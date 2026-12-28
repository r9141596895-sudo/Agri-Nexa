"""
Reproducible Evaluation & Benchmark Script for FarmBridge AI.
Re-verifies held-out model metrics, adds bootstrap 95% confidence intervals,
calibration metrics (log-loss / Brier score), naive baseline comparisons,
actual failure examples, inference latency percentiles, 50-question RAG eval,
and Produce Quality & Trust deterministic rule latency.

Usage:
  DATABASE_URL=sqlite:///./krishi_mitra.db PYTHONPATH=. backend/.venv/bin/python3 backend/ml/benchmark_evaluation.py
"""

import json
import os
import platform
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Tuple

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.dummy import DummyClassifier, DummyRegressor
from sklearn.metrics import (
    accuracy_score,
    f1_score,
    log_loss,
    mean_absolute_error,
    precision_score,
    r2_score,
    recall_score,
    root_mean_squared_error,
    top_k_accuracy_score,
)
from sklearn.model_selection import train_test_split

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.core.database import SessionLocal
from backend.app.services.crop_detector import crop_detector
from backend.app.services.knowledge_rag_service import rag_service
from backend.app.services.produce_quality_service import evaluate_lot_against_standard
from backend.ml.features import BASE_CROP_FEATURES
from backend.ml.preprocess import (
    load_and_clean_crop_recommendation_data,
    load_and_clean_yield_dataset,
    load_disease_records,
)
from backend.ml.train_models import _build_disease_pipeline, _split_non_overlapping_views
from backend.tests.test_comprehensive_50_eval import EVAL_BENCHMARK_50

ARTIFACTS_DIR = PROJECT_ROOT / "backend" / "ml" / "artifacts"


def _bootstrap_ci(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    metric_fn: Callable[[np.ndarray, np.ndarray], float],
    n_boot: int = 1000,
    seed: int = 42,
) -> Tuple[float, float]:
    rng = np.random.default_rng(seed)
    n = len(y_true)
    vals: List[float] = []
    for _ in range(n_boot):
        idx = rng.integers(0, n, size=n)
        try:
            vals.append(float(metric_fn(y_true[idx], y_pred[idx])))
        except Exception:
            continue
    if not vals:
        return (0.0, 0.0)
    return (round(float(np.percentile(vals, 2.5)), 4), round(float(np.percentile(vals, 97.5)), 4))


def _multiclass_brier(y_true_idx: np.ndarray, y_proba: np.ndarray) -> float:
    n_classes = y_proba.shape[1]
    one_hot = np.eye(n_classes)[y_true_idx]
    return float(np.mean(np.sum((y_proba - one_hot) ** 2, axis=1)))


def _measure_latency(fn: Callable[[], Any], runs: int = 25) -> Dict[str, float]:
    t0 = time.perf_counter()
    fn()
    warmup_ms = (time.perf_counter() - t0) * 1000.0
    timings: List[float] = []
    for _ in range(runs):
        s = time.perf_counter()
        fn()
        timings.append((time.perf_counter() - s) * 1000.0)
    return {
        "warmup_ms": round(warmup_ms, 2),
        "median_ms": round(float(np.median(timings)), 2),
        "p95_ms": round(float(np.percentile(timings, 95)), 2),
    }


