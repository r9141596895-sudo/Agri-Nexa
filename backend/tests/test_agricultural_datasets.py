import pytest
from fastapi.testclient import TestClient
from backend.app.main import app
from backend.app.core.database import SessionLocal, Base, engine
from backend.app.services.agricultural_data_service import agricultural_data_service
from backend.app.services.agricultural_qa_service import agricultural_qa_service
from backend.app.models.models import FarmerProfile

client = TestClient(app)

@pytest.fixture(scope="module")
def setup_agri_data():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    agricultural_data_service.sync_open_datasets(db)
    yield db
    db.close()

def test_endpoint_district_crop_statistics(setup_agri_data):
    """Verifies GET /api/v1/agriculture/district-crops returns real APY numbers."""
    resp = client.get("/api/v1/agriculture/district-crops?district=Belagavi")
    assert resp.status_code == 200
    data = resp.json()
    assert data["district"] == "Belagavi"
    assert data["total_crops_recorded"] > 0
    # Sugarcane is #1
    sugarcane = next((c for c in data["major_crops"] if "Sugarcane" in c["crop_name"]), None)
    assert sugarcane is not None
    assert sugarcane["cultivated_area_ha"] > 100000
    assert sugarcane["production_tonnes"] > 10000000

def test_endpoint_crop_varieties(setup_agri_data):
    """Verifies GET /api/v1/agriculture/crop-varieties returns ICAR cultivars with evidence categories."""
    resp = client.get("/api/v1/agriculture/crop-varieties?crop=Tomato")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total_varieties"] > 0
    rakshak = next((v for v in data["varieties"] if "Rakshak" in v["variety_name"]), None)
    assert rakshak is not None
    assert rakshak["evidence_category"] == "OFFICIAL_RECOMMENDATION"
    assert "IIHR" in rakshak["publishing_org"]

def test_endpoint_soil_profile(setup_agri_data):
    """Verifies GET /api/v1/agriculture/soil-profile returns exact pH and nutrient benchmarks."""
    resp = client.get("/api/v1/agriculture/soil-profile?district=Mandya")
    assert resp.status_code == 200
    data = resp.json()
    assert data["district"] == "Mandya"
    assert data["soil_ph_min"] is not None
    assert data["available_nitrogen_kg_ha"] is not None
    assert data["measurement_type"] in ["SOIL_HEALTH_CARD_AGGREGATE", "LAB_SOIL_SAMPLE"]

def test_endpoint_dataset_catalog(setup_agri_data):
    """Verifies GET /api/v1/agriculture/dataset-catalog returns audit metadata."""
    resp = client.get("/api/v1/agriculture/dataset-catalog")
    assert resp.status_code == 200
    catalog = resp.json()
    assert len(catalog) >= 3

def test_agent_12_capabilities_and_location_override(setup_agri_data):
    """Verifies location override: prompt district overrides profile location."""
    db = setup_agri_data
    fake_profile = FarmerProfile(district="Mandya", state="Karnataka")

    # Override: prompt says Belagavi, profile is Mandya
    res = agricultural_qa_service.handle_agricultural_query(
        db=db,
        query="Which crop has the largest cultivated area in Belagavi?",
        language="en",
        farm_profile=fake_profile
    )
    assert res is not None
    assert "Sugarcane" in res["answer"]
    assert "Belagavi" in res["answer"]
    assert len(res["citations"]) > 0
    assert res["citations"][0].url.startswith("http")
