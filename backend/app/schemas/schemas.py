from pydantic import BaseModel, Field, ConfigDict, field_validator
from typing import List, Optional, Dict, Any
from datetime import datetime


# --- Auth Schemas ---
class UserCreate(BaseModel):
    phone_or_email: str
    password: str
    full_name: Optional[str] = None
    preferred_language: str = "kn"


class UserLogin(BaseModel):
    phone_or_email: str
    password: str


class FarmerRegistration(BaseModel):
    mobile_number: str = Field(..., min_length=5, max_length=100)
    password: str = Field(..., min_length=4, max_length=128)
    full_name: Optional[str] = None
    preferred_language: str = "kn"
    state: str = "Karnataka"
    district: str = "Mandya"
    taluk: Optional[str] = None
    village: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    farm_name: Optional[str] = None
    farm_size: float = 2.0
    farm_size_unit: str = "Acres"
    soil_type: Optional[str] = "Red Sandy Loam"
    soil_ph: Optional[float] = None
    irrigation_available: bool = True
    irrigation_type: str = "Borewell Drip"
    water_source: str = "Borewell"
    current_crops: List[str] = Field(default_factory=list)
    farming_season: str = "Kharif"


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: Dict[str, Any]


class UserResponse(BaseModel):
    id: int
    phone_or_email: str
    full_name: Optional[str]
    preferred_language: str
    created_at: datetime


# --- Farmer Profile Schemas ---
class FarmerProfileBase(BaseModel):
    full_name: Optional[str] = None
    farm_name: str = "My Farm"
    state: str = "Karnataka"
    district: str = "Mandya"
    taluk: Optional[str] = None
    village: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    farm_size: float = 2.0
    farm_size_unit: str = "Acres"
    soil_type: Optional[str] = "Red Sandy Loam"
    soil_ph: Optional[float] = None
    nitrogen_level: Optional[str] = "Medium"
    phosphorus_level: Optional[str] = "Medium"
    potassium_level: Optional[str] = "High"
    organic_carbon: Optional[float] = 0.55
    irrigation_available: bool = True
    irrigation_type: str = "Drip"
    water_source: str = "Borewell"
    current_crops: List[str] = Field(default_factory=list)
    previous_crops: List[str] = Field(default_factory=list)
    farming_season: str = "Kharif"
    farming_type: str = "Conventional"
    budget_range: str = "Medium"


class FarmerProfileCreate(FarmerProfileBase):
    pass


class FarmerProfileUpdate(BaseModel):
    full_name: Optional[str] = None
    farm_name: Optional[str] = None
    state: Optional[str] = None
    district: Optional[str] = None
    taluk: Optional[str] = None
    village: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    farm_size: Optional[float] = None
    farm_size_unit: Optional[str] = None
    soil_type: Optional[str] = None
    soil_ph: Optional[float] = None
    nitrogen_level: Optional[str] = None
    phosphorus_level: Optional[str] = None
    potassium_level: Optional[str] = None
    organic_carbon: Optional[float] = None
    irrigation_available: Optional[bool] = None
    irrigation_type: Optional[str] = None
    water_source: Optional[str] = None
    current_crops: Optional[List[str]] = None
    previous_crops: Optional[List[str]] = None
    farming_season: Optional[str] = None
    farming_type: Optional[str] = None
    budget_range: Optional[str] = None


class FarmerProfileResponse(FarmerProfileBase):
    id: int
    user_id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# --- Chat & RAG Schemas ---
class CitationItem(BaseModel):
    title: str
    publishing_org: str
    url: Optional[str] = None
    passage: Optional[str] = None
    last_verified: Optional[str] = None


class ChatRequest(BaseModel):
    message: str
    conversation_id: Optional[str] = None
    language: Optional[str] = "kn"
    farm_profile_id: Optional[int] = None
    allow_external_llm: bool = False


class ChatResponse(BaseModel):
    conversation_id: str
    answer: str
    language: str
    citations: List[CitationItem] = Field(default_factory=list)
    follow_up_questions: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    provider: str = "groq"


# --- Crop Recommendation Schemas ---
class CropSuitabilityItem(BaseModel):
    crop_id: int
    crop_name: str
    crop_name_kn: str
    crop_name_hi: str
    category: str
    suitability_score: int
    is_high_value_alternative: bool
    suitability_explanation: str
    soil_match: str
    water_requirements: str
    growing_duration_days: str
    planting_season: str
    estimated_cost_per_acre: str
    estimated_yield_per_acre: str
    major_risks: str
    citations: List[CitationItem] = Field(default_factory=list)


class CropRecommendationResponse(BaseModel):
    primary_recommendations: List[CropSuitabilityItem]
    high_value_alternatives: List[CropSuitabilityItem]
    farmer_profile_summary: Dict[str, Any]
    disclaimer: str


# --- ML Prediction Schemas ---
class MLCropPredictRequest(BaseModel):
    nitrogen: float = Field(..., ge=0, le=300, description="Nitrogen (kg/ha)")
    phosphorus: float = Field(..., ge=0, le=300, description="Phosphorus (kg/ha)")
    potassium: float = Field(..., ge=0, le=350, description="Potassium (kg/ha)")
    temperature: float = Field(..., ge=-5, le=55, description="Temperature (°C)")
    humidity: float = Field(..., ge=0, le=100, description="Relative Humidity (%)")
    ph: float = Field(..., ge=0, le=14, description="Soil pH")
    rainfall: float = Field(..., ge=0, le=5000, description="Seasonal Rainfall (mm)")
    top_k: int = Field(default=3, ge=1, le=10)
    language: str = Field(default="en")


