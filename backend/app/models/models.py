from sqlalchemy import (
    Column, Integer, String, Float, Boolean, Text, DateTime, ForeignKey, JSON
)
from sqlalchemy.orm import relationship
from datetime import datetime, timezone
from backend.app.core.database import Base


def utc_now():
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    phone_or_email = Column(String(100), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(150), nullable=True)
    preferred_language = Column(String(10), default="kn")
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=utc_now)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)

    profiles = relationship("FarmerProfile", back_populates="user", cascade="all, delete-orphan")
    conversations = relationship("Conversation", back_populates="user", cascade="all, delete-orphan")
    documents = relationship("UploadedDocument", back_populates="user", cascade="all, delete-orphan")
    crop_plans = relationship("CropPlan", back_populates="user", cascade="all, delete-orphan")
    assessments = relationship("SchemeEligibilityAssessment", back_populates="user", cascade="all, delete-orphan")
    produce_lots = relationship("ProduceLot", back_populates="user", cascade="all, delete-orphan")


class FarmerProfile(Base):
    __tablename__ = "farmer_profiles"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    farm_name = Column(String(150), default="My Farm")
    state = Column(String(100), default="Karnataka")
    district = Column(String(100), default="Mandya")
    taluk = Column(String(100), nullable=True)
    village = Column(String(100), nullable=True)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)

    # Land details
    farm_size = Column(Float, default=2.0)
    farm_size_unit = Column(String(20), default="Acres")

    # Soil characteristics
    soil_type = Column(String(100), nullable=True, default="Red Sandy Loam")
    soil_ph = Column(Float, nullable=True)
    nitrogen_level = Column(String(50), nullable=True)
    phosphorus_level = Column(String(50), nullable=True)
    potassium_level = Column(String(50), nullable=True)
    organic_carbon = Column(Float, nullable=True)

    # Water & Irrigation
    irrigation_available = Column(Boolean, default=True)
    irrigation_type = Column(String(100), default="Borewell Drip")
    water_source = Column(String(100), default="Borewell")

    # Crops & History
    current_crops = Column(JSON, default=list)
    previous_crops = Column(JSON, default=list)
    farming_season = Column(String(50), default="Kharif")
    farming_type = Column(String(50), default="Conventional")
    budget_range = Column(String(50), default="Medium")

    created_at = Column(DateTime, default=utc_now)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)

    user = relationship("User", back_populates="profiles")


class Crop(Base):
    __tablename__ = "crops"

    id = Column(Integer, primary_key=True, index=True)
    name_en = Column(String(100), unique=True, index=True, nullable=False)
    name_kn = Column(String(100), nullable=False)
    name_hi = Column(String(100), nullable=False)
    category = Column(String(50), default="Field Crop")

    ideal_soil_types = Column(JSON, default=list)
    min_ph = Column(Float, default=6.0)
    max_ph = Column(Float, default=7.5)
    water_requirement_level = Column(String(50), default="Medium")
    irrigation_needed = Column(Boolean, default=False)
    duration_days_min = Column(Integer, default=90)
    duration_days_max = Column(Integer, default=120)
    suitable_seasons = Column(JSON, default=list)
    suitable_districts = Column(JSON, default=list)

    cost_per_acre_min = Column(Float, default=15000.0)
    cost_per_acre_max = Column(Float, default=25000.0)
    yield_per_acre_min = Column(Float, default=15.0)
    yield_per_acre_max = Column(Float, default=25.0)
    yield_unit = Column(String(30), default="Quintals/Acre")
    avg_market_price = Column(Float, default=2200.0)

    is_high_value_alternative = Column(Boolean, default=False)
    major_risks_en = Column(Text, nullable=True)
    major_risks_kn = Column(Text, nullable=True)
    created_at = Column(DateTime, default=utc_now)

    guides = relationship("CropGuide", back_populates="crop", cascade="all, delete-orphan")


class CropGuide(Base):
    __tablename__ = "crop_guides"

    id = Column(Integer, primary_key=True, index=True)
    crop_id = Column(Integer, ForeignKey("crops.id"), nullable=False, index=True)
    stage_name = Column(String(100), nullable=False)
    stage_order = Column(Integer, default=1)
    days_from_sowing_start = Column(Integer, default=0)
    days_from_sowing_end = Column(Integer, default=15)
    instructions_en = Column(Text, nullable=False)
    instructions_kn = Column(Text, nullable=False)
    instructions_hi = Column(Text, nullable=False)
    inputs_needed = Column(String(255), nullable=True)
    warnings = Column(String(255), nullable=True)
    source_authority = Column(String(150), default="University of Agricultural Sciences, Bangalore (UASB)")

    crop = relationship("Crop", back_populates="guides")


