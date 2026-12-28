import os
import re
import uuid
import shutil
from pathlib import Path
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Header, UploadFile, File, Form, Query
from fastapi.responses import Response
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from backend.app.core.config import settings
from backend.app.core.database import engine, get_db
from backend.app.core.rate_limit import rate_limit_ai, rate_limit_auth, rate_limit_public
from backend.app.core.security import verify_password, hash_password, create_access_token, decode_access_token
from backend.app.models.models import (
    User, FarmerProfile, Crop, CropGuide, CropPlan,
    GovernmentScheme, UploadedDocument, Conversation, ConversationMessage,
    KnowledgeChunk, ProduceLot
)
from backend.app.schemas.schemas import (
    UserCreate, UserLogin, FarmerRegistration, Token,
    FarmerProfileCreate, FarmerProfileResponse,
    ChatRequest, ChatResponse,
    CropRecommendationResponse,
    ProfitabilityInput, ProfitabilityResponse,
    SchemeAssessmentResponse,
    MarketObservationItem,
    CommodityQualityStandardResponse,
    ProduceLotCreate, ProduceLotUpdate,
    ProduceLotPrivateResponse, PublicProduceLotResponse,
    CropPlanCreate, CropPlanResponse,
    DocumentUploadResponse,
    MLCropPredictRequest, MLCropPredictResponse,
    MLDiseasePredictRequest, MLDiseasePredictResponse,
    MLYieldPredictRequest, MLYieldPredictResponse,
)
from backend.app.services.ai_orchestrator import ai_orchestrator
from backend.app.services.crop_recommendation_service import crop_recommendation_service
from backend.app.services.profitability_service import profitability_service
from backend.app.services.scheme_eligibility_service import scheme_eligibility_service
from backend.app.services.market_service import market_service
from backend.app.services.calendar_service import calendar_service
from backend.app.services.document_service import document_service
from backend.app.services.report_service import report_service
from backend.app.services.nearby_service import nearby_service
from backend.app.services.weather_service import weather_service
from backend.app.services.groq_service import groq_service
from backend.app.services.agricultural_data_service import agricultural_data_service
from backend.app.services.ml_service import ml_service
from backend.app.services import produce_quality_service

api_router = APIRouter(prefix="/v1")


# --- Dependencies ---
def get_current_user_optional(
    authorization: Optional[str] = Header(default=None),
    db: Session = Depends(get_db),
) -> Optional[User]:
    """
    Decodes JWT Bearer token when provided for strict multi-user isolation.
    Rejects malformed/expired Bearer tokens with 401 rather than falling back to the demo user.
    Falls back to demo farmer only when no Authorization header is sent.
    """
    if authorization is not None and authorization.strip():
        if not authorization.lower().startswith("bearer "):
            raise HTTPException(status_code=401, detail="Invalid authorization scheme.")
        token = authorization.split(" ", 1)[1].strip()
        payload = decode_access_token(token)
        if not payload or not payload.get("sub"):
            raise HTTPException(status_code=401, detail="Invalid or expired authentication token.")
        try:
            uid = int(payload["sub"])
        except (ValueError, TypeError):
            raise HTTPException(status_code=401, detail="Invalid authentication token subject.")
        user = db.query(User).filter(User.id == uid).first()
        if not user or not user.is_active:
            raise HTTPException(status_code=401, detail="Authenticated user not found.")
        return user

    return db.query(User).filter(User.phone_or_email == "farmer@krishi.in").first()


def get_current_user_required(
    authorization: Optional[str] = Header(default=None),
    db: Session = Depends(get_db),
) -> User:
    """Requires a valid JWT Bearer token; never falls back to the demo account."""
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Authentication required.")
    token = authorization.split(" ", 1)[1].strip()
    payload = decode_access_token(token)
    if not payload or not payload.get("sub"):
        raise HTTPException(status_code=401, detail="Invalid or expired authentication token.")
    try:
        uid = int(payload["sub"])
    except (ValueError, TypeError):
        raise HTTPException(status_code=401, detail="Invalid authentication token subject.")
    user = db.query(User).filter(User.id == uid).first()
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="Authenticated user not found.")
    return user


def _serialize_user_with_profile(user: User, profile: Optional[FarmerProfile]) -> Dict[str, Any]:
    return {
        "id": user.id,
        "phone_or_email": user.phone_or_email,
        "full_name": user.full_name,
        "preferred_language": user.preferred_language,
        "state": profile.state if profile else "Karnataka",
        "district": profile.district if profile else "Mandya",
        "taluk": profile.taluk if profile else None,
        "village": profile.village if profile else None,
        "latitude": profile.latitude if profile else None,
        "longitude": profile.longitude if profile else None,
        "farm_size": profile.farm_size if profile else 2.0,
        "soil_type": profile.soil_type if profile else "Red Sandy Loam",
        "farming_season": profile.farming_season if profile else "Kharif",
    }


