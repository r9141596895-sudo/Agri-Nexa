import os
import tempfile
import pytest
from fastapi.testclient import TestClient
from backend.app.main import app
from backend.app.services.ml_service import ml_service
from backend.ml.preprocess import load_and_clean_crop_recommendation_data, load_and_clean_yield_dataset

client = TestClient(app)


def test_datasets_cleaning_and_preprocessing():
    crop_df, crop_audit = load_and_clean_crop_recommendation_data()
    assert len(crop_df) >= 2000
    assert crop_audit["num_classes"] == 22
    assert crop_df.isna().sum().sum() == 0

    yield_df, yield_audit = load_and_clean_yield_dataset()
    assert len(yield_df) >= 50
    assert yield_audit["unique_districts"] >= 10


def test_ml_models_load_and_report_real_metrics():
    status = ml_service.load_models()
    assert status["models_loaded"] is True
    assert status["crop_recommender_loaded"] is True
    assert status["disease_classifier_loaded"] is True
    assert status["yield_estimator_loaded"] is True

    resp = client.get("/api/v1/ml/metrics")
    assert resp.status_code == 200
    metrics = resp.json()
    assert 0.85 <= metrics["crop_recommender"]["test_accuracy"] <= 1.0
    assert len(metrics["crop_recommender"]["confusion_matrix"]) == 22
    assert "test_f1_macro" in metrics["disease_classifier"]
    assert "test_r2" in metrics["yield_estimator"]


def test_ml_crop_prediction_valid_and_invalid():
    # Valid rice profile from ICAR/India soil-climate benchmarks
    resp = client.post(
        "/api/v1/ml/predict-crop",
        json={
            "nitrogen": 90,
            "phosphorus": 42,
            "potassium": 43,
            "temperature": 21.0,
            "humidity": 82.0,
            "ph": 6.5,
            "rainfall": 203.0,
            "top_k": 3,
            "language": "en",
        },
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["recommended_crop"].lower() == "rice"
    assert data["confidence_pct"] > 50.0
    assert len(data["top_candidates"]) == 3
    assert len(data["top_candidates"][0]["nutrient_gap_advice"]) >= 1

    # Invalid pH (>14) and negative nitrogen must be rejected with 422
    bad_resp = client.post(
        "/api/v1/ml/predict-crop",
        json={
            "nitrogen": -10,
            "phosphorus": 40,
            "potassium": 40,
            "temperature": 25.0,
            "humidity": 70.0,
            "ph": 19.5,
            "rainfall": 100.0,
        },
    )
    assert bad_resp.status_code == 422


def test_ml_disease_prediction_valid_and_invalid():
    resp = client.post(
        "/api/v1/ml/predict-disease",
        json={
            "symptoms": "Dark brown circular spots with concentric rings target board pattern on tomato leaves",
            "crop": "Tomato",
            "language": "en",
        },
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["predicted_crop"] == "Tomato"
    assert "Early Blight" in data["predicted_disease"]
    assert len(data["top_matches"]) >= 1

    # Blank symptoms must fail validation
    bad_resp = client.post("/api/v1/ml/predict-disease", json={"symptoms": "   "})
    assert bad_resp.status_code == 422


def test_ml_yield_prediction():
    resp = client.post(
        "/api/v1/ml/predict-yield",
        json={
            "crop_name": "Sugarcane",
            "district": "Belagavi",
            "season": "Whole Year",
            "farm_area_acres": 2.0,
        },
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["predicted_yield_kg_per_ha"] > 10000
    assert data["estimated_total_quintals"] > 0


def test_document_upload_validation_and_soil_ml_prediction():
    # 1. Reject unsupported .exe file
    bad_upload = client.post(
        "/api/v1/documents/upload",
        files={"file": ("malware.exe", b"MZ\x90\x00", "application/octet-stream")},
        data={"document_category": "Soil Health Card", "language": "en"},
    )
    assert bad_upload.status_code == 400
    assert "unsupported file format" in bad_upload.json()["detail"].lower()

    # 2. Valid Soil Health Card .txt file extracts real values & runs ML prediction
    shc_text = (
        "SOIL HEALTH CARD\n"
        "District: Mandya\n"
        "pH: 6.5\n"
        "Electrical Conductivity (EC): 0.35 dS/m\n"
        "Organic Carbon: 0.54%\n"
        "Available Nitrogen (N): 85 kg/ha\n"
        "Available Phosphorus (P2O5): 45 kg/ha\n"
        "Available Potassium (K2O): 40 kg/ha\n"
    ).encode("utf-8")

    good_upload = client.post(
        "/api/v1/documents/upload",
        files={"file": ("mandya_shc.txt", shc_text, "text/plain")},
        data={"document_category": "Soil Health Card", "language": "en"},
    )
    assert good_upload.status_code == 200, good_upload.text
    doc = good_upload.json()
    assert doc["ocr_status"] == "SUCCESS"
    assert doc["structured_data"]["soil_ph"] == 6.5
    assert doc["structured_data"]["nitrogen_kg_ha"] == 85.0
    assert "ml_recommended_crop" in doc["structured_data"]