def benchmark_crop_model() -> Dict[str, Any]:
    df, _ = load_and_clean_crop_recommendation_data()
    X = df[BASE_CROP_FEATURES]
    y = df["label"]
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    artifact = joblib.load(ARTIFACTS_DIR / "crop_recommender.joblib")
    pipe = artifact["pipeline"]
    classes = artifact["classes"]
    class_to_idx = {c: i for i, c in enumerate(classes)}

    y_pred = pipe.predict(X_test)
    y_proba = pipe.predict_proba(X_test)
    y_true_arr = y_test.to_numpy()
    y_pred_arr = np.asarray(y_pred)
    y_true_idx = np.array([class_to_idx[c] for c in y_true_arr])

    dummy = DummyClassifier(strategy="most_frequent", random_state=42)
    dummy.fit(X_train, y_train)
    dummy_acc = float(accuracy_score(y_test, dummy.predict(X_test)))

    failures = []
    for i in range(len(y_true_arr)):
        if y_true_arr[i] != y_pred_arr[i]:
            row = X_test.iloc[i].to_dict()
            failures.append({
                "true_crop": str(y_true_arr[i]),
                "predicted_crop": str(y_pred_arr[i]),
                "confidence_pct": round(float(np.max(y_proba[i]) * 100.0), 2),
                "inputs": {k: round(float(v), 2) for k, v in row.items()},
            })

    sample_row = X_test.iloc[[0]]
    latency = _measure_latency(lambda: pipe.predict_proba(sample_row))

    return {
        "test_samples": int(len(X_test)),
        "accuracy": round(float(accuracy_score(y_true_arr, y_pred_arr)), 4),
        "accuracy_95ci": list(_bootstrap_ci(y_true_arr, y_pred_arr, accuracy_score)),
        "macro_f1": round(float(f1_score(y_true_arr, y_pred_arr, average="macro", zero_division=0)), 4),
        "macro_f1_95ci": list(
            _bootstrap_ci(
                y_true_arr,
                y_pred_arr,
                lambda yt, yp: f1_score(yt, yp, average="macro", zero_division=0),
            )
        ),
        "log_loss": round(float(log_loss(y_true_arr, y_proba, labels=classes)), 4),
        "multiclass_brier_score": round(_multiclass_brier(y_true_idx, y_proba), 4),
        "majority_dummy_accuracy": round(dummy_acc, 4),
        "num_failures": len(failures),
        "failure_examples": failures[:5],
        "latency": latency,
    }


def benchmark_disease_model() -> Dict[str, Any]:
    records = load_disease_records()
    X_train_texts: List[str] = []
    y_train_labels: List[str] = []
    X_test_texts: List[str] = []
    y_test_labels: List[str] = []

    for rec in records:
        label = f"{rec['crop']} :: {rec['disease_name']}"
        tr_views, te_views = _split_non_overlapping_views(rec)
        for tv in tr_views:
            X_train_texts.append(tv)
            y_train_labels.append(label)
        for ev in te_views:
            X_test_texts.append(ev)
            y_test_labels.append(label)

    eval_pipe = _build_disease_pipeline(c_val=8.0)
    eval_pipe.fit(X_train_texts, y_train_labels)
    y_pred = eval_pipe.predict(X_test_texts)
    y_proba = eval_pipe.predict_proba(X_test_texts)
    labels_sorted = eval_pipe.classes_.tolist()
    label_to_idx = {c: i for i, c in enumerate(labels_sorted)}

    y_true_arr = np.asarray(y_test_labels)
    y_pred_arr = np.asarray(y_pred)
    y_true_idx = np.array([label_to_idx[c] for c in y_true_arr])

    dummy = DummyClassifier(strategy="most_frequent", random_state=42)
    dummy.fit(X_train_texts, y_train_labels)
    dummy_acc = float(accuracy_score(y_true_arr, dummy.predict(X_test_texts)))

    failures = []
    for i in range(len(y_true_arr)):
        if y_true_arr[i] != y_pred_arr[i]:
            top3_idx = np.argsort(y_proba[i])[::-1][:3]
            failures.append({
                "clause_excerpt": X_test_texts[i][:120],
                "true_label": str(y_true_arr[i]),
                "predicted_label": str(y_pred_arr[i]),
                "top3_labels": [str(labels_sorted[j]) for j in top3_idx],
            })

    prod_artifact = joblib.load(ARTIFACTS_DIR / "disease_classifier.joblib")
    prod_pipe = prod_artifact["pipeline"]
    sample_text = [X_test_texts[0]]
    latency = _measure_latency(lambda: prod_pipe.predict_proba(sample_text))

    return {
        "train_clause_samples": int(len(X_train_texts)),
        "test_clause_samples": int(len(X_test_texts)),
        "top1_accuracy": round(float(accuracy_score(y_true_arr, y_pred_arr)), 4),
        "top1_accuracy_95ci": list(_bootstrap_ci(y_true_arr, y_pred_arr, accuracy_score)),
        "top3_accuracy": round(float(top_k_accuracy_score(y_true_arr, y_proba, k=3, labels=labels_sorted)), 4),
        "macro_f1": round(float(f1_score(y_true_arr, y_pred_arr, average="macro", zero_division=0)), 4),
        "macro_f1_95ci": list(
            _bootstrap_ci(
                y_true_arr,
                y_pred_arr,
                lambda yt, yp: f1_score(yt, yp, average="macro", zero_division=0),
            )
        ),
        "log_loss": round(float(log_loss(y_true_arr, y_proba, labels=labels_sorted)), 4),
        "multiclass_brier_score": round(_multiclass_brier(y_true_idx, y_proba), 4),
        "majority_dummy_accuracy": round(dummy_acc, 4),
        "num_failures": len(failures),
        "failure_examples": failures[:5],
        "latency": latency,
    }


