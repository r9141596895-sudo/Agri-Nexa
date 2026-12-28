export type Language = 'kn' | 'en' | 'hi';

export interface CitationItem {
  title: string;
  publishing_org: string;
  url?: string;
  passage?: string;
  last_verified?: string;
}

export interface ChatMessage {
  id: string;
  sender: 'user' | 'assistant';
  content: string;
  language: Language;
  citations?: CitationItem[];
  follow_up_questions?: string[];
  warnings?: string[];
  provider?: string;
  created_at: string;
}

export interface FarmerProfile {
  id?: number;
  full_name?: string;
  farm_name: string;
  state: string;
  district: string;
  taluk?: string;
  village?: string;
  latitude?: number;
  longitude?: number;
  farm_size: number;
  farm_size_unit: string;
  soil_type?: string;
  soil_ph?: number;
  nitrogen_level?: string;
  phosphorus_level?: string;
  potassium_level?: string;
  organic_carbon?: number;
  irrigation_available: boolean;
  irrigation_type: string;
  water_source: string;
  current_crops: string[];
  previous_crops: string[];
  farming_season: string;
  farming_type: string;
  budget_range: string;
}

export interface WeatherForecastItem {
  date: string;
  temp_max?: number;
  temp_min?: number;
  rain_probability?: number;
  condition: string;
  weather_code?: number;
}

export interface WeatherData {
  available: boolean;
  location_name: string;
  latitude?: number;
  longitude?: number;
  temperature_celsius?: number;
  humidity_pct?: number;
  condition?: string;
  weather_code?: number;
  wind_speed_kmh?: number;
  precipitation_mm?: number;
  rainfall_probability?: number;
  forecast?: WeatherForecastItem[];
  agricultural_advisory?: string;
  source?: string;
  current_source?: string;
  forecast_source?: string | null;
  forecast_period_start?: string | null;
  forecast_period_end?: string | null;
  source_kind?: string;
  is_live?: boolean;
  freshness?: string;
  observation_time?: string;
  updated_at: string;
  message?: string;
}

export interface NasaPowerObservation {
  date: string;
  temperature_mean_c: number;
  temperature_max_c?: number | null;
  temperature_min_c?: number | null;
  precipitation_mm?: number | null;
  humidity_pct?: number | null;
  wind_speed_kmh?: number | null;
}

export interface NasaPowerWeatherData {
  available: boolean;
  location_name: string;
  latitude: number;
  longitude: number;
  source: string;
  source_url?: string;
  community?: string;
  parameters?: string[];
  source_kind: 'near_real_time_daily_observations';
  is_forecast: false;
  observation_start?: string | null;
  observation_end?: string | null;
  observed_through?: string | null;
  data_lag_days?: number | null;
  requested_days: number;
  observations: NasaPowerObservation[];
  wind_unit_conversion?: string;
  note: string;
  updated_at: string;
}

export interface CropSuitabilityItem {
  crop_id: number;
  crop_name: string;
  crop_name_kn: string;
  crop_name_hi: string;
  category: string;
  suitability_score: number;
  is_high_value_alternative: boolean;
  suitability_explanation: string;
  soil_match: string;
  water_requirements: string;
  growing_duration_days: string;
  planting_season: string;
  estimated_cost_per_acre: string;
  estimated_yield_per_acre: string;
  major_risks: string;
  citations: CitationItem[];
}

export interface CostBreakdown {
  seeds: number;
  land_preparation: number;
  fertilizers_and_manure: number;
  crop_protection_and_pesticides: number;
  irrigation_electricity: number;
  labor: number;
  machinery_rent: number;
  harvesting: number;
  packaging_and_bags: number;
  transportation: number;
  storage_and_market_cess: number;
}

export interface ScenarioResult {
  scenario: string;
  yield_amount: number;
  yield_unit: string;
  price_per_unit: number;
  gross_revenue: number;
  total_costs: number;
  net_return: number;
  roi_percentage: number;
}

export interface ProfitabilityResponse {
  crop_name: string;
  farm_area: number;
  area_unit: string;
  total_cost: number;
  cost_per_area_unit: number;
  gross_revenue: number;
  net_return: number;
  break_even_price: number;
  roi_percentage: number;
  break_even_yield: number;
  scenarios: ScenarioResult[];
  cost_breakdown_percentages: Record<string, number>;
  disclaimer: string;
}

export interface ConditionEvaluation {
  rule_code: string;
  description: string;
  field_name: string;
  status: 'SATISFIED' | 'NOT_SATISFIED' | 'UNKNOWN' | 'NOT_APPLICABLE';
  explanation: string;
}

export interface SchemeResult {
  scheme_id: number;
  scheme_code: string;
  scheme_name: string;
  scheme_name_kn: string;
  administering_authority: string;
  overall_status: 'POTENTIALLY_ELIGIBLE' | 'POTENTIALLY_INELIGIBLE' | 'MORE_INFO_REQUIRED';
  status_explanation: string;
  conditions: ConditionEvaluation[];
  required_documents: string[];
  benefits_summary: string;
  application_procedure?: string;
  official_url?: string;
  last_verified_date: string;
}