class CropPlan(Base):
    __tablename__ = "crop_plans"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    crop_id = Column(Integer, ForeignKey("crops.id"), nullable=False)
    crop_name = Column(String(100), nullable=False)
    planting_date = Column(DateTime, nullable=False)
    total_area = Column(Float, default=1.0)
    area_unit = Column(String(20), default="Acres")
    status = Column(String(50), default="ACTIVE")
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=utc_now)

    user = relationship("User", back_populates="crop_plans")
    tasks = relationship("CropTask", back_populates="plan", cascade="all, delete-orphan")
    expenses = relationship("FarmExpense", back_populates="plan", cascade="all, delete-orphan")


class CropTask(Base):
    __tablename__ = "crop_tasks"

    id = Column(Integer, primary_key=True, index=True)
    crop_plan_id = Column(Integer, ForeignKey("crop_plans.id"), nullable=False, index=True)
    task_title_en = Column(String(200), nullable=False)
    task_title_kn = Column(String(200), nullable=False)
    task_description = Column(Text, nullable=True)
    due_date = Column(DateTime, nullable=False)
    priority = Column(String(20), default="MEDIUM")
    status = Column(String(30), default="PENDING")
    rationale = Column(String(255), nullable=True)
    completed_at = Column(DateTime, nullable=True)

    plan = relationship("CropPlan", back_populates="tasks")


class FarmExpense(Base):
    __tablename__ = "farm_expenses"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    crop_plan_id = Column(Integer, ForeignKey("crop_plans.id"), nullable=True)
    category = Column(String(50), nullable=False)
    amount = Column(Float, nullable=False)
    description = Column(String(255), nullable=True)
    expense_date = Column(DateTime, default=utc_now)

    plan = relationship("CropPlan", back_populates="expenses")


class AgriculturalSource(Base):
    __tablename__ = "agricultural_sources"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    publishing_org = Column(String(150), nullable=False)
    url = Column(String(500), nullable=True)
    publication_date = Column(String(50), nullable=True)
    last_verified_date = Column(String(50), default="2026-01-15")
    region = Column(String(100), default="Karnataka")
    crop = Column(String(100), nullable=True)
    topic = Column(String(100), nullable=False)
    language = Column(String(10), default="kn")
    version = Column(String(50), default="2025-2026.1")

    documents = relationship("KnowledgeDocument", back_populates="source", cascade="all, delete-orphan")


class KnowledgeDocument(Base):
    __tablename__ = "knowledge_documents"

    id = Column(Integer, primary_key=True, index=True)
    source_id = Column(Integer, ForeignKey("agricultural_sources.id"), nullable=False, index=True)
    topic = Column(String(100), nullable=False)
    title = Column(String(255), nullable=False)
    content_en = Column(Text, nullable=False)
    content_kn = Column(Text, nullable=False)
    content_hi = Column(Text, nullable=True)
    keywords = Column(JSON, default=list)

    source = relationship("AgriculturalSource", back_populates="documents")


class KnowledgeDocumentSource(Base):
    __tablename__ = "knowledge_document_sources"

    id = Column(Integer, primary_key=True, index=True)
    file_hash = Column(String(64), unique=True, index=True, nullable=False)
    original_filename = Column(String(255), nullable=False)
    stored_filepath = Column(String(500), nullable=False)
    file_type = Column(String(20), nullable=False)
    title = Column(String(255), nullable=False)
    publishing_org = Column(String(200), default="ICAR / State Agricultural Universities")
    source_url = Column(String(500), nullable=True)
    publication_date = Column(String(50), nullable=True)
    last_verified_date = Column(String(50), nullable=True)
    verification_status = Column(String(50), default="NEEDS_REVIEW")  # VERIFIED or NEEDS_REVIEW
    region = Column(String(100), default="Karnataka")
    crop = Column(String(100), nullable=True)
    topic = Column(String(150), default="Package of Practices")
    language = Column(String(10), default="kn")
    license_info = Column(String(150), default="Government Public Domain / CC-BY")
    status = Column(String(50), default="PROCESSING")
    total_chunks = Column(Integer, default=0)
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime, default=utc_now)

    chunks = relationship("KnowledgeChunk", back_populates="source", cascade="all, delete-orphan")


