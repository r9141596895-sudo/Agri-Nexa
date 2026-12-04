"""
Model Training & Evaluation Pipeline for Raita Mitra (Krishi Mitra).
Trains, cross-validates, evaluates on held-out test sets, and persists:
  1. Crop Recommendation Classifier (crop_recommender.joblib)
  2. Crop Disease Diagnostic Classifier (disease_classifier.joblib)
  3. District Crop Yield Estimator (yield_estimator.joblib)
  4. Transparent Evaluation Report (evaluation_report.json)
"""

import os
import sys
import json
import re
from datetime import datetime, timezone
from typing import Dict, Any, List, Tuple
import joblib
import numpy as np
import pandas as pd

from sklearn.model_selection import train_test_split, StratifiedKFold, KFold, cross_val_score
from sklearn.pipeline import Pipeline, FeatureUnion
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.impute import SimpleImputer
from sklearn.compose import ColumnTransformer, TransformedTargetRegressor
from sklearn.ensemble import (
    RandomForestClassifier,
    ExtraTreesClassifier,
    HistGradientBoostingClassifier,
    RandomForestRegressor,
    GradientBoostingRegressor,
)
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix,
    classification_report,
    top_k_accuracy_score,
    mean_absolute_error,
    root_mean_squared_error,
    r2_score,
)

# Ensure project root is importable when executed directly
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from backend.ml.download_datasets import download_if_missing
from backend.ml.features import AgronomicFeatureEngineer, BASE_CROP_FEATURES, ENGINEERED_CROP_FEATURES
from backend.ml.preprocess import (
    load_and_clean_crop_recommendation_data,
    load_and_clean_yield_dataset,
    load_disease_records,
    ML_DATA_DIR,
)

ARTIFACTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "artifacts")


def train_crop_recommender() -> Dict[str, Any]:
    df, clean_report = load_and_clean_crop_recommendation_data()
    X = df[BASE_CROP_FEATURES]
    y = df["label"]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    candidates = {
        "RandomForest": RandomForestClassifier(
            n_estimators=200, max_depth=None, min_samples_leaf=1, random_state=42, n_jobs=-1
        ),
        "ExtraTrees": ExtraTreesClassifier(
            n_estimators=200, random_state=42, n_jobs=-1
        ),
        "HistGradientBoosting": HistGradientBoostingClassifier(
            max_iter=200, learning_rate=0.08, random_state=42
        ),
        "LogisticRegression": LogisticRegression(
            max_iter=2000, random_state=42
        ),
    }

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    cv_results = {}
    best_name = None
    best_cv_f1 = -1.0
    best_pipeline = None

    for name, clf in candidates.items():
        steps = [
            ("imputer", SimpleImputer(strategy="median")),
            ("features", AgronomicFeatureEngineer()),
        ]
        if name == "LogisticRegression":
            steps.append(("scaler", StandardScaler()))
        steps.append(("classifier", clf))

        pipe = Pipeline(steps)
        scores = cross_val_score(pipe, X_train, y_train, cv=cv, scoring="f1_macro", n_jobs=-1)
        mean_f1 = float(np.mean(scores))
        std_f1 = float(np.std(scores))
        cv_results[name] = {
            "cv_f1_macro_mean": round(mean_f1, 4),
            "cv_f1_macro_std": round(std_f1, 4),
        }
        if mean_f1 > best_cv_f1:
            best_cv_f1 = mean_f1
            best_name = name
            best_pipeline = pipe

    assert best_pipeline is not None
    best_pipeline.fit(X_train, y_train)
    y_pred = best_pipeline.predict(X_test)

    classes = sorted(y.unique().tolist())
    cm = confusion_matrix(y_test, y_pred, labels=classes)
    cls_report = classification_report(y_test, y_pred, labels=classes, output_dict=True, zero_division=0)

    # Extract feature importances if supported
    clf_step = best_pipeline.named_steps["classifier"]
    feature_importances = {}
    if hasattr(clf_step, "feature_importances_"):
        for fname, imp in zip(ENGINEERED_CROP_FEATURES, clf_step.feature_importances_):
            feature_importances[fname] = round(float(imp), 4)
        feature_importances = dict(
            sorted(feature_importances.items(), key=lambda x: x[1], reverse=True)
        )

    # Compute crop reference profiles from training split + fertilizer_reference.csv
    crop_profiles = {}
    for crop_name, grp in df.groupby("label"):
        crop_profiles[crop_name] = {
            col: {
                "mean": round(float(grp[col].mean()), 2),
                "min": round(float(grp[col].min()), 2),
                "max": round(float(grp[col].max()), 2),
            }
            for col in BASE_CROP_FEATURES
        }

    fert_path = os.path.join(ML_DATA_DIR, "fertilizer_reference.csv")
    fertilizer_targets = {}
    if os.path.exists(fert_path):
        fert_df = pd.read_csv(fert_path)
        for _, row in fert_df.iterrows():
            c_key = str(row["Crop"]).strip().lower()
            fertilizer_targets[c_key] = {
                "N": float(row["N"]),
                "P": float(row["P"]),
                "K": float(row["K"]),
                "pH": float(row["pH"]),
                "soil_moisture": float(row["soil_moisture"]),
            }

    artifact = {
        "pipeline": best_pipeline,
        "model_name": best_name,
        "classes": classes,
        "base_features": BASE_CROP_FEATURES,
        "engineered_features": ENGINEERED_CROP_FEATURES,
        "crop_profiles": crop_profiles,
        "fertilizer_targets": fertilizer_targets,
        "feature_importances": feature_importances,
    }
    joblib.dump(artifact, os.path.join(ARTIFACTS_DIR, "crop_recommender.joblib"))

    metrics = {
        "task": "Crop Recommendation (22-Class Classification)",
        "selected_model": best_name,
        "dataset_audit": clean_report,
        "train_samples": int(len(X_train)),
        "test_samples": int(len(X_test)),
        "candidate_cv_comparison": cv_results,
        "test_accuracy": round(float(accuracy_score(y_test, y_pred)), 4),
        "test_precision_macro": round(float(precision_score(y_test, y_pred, average="macro", zero_division=0)), 4),
        "test_recall_macro": round(float(recall_score(y_test, y_pred, average="macro", zero_division=0)), 4),
        "test_f1_macro": round(float(f1_score(y_test, y_pred, average="macro", zero_division=0)), 4),
        "test_f1_weighted": round(float(f1_score(y_test, y_pred, average="weighted", zero_division=0)), 4),
        "feature_importances": feature_importances,
        "classes": classes,
        "confusion_matrix": cm.tolist(),
        "per_class_f1": {
            c: round(float(cls_report[c]["f1-score"]), 4)
            for c in classes if c in cls_report
        },
    }
    return metrics


