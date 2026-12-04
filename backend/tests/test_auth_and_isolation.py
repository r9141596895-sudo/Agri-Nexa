import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from backend.app.models.models import Base, User, FarmerProfile
from backend.app.schemas.schemas import FarmerRegistration
from backend.app.api.v1.router import farmer_login_or_register

@pytest.fixture
def test_db_auth():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine)
    db = Session()
    yield db
    db.close()

def test_farmer_login_or_register_full_flow(test_db_auth):
    # 1. New farmer registers with mobile, password, location, soil, irrigation, and crops
    data = FarmerRegistration(
        mobile_number="9876543210",
        password="securePassword123",
        full_name="Shivananda Gowda",
        preferred_language="kn",
        # (Location)
        state="Karnataka",
        district="Mandya",
        taluk="Pandavapura",
        village="Shivalli",
        latitude=12.5218,
        longitude=76.8951,
        # (Soil & Land Details)
        farm_size=3.5,
        farm_size_unit="Acres",
        soil_type="Red Sandy Loam",
        soil_ph=6.8,
        # (Irrigation & Water)
        irrigation_available=True,
        irrigation_type="Borewell Drip",
        water_source="Borewell",
        # Crops & Season
        current_crops=["Ragi", "Red Gram"],
        farming_season="Kharif"
    )

    resp = farmer_login_or_register(data=data, db=test_db_auth)

    assert resp["access_token"] is not None
    assert resp["token_type"] == "bearer"
    user_info = resp["user"]
    assert user_info["phone_or_email"] == "9876543210"
    assert user_info["district"] == "Mandya"
    assert user_info["farm_size"] == 3.5
    assert user_info["soil_type"] == "Red Sandy Loam"
    assert user_info["latitude"] == 12.5218

    # 2. Existing farmer logs in again and updates location / season
    update_data = FarmerRegistration(
        mobile_number="9876543210",
        password="securePassword123",
        district="Mysuru",
        farming_season="Rabi",
        farm_size=4.0
    )

    resp2 = farmer_login_or_register(data=update_data, db=test_db_auth)
    assert resp2["access_token"] is not None
    assert resp2["user"]["district"] == "Mysuru"
    assert resp2["user"]["farm_size"] == 4.0