class KnowledgeChunk(Base):
    __tablename__ = "knowledge_chunks"

    id = Column(Integer, primary_key=True, index=True)
    source_id = Column(Integer, ForeignKey("knowledge_document_sources.id"), nullable=False, index=True)
    chunk_index = Column(Integer, default=0)
    page_number = Column(Integer, default=1)
    heading = Column(String(255), nullable=True)
    content = Column(Text, nullable=False)
    language = Column(String(10), default="en")
    embedding = Column(JSON, nullable=True)
    metadata_json = Column(JSON, default=dict)
    created_at = Column(DateTime, default=utc_now)

    source = relationship("KnowledgeDocumentSource", back_populates="chunks")


class DistrictCropStatistic(Base):
    __tablename__ = "district_crop_statistics"

    id = Column(Integer, primary_key=True, index=True)
    state = Column(String(100), index=True, nullable=False)
    district = Column(String(100), index=True, nullable=False)
    crop_name = Column(String(150), index=True, nullable=False)
    crop_name_kn = Column(String(150), nullable=True)
    crop_name_hi = Column(String(150), nullable=True)
    crop_category = Column(String(100), default="Field Crop")
    season = Column(String(80), default="Kharif")
    reporting_year = Column(String(30), default="2022-23")
    cultivated_area_ha = Column(Float, nullable=True)
    production_tonnes = Column(Float, nullable=True)
    yield_kg_per_ha = Column(Float, nullable=True)
    rank_in_district = Column(Integer, default=0)
    is_major_crop = Column(Boolean, default=False)
    data_type = Column(String(50), default="APY_STATISTIC")
    source_title = Column(String(255), nullable=True)
    source_url = Column(String(500), nullable=True)


class CropVarietyInfo(Base):
    __tablename__ = "crop_variety_info"

    id = Column(Integer, primary_key=True, index=True)
    crop_name = Column(String(150), index=True, nullable=False)
    crop_name_kn = Column(String(150), nullable=True)
    variety_name = Column(String(150), index=True, nullable=False)
    state = Column(String(200), nullable=True)
    district = Column(String(255), nullable=True)
    agroclimatic_zone = Column(String(255), nullable=True)
    season = Column(String(120), nullable=True)
    irrigation_type = Column(String(120), default="Irrigated / Rainfed")
    duration_days_min = Column(Integer, nullable=True)
    duration_days_max = Column(Integer, nullable=True)
    duration_text = Column(String(120), nullable=True)
    yield_potential_quintal_acre = Column(Float, nullable=True)
    yield_potential_text = Column(String(255), nullable=True)
    soil_climate_requirements = Column(Text, nullable=True)
    resistance_tolerance = Column(Text, nullable=True)
    release_year = Column(Integer, nullable=True)
    notification_year = Column(Integer, nullable=True)
    recommended_region = Column(String(255), nullable=True)
    publishing_org = Column(String(255), nullable=True)
    official_source_title = Column(String(255), nullable=True)
    official_source_url = Column(String(500), nullable=True)
    publication_year = Column(String(30), nullable=True)
    page_or_bulletin = Column(String(150), nullable=True)
    evidence_category = Column(String(80), default="OFFICIAL_RECOMMENDATION")
    notes = Column(Text, nullable=True)


class DistrictSoilProfile(Base):
    __tablename__ = "district_soil_profiles"

    id = Column(Integer, primary_key=True, index=True)
    state = Column(String(100), index=True, nullable=False)
    district = Column(String(100), index=True, nullable=False)
    taluk_block = Column(String(300), nullable=True)
    village = Column(String(150), nullable=True)
    soil_classification = Column(String(255), nullable=True)
    major_soil_group = Column(String(255), nullable=True)
    soil_texture = Column(String(255), nullable=True)
    soil_depth = Column(String(150), nullable=True)
    soil_ph_min = Column(Float, nullable=True)
    soil_ph_max = Column(Float, nullable=True)
    soil_ph_category = Column(String(150), nullable=True)
    organic_carbon_pct = Column(Float, nullable=True)
    organic_carbon_category = Column(String(150), nullable=True)
    electrical_conductivity_ds_m = Column(Float, nullable=True)
    salinity_category = Column(String(150), nullable=True)
    available_nitrogen_kg_ha = Column(Float, nullable=True)
    nitrogen_status = Column(String(150), nullable=True)
    available_phosphorus_kg_ha = Column(Float, nullable=True)
    phosphorus_status = Column(String(150), nullable=True)
    available_potassium_kg_ha = Column(Float, nullable=True)
    potassium_status = Column(String(150), nullable=True)
    secondary_micronutrients = Column(JSON, default=dict)
    drainage_class = Column(String(200), nullable=True)
    water_holding_capacity = Column(String(150), nullable=True)
    erosion_status = Column(String(200), nullable=True)
    land_capability_class = Column(String(150), nullable=True)
    land_suitability = Column(Text, nullable=True)
    scale_or_resolution = Column(String(200), nullable=True)
    observation_period = Column(String(100), nullable=True)
    measurement_type = Column(String(100), default="SOIL_HEALTH_CARD_AGGREGATE")
    source_title = Column(String(255), nullable=True)
    source_url = Column(String(500), nullable=True)