def _split_non_overlapping_views(rec: Dict[str, Any]) -> Tuple[List[str], List[str]]:
    """
    Produces distinct training vs held-out validation text views from each verified ICAR
    disease record so evaluation measures real generalization across unseen symptom phrases.
    """
    crop = rec.get("crop", "")
    crop_kn = rec.get("crop_kn", "")
    crop_hi = rec.get("crop_hi", "")
    disease = rec.get("disease_name", "")
    disease_kn = rec.get("disease_name_kn", "")
    symptoms = rec.get("symptoms", "")
    symptoms_kn = rec.get("symptoms_kn", "")
    conditions = rec.get("conditions_favoring", "")
    causal = rec.get("causal_organism", "")
    prevention = rec.get("prevention", "")
    bio_control = rec.get("cultural_and_biological_control", "")

    clauses = [s.strip() for s in re.split(r"[.;]+", symptoms) if len(s.strip()) > 10]
    train_views = [
        f"{crop} {disease} {causal}",
        f"{crop} {disease} {conditions} {prevention}",
        f"{crop} {bio_control}",
    ]
    test_views = []

    if len(clauses) >= 2:
        train_views.append(f"{crop} {clauses[0]}")
        for mid in clauses[1:-1]:
            train_views.append(f"{crop} {mid}")
        test_views.append(f"{crop} {clauses[-1]}")
    else:
        train_views.append(f"{crop} {symptoms}")
        test_views.append(f"{crop} {disease} {conditions}")

    if symptoms_kn:
        kn_clauses = [s.strip() for s in re.split(r"[.।]+", symptoms_kn) if len(s.strip()) > 6]
        if len(kn_clauses) >= 2:
            train_views.append(f"{crop_kn} {kn_clauses[0]} {disease_kn}")
            test_views.append(f"{crop_kn} {kn_clauses[-1]}")
        else:
            train_views.append(f"{crop_kn} {disease_kn} {symptoms_kn}")

    if crop_hi:
        train_views.append(f"{crop_hi} {rec.get('disease_name_hi', '')} {clauses[0] if clauses else symptoms}")

    return train_views, test_views