class MLCropCandidate(BaseModel):
    crop: str
    probability: float
    confidence_pct: float
    ideal_npk_ph: Optional[Dict[str, Any]] = None
    nutrient_gap_advice: List[str] = Field(default_factory=list)


class MLCropPredictResponse(BaseModel):
    recommended_crop: str
    confidence_pct: float
    top_candidates: List[MLCropCandidate]
    model_used: str
    model_test_accuracy: Optional[float] = None
    explanation: str
    input_summary: Dict[str, float]


class MLDiseasePredictRequest(BaseModel):
    symptoms: str = Field(..., min_length=4, max_length=2000)
    crop: Optional[str] = None
    language: str = Field(default="en")

    @field_validator("symptoms")
    @classmethod
    def symptoms_not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Symptoms description cannot be empty.")
        return v.strip()


class MLDiseaseCandidate(BaseModel):
    crop: str
    disease_name: str
    disease_name_kn: Optional[str] = None
    confidence_pct: float
    category: Optional[str] = None
    causal_organism: Optional[str] = None
    symptoms: Optional[str] = None
    cultural_and_biological_control: Optional[str] = None
    chemical_management: Optional[str] = None
    source_institution: Optional[str] = None
    source_url: Optional[str] = None


class MLDiseasePredictResponse(BaseModel):
    detected_crop_hint: Optional[str] = None
    predicted_disease: str
    predicted_crop: str
    confidence_pct: float
    top_matches: List[MLDiseaseCandidate]
    model_used: str
    model_test_accuracy: Optional[float] = None
    advisory_summary: str


class MLYieldPredictRequest(BaseModel):
    crop_name: str = Field(..., min_length=2, max_length=120)
    district: str = Field(default="Mandya", min_length=2, max_length=100)
    season: str = Field(default="Kharif", min_length=2, max_length=50)
    farm_area_acres: float = Field(default=1.0, gt=0, le=5000)


class MLYieldPredictResponse(BaseModel):
    crop_name: str
    district: str
    season: str
    predicted_yield_kg_per_ha: float
    predicted_yield_quintals_per_acre: float
    estimated_total_quintals: float
    model_used: str
    model_test_r2: Optional[float] = None
    soil_context_used: Dict[str, Any]


# --- Profitability Calculator Schemas ---
class CostBreakdown(BaseModel):
    seeds: float = 0.0
    land_preparation: float = 0.0
    fertilizers_and_manure: float = 0.0
    crop_protection_and_pesticides: float = 0.0
    irrigation_electricity: float = 0.0
    labor: float = 0.0
    machinery_rent: float = 0.0
    harvesting: float = 0.0
    packaging_and_bags: float = 0.0
    transportation: float = 0.0
    storage_and_market_cess: float = 0.0


class ScenarioResult(BaseModel):
    scenario: str
    yield_amount: float
    yield_unit: str
    price_per_unit: float
    gross_revenue: float
    total_costs: float
    net_return: float
    roi_percentage: float


class ProfitabilityInput(BaseModel):
    crop_name: str
    farm_area: float = 1.0
    area_unit: str = "Acres"
    expected_yield_per_acre: float
    yield_unit: str = "Quintals"
    farm_gate_price_per_unit: float
    costs: CostBreakdown


class ProfitabilityResponse(BaseModel):
    crop_name: str
    farm_area: float
    area_unit: str
    total_cost: float
    cost_per_area_unit: float
    gross_revenue: float
    net_return: float
    break_even_price: float
    roi_percentage: float
    break_even_yield: float
    scenarios: List[ScenarioResult]
    cost_breakdown_percentages: Dict[str, float]
    disclaimer: str


# --- Scheme Eligibility Schemas ---
class ConditionEvaluation(BaseModel):
    rule_code: str
    description: str
    field_name: str
    status: str
    explanation: str


class SchemeEligibilityResult(BaseModel):
    scheme_id: int
    scheme_code: str
    scheme_name: str
    scheme_name_kn: str
    administering_authority: str
    overall_status: str
    status_explanation: str
    conditions: List[ConditionEvaluation]
    required_documents: List[str]
    benefits_summary: str
    application_procedure: Optional[str]
    official_url: Optional[str]
    last_verified_date: str


class SchemeAssessmentResponse(BaseModel):
    schemes: List[SchemeEligibilityResult]
    disclaimer: str


# --- Market Schemas ---
class MarketObservationItem(BaseModel):
    id: int
    commodity_name: str
    commodity_name_kn: Optional[str]
    variety: str
    market_center: str
    district: str
    state: str
    min_price: float
    max_price: float
    modal_price: float
    price_unit: str
    observation_date: str
    source: str
    retrieved_at: datetime

    model_config = ConfigDict(from_attributes=True)


# --- Calendar & Task Schemas ---
class CropTaskResponse(BaseModel):
    id: int
    task_title_en: str
    task_title_kn: str
    task_description: Optional[str]
    due_date: datetime
    priority: str
    status: str
    rationale: Optional[str]

    model_config = ConfigDict(from_attributes=True)


class CropPlanCreate(BaseModel):
    crop_id: int
    planting_date: datetime
    total_area: float = 1.0
    area_unit: str = "Acres"
    notes: Optional[str] = None


class CropPlanResponse(BaseModel):
    id: int
    crop_name: str
    planting_date: datetime
    total_area: float
    area_unit: str
    status: str
    tasks: List[CropTaskResponse] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)


# --- Document OCR Schemas ---
class DocumentUploadResponse(BaseModel):
    id: int
    file_name: str
    document_category: str
    ocr_status: str
    extracted_text: Optional[str]
    structured_data: Dict[str, Any]
    plain_explanation: Optional[str]
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
