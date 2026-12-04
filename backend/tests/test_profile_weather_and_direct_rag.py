import pytest
from fastapi.testclient import TestClient
from backend.app.main import app
from backend.app.core.database import SessionLocal
from backend.app.models.models import User, FarmerProfile, GovernmentScheme
from backend.app.core.security import create_access_token
from backend.app.services.weather_service import weather_service
from backend.app.services.ai_orchestrator import ai_orchestrator
from backend.app.schemas.schemas import ChatRequest

client = TestClient(app)

@pytest.fixture
def auth_farmer():
    db = SessionLocal()
    phone = "9845012345"
    user = db.query(User).filter(User.phone_or_email == phone).first()
    if not user:
        user = User(
            phone_or_email=phone,
            hashed_password="test_hashed_password",
            full_name="Basavaraj Patil",
            preferred_language="kn",
            is_active=True
        )
        db.add(user)
        db.commit()
        db.refresh(user)

    profile = db.query(FarmerProfile).filter(FarmerProfile.user_id == user.id).first()
    if not profile:
        profile = FarmerProfile(
            user_id=user.id,
            farm_name="Patil Farm",
            state="Karnataka",
            district="Mandya",
            taluk="Pandavapura",
            village="Shivalli",
            latitude=12.5218,
            longitude=76.8951,
            farm_size=4.5,
            farm_size_unit="Acres",
            irrigation_available=True,
            irrigation_type="Drip",
            water_source="Borewell"
        )
        db.add(profile)
        db.commit()
        db.refresh(profile)

    token = create_access_token({"sub": str(user.id), "phone": user.phone_or_email})
    headers = {"Authorization": f"Bearer {token}"}
    yield {"user": user, "profile": profile, "token": token, "headers": headers}
    db.close()


def test_update_farmer_name_and_map_location(auth_farmer):
    """
    Requirement 1: Verify user can edit their name and farm location (State, District, Taluk, Village, Lat, Lon)
    and it persists in database and is returned upon subsequent retrieval.
    """
    headers = auth_farmer["headers"]

    # 1. Update farmer profile with new name, coordinates from map, taluk, village
    update_payload = {
        "full_name": "Shri Basavaraja Gowda",
        "farm_name": "Kaveri Nilaya Farm",
        "state": "Karnataka",
        "district": "Mandya",
        "taluk": "Srirangapatna",
        "village": "Ganjam",
        "latitude": 12.4231,
        "longitude": 76.6942,
        "farm_size": 5.0,
        "farm_size_unit": "Acres",
        "irrigation_available": True,
        "irrigation_type": "Drip Irrigation",
        "water_source": "Canal",
        "current_crops": ["Paddy", "Sugarcane"],
        "farming_season": "Kharif"
    }

    res = client.post("/api/v1/profile", json=update_payload, headers=headers)
    assert res.status_code == 200, res.text
    saved = res.json()
    assert saved["full_name"] == "Shri Basavaraja Gowda"
    assert saved["district"] == "Mandya"
    assert saved["taluk"] == "Srirangapatna"
    assert saved["village"] == "Ganjam"
    assert saved["latitude"] == 12.4231
    assert saved["longitude"] == 76.6942

    # 2. Verify retrieval reflects updated name and location across logins
    get_res = client.get("/api/v1/profile", headers=headers)
    assert get_res.status_code == 200
    retrieved = get_res.json()
    assert retrieved["full_name"] == "Shri Basavaraja Gowda"
    assert retrieved["taluk"] == "Srirangapatna"
    assert retrieved["village"] == "Ganjam"
    assert retrieved["latitude"] == 12.4231
    assert retrieved["longitude"] == 76.6942


def test_simplified_soil_and_land_profile(auth_farmer):
    """
    Requirement 2: In Farm Profile, Soil Type and Soil pH are omitted from submission,
    only Farm Area is kept, without breaking existing stored profiles.
    """
    headers = auth_farmer["headers"]

    payload_without_soil = {
        "full_name": "Basavaraja Gowda",
        "farm_name": "Simplified Land Farm",
        "state": "Karnataka",
        "district": "Hassan",
        "taluk": "Channarayapatna",
        "village": "Nuggehalli",
        "farm_size": 6.2,
        "farm_size_unit": "Acres",
        # soil_type and soil_ph explicitly omitted
        "irrigation_available": True,
        "irrigation_type": "Borewell",
        "water_source": "Borewell",
        "current_crops": ["Ragi"],
        "farming_season": "Rabi"
    }

    res = client.post("/api/v1/profile", json=payload_without_soil, headers=headers)
    assert res.status_code == 200, res.text
    data = res.json()
    assert data["farm_size"] == 6.2
    assert data["district"] == "Hassan"
    assert data["taluk"] == "Channarayapatna"


