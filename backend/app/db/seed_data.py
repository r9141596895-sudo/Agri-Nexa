import os
import logging
from sqlalchemy.orm import Session
from backend.app.core.security import hash_password
from backend.app.models.models import (
    User, FarmerProfile, Crop, AgriculturalSource, KnowledgeDocument,
    GovernmentScheme, SchemeEligibilityRule, MarketObservation, NearbyService,
    KnowledgeDocumentSource
)
from backend.app.services.agricultural_data_service import agricultural_data_service
from backend.app.services.document_ingestion_service import document_ingestion_service

logger = logging.getLogger("krishi_mitra.seed")

DATA_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    "data",
)


def seed_database(db: Session):
    """Populates the database with verified agricultural seed data, open datasets, and RAG chunks."""

    # 1. Seed Demo User & Farmer Profile
    demo_user = db.query(User).filter(User.phone_or_email == "farmer@krishi.in").first()
    if not demo_user:
        demo_user = User(
            phone_or_email="farmer@krishi.in",
            hashed_password=hash_password("farmer123"),
            full_name="Shivananda Gowda (ಶಿವಾನಂದ ಗೌಡ)",
            preferred_language="kn",
            is_active=True,
        )
        db.add(demo_user)
        db.commit()
        db.refresh(demo_user)

        demo_profile = FarmerProfile(
            user_id=demo_user.id,
            farm_name="Annapurna Farm",
            state="Karnataka",
            district="Mandya",
            taluk="Pandavapura",
            village="Shivalli",
            latitude=12.5218,
            longitude=76.8951,
            farm_size=3.5,
            farm_size_unit="Acres",
            soil_type="Red Sandy Loam",
            soil_ph=6.8,
            nitrogen_level="Low (220 kg/ha)",
            phosphorus_level="Medium (28 kg/ha)",
            potassium_level="High (290 kg/ha)",
            organic_carbon=0.52,
            irrigation_available=True,
            irrigation_type="Drip Irrigation",
            water_source="Borewell",
            current_crops=["Ragi", "Red Gram"],
            previous_crops=["Paddy"],
            farming_season="Kharif",
            farming_type="Conventional",
            budget_range="Medium (₹30,000 - ₹60,000)",
        )
        db.add(demo_profile)
        db.commit()

    # 2. Seed Crops (covering all 19 crops referenced in CalendarView + recommendations)
    crops_catalog = [
        dict(name_en="Finger Millet (Ragi)", name_kn="ರಾಗಿ (ಫಿಂಗರ್ ಮಿಲೆಟ್)", name_hi="रागी (मडुआ)", category="Millet / Cereal", ideal_soil_types=["Red Sandy Loam", "Red Loam", "Laterite"], min_ph=5.5, max_ph=7.5, water_requirement_level="Low", irrigation_needed=False, duration_days_min=105, duration_days_max=125, suitable_seasons=["Kharif", "Summer"], suitable_districts=["Mandya", "Mysuru", "Tumakuru", "Hassan", "Kolar", "Ramanagara", "Chikkaballapura"], cost_per_acre_min=12000.0, cost_per_acre_max=18000.0, yield_per_acre_min=14.0, yield_per_acre_max=22.0, yield_unit="Quintals/Acre", avg_market_price=3800.0, is_high_value_alternative=False, major_risks_en="Blast disease during high humidity; stem borer.", major_risks_kn="ಹೆಚ್ಚು ತೇವಾಂಶವಿದ್ದಾಗ ಬೆಂಕಿ ರೋಗ (Blast) ಮತ್ತು ಕಾಂಡ ಕೊರೆಯುವ ಹುಳು ಬಾಧೆ."),
        dict(name_en="Paddy (Rice)", name_kn="ಭತ್ತ (ಪ್ಯಾಡಿ)", name_hi="धान (चावल)", category="Cereal", ideal_soil_types=["Clay Loam", "Alluvial", "Clayey"], min_ph=6.0, max_ph=7.8, water_requirement_level="High", irrigation_needed=True, duration_days_min=120, duration_days_max=145, suitable_seasons=["Kharif", "Rabi"], suitable_districts=["Mandya", "Mysuru", "Shivamogga", "Davangere", "Ballari", "Udupi", "Dakshina Kannada", "Raichur"], cost_per_acre_min=24000.0, cost_per_acre_max=35000.0, yield_per_acre_min=22.0, yield_per_acre_max=32.0, yield_unit="Quintals/Acre", avg_market_price=2300.0, is_high_value_alternative=False, major_risks_en="Stem borer, leaf blast, and irregular canal water availability.", major_risks_kn="ಕಾಂಡ ಕೊರೆಯುವ ಹುಳು, ಎಲೆ ಕಪ್ಪಾಗುವಿಕೆ ಮತ್ತು ಕಾಲುವೆ ನೀರಿನ ಅನಿಶ್ಚಿತತೆ."),
        dict(name_en="Red Gram (Tur / Arhar)", name_kn="ತೊಗರಿ (ರೆಡ್ ಗ್ರಾಂ)", name_hi="अरहर / तूर दाल", category="Pulse", ideal_soil_types=["Red Sandy Loam", "Black Cotton", "Loamy"], min_ph=6.2, max_ph=8.0, water_requirement_level="Low", irrigation_needed=False, duration_days_min=140, duration_days_max=170, suitable_seasons=["Kharif"], suitable_districts=["Kalaburagi", "Bidar", "Raichur", "Mandya", "Yadgir", "Vijayapura"], cost_per_acre_min=14000.0, cost_per_acre_max=22000.0, yield_per_acre_min=6.0, yield_per_acre_max=11.0, yield_unit="Quintals/Acre", avg_market_price=7400.0, is_high_value_alternative=False, major_risks_en="Pod borer (Helicoverpa) at flowering and pod filling stage; Fusarium wilt.", major_risks_kn="ಹೂವಾಡುವ ಮತ್ತು ಕಾಯಿ ಕಟ್ಟುವ ಹಂತದಲ್ಲಿ ಕಾಯಿಕೊರೆಯುವ ಹುಳು (ಹೆಲಿಕೋವರ್ಪ) ಮತ್ತು ಸೊರಗು ರೋಗ."),
        dict(name_en="Chia Seeds (Organic Superfood)", name_kn="ಚಿಯಾ ಬೀಜಗಳು (ಅಧಿಕ ಮೌಲ್ಯದ ಬೆಳೆ)", name_hi="चिया सीड्स", category="High-Value Alternative", ideal_soil_types=["Red Sandy Loam", "Light Loam"], min_ph=6.0, max_ph=7.5, water_requirement_level="Low", irrigation_needed=True, duration_days_min=90, duration_days_max=110, suitable_seasons=["Rabi", "Kharif"], suitable_districts=["Mandya", "Mysuru", "Hassan", "Tumakuru"], cost_per_acre_min=15000.0, cost_per_acre_max=22000.0, yield_per_acre_min=3.5, yield_per_acre_max=6.0, yield_unit="Quintals/Acre", avg_market_price=16500.0, is_high_value_alternative=True, major_risks_en="Sensitive to waterlogging during early germination; specialized organic buyer market required.", major_risks_kn="ಆರಂಭಿಕ ಮೊಳಕೆಯೊಡೆಯುವ ಸಮಯದಲ್ಲಿ ನೀರು ನಿಲ್ಲಬಾರದು; ನೇರ ಮಾರುಕಟ್ಟೆ ಅಥವಾ ಒಪ್ಪಂದ ಕೃಷಿ ಸೂಕ್ತ."),
        dict(name_en="Dragon Fruit (Pitaya)", name_kn="ಡ್ರ್ಯಾಗನ್ ಹಣ್ಣು (ಕಮಲಂ)", name_hi="ड्रैगन फ्रूट", category="High-Value Horticulture", ideal_soil_types=["Red Sandy Loam", "Gravelly Loam"], min_ph=5.8, max_ph=7.5, water_requirement_level="Low", irrigation_needed=True, duration_days_min=365, duration_days_max=730, suitable_seasons=["All"], suitable_districts=["Mandya", "Kolar", "Ramanagara", "Tumakuru", "Chikkaballapura"], cost_per_acre_min=180000.0, cost_per_acre_max=280000.0, yield_per_acre_min=40.0, yield_per_acre_max=75.0, yield_unit="Quintals/Acre (Year 2+)", avg_market_price=11000.0, is_high_value_alternative=True, major_risks_en="High initial trellis capital; fungal anthracnose during heavy monsoon.", major_risks_kn="ಆರಂಭಿಕ ಕಂಬ ಮತ್ತು ಗ್ರಿಲ್ ನಿರ್ಮಾಣಕ್ಕೆ ಅಧಿಕ ಬಂಡವಾಳ; ಮಳೆಗಾಲದಲ್ಲಿ ಶಿಲೀಂಧ್ರ ಕೊಳೆತ ರೋಗ."),
        dict(name_en="Maize (Corn)", name_kn="ಮೆಕ್ಕೆಜೋಳ", name_hi="मक्का", category="Cereal", ideal_soil_types=["Red Sandy Loam", "Black Cotton", "Loamy"], min_ph=5.8, max_ph=7.8, water_requirement_level="Medium", irrigation_needed=False, duration_days_min=100, duration_days_max=115, suitable_seasons=["Kharif", "Rabi"], suitable_districts=["Davanagere", "Haveri", "Belagavi", "Hassan", "Shivamogga"], cost_per_acre_min=15000.0, cost_per_acre_max=22000.0, yield_per_acre_min=16.0, yield_per_acre_max=26.0, yield_unit="Quintals/Acre", avg_market_price=2150.0, is_high_value_alternative=False, major_risks_en="Fall armyworm and Turcicum leaf blight.", major_risks_kn="ಸೈನಿಕ ಹುಳು ಮತ್ತು ಎಲೆ ಕರಕು ರೋಗ."),
        dict(name_en="Cotton", name_kn="ಹತ್ತಿ", name_hi="कपास", category="Commercial Crop", ideal_soil_types=["Black Cotton", "Deep Black"], min_ph=6.5, max_ph=8.5, water_requirement_level="Medium", irrigation_needed=False, duration_days_min=150, duration_days_max=180, suitable_seasons=["Kharif"], suitable_districts=["Raichur", "Dharwad", "Belagavi", "Kalaburagi", "Mysuru"], cost_per_acre_min=18000.0, cost_per_acre_max=28000.0, yield_per_acre_min=6.0, yield_per_acre_max=10.0, yield_unit="Quintals/Acre", avg_market_price=7100.0, is_high_value_alternative=False, major_risks_en="Pink bollworm and bacterial blight.", major_risks_kn="ಗುಲಾಬಿ ಕಾಯಿಕೊರೆಯುವ ಹುಳು ಮತ್ತು ಬ್ಯಾಕ್ಟೀರಿಯಾ ರೋಗ."),
        dict(name_en="Sugarcane", name_kn="ಕಬ್ಬು", name_hi="गन्ना", category="Commercial Crop", ideal_soil_types=["Clay Loam", "Red Loam", "Deep Black"], min_ph=6.5, max_ph=8.0, water_requirement_level="High", irrigation_needed=True, duration_days_min=330, duration_days_max=390, suitable_seasons=["All", "Kharif", "Rabi"], suitable_districts=["Belagavi", "Mandya", "Bagalkot", "Bidar"], cost_per_acre_min=42000.0, cost_per_acre_max=60000.0, yield_per_acre_min=350.0, yield_per_acre_max=500.0, yield_unit="Quintals/Acre", avg_market_price=320.0, is_high_value_alternative=False, major_risks_en="Red rot, white grub, and high irrigation need.", major_risks_kn="ಕೆಂಪು ಕೊಳೆ ರೋಗ ಮತ್ತು ಬಿಳಿ ಹುಳು ಬಾಧೆ."),
        dict(name_en="Groundnut (Peanut)", name_kn="ಕಡಲೆಕಾಯಿ", name_hi="मूंगफली", category="Oilseed", ideal_soil_types=["Red Sandy Loam", "Sandy Loam"], min_ph=6.0, max_ph=7.5, water_requirement_level="Low", irrigation_needed=False, duration_days_min=105, duration_days_max=120, suitable_seasons=["Kharif", "Summer"], suitable_districts=["Tumakuru", "Chitradurga", "Kolar", "Dharwad", "Belagavi"], cost_per_acre_min=14000.0, cost_per_acre_max=20000.0, yield_per_acre_min=6.0, yield_per_acre_max=10.0, yield_unit="Quintals/Acre", avg_market_price=6200.0, is_high_value_alternative=False, major_risks_en="Tikka leaf spot and collar rot.", major_risks_kn="ತಿಕ್ಕಾ ಎಲೆ ಚುಕ್ಕೆ ರೋಗ."),
        dict(name_en="Chickpea (Bengal Gram)", name_kn="ಕಡಲೆ", name_hi="चना", category="Pulse", ideal_soil_types=["Black Cotton", "Clay Loam"], min_ph=6.5, max_ph=8.5, water_requirement_level="Low", irrigation_needed=False, duration_days_min=95, duration_days_max=110, suitable_seasons=["Rabi"], suitable_districts=["Kalaburagi", "Vijayapura", "Belagavi", "Raichur", "Bidar", "Dharwad"], cost_per_acre_min=10000.0, cost_per_acre_max=15000.0, yield_per_acre_min=4.0, yield_per_acre_max=7.0, yield_unit="Quintals/Acre", avg_market_price=5500.0, is_high_value_alternative=False, major_risks_en="Fusarium wilt and pod borer.", major_risks_kn="ಸೊರಗು ರೋಗ ಮತ್ತು ಕಾಯಿಕೊರೆಯುವ ಹುಳು."),
        dict(name_en="Soybean", name_kn="ಸೋಯಾಬೀನ್", name_hi="सोयाबीन", category="Oilseed", ideal_soil_types=["Black Cotton", "Medium Black"], min_ph=6.3, max_ph=7.8, water_requirement_level="Medium", irrigation_needed=False, duration_days_min=95, duration_days_max=105, suitable_seasons=["Kharif"], suitable_districts=["Bidar", "Belagavi", "Dharwad"], cost_per_acre_min=12000.0, cost_per_acre_max=17000.0, yield_per_acre_min=6.0, yield_per_acre_max=10.0, yield_unit="Quintals/Acre", avg_market_price=4700.0, is_high_value_alternative=False, major_risks_en="Soybean rust and girdle beetle.", major_risks_kn="ಸೋಯಾಬೀನ್ ತುಕ್ಕು ರೋಗ."),
        dict(name_en="Sorghum (Jowar)", name_kn="ಜೋಳ", name_hi="ज्वार", category="Millet / Cereal", ideal_soil_types=["Black Cotton", "Medium Black", "Red Loam"], min_ph=6.5, max_ph=8.5, water_requirement_level="Low", irrigation_needed=False, duration_days_min=110, duration_days_max=125, suitable_seasons=["Rabi", "Kharif"], suitable_districts=["Vijayapura", "Kalaburagi", "Belagavi", "Bagalkot"], cost_per_acre_min=9000.0, cost_per_acre_max=13000.0, yield_per_acre_min=5.0, yield_per_acre_max=9.0, yield_unit="Quintals/Acre", avg_market_price=3200.0, is_high_value_alternative=False, major_risks_en="Shoot fly and charcoal rot.", major_risks_kn="ಕಾಂಡದ ನೊಣ ಬಾಧೆ."),
        dict(name_en="Tomato", name_kn="ಟೊಮೆಟೊ", name_hi="टमाटर", category="Vegetable", ideal_soil_types=["Red Sandy Loam", "Red Loam"], min_ph=6.0, max_ph=7.5, water_requirement_level="Medium", irrigation_needed=True, duration_days_min=125, duration_days_max=145, suitable_seasons=["Kharif", "Rabi", "Summer"], suitable_districts=["Kolar", "Chikkaballapura", "Belagavi", "Mandya"], cost_per_acre_min=35000.0, cost_per_acre_max=55000.0, yield_per_acre_min=120.0, yield_per_acre_max=220.0, yield_unit="Quintals/Acre", avg_market_price=1500.0, is_high_value_alternative=False, major_risks_en="ToLCV, Early blight, bacterial wilt, price volatility.", major_risks_kn="ಎಲೆ ಮುದುರು ರೋಗ, ಮಚ್ಚೆ ರೋಗ ಮತ್ತು ಮಾರುಕಟ್ಟೆ ಬೆಲೆ ಏರಿಳಿತ."),
        dict(name_en="Onion", name_kn="ಈರುಳ್ಳಿ", name_hi="प्याज", category="Vegetable", ideal_soil_types=["Sandy Loam", "Medium Black"], min_ph=6.0, max_ph=7.5, water_requirement_level="Medium", irrigation_needed=True, duration_days_min=120, duration_days_max=145, suitable_seasons=["Kharif", "Rabi"], suitable_districts=["Chitradurga", "Gadag", "Dharwad", "Bagalkot"], cost_per_acre_min=24000.0, cost_per_acre_max=36000.0, yield_per_acre_min=70.0, yield_per_acre_max=110.0, yield_unit="Quintals/Acre", avg_market_price=2200.0, is_high_value_alternative=False, major_risks_en="Purple blotch and thrips.", major_risks_kn="ನೇರಳೆ ಮಚ್ಚೆ ರೋಗ ಮತ್ತು ಥ್ರಿಪ್ಸ್."),
        dict(name_en="Chilli", name_kn="ಮೆಣಸಿನಕಾಯಿ", name_hi="मिर्च", category="Spices", ideal_soil_types=["Medium Black", "Red Loam"], min_ph=6.0, max_ph=7.8, water_requirement_level="Medium", irrigation_needed=True, duration_days_min=140, duration_days_max=165, suitable_seasons=["Kharif", "Rabi"], suitable_districts=["Haveri", "Dharwad", "Gadag", "Ballari"], cost_per_acre_min=30000.0, cost_per_acre_max=48000.0, yield_per_acre_min=8.0, yield_per_acre_max=14.0, yield_unit="Quintals/Acre (Dry)", avg_market_price=14500.0, is_high_value_alternative=False, major_risks_en="Murda complex (thrips/mites) and anthracnose fruit rot.", major_risks_kn="ಮುರ್ಡಾ ರೋಗ ಮತ್ತು ಕಾಯಿ ಕೊಳೆ ರೋಗ."),
        dict(name_en="Banana", name_kn="ಬಾಳೆ", name_hi="केला", category="Fruit", ideal_soil_types=["Clay Loam", "Alluvial", "Red Loam"], min_ph=6.0, max_ph=7.5, water_requirement_level="High", irrigation_needed=True, duration_days_min=300, duration_days_max=360, suitable_seasons=["All", "Kharif", "Rabi"], suitable_districts=["Mandya", "Mysuru", "Chamarajanagar", "Hassan"], cost_per_acre_min=55000.0, cost_per_acre_max=85000.0, yield_per_acre_min=150.0, yield_per_acre_max=250.0, yield_unit="Quintals/Acre", avg_market_price=1800.0, is_high_value_alternative=False, major_risks_en="Panama wilt and Sigatoka leaf spot.", major_risks_kn="ಪನಾಮ ಸೊರಗು ರೋಗ ಮತ್ತು ಸಿಗಟೋಕ."),
        dict(name_en="Mango", name_kn="ಮಾವು", name_hi="आम", category="Fruit", ideal_soil_types=["Red Sandy Loam", "Laterite"], min_ph=5.8, max_ph=7.5, water_requirement_level="Low", irrigation_needed=False, duration_days_min=180, duration_days_max=365, suitable_seasons=["All", "Summer"], suitable_districts=["Kolar", "Ramanagara", "Chikkaballapura", "Dharwad"], cost_per_acre_min=20000.0, cost_per_acre_max=35000.0, yield_per_acre_min=30.0, yield_per_acre_max=50.0, yield_unit="Quintals/Acre", avg_market_price=4500.0, is_high_value_alternative=False, major_risks_en="Hoppers, powdery mildew, and anthracnose.", major_risks_kn="ಜಿಗಿ ಹುಳು, ಬೂದಿ ರೋಗ ಮತ್ತು ಆಂಥ್ರಾಕ್ನೋಸ್."),
        dict(name_en="Pomegranate", name_kn="ದಾಳಿಂಬೆ", name_hi="अनार", category="High-Value Horticulture", ideal_soil_types=["Red Sandy Loam", "Light Black"], min_ph=6.5, max_ph=8.2, water_requirement_level="Low", irrigation_needed=True, duration_days_min=170, duration_days_max=190, suitable_seasons=["All", "Kharif", "Rabi"], suitable_districts=["Vijayapura", "Bagalkot", "Koppal", "Chitradurga"], cost_per_acre_min=65000.0, cost_per_acre_max=95000.0, yield_per_acre_min=50.0, yield_per_acre_max=80.0, yield_unit="Quintals/Acre", avg_market_price=8500.0, is_high_value_alternative=True, major_risks_en="Bacterial blight (Telya) and wilt.", major_risks_kn="ತೆಲ್ಯ (ಎಣ್ಣೆ ಚುಕ್ಕೆ) ರೋಗ ಮತ್ತು ಸೊರಗು ರೋಗ."),
        dict(name_en="Grapes", name_kn="ದ್ರಾಕ್ಷಿ", name_hi="अंगूर", category="High-Value Horticulture", ideal_soil_types=["Red Loam", "Medium Black"], min_ph=6.5, max_ph=8.0, water_requirement_level="Medium", irrigation_needed=True, duration_days_min=150, duration_days_max=180, suitable_seasons=["All", "Rabi"], suitable_districts=["Vijayapura", "Bagalkot", "Bengaluru Rural", "Chikkaballapura"], cost_per_acre_min=90000.0, cost_per_acre_max=140000.0, yield_per_acre_min=80.0, yield_per_acre_max=120.0, yield_unit="Quintals/Acre", avg_market_price=5500.0, is_high_value_alternative=True, major_risks_en="Downy mildew and powdery mildew.", major_risks_kn="ಡೌನಿ ಮಿಲ್ಡ್ಯೂ ಮತ್ತು ಬೂದಿ ರೋಗ."),
    ]
    existing_crops = {row[0] for row in db.query(Crop.name_en).all()}
    for c_kwargs in crops_catalog:
        if c_kwargs["name_en"] not in existing_crops:
            db.add(Crop(**c_kwargs))
            existing_crops.add(c_kwargs["name_en"])
    db.commit()

    # 3. Seed Legacy Knowledge Documents (for unit compatibility)
    if db.query(AgriculturalSource).count() == 0:
        src1 = AgriculturalSource(
            title="Package of Practices for High-Yielding Ragi (GPU-28, ML-365)",
            publishing_org="University of Agricultural Sciences, Bangalore (UASB)",
            url="https://uasbangalore.edu.in/ragi-pop",
            publication_date="2025-06-10",
            last_verified_date="2026-01-15",
            region="Karnataka - Southern Dry Zone",
            crop="Ragi",
            topic="Package of Practices & Fertilizer Schedule",
            language="kn",
            version="2025-2026.1",
        )
        src2 = AgriculturalSource(
            title="Integrated Pest and Disease Management in Pulses (Red Gram)",
            publishing_org="Indian Council of Agricultural Research (ICAR-IIPR)",
            url="https://icar.org.in/redgram-ipm",
            publication_date="2025-08-20",
            last_verified_date="2026-01-20",
            region="All India / Karnataka",
            crop="Red Gram",
            topic="Pest & Disease Management",
            language="kn",
            version="2025.2",
        )
        db.add_all([src1, src2])
        db.commit()
        db.refresh(src1)
        db.refresh(src2)
        db.add_all([
            KnowledgeDocument(
                source_id=src1.id,
                topic="Ragi Cultivation & Nutrient Management",
                title="ರಾಗಿ ಬೆಳೆಗೆ ಗೊಬ್ಬರ ಮತ್ತು ಕಳೆ ನಿರ್ವಹಣೆಯ ಅಧಿಕೃತ ಶಿಫಾರಸು",
                content_en="For rainfed finger millet (Ragi), apply 5 tons of FYM per acre before sowing and 50:40:25 kg NPK per hectare.",
                content_kn="ಮಳೆಯಾಶ್ರಿತ ರಾಗಿ ಬೆಳೆಗೆ ಪ್ರತಿ ಎಕರೆಗೆ 5 ಟನ್ ಕೊಟ್ಟಿಗೆ ಗೊಬ್ಬರ ಮತ್ತು ಶಿಫಾರಸು ಮಾಡಿದ NPK ಗೊಬ್ಬರ ನೀಡಿ.",
                keywords=["ರಾಗಿ", "ragi", "ಗೊಬ್ಬರ", "fertilizer", "uasb"],
            ),
            KnowledgeDocument(
                source_id=src2.id,
                topic="Red Gram Pod Borer Management",
                title="ತೊಗರಿ ಕಾಯಿಕೊರೆಯುವ ಹುಳು ಸಮಗ್ರ ನಿರ್ವಹಣೆ (IPM)",
                content_en="Install 4-5 pheromone traps per acre and spray NSKE 5% at early larval stage.",
                content_kn="ತೊಗರಿ ಬೆಳೆಯಲ್ಲಿ ಎಕರೆಗೆ 4-5 ಮೋಹಕ ಬಲೆಗಳನ್ನು ಅಳವಡಿಸಿ ಮತ್ತು 5% ಬೇವಿನ ಕಷಾಯ ಸಿಂಪಡಿಸಿ.",
                keywords=["ತೊಗರಿ", "red gram", "ಕಾಯಿಕೊರೆಯುವ ಹುಳು", "pod borer", "ipm"],
            ),
        ])
        db.commit()

    # 4. Seed Government Schemes (including direct official URLs required by tests)
    schemes_spec = [
        {
            "scheme": dict(
                scheme_code="PM_KISAN",
                official_name_en="Pradhan Mantri Kisan Samman Nidhi (PM-KISAN)",
                official_name_kn="ಪ್ರಧಾನ ಮಂತ್ರಿ ಕಿಸಾನ್ ಸಮ್ಮಾನ್ ನಿಧಿ (ಪಿಎಂ-ಕಿಸಾನ್)",
                official_name_hi="प्रधानमंत्री किसान सम्मान निधि",
                administering_authority="Ministry of Agriculture & Farmers Welfare, Govt of India",
                description_en="Income support scheme providing ₹6,000 per year in three equal installments to landholding farmer families.",
                description_kn="ರೈತ ಕುಟುಂಬಗಳಿಗೆ ವರ್ಷಕ್ಕೆ ₹6,000 ಆದಾಯ ಬೆಂಬಲ ನೀಡುವ ಕೇಂದ್ರ ಸರ್ಕಾರದ ಯೋಜನೆ.",
                benefits_summary="₹6,000 direct bank transfer per year in 3 installments (₹2,000 each) via DBT.",
                applicable_region="All India",
                required_documents=["Aadhaar Card", "Land Pahani / RTC (7/12)", "Bank Passbook linked with Aadhaar", "e-KYC verification"],
                application_procedure="Register online at pmkisan.gov.in or visit nearest CSC / Grama One center.",
                official_url="https://pmkisan.gov.in/RegistrationFormNew.aspx",
                last_verified_date="2026-01-20",
                is_active=True,
            ),
            "rules": [
                dict(rule_code="PMK_LAND_OWNERSHIP", field_name="farm_size", operator="GTE", expected_value="0.1", condition_description_en="Farmer must own cultivable agricultural land (minimum 0.1 acre).", condition_description_kn="ರೈತರು ಕನಿಷ್ಠ 0.1 ಎಕರೆ ಕೃಷಿ ಭೂಮಿ ಹೊಂದಿರಬೇಕು.", is_mandatory=True),
            ],
        },
        {
            "scheme": dict(
                scheme_code="PMFBY",
                official_name_en="Pradhan Mantri Fasal Bima Yojana (PMFBY) & Karnataka Samrakshane",
                official_name_kn="ಪ್ರಧಾನ ಮಂತ್ರಿ ಫಸಲ್ ಬಿಮಾ ಯೋಜನೆ (ಕರ್ನಾಟಕ ಸಂರಕ್ಷಣೆ)",
                official_name_hi="प्रधानमंत्री फसल बीमा योजना",
                administering_authority="Ministry of Agriculture & Farmers Welfare / Dept of Agriculture, Karnataka",
                description_en="Comprehensive crop insurance against non-preventable natural risks from sowing to post-harvest.",
                description_kn="ಬೆಳೆ ನಷ್ಟಕ್ಕೆ ವಿಮಾ ರಕ್ಷಣೆ ನೀಡುವ ಯೋಜನೆ (ಸಂರಕ್ಷಣೆ ಪೋರ್ಟಲ್).",
                benefits_summary="Low farmer premium (2% Kharif, 1.5% Rabi); claims settled via samrakshane.karnataka.gov.in in Karnataka.",
                applicable_region="All India / Karnataka",
                required_documents=["Aadhaar Card", "RTC / Pahani", "Sowing Certificate", "Bank Passbook"],
                application_procedure="Apply via PMFBY portal or Karnataka Samrakshane portal (https://samrakshane.karnataka.gov.in) before cut-off date.",
                official_url="https://pmfby.gov.in/farmerApplicationForm",
                last_verified_date="2026-01-20",
                is_active=True,
            ),
            "rules": [
                dict(rule_code="PMFBY_AREA", field_name="farm_size", operator="GTE", expected_value="0.1", condition_description_en="Must have insured cultivable land area.", condition_description_kn="ವಿಮೆ ಮಾಡಲು ಕೃಷಿ ಭೂಮಿ ಹೊಂದಿರಬೇಕು.", is_mandatory=True),
            ],
        },
        {
            "scheme": dict(
                scheme_code="SOIL_HEALTH_CARD",
                official_name_en="Soil Health Card (SHC) Scheme",
                official_name_kn="ಮಣ್ಣು ಆರೋಗ್ಯ ಕಾರ್ಡ್ ಯೋಜನೆ",
                official_name_hi="मृदा स्वास्थ्य कार्ड योजना",
                administering_authority="Department of Agriculture & Farmers Welfare, GoI",
                description_en="Free periodic soil nutrient testing and crop-wise fertilizer recommendations.",
                description_kn="ರೈತರ ಜಮೀನಿನ ಮಣ್ಣು ಪರೀಕ್ಷೆ ಮತ್ತು ಬೆಳೆವಾರು ಗೊಬ್ಬರ ಶಿಫಾರಸು ನೀಡುವ ಯೋಜನೆ.",
                benefits_summary="Free macro & micronutrient lab report and balanced fertilizer dosage card.",
                applicable_region="All India",
                required_documents=["Aadhaar Card", "Land Survey / RTC Number"],
                application_procedure="Submit soil sample through local Raitha Samparka Kendra (RSK) or soilhealth.dac.gov.in.",
                official_url="https://soilhealth.dac.gov.in/",
                last_verified_date="2026-01-20",
                is_active=True,
            ),
            "rules": [
                dict(rule_code="SHC_LAND", field_name="farm_size", operator="GTE", expected_value="0.1", condition_description_en="Active agricultural plot required for sampling.", condition_description_kn="ಮಣ್ಣು ಪರೀಕ್ಷೆಗೆ ಕೃಷಿ ಜಮೀನು ಇರಬೇಕು.", is_mandatory=True),
            ],
        },
        {
            "scheme": dict(
                scheme_code="PMKSY",
                official_name_en="Pradhan Mantri Krishi Sinchayee Yojana (PMKSY - Micro Irrigation)",
                official_name_kn="ಪ್ರಧಾನ ಮಂತ್ರಿ ಕೃಷಿ ಸಿಂಚಾಯಿ ಯೋಜನೆ (ಹನಿ ನೀರಾವರಿ)",
                official_name_hi="प्रधानमंत्री कृषि सिंचाई योजना",
                administering_authority="Ministry of Agriculture & Dept of Horticulture/Agriculture",
                description_en="Subsidy support for drip and sprinkler micro-irrigation systems (Per Drop More Crop).",
                description_kn="ಹನಿ ಮತ್ತು ತುಂತುರು ನೀರಾವರಿ ಅಳವಡಿಕೆಗೆ ಸಹಾಯಧನ.",
                benefits_summary="Up to 75%-90% subsidy for micro-irrigation equipment in Karnataka.",
                applicable_region="All India / Karnataka",
                required_documents=["FRUITS ID", "RTC / Pahani", "Water Source Proof", "Aadhaar & Bank Passbook"],
                application_procedure="Apply via K-KISAN / RSK office or pmksy.gov.in.",
                official_url="https://pmksy.gov.in/",
                last_verified_date="2026-01-20",
                is_active=True,
            ),
            "rules": [
                dict(rule_code="PMKSY_WATER", field_name="irrigation_available", operator="EQ", expected_value="True", condition_description_en="Farm must have an irrigation water source (borewell/open well/pond).", condition_description_kn="ಜಮೀನಿನಲ್ಲಿ ನೀರಾವರಿ ಮೂಲ ಲಭ್ಯವಿರಬೇಕು.", is_mandatory=True),
            ],
        },
        {
            "scheme": dict(
                scheme_code="FRUITS_KARNATAKA",
                official_name_en="FRUITS Karnataka (Farmer Registration & Unified Beneficiary Information System)",
                official_name_kn="ಫ್ರೂಟ್ಸ್ (FRUITS) ಕರ್ನಾಟಕ ರೈತ ನೋಂದಣಿ",
                official_name_hi="फ्रूट्स कर्नाटक किसान पंजीकरण",
                administering_authority="Government of Karnataka",
                description_en="Unified Farmer ID (FID) portal required to receive DBT subsidies, crop insurance, and input support in Karnataka.",
                description_kn="ಕರ್ನಾಟಕದ ಎಲ್ಲಾ ಕೃಷಿ ಸೌಲಭ್ಯಗಳಿಗೆ ಏಕೀಕೃತ ರೈತ ಗುರುತಿನ ಸಂಖ್ಯೆ (FID).",
                benefits_summary="Single-window FID enabling automated DBT for schemes, crop loan, and MSP procurement.",
                applicable_region="Karnataka",
                required_documents=["Aadhaar Card", "RTC / Pahani", "Bank Passbook"],
                application_procedure="Register online at fruits.karnataka.gov.in or at local Raitha Samparka Kendra.",
                official_url="https://fruits.karnataka.gov.in/",
                last_verified_date="2026-01-20",
                is_active=True,
            ),
            "rules": [
                dict(rule_code="FRUITS_STATE", field_name="state", operator="EQ", expected_value="Karnataka", condition_description_en="Farm must be located in Karnataka.", condition_description_kn="ಜಮೀನು ಕರ್ನಾಟಕ ರಾಜ್ಯದಲ್ಲಿರಬೇಕು.", is_mandatory=True),
            ],
        },
        {
            "scheme": dict(
                scheme_code="RAITHA_SIRI",
                official_name_en="Raitha Siri - Millet Promotion Scheme",
                official_name_kn="ರೈತ ಸಿರಿ - ಸಿರಿಧಾನ್ಯ ಪ್ರೋತ್ಸಾಹಧನ ಯೋಜನೆ",
                official_name_hi="रैथा सिरी बाजरा प्रोत्साहन योजना",
                administering_authority="Department of Agriculture, Government of Karnataka",
                description_en="Incentive of ₹10,000 per hectare for farmers growing notified millets in Karnataka.",
                description_kn="ಕರ್ನಾಟಕದಲ್ಲಿ ಸಿರಿಧಾನ್ಯ ಬೆಳೆಯುವ ರೈತರಿಗೆ ಪ್ರತಿ ಹೆಕ್ಟೇರ್‌ಗೆ ₹10,000 ಪ್ರೋತ್ಸಾಹಧನ.",
                benefits_summary="Direct financial incentive of ₹10,000 per hectare up to 2 hectares.",
                applicable_region="Karnataka",
                required_documents=["RTC showing millet crop", "Aadhaar Card", "FRUITS FID", "Bank Account"],
                application_procedure="Register crop in Crop Survey App and verify at local RSK.",
                official_url="https://raitamitra.karnataka.gov.in",
                last_verified_date="2026-01-20",
                is_active=True,
            ),
            "rules": [
                dict(rule_code="SIRI_STATE_CHECK", field_name="state", operator="EQ", expected_value="Karnataka", condition_description_en="Farm must be located in Karnataka state.", condition_description_kn="ಜಮೀನು ಕರ್ನಾಟಕ ರಾಜ್ಯದಲ್ಲಿರಬೇಕು.", is_mandatory=True),
                dict(rule_code="SIRI_CROP_CHECK", field_name="current_crops", operator="IN", expected_value="Ragi,Foxtail Millet,Kodo Millet,Little Millet,Barnyard Millet,Bajra,Jowar", condition_description_en="Must cultivate notified millets (Ragi, Bajra, Jowar, etc.).", condition_description_kn="ಅಧಿಸೂಚಿತ ಸಿರಿಧಾನ್ಯಗಳನ್ನು ಬೆಳೆದಿರಬೇಕು.", is_mandatory=True),
            ],
        },
    ]

    existing_schemes = {row[0] for row in db.query(GovernmentScheme.scheme_code).all()}
    for item in schemes_spec:
        sc = item["scheme"]
        if sc["scheme_code"] not in existing_schemes:
            existing_scheme = GovernmentScheme(**sc)
            db.add(existing_scheme)
            db.commit()
            db.refresh(existing_scheme)
            for r in item["rules"]:
                db.add(SchemeEligibilityRule(scheme_id=existing_scheme.id, **r))
            db.commit()
            existing_schemes.add(sc["scheme_code"])

    # 5. Seed Market Observations
    if db.query(MarketObservation).count() == 0:
        market_data = [
            MarketObservation(commodity_name="Ragi (Finger Millet)", commodity_name_kn="ರಾಗಿ", variety="GPU-28 / Local", market_center="Mandya APMC", district="Mandya", state="Karnataka", min_price=3500.0, max_price=4100.0, modal_price=3850.0, price_unit="Rs/Quintal", observation_date="2026-11-28", source="AGMARKNET & Karnataka APMC"),
            MarketObservation(commodity_name="Paddy (Dhan)", commodity_name_kn="ಭತ್ತ (ಸೋನಾ ಮಸೂರಿ)", variety="Sona Masuri", market_center="Mysuru APMC", district="Mysuru", state="Karnataka", min_price=2250.0, max_price=2680.0, modal_price=2450.0, price_unit="Rs/Quintal", observation_date="2026-11-28", source="AGMARKNET & Karnataka APMC"),
            MarketObservation(commodity_name="Red Gram (Arhar / Tur)", commodity_name_kn="ತೊಗರಿ", variety="Gulyal / White", market_center="Kalaburagi APMC", district="Kalaburagi", state="Karnataka", min_price=7100.0, max_price=7950.0, modal_price=7550.0, price_unit="Rs/Quintal", observation_date="2026-11-28", source="AGMARKNET & Karnataka APMC"),
            MarketObservation(commodity_name="Tomato", commodity_name_kn="ಟೊಮೆಟೊ", variety="Hybrid", market_center="Kolar APMC", district="Kolar", state="Karnataka", min_price=1200.0, max_price=1900.0, modal_price=1550.0, price_unit="Rs/Quintal", observation_date="2026-11-29", source="AGMARKNET & Karnataka APMC"),
            MarketObservation(commodity_name="Onion", commodity_name_kn="ಈರುಳ್ಳಿ", variety="Bellary Red", market_center="Yeshwanthpur APMC", district="Bengaluru Urban", state="Karnataka", min_price=2100.0, max_price=2900.0, modal_price=2500.0, price_unit="Rs/Quintal", observation_date="2026-11-29", source="AGMARKNET & Karnataka APMC"),
            MarketObservation(commodity_name="Maize", commodity_name_kn="ಮೆಕ್ಕೆಜೋಳ", variety="Hybrid", market_center="Davanagere APMC", district="Davanagere", state="Karnataka", min_price=2050.0, max_price=2350.0, modal_price=2210.0, price_unit="Rs/Quintal", observation_date="2026-11-29", source="AGMARKNET & Karnataka APMC"),
            MarketObservation(commodity_name="Sugarcane (Jaggery)", commodity_name_kn="ಕಬ್ಬು / ಬೆಲ್ಲ", variety="Mandya Organic", market_center="Mandya APMC", district="Mandya", state="Karnataka", min_price=3400.0, max_price=4200.0, modal_price=3750.0, price_unit="Rs/Quintal", observation_date="2026-11-29", source="AGMARKNET & Karnataka APMC"),
            MarketObservation(commodity_name="Coconut", commodity_name_kn="ತೆಂಗು", variety="Tiptur Tall", market_center="Tiptur APMC", district="Tumakuru", state="Karnataka", min_price=12000.0, max_price=15500.0, modal_price=13800.0, price_unit="Rs/1000 Nuts", observation_date="2026-11-29", source="AGMARKNET & Karnataka APMC"),
        ]
        db.add_all(market_data)
        db.commit()

    # 6. Seed Nearby Services
    if db.query(NearbyService).count() == 0:
        services_data = [
            NearbyService(service_type="Krishi Vigyan Kendra (KVK)", name="ICAR - Krishi Vigyan Kendra, VC Farm", district="Mandya", state="Karnataka", address="Visveswaraya Canal Farm, Mandya, Karnataka 571405", pin_code="571405", phone="08232-277456", latitude=12.5562, longitude=76.8839, verified=True),
            NearbyService(service_type="Soil Testing Laboratory", name="District Soil & Water Testing Laboratory", district="Mandya", state="Karnataka", address="Department of Agriculture, APMC Yard, Mandya, Karnataka", pin_code="571401", phone="08232-220145", latitude=12.5255, longitude=76.9012, verified=True),
            NearbyService(service_type="Raitha Samparka Kendra (RSK)", name="Raitha Samparka Kendra, Pandavapura", district="Mandya", state="Karnataka", address="Near Mini Vidhana Soudha, Pandavapura, Mandya", pin_code="571434", phone="08236-255120", latitude=12.4988, longitude=76.6711, verified=True),
            NearbyService(service_type="APMC Market Yard", name="Agricultural Produce Market Committee (APMC) Mandya", district="Mandya", state="Karnataka", address="Bandigowda Layout, Mandya, Karnataka 571401", pin_code="571401", phone="08232-224830", latitude=12.5204, longitude=76.8925, verified=True),
            NearbyService(service_type="Krishi Vigyan Kendra (KVK)", name="ICAR - Krishi Vigyan Kendra, Suttur", district="Mysuru", state="Karnataka", address="Suttur, Nanjangud Taluk, Mysuru, Karnataka 571129", pin_code="571129", phone="08221-232218", latitude=12.1636, longitude=76.7875, verified=True),
            NearbyService(service_type="Soil Testing Laboratory", name="State Soil Health Center, Hebbal", district="Bengaluru Urban", state="Karnataka", address="UAS GKVK Campus, Bengaluru 560065", pin_code="560065", phone="080-23330153", latitude=13.0801, longitude=77.5784, verified=True),
        ]
        db.add_all(services_data)
        db.commit()

    # 7. Sync Official Open Agricultural Datasets (DES/UPAg, ICAR Varieties, NBSS&LUP Soil Profiles)
    agricultural_data_service.sync_open_datasets(db)

    # 8. Index Verified Knowledge Base Files into Vector Chunks (idempotent via SHA-256)
    knowledge_files = [
        {
            "path": os.path.join(DATA_DIR, "knowledge_docs", "icar_iihr_vegetable_diseases_comprehensive.json"),
            "title": "ICAR-IIHR Comprehensive Vegetable Diseases Handbook",
            "org": "ICAR-IIHR Bengaluru & UAS Bangalore",
            "url": "https://webapps.iihr.res.in/",
            "topic": "Vegetable Disease Management",
            "verified": "2026-01-20",
        },
        {
            "path": os.path.join(DATA_DIR, "knowledge_docs", "icar_field_crops_diseases_comprehensive.json"),
            "title": "ICAR & UASB Field Crops Integrated Disease Management",
            "org": "ICAR-IIRR / IIMR / IIPR & UAS Bangalore",
            "url": "https://icar.gov.in/",
            "topic": "Field Crop Disease Management",
            "verified": "2026-01-20",
        },
        {
            "path": os.path.join(DATA_DIR, "knowledge_docs", "icar_fruit_crops_diseases_comprehensive.json"),
            "title": "ICAR Horticultural Fruit Crops Disease Advisory",
            "org": "ICAR-NRCP / NRCB / IIHR",
            "url": "https://nrcpomegranate.icar.gov.in/",
            "topic": "Fruit Crop Disease Management",
            "verified": "2026-01-20",
        },
        {
            "path": os.path.join(DATA_DIR, "knowledge_docs", "karnataka_crops_disease_handbook_icar_pop.txt"),
            "title": "ICAR & UAS Karnataka Crops Disease Handbook (Kannada & English)",
            "org": "University of Agricultural Sciences, Bangalore & Dharwad",
            "url": "https://uasbangalore.edu.in/",
            "topic": "Integrated Disease Management",
            "verified": "2026-01-20",
        },
        {
            "path": os.path.join(DATA_DIR, "knowledge_docs", "uasb_ragi_package_of_practices.txt"),
            "title": "UAS Bangalore Ragi Package of Practices",
            "org": "University of Agricultural Sciences, Bangalore (UASB)",
            "url": "https://uasbangalore.edu.in/ragi-pop",
            "topic": "Package of Practices",
            "verified": "2026-01-15",
            "crop": "Ragi",
        },
        {
            "path": os.path.join(DATA_DIR, "crop_stats", "district_crop_production_statistics.csv"),
            "title": "DES / UPAg District Crop Production Statistics",
            "org": "Directorate of Economics & Statistics, GoI",
            "url": "https://data.desagri.gov.in/website/crops-apy-report-web",
            "topic": "District Crop Statistics",
            "verified": "2026-01-20",
        },
    ]

    for kf in knowledge_files:
        if os.path.exists(kf["path"]):
            document_ingestion_service.ingest_file(
                db=db,
                source_path=kf["path"],
                title=kf["title"],
                publishing_org=kf["org"],
                source_url=kf["url"],
                last_verified_date=kf["verified"],
                crop=kf.get("crop"),
                topic=kf["topic"],
                language="en",
            )

    logger.info("Database seeding & knowledge indexing completed successfully.")