# --- Health & Diagnostics ---
@api_router.get("/health")
def health_check(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
        chunks_count = db.query(KnowledgeChunk).count()
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail=f"Database unavailable: {type(exc).__name__}") from exc
    return {
        "status": "healthy",
        "app": "FarmBridge AI",
        "version": "1.1.0",
        "database_connected": True,
        "database_dialect": engine.dialect.name,
        "neon_postgresql": engine.dialect.name == "postgresql" and "neon.tech" in settings.DATABASE_URL,
        "groq_configured": groq_service.is_configured(),
        "groq_model": groq_service.model,
        "ml_status": ml_service.get_status(),
        "knowledge_chunks": chunks_count,
    }


# --- Auth Endpoints ---
@api_router.post("/auth/register", response_model=Token, dependencies=[Depends(rate_limit_auth)])
def register(user_in: UserCreate, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.phone_or_email == user_in.phone_or_email).first()
    if existing:
        raise HTTPException(status_code=400, detail="User already registered with this phone/email.")

    user = User(
        phone_or_email=user_in.phone_or_email,
        hashed_password=hash_password(user_in.password),
        full_name=user_in.full_name or "Farmer",
        preferred_language=user_in.preferred_language,
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    token = create_access_token({"sub": str(user.id), "phone": user.phone_or_email})
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": _serialize_user_with_profile(user, None),
    }


@api_router.post("/auth/login", response_model=Token, dependencies=[Depends(rate_limit_auth)])
def login(login_in: UserLogin, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.phone_or_email == login_in.phone_or_email).first()
    if not user or not verify_password(login_in.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid phone/email or password.")

    profile = db.query(FarmerProfile).filter(FarmerProfile.user_id == user.id).first()
    token = create_access_token({"sub": str(user.id), "phone": user.phone_or_email})
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": _serialize_user_with_profile(user, profile),
    }


@api_router.post("/auth/farmer-login", response_model=Token, dependencies=[Depends(rate_limit_auth)])
def farmer_login_or_register(data: FarmerRegistration, db: Session = Depends(get_db)):
    """
    Unified Farmer Portal Login/Registration endpoint with GPS & Agro-Profile capture.
    If the mobile number exists, verifies password and updates profile fields provided.
    If new, creates User and FarmerProfile atomically.
    """
    phone = data.mobile_number.strip()
    user = db.query(User).filter(User.phone_or_email == phone).first()

    if user:
        if not verify_password(data.password, user.hashed_password):
            raise HTTPException(status_code=401, detail="Invalid password for this mobile number.")
        if data.full_name:
            user.full_name = data.full_name.strip()
        if data.preferred_language:
            user.preferred_language = data.preferred_language
        db.commit()
        db.refresh(user)
    else:
        user = User(
            phone_or_email=phone,
            hashed_password=hash_password(data.password),
            full_name=data.full_name or f"Farmer {phone[-4:]}",
            preferred_language=data.preferred_language,
            is_active=True,
        )
        db.add(user)
        db.commit()
        db.refresh(user)

    profile = db.query(FarmerProfile).filter(FarmerProfile.user_id == user.id).first()
    if profile:
        profile.state = data.state or profile.state
        profile.district = data.district or profile.district
        if data.taluk is not None:
            profile.taluk = data.taluk
        if data.village is not None:
            profile.village = data.village
        if data.latitude is not None:
            profile.latitude = data.latitude
        if data.longitude is not None:
            profile.longitude = data.longitude
        if data.farm_size:
            profile.farm_size = data.farm_size
        if data.soil_type:
            profile.soil_type = data.soil_type
        if data.soil_ph is not None:
            profile.soil_ph = data.soil_ph
        if data.current_crops:
            profile.current_crops = data.current_crops
        if data.farming_season:
            profile.farming_season = data.farming_season
        db.commit()
        db.refresh(profile)
    else:
        profile = FarmerProfile(
            user_id=user.id,
            farm_name=data.farm_name or f"{user.full_name or 'My'} Farm",
            state=data.state,
            district=data.district,
            taluk=data.taluk,
            village=data.village,
            latitude=data.latitude,
            longitude=data.longitude,
            farm_size=data.farm_size,
            farm_size_unit=data.farm_size_unit,
            soil_type=data.soil_type or "Red Sandy Loam",
            soil_ph=data.soil_ph,
            irrigation_available=data.irrigation_available,
            irrigation_type=data.irrigation_type,
            water_source=data.water_source,
            current_crops=data.current_crops,
            farming_season=data.farming_season,
        )
        db.add(profile)
        db.commit()
        db.refresh(profile)

    token = create_access_token({"sub": str(user.id), "phone": user.phone_or_email})
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": _serialize_user_with_profile(user, profile),
    }


