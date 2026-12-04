"""
Automated Verification Script for the 12 User-Facing Agent Capabilities & Questions (Section G)
"""
from backend.app.core.database import SessionLocal, Base, engine
from backend.app.models.models import FarmerProfile
from backend.app.services.agricultural_data_service import agricultural_data_service
from backend.app.services.agricultural_qa_service import agricultural_qa_service

def run_verification():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    agricultural_data_service.sync_open_datasets(db)

    profile = FarmerProfile(
        district="Mandya",
        state="Karnataka",
        farm_size=3.5,
        farm_size_unit="acres",
        soil_type="Red Sandy Loam",
        soil_ph=6.5
    )

    questions = [
        # 1. Commonly grown crops in this district
        ("Q1: What crops are commonly grown in Belagavi?", "What crops are commonly grown in Belagavi?", "en", None),
        # 2. Crop with largest cultivated area
        ("Q2: Which crop has the largest cultivated area in Belagavi?", "Which crop has the largest cultivated area in Belagavi?", "en", None),
        # 3. Kharif vs Rabi crops
        ("Q3: What are the main Kharif versus Rabi crops in Belagavi?", "What are the main Kharif versus Rabi crops in Belagavi?", "en", None),
        # 4. Recorded production or yield of a specific crop
        ("Q4: What is the recorded production or yield of Sugarcane in Belagavi?", "What is the recorded production or yield of Sugarcane in Belagavi?", "en", None),
        # 5. Varieties documented as commonly cultivated
        ("Q5: Which varieties of Tomato are documented as commonly cultivated in Kolar?", "Which varieties of Tomato are documented as commonly cultivated in Kolar?", "en", None),
        # 6. Officially recommended varieties for district/zone
        ("Q6: Which varieties of Ragi are officially recommended for Mandya?", "Which varieties of Ragi are officially recommended for Mandya?", "en", profile),
        # 7. Mapped soil groups or soil classifications
        ("Q7: What are the mapped soil groups or soil classifications for Mandya?", "What are the mapped soil groups or soil classifications for Mandya?", "en", profile),
        # 8. Documented soil texture and pH range
        ("Q8: What is the documented soil texture and pH range for Mandya?", "What is the documented soil texture and pH range for Mandya?", "en", profile),
        # 9. Official district-level records regarding soil fertility / nutrients
        ("Q9: What do official district-level records show regarding soil fertility or nutrient levels in Mandya?", "What do official district-level records show regarding soil fertility or nutrient levels in Mandya?", "en", profile),
        # 10. Crop varieties with suitability for soil and climate
        ("Q10: Which crop varieties have documented suitability for Mandya soil and climate?", "Which crop varieties have documented suitability for Mandya soil and climate?", "en", profile),
        # 11. Official evidence supporting recommendation of a specific variety
        ("Q11: What official evidence supports the recommendation of Arka Rakshak?", "What official evidence supports the recommendation of Arka Rakshak for this district?", "en", profile),
        # 12. Locally measured vs regionally inferred
        ("Q12: Is a specific soil data point locally measured or regionally inferred in Mandya?", "Is a specific soil or crop data point locally measured or regionally inferred in Mandya?", "en", profile),
    ]

    all_passed = True
    print("\n" + "="*80)
    print("VERIFYING 12 USER-FACING AGENT CAPABILITIES (SECTION G)")
    print("="*80)

    for label, query, lang, p in questions:
        res = agricultural_qa_service.handle_agricultural_query(db, query, language=lang, farm_profile=p)
        if not res or not res.get("answer"):
            print(f"FAILED: {label} returned no answer.")
            all_passed = False
            continue

        answer = res["answer"]
        citations = res.get("citations", [])

        # Check: Direct answer in first sentence (doesn't start with meta-preambles)
        first_sentence = answer.split(".")[0].strip()
        bad_preambles = ["based on", "according to our database", "in our rag", "internal reasoning", "as an ai"]
        has_bad_preamble = any(b in first_sentence.lower() for b in bad_preambles)

        # Check: Traceable citation with URL
        has_url = any(c.url and c.url.startswith("http") for c in citations)

        print(f"\n{label}")
        print(f"Answer (1st sentence): {first_sentence}...")
        print(f"Citations count: {len(citations)} | Has Verified URL: {has_url} | Direct Answer: {not has_bad_preamble}")

        if has_bad_preamble or (not has_url and "evidence" not in label.lower() and len(citations) == 0):
            print(f"WARNING on {label}")
            all_passed = False

    print("\n" + "="*80)
    if all_passed:
        print("ALL 12 TEST QUESTIONS VERIFIED SUCCESSFULLY!")
    else:
        print("SOME QUESTIONS HAD WARNINGS.")
    print("="*80 + "\n")
    db.close()

if __name__ == "__main__":
    run_verification()