class DistrictBoundaryMapping(Base):
    __tablename__ = "district_boundary_mappings"

    id = Column(Integer, primary_key=True, index=True)
    state_name = Column(String(100), nullable=False)
    canonical_district_name = Column(String(100), unique=True, index=True, nullable=False)
    aliases = Column(JSON, default=list)
    historical_bifurcations = Column(Text, nullable=True)
    agroclimatic_zone = Column(String(150), nullable=True)


class DatasetImportMeta(Base):
    __tablename__ = "dataset_import_meta"

    id = Column(Integer, primary_key=True, index=True)
    dataset_identifier = Column(String(100), unique=True, index=True, nullable=False)
    title = Column(String(255), nullable=False)
    publishing_org = Column(String(255), nullable=False)
    source_url = Column(String(500), nullable=True)
    category = Column(String(100), nullable=False)
    total_records = Column(Integer, default=0)
    coverage_summary = Column(Text, nullable=True)
    reporting_period = Column(String(100), nullable=True)
    license_info = Column(String(150), nullable=True)
    import_status = Column(String(50), default="SUCCESS")
    imported_at = Column(DateTime, default=utc_now)


class GovernmentScheme(Base):
    __tablename__ = "government_schemes"

    id = Column(Integer, primary_key=True, index=True)
    scheme_code = Column(String(50), unique=True, index=True, nullable=False)
    official_name_en = Column(String(255), nullable=False)
    official_name_kn = Column(String(255), nullable=False)
    official_name_hi = Column(String(255), nullable=False)
    administering_authority = Column(String(150), nullable=False)
    description_en = Column(Text, nullable=False)
    description_kn = Column(Text, nullable=False)
    description_hi = Column(Text, nullable=True)
    benefits_summary = Column(Text, nullable=False)
    applicable_region = Column(String(100), default="Karnataka")
    required_documents = Column(JSON, default=list)
    application_procedure = Column(Text, nullable=True)
    official_url = Column(String(500), nullable=True)
    last_verified_date = Column(String(50), default="2026-01-20")
    is_active = Column(Boolean, default=True)

    rules = relationship("SchemeEligibilityRule", back_populates="scheme", cascade="all, delete-orphan")
    assessments = relationship("SchemeEligibilityAssessment", back_populates="scheme")


class SchemeEligibilityRule(Base):
    __tablename__ = "scheme_eligibility_rules"

    id = Column(Integer, primary_key=True, index=True)
    scheme_id = Column(Integer, ForeignKey("government_schemes.id"), nullable=False, index=True)
    rule_code = Column(String(50), nullable=False)
    field_name = Column(String(100), nullable=False)
    operator = Column(String(20), nullable=False)
    expected_value = Column(String(100), nullable=False)
    condition_description_en = Column(String(255), nullable=False)
    condition_description_kn = Column(String(255), nullable=False)
    is_mandatory = Column(Boolean, default=True)

    scheme = relationship("GovernmentScheme", back_populates="rules")


class SchemeEligibilityAssessment(Base):
    __tablename__ = "scheme_eligibility_assessments"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    scheme_id = Column(Integer, ForeignKey("government_schemes.id"), nullable=False, index=True)
    overall_status = Column(String(50), nullable=False)
    evaluation_details = Column(JSON, default=list)
    missing_fields = Column(JSON, default=list)
    evaluated_at = Column(DateTime, default=utc_now)

    user = relationship("User", back_populates="assessments")
    scheme = relationship("GovernmentScheme", back_populates="assessments")


class MarketObservation(Base):
    __tablename__ = "market_observations"

    id = Column(Integer, primary_key=True, index=True)
    commodity_name = Column(String(100), index=True, nullable=False)
    commodity_name_kn = Column(String(100), nullable=True)
    variety = Column(String(100), default="Common")
    market_center = Column(String(150), index=True, nullable=False)
    district = Column(String(100), index=True, nullable=False)
    state = Column(String(100), default="Karnataka")
    min_price = Column(Float, nullable=False)
    max_price = Column(Float, nullable=False)
    modal_price = Column(Float, nullable=False)
    price_unit = Column(String(30), default="Rs/Quintal")
    observation_date = Column(String(50), nullable=False)
    source = Column(String(100), default="AGMARKNET Official Portal")
    retrieved_at = Column(DateTime, default=utc_now)