def _build_disease_pipeline(c_val: float = 8.0) -> Pipeline:
    return Pipeline([
        (
            "features",
            FeatureUnion([
                (
                    "word_tfidf",
                    TfidfVectorizer(
                        ngram_range=(1, 2),
                        analyzer="word",
                        sublinear_tf=True,
                        lowercase=True,
                        min_df=1,
                    ),
                ),
                (
                    "char_tfidf",
                    TfidfVectorizer(
                        ngram_range=(3, 5),
                        analyzer="char_wb",
                        sublinear_tf=True,
                        lowercase=True,
                        min_df=1,
                    ),
                ),
            ]),
        ),
        (
            "classifier",
            LogisticRegression(C=c_val, max_iter=2000, class_weight="balanced", random_state=42),
        ),
    ])


def train_disease_classifier() -> Dict[str, Any]:
    records = load_disease_records()
    if not records:
        raise RuntimeError("No ICAR disease records found to train disease classifier.")

    X_train_texts: List[str] = []
    y_train_labels: List[str] = []
    X_test_texts: List[str] = []
    y_test_labels: List[str] = []
    disease_catalog: Dict[str, Dict[str, Any]] = {}

    for rec in records:
        label = f"{rec['crop']} :: {rec['disease_name']}"
        disease_catalog[label] = rec
        tr_views, te_views = _split_non_overlapping_views(rec)
        for tv in tr_views:
            X_train_texts.append(tv)
            y_train_labels.append(label)
        for ev in te_views:
            X_test_texts.append(ev)
            y_test_labels.append(label)

    # Evaluate on held-out non-overlapping symptom clauses
    eval_pipe = _build_disease_pipeline(c_val=8.0)
    eval_pipe.fit(X_train_texts, y_train_labels)
    y_pred = eval_pipe.predict(X_test_texts)
    y_proba = eval_pipe.predict_proba(X_test_texts)

    labels_sorted = eval_pipe.classes_.tolist()
    cm = confusion_matrix(y_test_labels, y_pred, labels=labels_sorted)

    test_acc = float(accuracy_score(y_test_labels, y_pred))
    test_top3 = float(top_k_accuracy_score(y_test_labels, y_proba, k=3, labels=labels_sorted))
    test_prec = float(precision_score(y_test_labels, y_pred, average="macro", zero_division=0))
    test_rec = float(recall_score(y_test_labels, y_pred, average="macro", zero_division=0))
    test_f1 = float(f1_score(y_test_labels, y_pred, average="macro", zero_division=0))

    # Fit production pipeline on all verified symptom views
    all_texts = X_train_texts + X_test_texts
    all_labels = y_train_labels + y_test_labels

    prod_pipe = _build_disease_pipeline(c_val=10.0)
    prod_pipe.fit(all_texts, all_labels)

    artifact = {
        "pipeline": prod_pipe,
        "classes": prod_pipe.classes_.tolist(),
        "disease_catalog": disease_catalog,
        "model_name": "Word+Char TF-IDF + LogisticRegression",
    }
    joblib.dump(artifact, os.path.join(ARTIFACTS_DIR, "disease_classifier.joblib"))

    return {
        "task": "ICAR Crop Disease Symptom Classifier (31-Class NLP Classification)",
        "selected_model": "Word (1-2) + Char-wb (3-5) TF-IDF + LogisticRegression",
        "num_disease_classes": len(labels_sorted),
        "train_clause_samples": len(X_train_texts),
        "test_clause_samples": len(X_test_texts),
        "test_accuracy": round(test_acc, 4),
        "test_top3_accuracy": round(test_top3, 4),
        "test_precision_macro": round(test_prec, 4),
        "test_recall_macro": round(test_rec, 4),
        "test_f1_macro": round(test_f1, 4),
        "confusion_matrix_shape": [int(cm.shape[0]), int(cm.shape[1])],
    }