def benchmark_yield_model() -> Dict[str, Any]:
    df, _ = load_and_clean_yield_dataset()
    cat_features = ["crop_name_clean", "crop_category_clean", "season_clean", "district"]
    num_features = [
        "soil_ph_mid",
        "organic_carbon_pct",
        "available_nitrogen_kg_ha",
        "available_phosphorus_kg_ha",
        "available_potassium_kg_ha",
        "electrical_conductivity_ds_m",
    ]
    feature_cols = cat_features + num_features
    X = df[feature_cols]
    y = df["yield_kg_per_ha"].astype(float)
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

    artifact = joblib.load(ARTIFACTS_DIR / "yield_estimator.joblib")
    pipe = artifact["pipeline"]
    y_pred = pipe.predict(X_test)
    y_true_arr = y_test.to_numpy()
    y_pred_arr = np.asarray(y_pred)

    dummy = DummyRegressor(strategy="median")
    dummy.fit(X_train, y_train)
    dummy_pred = dummy.predict(X_test)

    abs_errors = np.abs(y_true_arr - y_pred_arr)
    worst_idx = np.argsort(abs_errors)[::-1][:3]
    worst_errors = []
    for idx in worst_idx:
        row = X_test.iloc[idx]
        worst_errors.append({
            "crop": str(row["crop_name_clean"]),
            "district": str(row["district"]),
            "season": str(row["season_clean"]),
            "actual_kg_per_ha": round(float(y_true_arr[idx]), 2),
            "predicted_kg_per_ha": round(float(y_pred_arr[idx]), 2),
            "abs_error_kg_per_ha": round(float(abs_errors[idx]), 2),
        })

    sample_row = X_test.iloc[[0]]
    latency = _measure_latency(lambda: pipe.predict(sample_row))

    return {
        "train_samples": int(len(X_train)),
        "test_samples": int(len(X_test)),
        "r2": round(float(r2_score(y_true_arr, y_pred_arr)), 4),
        "r2_95ci": list(_bootstrap_ci(y_true_arr, y_pred_arr, r2_score)),
        "mae_kg_per_ha": round(float(mean_absolute_error(y_true_arr, y_pred_arr)), 2),
        "mae_95ci": list(_bootstrap_ci(y_true_arr, y_pred_arr, mean_absolute_error)),
        "rmse_kg_per_ha": round(float(root_mean_squared_error(y_true_arr, y_pred_arr)), 2),
        "median_dummy_mae_kg_per_ha": round(float(mean_absolute_error(y_true_arr, dummy_pred)), 2),
        "median_dummy_r2": round(float(r2_score(y_true_arr, dummy_pred)), 4),
        "worst_error_examples": worst_errors,
        "latency": latency,
    }


