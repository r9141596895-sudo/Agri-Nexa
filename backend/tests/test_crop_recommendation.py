import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from backend.app.models.models import Base, Crop, FarmerProfile
from backend.app.services.crop_recommendation_service import crop_recommendation_service

@pytest.fixture
def test_db():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine)
    db = Session()

    # Add sample crops
    ragi = Crop(
        name_en="Ragi",
        name_kn="ರಾಗಿ",
        name_hi="रागी",
        category="Millet",
        ideal_soil_types=["Red Sandy Loam"],
        min_ph=5.5,
        max_ph=7.5,
        water_requirement_level="Low",
        irrigation_needed=False,
        suitable_seasons=["Kharif"],
        suitable_districts=["Mandya"],
        is_high_value_alternative=False
    )
    chia = Crop(
        name_en="Chia Seeds",
        name_kn="ಚಿಯಾ",
        name_hi="चिया",
        category="Alternative",
        ideal_soil_types=["Red Sandy Loam"],
        min_ph=6.0,
        max_ph=7.5,
        water_requirement_level="Low",
        irrigation_needed=True,
        suitable_seasons=["Rabi", "Kharif"],
        suitable_districts=["Mandya"],
        is_high_value_alternative=True
    )
    db.add_all([ragi, chia])
    db.commit()

    yield db
    db.close()

def test_crop_suitability_evaluation(test_db):
    profile = FarmerProfile(
        district="Mandya",
        farming_season="Kharif",
        soil_type="Red Sandy Loam",
        soil_ph=6.5,
        irrigation_available=True
    )

    result = crop_recommendation_service.evaluate_suitability(
        db=test_db,
        profile=profile
    )

    assert len(result.primary_recommendations) == 1
    assert result.primary_recommendations[0].crop_name == "Ragi"
    assert result.primary_recommendations[0].suitability_score >= 80

    assert len(result.high_value_alternatives) == 1
    assert result.high_value_alternatives[0].crop_name == "Chia Seeds"
    assert result.high_value_alternatives[0].is_high_value_alternative is True