class NearbyService(Base):
    __tablename__ = "nearby_services"

    id = Column(Integer, primary_key=True, index=True)
    service_type = Column(String(100), nullable=False)
    name = Column(String(200), nullable=False)
    district = Column(String(100), index=True, nullable=False)
    state = Column(String(100), default="Karnataka")
    address = Column(String(300), nullable=False)
    pin_code = Column(String(20), nullable=True)
    phone = Column(String(50), nullable=True)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    verified = Column(Boolean, default=True)


class UploadedDocument(Base):
    __tablename__ = "uploaded_documents"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    file_name = Column(String(255), nullable=False)
    file_type = Column(String(50), nullable=False)
    file_path = Column(String(500), nullable=False)
    document_category = Column(String(50), default="Soil Health Card")
    ocr_status = Column(String(50), default="SUCCESS")
    extracted_text = Column(Text, nullable=True)
    structured_data = Column(JSON, default=dict)
    plain_explanation = Column(Text, nullable=True)
    created_at = Column(DateTime, default=utc_now)

    user = relationship("User", back_populates="documents")


class Conversation(Base):
    __tablename__ = "conversations"

    id = Column(String(64), primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    title = Column(String(200), default="New Farming Query")
    language = Column(String(10), default="kn")
    created_at = Column(DateTime, default=utc_now)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)

    user = relationship("User", back_populates="conversations")
    messages = relationship("ConversationMessage", back_populates="conversation", cascade="all, delete-orphan")


class ConversationMessage(Base):
    __tablename__ = "conversation_messages"

    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(String(64), ForeignKey("conversations.id"), nullable=False, index=True)
    sender = Column(String(20), nullable=False)
    content = Column(Text, nullable=False)
    language = Column(String(10), default="kn")
    citations = Column(JSON, default=list)
    follow_up_questions = Column(JSON, default=list)
    warnings = Column(JSON, default=list)
    provider = Column(String(50), default="groq")
    created_at = Column(DateTime, default=utc_now)

    conversation = relationship("Conversation", back_populates="messages")


class ProduceLot(Base):
    __tablename__ = "produce_lots"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    lot_code = Column(String(40), unique=True, index=True, nullable=False)
    share_token = Column(String(80), unique=True, index=True, nullable=False)
    is_public = Column(Boolean, default=True, nullable=False)

    # Core lot identity & approximate origin (never expose exact GPS/village publicly)
    commodity = Column(String(100), index=True, nullable=False)
    variety = Column(String(150), nullable=False)
    harvest_date = Column(String(20), nullable=False)
    quantity_value = Column(Float, nullable=True)
    quantity_unit = Column(String(40), default="Quintals", nullable=False)
    approximate_origin_state = Column(String(100), default="Karnataka", nullable=False)
    approximate_origin_district = Column(String(100), nullable=False)

    # Traceable published standard reference
    standard_code = Column(String(120), nullable=False)
    standard_title = Column(String(255), nullable=False)
    standard_version = Column(String(120), nullable=False)
    standard_source_url = Column(String(500), nullable=False)

    # Structured criteria observations & deterministic standard evaluation
    quality_observations = Column(JSON, default=dict, nullable=False)
    criteria_evaluation = Column(JSON, default=list, nullable=False)
    indicative_grade = Column(String(100), nullable=False)

    # Strict provenance & verification separation
    evidence_status = Column(String(40), default="SELF_REPORTED", nullable=False)
    evidence_notes = Column(Text, nullable=True)
    supporting_document_id = Column(Integer, ForeignKey("uploaded_documents.id"), nullable=True)

    # Populated ONLY by an explicit, defined independent verification process
    verified_by_name = Column(String(150), nullable=True)
    verified_by_role = Column(String(120), nullable=True)
    verification_reference = Column(String(120), nullable=True)
    verified_at = Column(DateTime, nullable=True)

    # Context-only AGMARKNET snapshot (never proof of lot quality)
    market_context_snapshot = Column(JSON, default=dict, nullable=True)

    created_at = Column(DateTime, default=utc_now)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)

    user = relationship("User", back_populates="produce_lots")
    supporting_document = relationship("UploadedDocument")