export interface MarketObservation {
  id: number;
  commodity_name: string;
  commodity_name_kn?: string;
  variety: string;
  market_center: string;
  district: string;
  state: string;
  min_price: number;
  max_price: number;
  modal_price: number;
  price_unit: string;
  observation_date: string;
  source: string;
}

export interface CropTask {
  id: number;
  task_title_en: string;
  task_title_kn: string;
  task_description?: string;
  due_date: string;
  priority: string;
  status: 'PENDING' | 'COMPLETED' | 'SNOOZED';
  rationale?: string;
}

export interface CropPlan {
  id: number;
  crop_name: string;
  planting_date: string;
  total_area: number;
  area_unit: string;
  status: string;
  tasks: CropTask[];
}

export interface UploadedDocument {
  id: number;
  file_name: string;
  document_category: string;
  ocr_status: string;
  extracted_text?: string;
  structured_data: Record<string, any>;
  plain_explanation?: string;
  created_at: string;
}

export interface QualityCriterionOption {
  value: string;
  label_en: string;
  label_kn: string;
  label_hi: string;
}

export interface QualityCriterionDefinition {
  key: string;
  label_en: string;
  label_kn: string;
  label_hi: string;
  input_type: 'number' | 'select' | 'boolean';
  unit?: string | null;
  min_value?: number | null;
  max_value?: number | null;
  options: QualityCriterionOption[];
  required: boolean;
  standard_clause_ref: string;
  guidance_en: string;
  guidance_kn: string;
  guidance_hi: string;
}

export interface CommodityQualityStandard {
  commodity: string;
  commodity_kn: string;
  commodity_hi: string;
  commodity_type: string;
  standard_code: string;
  standard_title: string;
  issuing_body: string;
  publication_date: string;
  last_amended_or_verified: string;
  source_url: string;
  secondary_source_url?: string | null;
  license_info: string;
  notes_en: string;
  notes_kn: string;
  notes_hi: string;
  criteria: QualityCriterionDefinition[];
}

export interface CriterionEvaluationItem {
  key: string;
  label_en: string;
  label_kn: string;
  label_hi: string;
  observed_value: any;
  tier_result: 'PASS_EXTRA' | 'PASS_CLASS_I' | 'PASS_CLASS_II' | 'BELOW_MINIMUM' | 'NOT_PROVIDED';
  standard_clause_ref: string;
  explanation_en: string;
  explanation_kn: string;
  explanation_hi: string;
}

export interface MarketContextSnapshot {
  context_only: boolean;
  disclaimer: string;
  commodity_matched?: string | null;
  district?: string | null;
  market_center?: string | null;
  min_price?: number | null;
  max_price?: number | null;
  modal_price?: number | null;
  price_unit?: string | null;
  observation_date?: string | null;
  source?: string | null;
}

export type EvidenceStatus = 'SELF_REPORTED' | 'DOCUMENT_SUPPORTED' | 'INDEPENDENTLY_VERIFIED';

export interface ProduceLotPrivate {
  id: number;
  lot_code: string;
  share_token: string;
  is_public: boolean;
  commodity: string;
  variety: string;
  harvest_date: string;
  quantity_value?: number | null;
  quantity_unit: string;
  approximate_origin_state: string;
  approximate_origin_district: string;
  standard_code: string;
  standard_title: string;
  standard_version: string;
  standard_source_url: string;
  quality_observations: Record<string, any>;
  criteria_evaluation: CriterionEvaluationItem[];
  indicative_grade: string;
  evidence_status: EvidenceStatus;
  evidence_label: string;
  evidence_notes?: string | null;
  supporting_document_id?: number | null;
  supporting_document_name?: string | null;
  verified_by_name?: string | null;
  verified_by_role?: string | null;
  verification_reference?: string | null;
  verified_at?: string | null;
  market_context_snapshot?: MarketContextSnapshot | null;
  qr_svg?: string | null;
  share_disclaimer: string;
  created_at: string;
  updated_at: string;
}

export interface PublicProduceLot {
  lot_code: string;
  share_token: string;
  commodity: string;
  variety: string;
  harvest_date: string;
  quantity_value?: number | null;
  quantity_unit: string;
  approximate_origin_label: string;
  approximate_origin_district: string;
  approximate_origin_state: string;
  standard_code: string;
  standard_title: string;
  standard_version: string;
  standard_source_url: string;
  standard_license_info: string;
  quality_observations: Record<string, any>;
  criteria_evaluation: CriterionEvaluationItem[];
  indicative_grade: string;
  evidence_status: EvidenceStatus;
  evidence_label: string;
  evidence_notes?: string | null;
  has_supporting_document: boolean;
  supporting_document_category?: string | null;
  verified_by_name?: string | null;
  verified_by_role?: string | null;
  verification_reference?: string | null;
  verified_at?: string | null;
  market_context_snapshot?: MarketContextSnapshot | null;
  qr_svg?: string | null;
  share_disclaimer: string;
  created_at: string;
  updated_at: string;
}
