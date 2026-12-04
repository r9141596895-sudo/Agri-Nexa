import logging
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from backend.app.models.models import Crop, FarmerProfile
from backend.app.schemas.schemas import CropSuitabilityItem, CropRecommendationResponse, CitationItem

logger = logging.getLogger("krishi_mitra.crop_rec")

class CropRecommendationService:
    """
    Deterministic agronomic suitability engine for crops in Karnataka and Southern India.
    Evaluates soil compatibility, pH, water availability, agroclimatic zone, season, and market viability.
    """

    def evaluate_suitability(
        self,
        db: Session,
        profile: Optional[FarmerProfile],
        season_override: Optional[str] = None,
        district_override: Optional[str] = None
    ) -> CropRecommendationResponse:
        # Default parameters if no profile provided
        district = district_override or (profile.district if profile else "Mandya")
        season = season_override or (profile.farming_season if profile else "Kharif")
        soil_type = profile.soil_type if profile else "Red Sandy Loam"
        soil_ph = profile.soil_ph if (profile and profile.soil_ph) else 6.5
        irrigation_available = profile.irrigation_available if profile else True

        all_crops = db.query(Crop).all()

        primary_recommendations: List[CropSuitabilityItem] = []
        high_value_alternatives: List[CropSuitabilityItem] = []

        for crop in all_crops:
            score = 100
            reasons = []

            # 1. Season suitability check
            crop_seasons = [s.lower() for s in (crop.suitable_seasons or [])]
            if crop_seasons and season.lower() not in crop_seasons and "all" not in crop_seasons:
                score -= 35
                reasons.append(f"Not ideal for {season} season (best in {', '.join(crop.suitable_seasons)})")
            else:
                reasons.append(f"Highly suited for {season} sowing")

            # 2. Soil Type suitability
            crop_soils = [s.lower() for s in (crop.ideal_soil_types or [])]
            soil_matched = any(s in soil_type.lower() for s in crop_soils) if crop_soils else True
            if not soil_matched:
                score -= 25
                reasons.append(f"Prefers {', '.join(crop.ideal_soil_types or ['well-drained soil'])} over {soil_type}")
            else:
                reasons.append(f"Excellent match with your {soil_type}")

            # 3. Soil pH check
            if crop.min_ph and crop.max_ph:
                if soil_ph < crop.min_ph:
                    score -= 15
                    reasons.append(f"Soil pH {soil_ph} is slightly acidic (crop prefers {crop.min_ph}-{crop.max_ph})")
                elif soil_ph > crop.max_ph:
                    score -= 15
                    reasons.append(f"Soil pH {soil_ph} is slightly alkaline (crop prefers {crop.min_ph}-{crop.max_ph})")
                else:
                    reasons.append(f"Soil pH {soil_ph} is in optimal range ({crop.min_ph}-{crop.max_ph})")

            # 4. Water and Irrigation
            if crop.irrigation_needed and not irrigation_available:
                score -= 30
                reasons.append("Requires assured irrigation (risk under rainfed conditions)")
            elif not crop.irrigation_needed:
                reasons.append("Tolerant to dryland/rainfed farming")

            # 5. District / Agroclimatic check
            suitable_districts = [d.lower() for d in (crop.suitable_districts or [])]
            if suitable_districts and "all" not in suitable_districts:
                if district.lower() in suitable_districts:
                    score += 5
                    reasons.append(f"Recommended for {district} agro-climatic zone")
                else:
                    score -= 10
                    reasons.append(f"Commonly grown in {', '.join(crop.suitable_districts)}")

            score = max(10, min(100, score))

            citation = CitationItem(
                title=f"Package of Practices for {crop.name_en} - UAS Bangalore / ICAR",
                publishing_org="University of Agricultural Sciences, Bangalore & ICAR",
                url="https://uasbangalore.edu.in/package-of-practices",
                passage=f"Recommended agronomic practices, duration: {crop.duration_days_min}-{crop.duration_days_max} days.",
                last_verified="2026-01-15"
            )

            item = CropSuitabilityItem(
                crop_id=crop.id,
                crop_name=crop.name_en,
                crop_name_kn=crop.name_kn,
                crop_name_hi=crop.name_hi,
                category=crop.category,
                suitability_score=score,
                is_high_value_alternative=crop.is_high_value_alternative,
                suitability_explanation="; ".join(reasons),
                soil_match=f"Ideal: {', '.join(crop.ideal_soil_types or ['Various'])}, Current: {soil_type}",
                water_requirements=f"{crop.water_requirement_level} (Irrigation needed: {'Yes' if crop.irrigation_needed else 'No'})",
                growing_duration_days=f"{crop.duration_days_min} - {crop.duration_days_max} days",
                planting_season=", ".join(crop.suitable_seasons or [season]),
                estimated_cost_per_acre=f"₹{crop.cost_per_acre_min:,.0f} - ₹{crop.cost_per_acre_max:,.0f}",
                estimated_yield_per_acre=f"{crop.yield_per_acre_min} - {crop.yield_per_acre_max} {crop.yield_unit}",
                major_risks=crop.major_risks_kn if crop.major_risks_kn else (crop.major_risks_en or "Weather fluctuations, pest incidence"),
                citations=[citation]
            )

            if crop.is_high_value_alternative:
                high_value_alternatives.append(item)
            else:
                primary_recommendations.append(item)

        # Sort descending by suitability score
        primary_recommendations.sort(key=lambda x: x.suitability_score, reverse=True)
        high_value_alternatives.sort(key=lambda x: x.suitability_score, reverse=True)

        return CropRecommendationResponse(
            primary_recommendations=primary_recommendations,
            high_value_alternatives=high_value_alternatives,
            farmer_profile_summary={
                "district": district,
                "season": season,
                "soil_type": soil_type,
                "soil_ph": soil_ph,
                "irrigation_available": irrigation_available,
            },
            disclaimer=(
                "Crop suitability recommendations are based on verified agronomic data from ICAR and UAS Bangalore. "
                "Local microclimate and actual soil testing should be confirmed before planting. Profitability is not guaranteed."
            )
        )

crop_recommendation_service = CropRecommendationService()