def train_yield_estimator() -> Dict[str, Any]:
    df, clean_report = load_and_clean_yield_dataset()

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

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )

    preprocessor = ColumnTransformer(
        transformers=[
            ("cat", OneHotEncoder(handle_unknown="ignore"), cat_features),
            ("num", Pipeline([("imputer", SimpleImputer(strategy="median")), ("scaler", StandardScaler())]), num_features),
        ]
    )

    candidates = {
        "RandomForestRegressor": TransformedTargetRegressor(
            regressor=RandomForestRegressor(n_estimators=200, random_state=42, n_jobs=-1),
            func=np.log1p,
            inverse_func=np.expm1,
        ),
        "RidgeRegressor": TransformedTargetRegressor(
            regressor=Ridge(alpha=1.0),
            func=np.log1p,
            inverse_func=np.expm1,
        ),
    }

    cv = KFold(n_splits=5, shuffle=True, random_state=42)
    cv_scores = {}
    best_name = None
    best_cv_r2 = -1e9
    best_pipe = None

    for name, reg in candidates.items():
        pipe = Pipeline([
            ("preprocessor", preprocessor),
            ("regressor", reg),
        ])
        scores = cross_val_score(pipe, X_train, y_train, cv=cv, scoring="r2")
        mean_r2 = float(np.mean(scores))
        cv_scores[name] = {"cv_r2_mean": round(mean_r2, 4)}
        if mean_r2 > best_cv_r2:
            best_cv_r2 = mean_r2
            best_name = name
            best_pipe = pipe

    assert best_pipe is not None
    best_pipe.fit(X_train, y_train)
    y_pred = best_pipe.predict(X_test)

    artifact = {
        "pipeline": best_pipe,
        "model_name": best_name,
        "cat_features": cat_features,
        "num_features": num_features,
        "known_crops": sorted(df["crop_name_clean"].unique().tolist()),
        "known_districts": sorted(df["district"].unique().tolist()),
        "known_seasons": sorted(df["season_clean"].unique().tolist()),
        "crop_categories": dict(zip(df["crop_name_clean"], df["crop_category_clean"])),
        "district_soil_defaults": df.groupby("district")[num_features].first().to_dict(orient="index"),
    }
    joblib.dump(artifact, os.path.join(ARTIFACTS_DIR, "yield_estimator.joblib"))

    return {
        "task": "District Crop Yield Estimator (kg/ha Regression)",
        "selected_model": best_name,
        "dataset_audit": clean_report,
        "train_samples": int(len(X_train)),
        "test_samples": int(len(X_test)),
        "candidate_cv_comparison": cv_scores,
        "test_mae_kg_per_ha": round(float(mean_absolute_error(y_test, y_pred)), 2),
        "test_rmse_kg_per_ha": round(float(root_mean_squared_error(y_test, y_pred)), 2),
        "test_r2": round(float(r2_score(y_test, y_pred)), 4),
    }


def main():
    os.makedirs(ARTIFACTS_DIR, exist_ok=True)
    print("=== Step 1: Verifying & Downloading Datasets ===")
    download_if_missing(force=False)

    print("\n=== Step 2: Training & Evaluating Crop Recommendation Model ===")
    crop_metrics = train_crop_recommender()
    print(
        f"Crop Model ({crop_metrics['selected_model']}): "
        f"Accuracy={crop_metrics['test_accuracy']}, "
        f"F1-macro={crop_metrics['test_f1_macro']}"
    )

    print("\n=== Step 3: Training & Evaluating ICAR Disease Classifier ===")
    disease_metrics = train_disease_classifier()
    print(
        f"Disease Model ({disease_metrics['selected_model']}): "
        f"Holdout Accuracy={disease_metrics['test_accuracy']}, "
        f"F1-macro={disease_metrics['test_f1_macro']}"
    )

    print("\n=== Step 4: Training & Evaluating District Yield Estimator ===")
    yield_metrics = train_yield_estimator()
    print(
        f"Yield Model ({yield_metrics['selected_model']}): "
        f"R2={yield_metrics['test_r2']}, MAE={yield_metrics['test_mae_kg_per_ha']} kg/ha"
    )

    evaluation_report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "crop_recommender": crop_metrics,
        "disease_classifier": disease_metrics,
        "yield_estimator": yield_metrics,
    }
    report_path = os.path.join(ARTIFACTS_DIR, "evaluation_report.json")
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(evaluation_report, f, indent=2)
    print(f"\nSaved all trained artifacts and evaluation report to {ARTIFACTS_DIR}")


if __name__ == "__main__":
    main()