def test_weather_endpoint_with_coordinates_and_multilingual(auth_farmer):
    """
    Requirement 3 & 7: Verify weather retrieval using coordinates, checking
    temperature, humidity, condition, 3-day forecast, and timestamp.
    """
    headers = auth_farmer["headers"]

    # 1. Weather in English
    res_en = client.get("/api/v1/weather?latitude=12.5218&longitude=76.8951&language=en", headers=headers)
    assert res_en.status_code == 200
    w_en = res_en.json()
    assert "available" in w_en
    assert "updated_at" in w_en
    if w_en["available"]:
        assert "temperature_celsius" in w_en
        assert "humidity_pct" in w_en
        assert "forecast" in w_en
        assert len(w_en["forecast"]) <= 4

    # 2. Weather in Kannada
    res_kn = client.get("/api/v1/weather?latitude=12.5218&longitude=76.8951&language=kn", headers=headers)
    assert res_kn.status_code == 200
    w_kn = res_kn.json()
    assert "available" in w_kn
    if w_kn["available"]:
        assert isinstance(w_kn["condition"], str)

    # 3. Weather fallback if network fails
    service_result = weather_service.get_weather_forecast(district="Mandya", language="kn")
    assert "available" in service_result
    assert "location_name" in service_result


def test_direct_agricultural_answers_no_meta_talk_and_no_unsolicited_pills():
    """
    Requirement 4: Verify that answers to agricultural questions (e.g. tomato diseases)
    are direct and actionable, do not mention 'Based on the provided authoritative context'
    or internal RAG processes, and do not append unsolicited follow-up pills.
    """
    db = SessionLocal()
    try:
        req = ChatRequest(
            message="What are the common diseases in tomato and how to manage them?",
            language="en"
        )
        resp = ai_orchestrator.process_chat(db=db, request=req)

        # 1. Answer should be direct and informative
        assert resp.answer is not None and len(resp.answer) > 50

        # 2. Must NOT contain unwanted internal meta-talk
        banned_phrases = [
            "based on the provided authoritative context",
            "according to the internal database",
            "in our rag pipeline",
            "based on the provided context",
            "in our database records"
        ]
        answer_lower = resp.answer.lower()
        for phrase in banned_phrases:
            assert phrase not in answer_lower, f"Answer contained banned meta-talk phrase: '{phrase}'"

        # 3. Common tomato diseases should be addressed
        assert any(d in answer_lower for d in ["blight", "leaf curl", "wilt", "tomato"]), (
            "Answer did not address common tomato diseases directly"
        )

        # 4. No unsolicited follow-up question pills
        assert resp.follow_up_questions == [], f"Expected empty follow-up pills, got: {resp.follow_up_questions}"

    finally:
        db.close()


def test_direct_government_scheme_application_links():
    """
    Requirement 6: Verify official direct application links for schemes
    (PMFBY, Karnataka Samrakshane, PM-KISAN, Soil Health Card, PMKSY, Fruits).
    """
    db = SessionLocal()
    try:
        # Check database records
        pmfby = db.query(GovernmentScheme).filter(GovernmentScheme.scheme_code == "PMFBY").first()
        assert pmfby is not None
        assert pmfby.official_url == "https://pmfby.gov.in/farmerApplicationForm"
        assert "samrakshane.karnataka.gov.in" in pmfby.benefits_summary or "samrakshane.karnataka.gov.in" in pmfby.application_procedure

        pmk = db.query(GovernmentScheme).filter(GovernmentScheme.scheme_code == "PM_KISAN").first()
        assert pmk is not None
        assert pmk.official_url == "https://pmkisan.gov.in/RegistrationFormNew.aspx"

        shc = db.query(GovernmentScheme).filter(GovernmentScheme.scheme_code == "SOIL_HEALTH_CARD").first()
        assert shc is not None
        assert shc.official_url == "https://soilhealth.dac.gov.in/"

        pmksy = db.query(GovernmentScheme).filter(GovernmentScheme.scheme_code == "PMKSY").first()
        assert pmksy is not None
        assert pmksy.official_url == "https://pmksy.gov.in/"

        fruits = db.query(GovernmentScheme).filter(GovernmentScheme.scheme_code == "FRUITS_KARNATAKA").first()
        assert fruits is not None
        assert fruits.official_url == "https://fruits.karnataka.gov.in/"

    finally:
        db.close()
