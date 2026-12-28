"""
Real-Time ML Inference Service for FarmBridge AI.
Loads pre-trained scikit-learn artifacts at startup without retraining.
Provides real predictions for:
  1. Soil & Climate Crop Recommendation (RandomForest Classifier)
  2. ICAR Crop Disease Symptom Diagnosis (Word+Char TF-IDF + LogisticRegression)
  3. District Crop Yield Estimation (Log-Target Ridge/RF Regressor)
"""

import os
import json
import logging
from typing import Dict, Any, List, Optional
import joblib
import numpy as np
import pandas as pd

from backend.app.core.config import settings
from backend.app.services.crop_detector import crop_detector
from backend.ml.features import BASE_CROP_FEATURES

logger = logging.getLogger("krishi_mitra.ml_service")


class MLInferenceService:
    def __init__(self):
        self.artifacts_dir = os.path.abspath(settings.ML_ARTIFACTS_PATH)
        self.crop_artifact: Optional[Dict[str, Any]] = None
        self.disease_artifact: Optional[Dict[str, Any]] = None
        self.yield_artifact: Optional[Dict[str, Any]] = None
        self.evaluation_report: Optional[Dict[str, Any]] = None
        self.loaded = False

    def load_models(self) -> Dict[str, Any]:
        """Loads all pre-trained .joblib models and evaluation metrics from disk."""

        def _load_from_dir(target_dir: str) -> bool:
            c_path = os.path.join(target_dir, "crop_recommender.joblib")
            d_path = os.path.join(target_dir, "disease_classifier.joblib")
            y_path = os.path.join(target_dir, "yield_estimator.joblib")
            r_path = os.path.join(target_dir, "evaluation_report.json")
            if os.path.exists(r_path):
                try:
                    with open(r_path, "r", encoding="utf-8") as f:
                        self.evaluation_report = json.load(f)
                except Exception as report_err:
                    logger.warning("Failed to read evaluation_report.json at %s: %s", r_path, report_err)
            try:
                if os.path.exists(c_path) and os.path.exists(d_path) and os.path.exists(y_path):
                    self.crop_artifact = joblib.load(c_path)
                    self.disease_artifact = joblib.load(d_path)
                    self.yield_artifact = joblib.load(y_path)
                    return bool(self.crop_artifact and self.disease_artifact and self.yield_artifact)
            except Exception as load_err:
                logger.warning("Failed to unpickle ML artifacts at %s (%s); will rebuild for current environment.", target_dir, load_err)
                self.crop_artifact = None
                self.disease_artifact = None
                self.yield_artifact = None
            return False

        # Try configured artifacts_dir first, then /tmp/ml_artifacts if previously rebuilt on read-only FS
        if _load_from_dir(self.artifacts_dir) or _load_from_dir("/tmp/ml_artifacts"):
            self.loaded = True
        else:
            target_dir = self.artifacts_dir
            try:
                os.makedirs(target_dir, exist_ok=True)
                probe = os.path.join(target_dir, ".write_test")
                with open(probe, "w", encoding="utf-8") as pf:
                    pf.write("ok")
                os.remove(probe)
            except OSError:
                target_dir = "/tmp/ml_artifacts"
                os.makedirs(target_dir, exist_ok=True)

            logger.warning("Rebuilding ML artifacts at %s...", target_dir)
            try:
                import backend.ml.train_models as train_models_mod
                train_models_mod.ARTIFACTS_DIR = target_dir
                train_models_mod.main()
                self.loaded = _load_from_dir(target_dir)
            except Exception as rebuild_err:
                logger.exception("Failed to rebuild ML artifacts: %s", str(rebuild_err))
                self.loaded = False

        logger.info("ML models loaded successfully (loaded=%s)", self.loaded)
        return self.get_status()

    def ensure_loaded(self) -> None:
        if not self.loaded:
            self.load_models()

    def get_status(self) -> Dict[str, Any]:
        crop_acc = None
        disease_acc = None
        yield_r2 = None
        if self.evaluation_report:
            crop_acc = self.evaluation_report.get("crop_recommender", {}).get("test_accuracy")
            disease_acc = self.evaluation_report.get("disease_classifier", {}).get("test_accuracy")
            yield_r2 = self.evaluation_report.get("yield_estimator", {}).get("test_r2")
        return {
            "models_loaded": self.loaded,
            "crop_recommender_loaded": self.crop_artifact is not None,
            "disease_classifier_loaded": self.disease_artifact is not None,
            "yield_estimator_loaded": self.yield_artifact is not None,
            "crop_model_test_accuracy": crop_acc,
            "disease_model_test_accuracy": disease_acc,
            "yield_model_test_r2": yield_r2,
        }

    def get_evaluation_metrics(self) -> Dict[str, Any]:
        self.ensure_loaded()
        if not self.evaluation_report:
            raise RuntimeError("Model evaluation report is not available.")
        return self.evaluation_report

    def predict_crop(
        self,
        nitrogen: float,
        phosphorus: float,
        potassium: float,
        temperature: float,
        humidity: float,
        ph: float,
        rainfall: float,
        top_k: int = 3,
        language: str = "en",
    ) -> Dict[str, Any]:
        self.ensure_loaded()
        if not self.crop_artifact:
            raise RuntimeError("Crop recommendation model is not loaded.")

        pipe = self.crop_artifact["pipeline"]
        classes = self.crop_artifact["classes"]
        fert_targets = self.crop_artifact.get("fertilizer_targets", {})
        crop_profiles = self.crop_artifact.get("crop_profiles", {})

        X_input = pd.DataFrame([{
            "N": float(nitrogen),
            "P": float(phosphorus),
            "K": float(potassium),
            "temperature": float(temperature),
            "humidity": float(humidity),
            "ph": float(ph),
            "rainfall": float(rainfall),
        }])[BASE_CROP_FEATURES]

        probs = pipe.predict_proba(X_input)[0]
        top_indices = np.argsort(probs)[::-1][:top_k]

        candidates: List[Dict[str, Any]] = []
        for idx in top_indices:
            crop_label = classes[int(idx)]
            prob = float(probs[int(idx)])
            target = fert_targets.get(crop_label) or {}
            prof = crop_profiles.get(crop_label, {})

            advice = self._build_nutrient_gap_advice(
                nitrogen=nitrogen,
                phosphorus=phosphorus,
                potassium=potassium,
                ph=ph,
                target=target,
                profile=prof,
                language=language,
            )

            candidates.append({
                "crop": crop_label.title(),
                "probability": round(prob, 4),
                "confidence_pct": round(prob * 100.0, 2),
                "ideal_npk_ph": target if target else {
                    k: v["mean"] for k, v in prof.items() if k in ["N", "P", "K", "ph"]
                },
                "nutrient_gap_advice": advice,
            })

        best = candidates[0]
        model_name = self.crop_artifact.get("model_name", "RandomForest")
        test_acc = (
            self.evaluation_report.get("crop_recommender", {}).get("test_accuracy")
            if self.evaluation_report else None
        )

        if language == "kn":
            explanation = (
                f"ನಿಮ್ಮ ಮಣ್ಣಿನ NPK ({nitrogen:.0f}:{phosphorus:.0f}:{potassium:.0f}), pH ({ph:.1f}) ಮತ್ತು "
                f"ಹವಾಮಾನ ({temperature:.1f}°C, {humidity:.0f}% ತೇವಾಂಶ, {rainfall:.0f} mm ಮಳೆ) ಆಧಾರದ ಮೇಲೆ "
                f"{model_name} ML ಮಾದರಿಯು '{best['crop']}' ಬೆಳೆಯನ್ನು ({best['confidence_pct']}% ವಿಶ್ವಾಸಾರ್ಹತೆ) ಶಿಫಾರಸು ಮಾಡಿದೆ."
            )
        elif language == "hi":
            explanation = (
                f"आपकी मिट्टी के NPK ({nitrogen:.0f}:{phosphorus:.0f}:{potassium:.0f}), pH ({ph:.1f}) और "
                f"मौसम ({temperature:.1f}°C, {rainfall:.0f} mm वर्षा) के आधार पर {model_name} ML मॉडल ने "
                f"'{best['crop']}' की सिफारिश की है ({best['confidence_pct']}% विश्वास)।"
            )
        else:
            explanation = (
                f"Based on soil NPK ({nitrogen:.0f}:{phosphorus:.0f}:{potassium:.0f}), pH ({ph:.1f}), "
                f"temperature ({temperature:.1f}°C), humidity ({humidity:.0f}%), and rainfall ({rainfall:.0f} mm), "
                f"the trained {model_name} classifier predicts '{best['crop']}' as the top match ({best['confidence_pct']}% probability)."
            )

        return {
            "recommended_crop": best["crop"],
            "confidence_pct": best["confidence_pct"],
            "top_candidates": candidates,
            "model_used": model_name,
            "model_test_accuracy": test_acc,
            "explanation": explanation,
            "input_summary": {
                "nitrogen": float(nitrogen),
                "phosphorus": float(phosphorus),
                "potassium": float(potassium),
                "temperature": float(temperature),
                "humidity": float(humidity),
                "ph": float(ph),
                "rainfall": float(rainfall),
            },
        }

    def _build_nutrient_gap_advice(
        self,
        nitrogen: float,
        phosphorus: float,
        potassium: float,
        ph: float,
        target: Dict[str, Any],
        profile: Dict[str, Any],
        language: str,
    ) -> List[str]:
        advice: List[str] = []
        ref_n = target.get("N") or profile.get("N", {}).get("mean")
        ref_p = target.get("P") or profile.get("P", {}).get("mean")
        ref_k = target.get("K") or profile.get("K", {}).get("mean")
        ref_ph = target.get("pH") or profile.get("ph", {}).get("mean")

        if ref_n is not None:
            diff_n = ref_n - nitrogen
            if diff_n > 15:
                advice.append(
                    f"Nitrogen is low by ~{diff_n:.0f} kg/ha vs target ({ref_n:.0f}); supplement with green manure / split urea."
                    if language != "kn"
                    else f"ಸಾರಜನಕ (N) ಗುರಿ ಪ್ರಮಾಣಕ್ಕಿಂತ ({ref_n:.0f}) ಸುಮಾರು {diff_n:.0f} kg/ha ಕಡಿಮೆ ಇದೆ; ಹಸಿರೆಲೆ ಗೊಬ್ಬರ ಅಥವಾ ಯೂರಿಯಾ ನೀಡಿ."
                )
            elif diff_n < -25:
                advice.append(f"Nitrogen is high (+{-diff_n:.0f} kg/ha vs target); reduce basal urea to avoid lodging.")

        if ref_p is not None:
            diff_p = ref_p - phosphorus
            if diff_p > 12:
                advice.append(f"Phosphorus is below target ({ref_p:.0f} kg/ha); apply basal DAP or SSP with compost.")

        if ref_k is not None:
            diff_k = ref_k - potassium
            if diff_k > 15:
                advice.append(f"Potassium is below target ({ref_k:.0f} kg/ha); supplement with MOP / wood ash.")

        if ref_ph is not None:
            if ph < float(ref_ph) - 1.0:
                advice.append(f"Soil pH ({ph:.1f}) is acidic relative to ideal ({ref_ph:.1f}); consider agricultural lime.")
            elif ph > float(ref_ph) + 1.2:
                advice.append(f"Soil pH ({ph:.1f}) is alkaline relative to ideal ({ref_ph:.1f}); apply gypsum and organic matter.")

        if not advice:
            advice.append(
                "Soil NPK and pH are well aligned with this crop's agronomic target."
                if language != "kn"
                else "ಮಣ್ಣಿನ NPK ಮತ್ತು pH ಮಟ್ಟವು ಈ ಬೆಳೆಗೆ ಉತ್ತಮವಾಗಿ ಹೊಂದಿಕೆಯಾಗುತ್ತದೆ."
            )
        return advice

    def predict_disease(
        self,
        symptoms: str,
        crop: Optional[str] = None,
        language: str = "en",
        top_k: int = 3,
    ) -> Dict[str, Any]:
        self.ensure_loaded()
        if not self.disease_artifact:
            raise RuntimeError("Disease classification model is not loaded.")

        pipe = self.disease_artifact["pipeline"]
        classes = self.disease_artifact["classes"]
        catalog = self.disease_artifact["disease_catalog"]

        detected_crops = crop_detector.detect_crops_in_text(symptoms)
        crop_hint = crop.strip() if (crop and crop.strip()) else (detected_crops[0] if detected_crops else None)

        query_text = f"{crop_hint} {symptoms}" if crop_hint else symptoms
        probs = pipe.predict_proba([query_text])[0].copy()

        # Apply soft crop-consistent prior boost if user specified or mentioned a known crop
        if crop_hint:
            for i, cls_label in enumerate(classes):
                cls_crop = cls_label.split(" :: ")[0].strip().lower()
                if cls_crop == crop_hint.lower():
                    probs[i] *= 2.5
            prob_sum = float(np.sum(probs))
            if prob_sum > 0:
                probs = probs / prob_sum

        top_indices = np.argsort(probs)[::-1][:top_k]
        matches: List[Dict[str, Any]] = []
        for idx in top_indices:
            label = classes[int(idx)]
            prob = float(probs[int(idx)])
            rec = catalog.get(label, {})
            matches.append({
                "crop": rec.get("crop", label.split(" :: ")[0]),
                "disease_name": rec.get("disease_name", label.split(" :: ")[-1]),
                "disease_name_kn": rec.get("disease_name_kn"),
                "confidence_pct": round(prob * 100.0, 2),
                "category": rec.get("category"),
                "causal_organism": rec.get("causal_organism"),
                "symptoms": rec.get("symptoms_kn") if (language == "kn" and rec.get("symptoms_kn")) else rec.get("symptoms"),
                "cultural_and_biological_control": rec.get("cultural_and_biological_control"),
                "chemical_management": rec.get("chemical_management"),
                "source_institution": rec.get("source_institution"),
                "source_url": rec.get("source_url"),
            })

        best = matches[0]
        test_acc = (
            self.evaluation_report.get("disease_classifier", {}).get("test_accuracy")
            if self.evaluation_report else None
        )

        advisory = (
            f"Predicted {best['crop']} — {best['disease_name']} ({best['confidence_pct']}% confidence). "
            f"Bio/Cultural Control: {best.get('cultural_and_biological_control') or 'Consult local KVK.'}"
        )

        return {
            "detected_crop_hint": crop_hint,
            "predicted_disease": best["disease_name"],
            "predicted_crop": best["crop"],
            "confidence_pct": best["confidence_pct"],
            "top_matches": matches,
            "model_used": self.disease_artifact.get("model_name", "TF-IDF + LogisticRegression"),
            "model_test_accuracy": test_acc,
            "advisory_summary": advisory,
        }

    def predict_yield(
        self,
        crop_name: str,
        district: str = "Mandya",
        season: str = "Kharif",
        farm_area_acres: float = 1.0,
    ) -> Dict[str, Any]:
        self.ensure_loaded()
        if not self.yield_artifact:
            raise RuntimeError("Yield estimation model is not loaded.")

        pipe = self.yield_artifact["pipeline"]
        crop_categories = self.yield_artifact.get("crop_categories", {})
        district_defaults = self.yield_artifact.get("district_soil_defaults", {})

        # Resolve closest known crop & district soil context
        matched_crop = crop_name.strip()
        for kc in self.yield_artifact.get("known_crops", []):
            if matched_crop.lower() in kc.lower() or kc.lower() in matched_crop.lower():
                matched_crop = kc
                break

        soil_ctx = district_defaults.get(district)
        if not soil_ctx:
            # Fallback to Mandya or first available district
            soil_ctx = district_defaults.get("Mandya") or next(iter(district_defaults.values()))

        row = {
            "crop_name_clean": matched_crop,
            "crop_category_clean": crop_categories.get(matched_crop, "Field Crop"),
            "season_clean": season.strip(),
            "district": district.strip(),
            **soil_ctx,
        }
        X_in = pd.DataFrame([row])
        pred_kg_ha = float(max(100.0, pipe.predict(X_in)[0]))
        # 1 hectare = 2.47105 acres; 1 quintal = 100 kg
        pred_q_acre = pred_kg_ha / (100.0 * 2.47105)
        total_quintals = pred_q_acre * float(farm_area_acres)

        test_r2 = (
            self.evaluation_report.get("yield_estimator", {}).get("test_r2")
            if self.evaluation_report else None
        )

        return {
            "crop_name": matched_crop,
            "district": district,
            "season": season,
            "predicted_yield_kg_per_ha": round(pred_kg_ha, 2),
            "predicted_yield_quintals_per_acre": round(pred_q_acre, 2),
            "estimated_total_quintals": round(total_quintals, 2),
            "model_used": self.yield_artifact.get("model_name", "RidgeRegressor"),
            "model_test_r2": test_r2,
            "soil_context_used": {k: round(float(v), 2) for k, v in soil_ctx.items()},
        }


ml_service = MLInferenceService()