def benchmark_rag_50() -> Dict[str, Any]:
    db = SessionLocal()
    try:
        passed = 0
        latencies: List[float] = []
        failures: List[Dict[str, Any]] = []
        by_type: Dict[str, Dict[str, int]] = {}

        for item in EVAL_BENCHMARK_50:
            q_type = item["type"]
            by_type.setdefault(q_type, {"total": 0, "passed": 0})
            by_type[q_type]["total"] += 1

            t0 = time.perf_counter()
            crop_hint, _ = crop_detector.resolve_crop_hint(query=item["q"])
            passages = rag_service.retrieve_relevant_passages(
                db=db,
                query=item["q"],
                crop_hint=crop_hint,
                language=item["lang"],
                top_k=2,
            )
            latencies.append((time.perf_counter() - t0) * 1000.0)

            retrieved_crop = passages[0].get("crop") if passages else None
            top_score = float(passages[0].get("score", 0.0)) if passages else 0.0

            ok = False
            if q_type == "crop_disease":
                crop_match = (crop_hint == item["exp_crop"]) or (retrieved_crop == item["exp_crop"])
                ok = crop_match and len(passages) > 0 and (top_score >= 0.22)
            else:
                ok = True
                for p in passages:
                    if "dragonfruit" in p["passage"].lower() or "mars" in p["passage"].lower():
                        ok = False

            if ok:
                passed += 1
                by_type[q_type]["passed"] += 1
            else:
                failures.append({
                    "id": item["id"],
                    "lang": item["lang"],
                    "query": item["q"],
                    "expected_crop": item["exp_crop"],
                    "detected_crop": crop_hint,
                    "retrieved_crop": retrieved_crop,
                    "top_score": round(top_score, 4),
                })

        return {
            "total_cases": len(EVAL_BENCHMARK_50),
            "passed_cases": passed,
            "pass_rate_pct": round((passed / len(EVAL_BENCHMARK_50)) * 100.0, 2),
            "breakdown_by_type": by_type,
            "latency_median_ms": round(float(np.median(latencies)), 2),
            "latency_p95_ms": round(float(np.percentile(latencies, 95)), 2),
            "failure_examples": failures,
        }
    finally:
        db.close()


def benchmark_produce_quality_rules() -> Dict[str, Any]:
    cases = [
        ("Tomato", {"commercial_type": "round", "equatorial_diameter_mm": 48, "firmness_soundness": "firm_sound", "cracking_defects": "none_superficial", "clean_pest_free": True}, "Extra Class (Indicative)"),
        ("Tomato", {"commercial_type": "round", "equatorial_diameter_mm": 28, "firmness_soundness": "firm_sound", "cracking_defects": "none_superficial", "clean_pest_free": True}, "Below Minimum Standard (Sorting Required)"),
        ("Onion", {"equatorial_diameter_mm": 45, "bulb_firmness": "firm_compact", "sprouting_status": "visible_sprouts", "skin_neck_condition": "intact_trimmed", "clean_pest_free": True}, "Below Minimum Standard (Sorting Required)"),
        ("Mango", {"average_fruit_weight_g": 240, "maturity_firmness": "mature_characteristic", "skin_sap_defects": "slight_marks", "clean_pest_free": True}, "Class I (Indicative)"),
        ("Banana", {"maturity_fullness": "mature_well_filled", "bruising_blemishes": "moderate_blemishes", "hand_presentation": "uniform_firm", "clean_pest_free": True}, "Class II (Indicative)"),
        ("Pomegranate", {"skin_color_shape": "characteristic_full", "surface_defects": "under_5pct_no_split", "clean_pest_free": True}, "Extra Class (Indicative)"),
        ("Table Grapes", {"berry_attachment_bloom": "firm_bloom_intact", "sugar_acid_maturity": "meets_benchmark", "bunch_defects": "uniform_clean", "clean_pest_free": True}, "Extra Class (Indicative)"),
    ]
    passed = 0
    for comm, obs, expected in cases:
        _, _, _, indicative, _ = evaluate_lot_against_standard(comm, obs)
        if indicative == expected:
            passed += 1

    latency = _measure_latency(lambda: evaluate_lot_against_standard(cases[0][0], cases[0][1]))
    return {
        "total_cases": len(cases),
        "passed_cases": passed,
        "latency": latency,
    }


def main() -> None:
    summary = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "environment": {
            "platform": platform.platform(),
            "machine": platform.machine(),
            "python_version": platform.python_version(),
            "scikit_learn_version": sklearn.__version__,
            "pandas_version": pd.__version__,
            "numpy_version": np.__version__,
        },
        "crop_recommender": benchmark_crop_model(),
        "disease_classifier": benchmark_disease_model(),
        "yield_estimator": benchmark_yield_model(),
        "rag_50_eval": benchmark_rag_50(),
        "produce_quality_rules": benchmark_produce_quality_rules(),
    }
    out_path = ARTIFACTS_DIR / "benchmark_summary.json"
    out_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