# --- Chat Endpoint ---
@api_router.post("/chat", response_model=ChatResponse, dependencies=[Depends(rate_limit_ai)])
def chat_with_assistant(
    request: ChatRequest,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    if not request.message or not request.message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty.")
    user_id = current_user.id if current_user else None
    return ai_orchestrator.process_chat(db=db, request=request, user_id=user_id)


@api_router.get("/chat/conversations")
def list_conversations(
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    if not current_user:
        return []
    convs = (
        db.query(Conversation)
        .filter(Conversation.user_id == current_user.id)
        .order_by(Conversation.updated_at.desc())
        .limit(20)
        .all()
    )
    return [
        {
            "id": c.id,
            "title": c.title,
            "language": c.language,
            "created_at": c.created_at,
            "updated_at": c.updated_at,
        }
        for c in convs
    ]


@api_router.get("/chat/history/{conversation_id}")
def get_conversation_history(
    conversation_id: str,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    conv = db.query(Conversation).filter(Conversation.id == conversation_id).first()
    if not conv or (conv.user_id is not None and (not current_user or conv.user_id != current_user.id)):
        raise HTTPException(status_code=404, detail="Conversation not found.")
    msgs = (
        db.query(ConversationMessage)
        .filter(ConversationMessage.conversation_id == conversation_id)
        .order_by(ConversationMessage.created_at.asc())
        .all()
    )
    return [
        {
            "id": m.id,
            "sender": m.sender,
            "content": m.content,
            "language": m.language,
            "citations": m.citations or [],
            "follow_up_questions": m.follow_up_questions or [],
            "warnings": m.warnings or [],
            "provider": m.provider,
            "created_at": m.created_at,
        }
        for m in msgs
    ]


# --- Farmer Profile Endpoints ---
def _format_profile_response(profile: FarmerProfile, user: User) -> Dict[str, Any]:
    return {
        "id": profile.id,
        "user_id": profile.user_id,
        "full_name": user.full_name,
        "farm_name": profile.farm_name,
        "state": profile.state,
        "district": profile.district,
        "taluk": profile.taluk,
        "village": profile.village,
        "latitude": profile.latitude,
        "longitude": profile.longitude,
        "farm_size": profile.farm_size,
        "farm_size_unit": profile.farm_size_unit,
        "soil_type": profile.soil_type,
        "soil_ph": profile.soil_ph,
        "nitrogen_level": profile.nitrogen_level,
        "phosphorus_level": profile.phosphorus_level,
        "potassium_level": profile.potassium_level,
        "organic_carbon": profile.organic_carbon,
        "irrigation_available": profile.irrigation_available,
        "irrigation_type": profile.irrigation_type,
        "water_source": profile.water_source,
        "current_crops": profile.current_crops or [],
        "previous_crops": profile.previous_crops or [],
        "farming_season": profile.farming_season,
        "farming_type": profile.farming_type,
        "budget_range": profile.budget_range,
        "created_at": profile.created_at,
        "updated_at": profile.updated_at,
    }


@api_router.get("/profile", response_model=Optional[FarmerProfileResponse])
def get_farmer_profile(
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    if not current_user:
        return None
    profile = db.query(FarmerProfile).filter(FarmerProfile.user_id == current_user.id).first()
    if not profile:
        return None
    return _format_profile_response(profile, current_user)


@api_router.post("/profile", response_model=FarmerProfileResponse)
def save_farmer_profile(
    profile_in: FarmerProfileCreate,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    if not current_user:
        raise HTTPException(status_code=401, detail="Authentication required")

    data_dict = profile_in.model_dump()
    full_name = data_dict.pop("full_name", None)
    if full_name is not None and full_name.strip():
        current_user.full_name = full_name.strip()
        db.commit()

    profile = db.query(FarmerProfile).filter(FarmerProfile.user_id == current_user.id).first()
    if profile:
        for k, v in data_dict.items():
            if v is not None:
                setattr(profile, k, v)
    else:
        profile = FarmerProfile(**data_dict, user_id=current_user.id)
        db.add(profile)

    db.commit()
    db.refresh(profile)
    return _format_profile_response(profile, current_user)


# --- Crop Recommendations & Cultivation Guides ---
@api_router.get("/crops/recommendations", response_model=CropRecommendationResponse)
def get_crop_recommendations(
    season: Optional[str] = None,
    district: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    profile = db.query(FarmerProfile).filter(FarmerProfile.user_id == current_user.id).first() if current_user else None
    return crop_recommendation_service.evaluate_suitability(
        db=db,
        profile=profile,
        season_override=season,
        district_override=district,
    )


@api_router.get("/crops")
def list_crops(db: Session = Depends(get_db)):
    return db.query(Crop).all()


@api_router.get("/crops/{crop_id}/guide")
def get_crop_guide(crop_id: int, db: Session = Depends(get_db)):
    crop = db.query(Crop).filter(Crop.id == crop_id).first()
    if not crop:
        raise HTTPException(status_code=404, detail="Crop not found")
    guides = db.query(CropGuide).filter(CropGuide.crop_id == crop_id).order_by(CropGuide.stage_order.asc()).all()
    return {
        "crop_name": crop.name_en,
        "crop_name_kn": crop.name_kn,
        "category": crop.category,
        "stages": guides,
    }


# --- Official Agricultural Datasets Endpoints ---
@api_router.get("/agriculture/district-crops")
def get_district_crop_statistics(
    district: str = "Mandya",
    season: Optional[str] = None,
    year: Optional[str] = None,
    db: Session = Depends(get_db),
):
    canonical = agricultural_data_service.resolve_canonical_district(db, district)
    crops = agricultural_data_service.get_district_crop_statistics(db, canonical, season=season, year=year)
    if not crops and season:
        # Also include Whole Year crops when filtering by Kharif/Rabi
        all_crops = agricultural_data_service.get_district_crop_statistics(db, canonical, season=None, year=year)
        crops = [c for c in all_crops if season.lower() in (c.season or "").lower() or "whole year" in (c.season or "").lower()]

    return {
        "district": canonical,
        "reporting_year": crops[0].reporting_year if crops else "2022-23",
        "total_crops_recorded": len(crops),
        "major_crops": [
            {
                "id": c.id,
                "state": c.state,
                "district": c.district,
                "crop_name": c.crop_name,
                "crop_name_kn": c.crop_name_kn,
                "crop_name_hi": c.crop_name_hi,
                "crop_category": c.crop_category,
                "season": c.season,
                "reporting_year": c.reporting_year,
                "cultivated_area_ha": c.cultivated_area_ha,
                "production_tonnes": c.production_tonnes,
                "yield_kg_per_ha": c.yield_kg_per_ha,
                "rank_in_district": c.rank_in_district,
                "is_major_crop": c.is_major_crop,
                "source_title": c.source_title,
                "source_url": c.source_url,
            }
            for c in crops
        ],
    }


@api_router.get("/agriculture/crop-varieties")
def get_crop_varieties(
    crop: Optional[str] = None,
    district: Optional[str] = None,
    evidence_category: Optional[str] = None,
    db: Session = Depends(get_db),
):
    varieties = agricultural_data_service.get_varieties_for_crop(
        db=db, crop_name=crop, district=district, evidence_category=evidence_category
    )
    if not varieties and district:
        varieties = agricultural_data_service.get_varieties_for_crop(db=db, crop_name=crop)
    return {
        "total_varieties": len(varieties),
        "varieties": [
            {
                "id": v.id,
                "crop_name": v.crop_name,
                "crop_name_kn": v.crop_name_kn,
                "variety_name": v.variety_name,
                "state": v.state,
                "district": v.district,
                "agroclimatic_zone": v.agroclimatic_zone,
                "season": v.season,
                "irrigation_type": v.irrigation_type,
                "duration_days_min": v.duration_days_min,
                "duration_days_max": v.duration_days_max,
                "duration_text": v.duration_text,
                "yield_potential_quintal_acre": v.yield_potential_quintal_acre,
                "yield_potential_text": v.yield_potential_text,
                "soil_climate_requirements": v.soil_climate_requirements,
                "resistance_tolerance": v.resistance_tolerance,
                "release_year": v.release_year,
                "recommended_region": v.recommended_region,
                "publishing_org": v.publishing_org,
                "official_source_title": v.official_source_title,
                "official_source_url": v.official_source_url,
                "evidence_category": v.evidence_category,
            }
            for v in varieties
        ],
    }


@api_router.get("/agriculture/soil-profile")
def get_district_soil_profile(district: str = "Mandya", db: Session = Depends(get_db)):
    profile = agricultural_data_service.get_district_soil_profile(db, district)
    if not profile:
        raise HTTPException(status_code=404, detail=f"Soil profile not found for '{district}'.")
    return {
        "id": profile.id,
        "state": profile.state,
        "district": profile.district,
        "taluk_block": profile.taluk_block,
        "soil_classification": profile.soil_classification,
        "major_soil_group": profile.major_soil_group,
        "soil_texture": profile.soil_texture,
        "soil_depth": profile.soil_depth,
        "soil_ph_min": profile.soil_ph_min,
        "soil_ph_max": profile.soil_ph_max,
        "soil_ph_category": profile.soil_ph_category,
        "organic_carbon_pct": profile.organic_carbon_pct,
        "organic_carbon_category": profile.organic_carbon_category,
        "electrical_conductivity_ds_m": profile.electrical_conductivity_ds_m,
        "available_nitrogen_kg_ha": profile.available_nitrogen_kg_ha,
        "nitrogen_status": profile.nitrogen_status,
        "available_phosphorus_kg_ha": profile.available_phosphorus_kg_ha,
        "phosphorus_status": profile.phosphorus_status,
        "available_potassium_kg_ha": profile.available_potassium_kg_ha,
        "potassium_status": profile.potassium_status,
        "secondary_micronutrients": profile.secondary_micronutrients,
        "drainage_class": profile.drainage_class,
        "land_suitability": profile.land_suitability,
        "measurement_type": profile.measurement_type,
        "source_title": profile.source_title,
        "source_url": profile.source_url,
    }


@api_router.get("/agriculture/dataset-catalog")
def get_dataset_catalog(db: Session = Depends(get_db)):
    records = agricultural_data_service.get_dataset_catalog(db)
    return [
        {
            "dataset_identifier": r.dataset_identifier,
            "title": r.title,
            "publishing_org": r.publishing_org,
            "source_url": r.source_url,
            "category": r.category,
            "total_records": r.total_records,
            "coverage_summary": r.coverage_summary,
            "reporting_period": r.reporting_period,
            "license_info": r.license_info,
            "import_status": r.import_status,
        }
        for r in records
    ]


# --- Trained AI/ML Prediction Endpoints ---
@api_router.post("/ml/predict-crop", response_model=MLCropPredictResponse)
def ml_predict_crop(payload: MLCropPredictRequest):
    try:
        return ml_service.predict_crop(
            nitrogen=payload.nitrogen,
            phosphorus=payload.phosphorus,
            potassium=payload.potassium,
            temperature=payload.temperature,
            humidity=payload.humidity,
            ph=payload.ph,
            rainfall=payload.rainfall,
            top_k=payload.top_k,
            language=payload.language,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Crop ML prediction error: {str(e)}")


@api_router.post("/ml/predict-disease", response_model=MLDiseasePredictResponse)
def ml_predict_disease(payload: MLDiseasePredictRequest):
    try:
        return ml_service.predict_disease(
            symptoms=payload.symptoms,
            crop=payload.crop,
            language=payload.language,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Disease ML prediction error: {str(e)}")


@api_router.post("/ml/predict-yield", response_model=MLYieldPredictResponse)
def ml_predict_yield(payload: MLYieldPredictRequest):
    try:
        return ml_service.predict_yield(
            crop_name=payload.crop_name,
            district=payload.district,
            season=payload.season,
            farm_area_acres=payload.farm_area_acres,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Yield ML prediction error: {str(e)}")


@api_router.get("/ml/metrics")
def ml_evaluation_metrics():
    """Returns genuine saved test evaluation metrics (Accuracy, Precision, Recall, F1, Confusion Matrix, R2)."""
    try:
        return ml_service.get_evaluation_metrics()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Unable to read ML evaluation metrics: {str(e)}")


# --- Deterministic Profitability Calculator ---
@api_router.post("/calculator/profitability", response_model=ProfitabilityResponse)
def calculate_profitability(input_data: ProfitabilityInput):
    return profitability_service.calculate_crop_profitability(input_data)


# --- Government Scheme Discovery & Rule Eligibility ---
@api_router.get("/schemes")
def list_schemes(db: Session = Depends(get_db)):
    return db.query(GovernmentScheme).filter(GovernmentScheme.is_active == True).all()


@api_router.post("/schemes/evaluate", response_model=SchemeAssessmentResponse)
def evaluate_schemes(
    extra_answers: Optional[Dict[str, Any]] = None,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    profile = db.query(FarmerProfile).filter(FarmerProfile.user_id == current_user.id).first() if current_user else None
    return scheme_eligibility_service.evaluate_all_schemes(
        db=db,
        profile=profile,
        extra_answers=extra_answers,
    )


# --- Market Prices ---
@api_router.get("/market/prices", response_model=List[MarketObservationItem])
def get_market_prices(
    commodity: Optional[str] = None,
    district: Optional[str] = None,
    state: Optional[str] = "Karnataka",
    limit: int = 50,
    db: Session = Depends(get_db),
):
    return market_service.query_prices(db=db, commodity=commodity, district=district, state=state, limit=limit)


@api_router.post("/market/refresh")
def refresh_market_prices(
    state: str = "Karnataka",
    commodity: Optional[str] = None,
    db: Session = Depends(get_db),
):
    return market_service.sync_live_agmarknet(db=db, state=state, commodity=commodity)


@api_router.get("/market/summary")
def get_market_summary(commodity: str, db: Session = Depends(get_db)):
    return market_service.get_commodity_summary(db=db, commodity=commodity)


# --- Produce Quality & Trust (Integrated with Market) ---
@api_router.get("/market/quality-standards", response_model=List[CommodityQualityStandardResponse])
def get_produce_quality_standards():
    return produce_quality_service.list_standards()


@api_router.get("/market/lots/mine", response_model=List[ProduceLotPrivateResponse])
def list_my_produce_lots(
    origin: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_required),
):
    lots = (
        db.query(ProduceLot)
        .filter(ProduceLot.user_id == current_user.id)
        .order_by(ProduceLot.id.desc())
        .all()
    )
    doc_ids = [lot.supporting_document_id for lot in lots if lot.supporting_document_id]
    doc_map: Dict[int, str] = {}
    if doc_ids:
        docs = (
            db.query(UploadedDocument)
            .filter(UploadedDocument.id.in_(doc_ids), UploadedDocument.user_id == current_user.id)
            .all()
        )
        doc_map = {d.id: d.file_name for d in docs}

    return [
        produce_quality_service.serialize_private_lot(
            lot,
            doc_name=doc_map.get(lot.supporting_document_id) if lot.supporting_document_id else None,
            share_origin=origin,
        )
        for lot in lots
    ]


@api_router.post("/market/lots", response_model=ProduceLotPrivateResponse)
def create_produce_lot(
    payload: ProduceLotCreate,
    origin: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_required),
):
    try:
        harvest_date = produce_quality_service.validate_harvest_date(payload.harvest_date)
        canonical_commodity, std, criteria_eval, indicative_grade, clean_obs = (
            produce_quality_service.evaluate_lot_against_standard(
                commodity=payload.commodity,
                observations=payload.quality_observations,
            )
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    try:
        supporting_doc, evidence_status = produce_quality_service.resolve_supporting_document(
            db=db,
            user_id=current_user.id,
            supporting_document_id=payload.supporting_document_id,
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    lot_code, share_token = produce_quality_service.generate_lot_code_and_token(db)
    market_snapshot = produce_quality_service.build_market_context_snapshot(
        db=db,
        commodity=canonical_commodity,
        district=payload.approximate_origin_district,
    )

    lot = ProduceLot(
        user_id=current_user.id,
        lot_code=lot_code,
        share_token=share_token,
        is_public=payload.is_public,
        commodity=canonical_commodity,
        variety=payload.variety,
        harvest_date=harvest_date,
        quantity_value=payload.quantity_value,
        quantity_unit=payload.quantity_unit,
        approximate_origin_state=payload.approximate_origin_state,
        approximate_origin_district=payload.approximate_origin_district,
        standard_code=std["standard_code"],
        standard_title=std["standard_title"],
        standard_version=f"{std['publication_date']} ({std['last_amended_or_verified']})",
        standard_source_url=std["source_url"],
        quality_observations=clean_obs,
        criteria_evaluation=criteria_eval,
        indicative_grade=indicative_grade,
        evidence_status=evidence_status,
        evidence_notes=payload.evidence_notes.strip() if payload.evidence_notes else None,
        supporting_document_id=supporting_doc.id if supporting_doc else None,
        market_context_snapshot=market_snapshot,
    )
    db.add(lot)
    db.commit()
    db.refresh(lot)
    return produce_quality_service.serialize_private_lot(
        lot,
        doc_name=supporting_doc.file_name if supporting_doc else None,
        share_origin=origin,
    )


@api_router.patch("/market/lots/{lot_id}", response_model=ProduceLotPrivateResponse)
def update_produce_lot(
    lot_id: int,
    payload: ProduceLotUpdate,
    origin: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_required),
):
    lot = (
        db.query(ProduceLot)
        .filter(ProduceLot.id == lot_id, ProduceLot.user_id == current_user.id)
        .first()
    )
    if not lot:
        raise HTTPException(status_code=404, detail="Produce lot not found.")

    claims_modified = False
    if payload.variety is not None:
        new_variety = payload.variety.strip()
        if new_variety != lot.variety:
            lot.variety = new_variety
            claims_modified = True
    if payload.harvest_date is not None:
        try:
            new_harvest_date = produce_quality_service.validate_harvest_date(payload.harvest_date)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        if new_harvest_date != lot.harvest_date:
            lot.harvest_date = new_harvest_date
            claims_modified = True
    if payload.quantity_value is not None and payload.quantity_value != lot.quantity_value:
        lot.quantity_value = payload.quantity_value
        claims_modified = True
    if payload.quantity_unit is not None:
        new_unit = payload.quantity_unit.strip()
        if new_unit != lot.quantity_unit:
            lot.quantity_unit = new_unit
            claims_modified = True
    if payload.approximate_origin_state is not None:
        new_state = payload.approximate_origin_state.strip()
        if new_state != lot.approximate_origin_state:
            lot.approximate_origin_state = new_state
            claims_modified = True
    if payload.approximate_origin_district is not None:
        new_district = payload.approximate_origin_district.strip()
        if new_district != lot.approximate_origin_district:
            lot.approximate_origin_district = new_district
            lot.market_context_snapshot = produce_quality_service.build_market_context_snapshot(
                db=db, commodity=lot.commodity, district=lot.approximate_origin_district
            )
            claims_modified = True
    if payload.evidence_notes is not None:
        new_notes = payload.evidence_notes.strip() or None
        if new_notes != lot.evidence_notes:
            lot.evidence_notes = new_notes
            claims_modified = True
    if payload.is_public is not None:
        lot.is_public = payload.is_public

    if payload.quality_observations is not None:
        try:
            _, std, criteria_eval, indicative_grade, clean_obs = (
                produce_quality_service.evaluate_lot_against_standard(
                    commodity=lot.commodity,
                    observations=payload.quality_observations,
                )
            )
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        if clean_obs != (lot.quality_observations or {}):
            claims_modified = True
        lot.quality_observations = clean_obs
        lot.criteria_evaluation = criteria_eval
        lot.indicative_grade = indicative_grade
        lot.standard_code = std["standard_code"]
        lot.standard_title = std["standard_title"]
        lot.standard_version = f"{std['publication_date']} ({std['last_amended_or_verified']})"
        lot.standard_source_url = std["source_url"]

    doc_name: Optional[str] = None
    if payload.clear_supporting_document:
        lot.supporting_document_id = None
        lot.evidence_status = "SELF_REPORTED"
        claims_modified = True
    elif payload.supporting_document_id is not None:
        try:
            doc, evidence_status = produce_quality_service.resolve_supporting_document(
                db=db,
                user_id=current_user.id,
                supporting_document_id=payload.supporting_document_id,
            )
        except LookupError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        new_doc_id = doc.id if doc else None
        if new_doc_id != lot.supporting_document_id:
            claims_modified = True
        lot.supporting_document_id = new_doc_id
        lot.evidence_status = evidence_status
        doc_name = doc.file_name if doc else None
    elif lot.supporting_document_id:
        existing_doc = (
            db.query(UploadedDocument)
            .filter(UploadedDocument.id == lot.supporting_document_id, UploadedDocument.user_id == current_user.id)
            .first()
        )
        doc_name = existing_doc.file_name if existing_doc else None

    # If a farmer edits quality claims on a previously verified lot, reset verification
    if claims_modified and lot.evidence_status in ("INDEPENDENTLY_VERIFIED", "VERIFIED"):
        lot.evidence_status = "DOCUMENT_SUPPORTED" if lot.supporting_document_id else "SELF_REPORTED"
        lot.verified_by_name = None
        lot.verified_by_role = None
        lot.verification_reference = None
        lot.verified_at = None

    db.commit()
    db.refresh(lot)
    return produce_quality_service.serialize_private_lot(lot, doc_name=doc_name, share_origin=origin)


@api_router.delete("/market/lots/{lot_id}")
def delete_produce_lot(
    lot_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_required),
):
    lot = (
        db.query(ProduceLot)
        .filter(ProduceLot.id == lot_id, ProduceLot.user_id == current_user.id)
        .first()
    )
    if not lot:
        raise HTTPException(status_code=404, detail="Produce lot not found.")

    lot_code = lot.lot_code
    db.delete(lot)
    db.commit()
    return {"deleted": True, "id": lot_id, "lot_code": lot_code}


@api_router.get("/market/lots/public/{share_token}", response_model=PublicProduceLotResponse, dependencies=[Depends(rate_limit_public)])
def get_public_produce_lot(
    share_token: str,
    origin: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    if not re.fullmatch(r"[A-Za-z0-9_-]{8,80}", share_token):
        raise HTTPException(status_code=404, detail="Shared produce lot not found or is private.")
    lot = (
        db.query(ProduceLot)
        .filter(ProduceLot.share_token == share_token, ProduceLot.is_public == True)
        .first()
    )
    if not lot:
        raise HTTPException(status_code=404, detail="Shared produce lot not found or is private.")

    doc_category: Optional[str] = None
    if lot.supporting_document_id:
        doc = db.query(UploadedDocument).filter(UploadedDocument.id == lot.supporting_document_id).first()
        if doc:
            doc_category = doc.document_category

    return produce_quality_service.serialize_public_lot(
        lot,
        doc_category=doc_category,
        share_origin=origin,
    )


@api_router.get("/market/lots/public/{share_token}/qr.svg", dependencies=[Depends(rate_limit_public)])
def get_public_produce_lot_qr(
    share_token: str,
    origin: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    if not re.fullmatch(r"[A-Za-z0-9_-]{8,80}", share_token):
        raise HTTPException(status_code=404, detail="Shared produce lot not found or is private.")
    lot = (
        db.query(ProduceLot)
        .filter(ProduceLot.share_token == share_token, ProduceLot.is_public == True)
        .first()
    )
    if not lot:
        raise HTTPException(status_code=404, detail="Shared produce lot not found or is private.")

    share_url = produce_quality_service.build_share_url(lot.share_token, origin)
    svg = produce_quality_service.generate_qr_svg(share_url)
    return Response(
        content=svg,
        media_type="image/svg+xml",
        headers={"Cache-Control": "no-store"},
    )


# --- Crop Calendar & Tasks ---
@api_router.post("/calendar/plans", response_model=CropPlanResponse)
def create_crop_plan(
    plan_in: CropPlanCreate,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    user_id = current_user.id if current_user else 1
    return calendar_service.create_crop_plan(db=db, user_id=user_id, data=plan_in)


@api_router.get("/calendar/plans", response_model=List[CropPlanResponse])
def get_user_crop_plans(
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    user_id = current_user.id if current_user else 1
    return db.query(CropPlan).filter(CropPlan.user_id == user_id).order_by(CropPlan.id.desc()).all()


@api_router.put("/calendar/tasks/{task_id}/status")
def update_task_status(
    task_id: int,
    status: str,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    user_id = current_user.id if current_user else 1
    updated = calendar_service.update_task_status(db=db, task_id=task_id, status=status, user_id=user_id)
    if not updated:
        raise HTTPException(status_code=404, detail="Task not found")
    return {"success": True, "task_id": updated.id, "status": updated.status}


@api_router.delete("/calendar/plans/{plan_id}")
def delete_crop_plan(
    plan_id: int,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    user_id = current_user.id if current_user else 1
    deleted = calendar_service.delete_crop_plan(db=db, plan_id=plan_id, user_id=user_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Crop plan not found")
    return {"deleted": True, "id": plan_id}


# --- Document Upload, Validation & Soil ML Inference ---
@api_router.post("/documents/upload", response_model=DocumentUploadResponse)
def upload_agricultural_document(
    file: UploadFile = File(...),
    document_category: str = Form("Soil Health Card"),
    language: str = Form("kn"),
    allow_external_llm: bool = Form(False),
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    if not file.filename:
        raise HTTPException(status_code=400, detail="No filename provided.")

    try:
        document_service.validate_extension(file.filename)
    except ValueError as val_err:
        raise HTTPException(status_code=400, detail=str(val_err))

    user_id = current_user.id if current_user else 1
    upload_dir = Path(settings.UPLOADS_PATH).resolve()
    upload_dir.mkdir(parents=True, exist_ok=True)
    safe_name = os.path.basename(file.filename)
    stored_name = f"{user_id}_{uuid.uuid4().hex[:12]}_{safe_name}"
    saved_path = str(upload_dir / stored_name)

    max_bytes = settings.MAX_UPLOAD_BYTES
    written = 0
    try:
        with open(saved_path, "wb") as f:
            while True:
                chunk = file.file.read(1024 * 1024)
                if not chunk:
                    break
                written += len(chunk)
                if written > max_bytes:
                    raise HTTPException(
                        status_code=413,
                        detail=f"File exceeds maximum allowed size of {max_bytes // (1024 * 1024)} MB.",
                    )
                f.write(chunk)
    except HTTPException:
        if os.path.exists(saved_path):
            os.remove(saved_path)
        raise

    if written == 0:
        if os.path.exists(saved_path):
            os.remove(saved_path)
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    try:
        extracted_info = document_service.extract_document(saved_path, document_category=document_category)
    except ValueError as err:
        if os.path.exists(saved_path):
            os.remove(saved_path)
        raise HTTPException(status_code=400, detail=str(err))

    explanation = document_service.generate_plain_explanation(
        extracted_text=extracted_info["extracted_text"],
        structured_data=extracted_info["structured_data"],
        ocr_status=extracted_info["ocr_status"],
        language=language,
        allow_external_llm=allow_external_llm,
    )

    doc_record = UploadedDocument(
        user_id=user_id,
        file_name=safe_name,
        file_type=file.content_type or "application/octet-stream",
        file_path=saved_path,
        document_category=document_category,
        ocr_status=extracted_info["ocr_status"],
        extracted_text=extracted_info["extracted_text"],
        structured_data=extracted_info["structured_data"],
        plain_explanation=explanation,
    )
    db.add(doc_record)
    db.commit()
    db.refresh(doc_record)
    return doc_record


@api_router.get("/documents", response_model=List[DocumentUploadResponse])
def get_user_documents(
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    user_id = current_user.id if current_user else 1
    return (
        db.query(UploadedDocument)
        .filter(UploadedDocument.user_id == user_id)
        .order_by(UploadedDocument.id.desc())
        .all()
    )


@api_router.delete("/documents/{doc_id}")
def delete_user_document(
    doc_id: int,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    user_id = current_user.id if current_user else 1
    doc = (
        db.query(UploadedDocument)
        .filter(UploadedDocument.id == doc_id, UploadedDocument.user_id == user_id)
        .first()
    )
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")

    upload_dir = Path(settings.UPLOADS_PATH).resolve()
    if doc.file_path:
        try:
            target_path = Path(doc.file_path).resolve()
            if target_path == upload_dir or upload_dir in target_path.parents:
                if target_path.is_file():
                    target_path.unlink()
        except Exception:
            pass

    file_name = doc.file_name
    db.delete(doc)
    db.commit()
    return {"deleted": True, "id": doc_id, "file_name": file_name}


# --- Nearby Agricultural Directory ---
@api_router.get("/nearby/services")
def get_nearby_services(
    district: Optional[str] = None,
    service_type: Optional[str] = None,
    db: Session = Depends(get_db),
):
    return nearby_service.search_services(db=db, district=district, service_type=service_type)


# --- Weather Advisories ---
@api_router.get("/weather")
def get_weather(
    district: str = "Mandya",
    latitude: Optional[float] = None,
    longitude: Optional[float] = None,
    language: str = "kn",
):
    return weather_service.get_weather_forecast(
        district=district,
        latitude=latitude,
        longitude=longitude,
        language=language,
    )


@api_router.get("/weather/nasa-power")
def get_nasa_power_weather(
    latitude: float = Query(..., ge=-90, le=90),
    longitude: float = Query(..., ge=-180, le=180),
    days: int = Query(7, ge=1, le=14),
    location_name: Optional[str] = None,
):
    try:
        return weather_service.get_nasa_power_observations(
            latitude=latitude,
            longitude=longitude,
            days=days,
            location_name=location_name,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


# --- Report Exports ---
@api_router.post("/reports/export")
def export_report(payload: Dict[str, Any]):
    fmt = payload.get("format", "txt").lower()
    title = payload.get("title", "Agricultural Advisory Report")
    lang = payload.get("language", "en")

    if fmt == "pdf":
        pdf_bytes = report_service.generate_pdf_report(title=title, data=payload, language=lang)
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": f"attachment; filename=farmbridge_ai_{title.lower().replace(' ', '_')}.pdf"},
        )
    else:
        txt_content = report_service.generate_txt_report(title=title, data=payload, language=lang)
        return Response(
            content=txt_content,
            media_type="text/plain; charset=utf-8",
            headers={"Content-Disposition": f"attachment; filename=farmbridge_ai_{title.lower().replace(' ', '_')}.txt"},
        )
