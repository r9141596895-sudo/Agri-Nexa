import React, { useState, useEffect } from 'react';
import {
  Sprout, Sparkles, CheckCircle, ShieldAlert, ExternalLink,
  Filter, MapPin, Compass, BarChart3, Database, Award,
  Layers, FlaskConical, Globe, BookOpen, AlertCircle, Cpu, Stethoscope, TrendingUp, Loader2
} from 'lucide-react';
import { Language, CropSuitabilityItem } from '../types';
import { translations } from '../i18n/translations';
import { ResearchStage } from './ResearchStage';
import {
  getCropRecommendations, getFarmerProfile,
  getDistrictCropStatistics, getCropVarieties, getDistrictSoilProfile,
  predictCropML, predictDiseaseML, predictYieldML, getMLMetrics
} from '../services/api';
import { KARNATAKA_DISTRICTS, matchKarnatakaDistrict } from '../utils/karnatakaGeo';

interface CropsViewProps {
  language: Language;
  currentUser?: any;
}

type TabType = 'recommendations' | 'ml_lab' | 'district_apy' | 'varieties' | 'soil_profile';

export const CropsView: React.FC<CropsViewProps> = ({ language, currentUser }) => {
  const t = translations[language];
  const [activeTab, setActiveTab] = useState<TabType>('recommendations');
  const [primaryCrops, setPrimaryCrops] = useState<CropSuitabilityItem[]>([]);
  const [altCrops, setAltCrops] = useState<CropSuitabilityItem[]>([]);
  const [disclaimer, setDisclaimer] = useState('');
  const [isLoading, setIsLoading] = useState(true);
  const [selectedSeason, setSelectedSeason] = useState('Kharif');
  const [selectedDistrict, setSelectedDistrict] = useState<string>(
    matchKarnatakaDistrict(currentUser?.district) || currentUser?.district || 'Mandya'
  );

  // Structured Government Datasets State
  const [apyData, setApyData] = useState<any | null>(null);
  const [cultivars, setCultivars] = useState<any[]>([]);
  const [soilProfile, setSoilProfile] = useState<any | null>(null);
  const [isLoadingStructured, setIsLoadingStructured] = useState(false);

  // Trained ML Predictors State
  const [mlN, setMlN] = useState<number>(85);
  const [mlP, setMlP] = useState<number>(42);
  const [mlK, setMlK] = useState<number>(40);
  const [mlTemp, setMlTemp] = useState<number>(25.5);
  const [mlHum, setMlHum] = useState<number>(72.0);
  const [mlPh, setMlPh] = useState<number>(6.6);
  const [mlRain, setMlRain] = useState<number>(165.0);
  const [mlCropResult, setMlCropResult] = useState<any | null>(null);
  const [mlCropLoading, setMlCropLoading] = useState(false);
  const [mlCropError, setMlCropError] = useState<string | null>(null);

  const [diseaseCrop, setDiseaseCrop] = useState<string>('Tomato');
  const [diseaseSymptoms, setDiseaseSymptoms] = useState<string>('Dark brown circular spots with concentric rings on lower leaves');
  const [mlDiseaseResult, setMlDiseaseResult] = useState<any | null>(null);
  const [mlDiseaseLoading, setMlDiseaseLoading] = useState(false);
  const [mlDiseaseError, setMlDiseaseError] = useState<string | null>(null);

  const [yieldCrop, setYieldCrop] = useState<string>('Finger Millet (Ragi)');
  const [yieldArea, setYieldArea] = useState<number>(2.0);
  const [mlYieldResult, setMlYieldResult] = useState<any | null>(null);
  const [mlYieldLoading, setMlYieldLoading] = useState(false);
  const [mlYieldError, setMlYieldError] = useState<string | null>(null);

  const [mlMetrics, setMlMetrics] = useState<any | null>(null);

  useEffect(() => {
    getMLMetrics().then(setMlMetrics).catch((err) => console.warn('ML metrics unavailable:', err));
  }, []);

  const handlePredictCropML = async (e: React.FormEvent) => {
    e.preventDefault();
    setMlCropLoading(true);
    setMlCropError(null);
    try {
      const res = await predictCropML({
        nitrogen: mlN,
        phosphorus: mlP,
        potassium: mlK,
        temperature: mlTemp,
        humidity: mlHum,
        ph: mlPh,
        rainfall: mlRain,
        top_k: 3,
        language,
      });
      setMlCropResult(res);
    } catch (err: any) {
      setMlCropError(err?.message || 'Prediction failed');
    } finally {
      setMlCropLoading(false);
    }
  };

  const handleAutofillSoil = () => {
    if (soilProfile) {
      const phMid = soilProfile.soil_ph_min && soilProfile.soil_ph_max
        ? Number(((soilProfile.soil_ph_min + soilProfile.soil_ph_max) / 2).toFixed(1))
        : 6.5;
      setMlN(Math.min(140, Math.max(10, Math.round((soilProfile.available_nitrogen_kg_ha || 200) / 3))));
      setMlP(Math.min(140, Math.max(10, Math.round((soilProfile.available_phosphorus_kg_ha || 30) * 1.4))));
      setMlK(Math.min(200, Math.max(15, Math.round((soilProfile.available_potassium_kg_ha || 280) / 6))));
      setMlPh(phMid);
    }
  };

  const handlePredictDiseaseML = async (e: React.FormEvent) => {
    e.preventDefault();
    setMlDiseaseLoading(true);
    setMlDiseaseError(null);
    try {
      const res = await predictDiseaseML({
        symptoms: diseaseSymptoms,
        crop: diseaseCrop || undefined,
        language,
      });
      setMlDiseaseResult(res);
    } catch (err: any) {
      setMlDiseaseError(err?.message || 'Disease diagnosis failed');
    } finally {
      setMlDiseaseLoading(false);
    }
  };

  const handlePredictYieldML = async (e: React.FormEvent) => {
    e.preventDefault();
    setMlYieldLoading(true);
    setMlYieldError(null);
    try {
      const res = await predictYieldML({
        crop_name: yieldCrop,
        district: selectedDistrict,
        season: selectedSeason,
        farm_area_acres: yieldArea,
      });
      setMlYieldResult(res);
    } catch (err: any) {
      setMlYieldError(err?.message || 'Yield estimation failed');
    } finally {
      setMlYieldLoading(false);
    }
  };

  // Load district from profile if available
  useEffect(() => {
    if (currentUser?.district) {
      setSelectedDistrict(matchKarnatakaDistrict(currentUser.district) || currentUser.district);
    } else {
      getFarmerProfile().then((p) => {
        if (p?.district) setSelectedDistrict(matchKarnatakaDistrict(p.district) || p.district);
      });
    }
  }, [currentUser]);

  // Fetch Agronomic Recommendations
  const fetchRecommendations = async (season: string, district: string) => {
    setIsLoading(true);
    try {
      const data = await getCropRecommendations(season, district, language);
      if (data) {
        setPrimaryCrops(data.primary_recommendations || []);
        setAltCrops(data.high_value_alternatives || []);
        setDisclaimer(data.disclaimer || '');
      }
    } catch (e) {
      console.error('Error fetching crop recommendations:', e);
    } finally {
      setIsLoading(false);
    }
  };

  // Fetch Official District Datasets
  const fetchStructuredDatasets = async (district: string, season: string) => {
    setIsLoadingStructured(true);
    try {
      const [apyRes, varRes, soilRes] = await Promise.allSettled([
        getDistrictCropStatistics(district, season),
        getCropVarieties(undefined, district),
        getDistrictSoilProfile(district)
      ]);

      if (apyRes.status === 'fulfilled') setApyData(apyRes.value);
      if (varRes.status === 'fulfilled') setCultivars(varRes.value?.varieties || []);
      if (soilRes.status === 'fulfilled') setSoilProfile(soilRes.value);
    } catch (e) {
      console.error('Error fetching structured district datasets:', e);
    } finally {
      setIsLoadingStructured(false);
    }
  };

  useEffect(() => {
    fetchRecommendations(selectedSeason, selectedDistrict);
    fetchStructuredDatasets(selectedDistrict, selectedSeason);
  }, [selectedSeason, selectedDistrict, language]);

  // Evidence badge color helper
  const getEvidenceBadge = (cat: string) => {
    switch (cat) {
      case 'OFFICIAL_RECOMMENDATION':
        return {
          bg: 'bg-emerald-50 text-emerald-800 border-emerald-300',
          label: language === 'kn' ? 'ಅಧಿಕೃತ ಶಿಫಾರಸು (Official)' : 'Official Recommendation'
        };
      case 'OBSERVED_CULTIVATION':
        return {
          bg: 'bg-blue-50 text-blue-800 border-blue-300',
          label: language === 'kn' ? 'ದಾಖಲಾದ ಕೃಷಿ (Observed)' : 'Observed Cultivation'
        };
      case 'RELEASED_REGISTERED':
        return {
          bg: 'bg-purple-50 text-purple-800 border-purple-300',
          label: language === 'kn' ? 'ನೋಂದಾಯಿತ ತಳಿ (Registered)' : 'Released / Registered'
        };
      case 'RESEARCH_EXPERIMENTAL':
        return {
          bg: 'bg-amber-50 text-amber-800 border-amber-300',
          label: language === 'kn' ? 'ಸಂಶೋಧನಾ ತಳಿ (Trial)' : 'Research / Experimental'
        };
      default:
        return {
          bg: 'bg-stone-50 text-stone-700 border-stone-300',
          label: language === 'kn' ? 'ಸಾಮಾನ್ಯ ತಳಿ' : 'General Variety'
        };
    }
  };

  const renderCropCard = (crop: CropSuitabilityItem) => (
    <div
      key={crop.crop_id}
      className={`bg-white rounded-2xl border transition-all duration-200 overflow-hidden shadow-xs hover:shadow-md ${
        crop.is_high_value_alternative
          ? 'border-amber-200 hover:border-amber-400'
          : 'border-krishi-100 hover:border-krishi-300'
      }`}
    >
      <div className={`p-4 sm:p-5 ${crop.is_high_value_alternative ? 'bg-amber-50/50' : 'bg-krishi-50/40'}`}>
        <div className="flex items-start justify-between">
          <div>
            <div className="flex items-center space-x-2">
              <span className="font-bold text-lg text-stone-900">
                {language === 'kn' ? crop.crop_name_kn : crop.crop_name}
              </span>
              {crop.is_high_value_alternative && (
                <span className="bg-amber-100 text-amber-800 text-[11px] font-semibold px-2 py-0.5 rounded-full border border-amber-300">
                  {language === 'kn' ? 'ಅಧಿಕ ಮೌಲ್ಯ (High Value)' : 'High Value Crop'}
                </span>
              )}
            </div>
            <p className="text-xs text-stone-500 mt-0.5">{crop.category}</p>
          </div>

          <div className="text-right">
            <div className="inline-flex items-center space-x-1 px-2.5 py-1 rounded-full text-xs font-bold bg-white shadow-xs border border-krishi-200 text-krishi-700">
              <Sparkles className="w-3.5 h-3.5 text-krishi-600" />
              <span>{crop.suitability_score}% {language === 'kn' ? 'ಹೊಂದಾಣಿಕೆ' : 'Match'}</span>
            </div>
          </div>
        </div>
      </div>

      <div className="p-5 space-y-3 text-xs text-stone-700">
        <div>
          <span className="font-semibold text-stone-900 block mb-0.5">
            {language === 'kn' ? 'ವೈಜ್ಞಾನಿಕ ವಿಶ್ಲೇಷಣೆ (Agronomic Match):' : 'Agronomic Analysis:'}
          </span>
          <p className="text-stone-600 bg-stone-50 p-2.5 rounded-xl leading-relaxed border border-stone-100">
            {crop.suitability_explanation}
          </p>
        </div>

        <div className="grid grid-cols-2 gap-2 pt-1 border-t border-stone-100">
          <div>
            <span className="text-stone-400 block">{t.crops.duration}</span>
            <span className="font-medium text-stone-800">{crop.growing_duration_days}</span>
          </div>
          <div>
            <span className="text-stone-400 block">{language === 'kn' ? 'ನೀರಾವರಿ ಅಗತ್ಯ:' : 'Water Need:'}</span>
            <span className="font-medium text-stone-800">{crop.water_requirements}</span>
          </div>
          <div>
            <span className="text-stone-400 block">{t.crops.cost}</span>
            <span className="font-medium text-stone-800">{crop.estimated_cost_per_acre}</span>
          </div>
          <div>
            <span className="text-stone-400 block">{t.crops.yield}</span>
            <span className="font-medium text-stone-800">{crop.estimated_yield_per_acre}</span>
          </div>
        </div>

        {crop.major_risks && (
          <div className="pt-2 border-t border-stone-100 text-[11px] text-amber-800 bg-amber-50/60 p-2.5 rounded-xl flex items-start space-x-1.5 border border-amber-200/50">
            <ShieldAlert className="w-3.5 h-3.5 text-amber-600 shrink-0 mt-0.5" />
            <div>
              <span className="font-semibold block">{language === 'kn' ? 'ಪ್ರಮುಖ ಅಪಾಯಗಳು / ಎಚ್ಚರಿಕೆ:' : 'Major Risks:'}</span>
              <span>{crop.major_risks}</span>
            </div>
          </div>
        )}
      </div>
    </div>
  );

  return (
    <div className="max-w-6xl mx-auto space-y-6">
      {/* Header, District Selector & Season Filter */}
      <div className="bg-white p-6 rounded-2xl border border-stone-200 shadow-sm flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-stone-900 flex items-center space-x-2">
            <Sprout className="w-6 h-6 text-krishi-600" />
            <span>{t.crops.title}</span>
          </h2>
          <p className="text-sm text-stone-500 mt-1">
            {language === 'kn'
              ? 'ಅಧಿಕೃತ ಸರ್ಕಾರಿ APY ಅಂಕಿಅಂಶಗಳು, ICAR ದೃಢೀಕೃತ ತಳಿಗಳು ಮತ್ತು ಮಣ್ಣಿನ ಫಲವತ್ತತೆ ವರದಿ.'
              : 'Official DES/UPAg APY statistics, verified ICAR cultivars, and ICAR-NBSS&LUP soil profiles.'}
          </p>
        </div>

        {/* Filter Controls: District Dropdown & Season Buttons */}
        <div className="flex flex-wrap items-center gap-2 self-start md:self-auto">
          {/* District Selector */}
          <div className="flex items-center space-x-1.5 bg-krishi-50 border border-krishi-200 rounded-xl px-3 py-1.5 shadow-2xs">
            <MapPin className="w-4 h-4 text-krishi-600 shrink-0" />
            <select
              value={selectedDistrict}
              onChange={(e) => setSelectedDistrict(e.target.value)}
              className="bg-transparent text-xs font-bold text-krishi-900 focus:outline-none cursor-pointer"
            >
              {KARNATAKA_DISTRICTS.map((d) => (
                <option key={d.en} value={d.en}>
                  {d.en} ({d.kn})
                </option>
              ))}
            </select>
          </div>

          {/* Season Filter Buttons */}
          <div className="flex items-center space-x-1 bg-stone-100 p-1 rounded-xl">
            <Filter className="w-3.5 h-3.5 text-stone-400 ml-1.5" />
            {['Kharif', 'Rabi', 'Summer'].map((s) => (
              <button
                key={s}
                onClick={() => setSelectedSeason(s)}
                className={`px-3 py-1 rounded-lg text-xs font-semibold transition ${
                  selectedSeason === s
                    ? 'bg-white text-krishi-800 shadow-xs border border-stone-200'
                    : 'text-stone-600 hover:text-stone-900'
                }`}
              >
                {s === 'Kharif' ? (language === 'kn' ? 'ಮುಂಗಾರು' : 'Kharif') : s === 'Rabi' ? (language === 'kn' ? 'ಹಿಂಗಾರು' : 'Rabi') : (language === 'kn' ? 'ಬೇಸಿಗೆ' : 'Summer')}
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Navigation Tabs */}
      <div className="flex items-center space-x-2 border-b border-stone-200 pb-2 overflow-x-auto text-xs font-bold">
        <button
          onClick={() => setActiveTab('recommendations')}
          className={`flex items-center space-x-2 px-4 py-2.5 rounded-xl transition ${
            activeTab === 'recommendations'
              ? 'bg-krishi-700 text-white shadow-xs'
              : 'bg-white text-stone-600 hover:bg-stone-50 border border-stone-200'
          }`}
        >
          <Compass className="w-4 h-4" />
          <span>{language === 'kn' ? 'ಬೆಳೆ ಶಿಫಾರಸು (Suitability)' : 'Crop Suitability'}</span>
        </button>

        <button
          onClick={() => setActiveTab('ml_lab')}
          className={`flex items-center space-x-2 px-4 py-2.5 rounded-xl transition shrink-0 ${
            activeTab === 'ml_lab'
              ? 'bg-krishi-700 text-white shadow-xs'
              : 'bg-white text-stone-600 hover:bg-stone-50 border border-stone-200'
          }`}
        >
          <Cpu className="w-4 h-4" />
          <span>{language === 'kn' ? 'AI/ML ಮುನ್ಸೂಚನೆ (Predictor)' : 'AI/ML Crop & Disease Lab'}</span>
        </button>

        <button
          onClick={() => setActiveTab('district_apy')}
          className={`flex items-center space-x-2 px-4 py-2.5 rounded-xl transition ${
            activeTab === 'district_apy'
              ? 'bg-krishi-700 text-white shadow-xs'
              : 'bg-white text-stone-600 hover:bg-stone-50 border border-stone-200'
          }`}
        >
          <BarChart3 className="w-4 h-4" />
          <span>{language === 'kn' ? 'ಅಧಿಕೃತ ಬೆಳೆ ಅಂಕಿಅಂಶ (APY)' : 'District APY Statistics'}</span>
        </button>

        <button
          onClick={() => setActiveTab('varieties')}
          className={`flex items-center space-x-2 px-4 py-2.5 rounded-xl transition ${
            activeTab === 'varieties'
              ? 'bg-krishi-700 text-white shadow-xs'
              : 'bg-white text-stone-600 hover:bg-stone-50 border border-stone-200'
          }`}
        >
          <Award className="w-4 h-4" />
          <span>{language === 'kn' ? 'ICAR ದೃಢೀಕೃತ ತಳಿಗಳು' : 'ICAR Cultivars & Varieties'}</span>
        </button>

        <button
          onClick={() => setActiveTab('soil_profile')}
          className={`flex items-center space-x-2 px-4 py-2.5 rounded-xl transition ${
            activeTab === 'soil_profile'
              ? 'bg-krishi-700 text-white shadow-xs'
              : 'bg-white text-stone-600 hover:bg-stone-50 border border-stone-200'
          }`}
        >
          <FlaskConical className="w-4 h-4" />
          <span>{language === 'kn' ? 'ಮಣ್ಣು & ಫಲವತ್ತತೆ ವರದಿ' : 'Soil Health & Fertility'}</span>
        </button>
      </div>

      {/* Active District Banner */}
      <div className="bg-gradient-to-r from-krishi-700 to-krishi-800 text-white p-4 rounded-2xl shadow-xs flex items-center justify-between">
        <div className="flex items-center space-x-3">
          <div className="w-10 h-10 rounded-xl bg-white/20 flex items-center justify-center">
            <Compass className="w-5 h-5 text-white" />
          </div>
          <div>
            <h3 className="font-bold text-sm sm:text-base">
              📍 {selectedDistrict} {language === 'kn' ? 'ಜಿಲ್ಲೆಯ ಕೃಷಿ ವಲಯ' : 'District Agroclimatic Zone'} ({selectedSeason})
            </h3>
            <p className="text-xs text-krishi-100">
              {language === 'kn'
                ? 'ಅಧಿಕೃತ ಭಾರತ ಸರ್ಕಾರದ DES/UPAg, ICAR-IIHR/IIRR ಮತ್ತು NBSS&LUP ದೃಢೀಕೃತ ದಾಖಲೆಗಳು'
                : 'Directly linked to GoI DES/UPAg APY statistics, ICAR cultivar registries, and Soil Health Card datasets'}
            </p>
          </div>
        </div>
      </div>

      {/* TAB 1: AGRONOMIC RECOMMENDATIONS */}
      {activeTab === 'recommendations' && (
        <>
          {isLoading ? (
            <div className="text-center py-12 text-stone-500 text-sm bg-white rounded-2xl border border-stone-200 p-8 shadow-xs">
              <Sprout className="w-8 h-8 text-krishi-600 animate-pulse mx-auto mb-2" />
              <span>
                {language === 'kn'
                  ? `${selectedDistrict} ಜಿಲ್ಲೆಗೆ ಸೂಕ್ತವಾದ ಬೆಳೆಗಳ ವೈಜ್ಞಾನಿಕ ಹೊಂದಾಣಿಕೆ ಪರಿಶೀಲಿಸಲಾಗುತ್ತಿದೆ...`
                  : `Evaluating crop suitability for ${selectedDistrict} district...`}
              </span>
            </div>
          ) : (
            <>
              <div>
                <div className="flex items-center space-x-2 mb-3">
                  <CheckCircle className="w-5 h-5 text-krishi-700" />
                  <h3 className="font-bold text-base text-stone-800">{t.crops.primaryTitle}</h3>
                  <span className="text-xs text-stone-400">({primaryCrops.length})</span>
                </div>
                {primaryCrops.length > 0 ? (
                  <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
                    {primaryCrops.map(renderCropCard)}
                  </div>
                ) : (
                  <p className="text-xs text-stone-500 bg-white p-4 rounded-xl border border-stone-200">
                    {language === 'kn'
                      ? 'ಈ ಋತುವಿನಲ್ಲಿ ಯಾವುದೇ ಪ್ರಮುಖ ಬೆಳೆ ಲಭ್ಯವಿಲ್ಲ.'
                      : 'No primary crops found for this season.'}
                  </p>
                )}
              </div>

              {altCrops.length > 0 && (
                <div className="pt-4">
                  <div className="flex items-center space-x-2 mb-3">
                    <Sparkles className="w-5 h-5 text-amber-600" />
                    <h3 className="font-bold text-base text-stone-800">{t.crops.alternativeTitle}</h3>
                    <span className="text-xs text-stone-400">({altCrops.length})</span>
                  </div>
                  <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
                    {altCrops.map(renderCropCard)}
                  </div>
                </div>
              )}

              {disclaimer && (
                <div className="bg-stone-50 border border-stone-200 p-4 rounded-xl text-xs text-stone-500 leading-relaxed">
                  <strong>{language === 'kn' ? 'ಕೃಷಿ ವಿಜ್ಞಾನಿಗಳ ಶಿಫಾರಸು:' : 'Agronomic Source:'}</strong> {disclaimer}
                </div>
              )}
            </>
          )}
        </>
      )}

      {/* TAB 1B: REAL TRAINED AI/ML PREDICTORS & METRICS */}
      {activeTab === 'ml_lab' && (
        <div className="space-y-6 text-stone-800">
          <ResearchStage language={language} evaluationReady={Boolean(mlMetrics)} />

          {/* 1. Soil & Climate Crop Recommendation Classifier */}
          <div className="bg-white p-6 rounded-2xl border border-stone-200 shadow-xs space-y-4">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b border-stone-100 pb-3">
              <div>
                <h3 className="font-bold text-base text-stone-900 flex items-center space-x-2">
                  <Cpu className="w-5 h-5 text-krishi-700" />
                  <span>
                    {language === 'kn'
                      ? 'ಮಣ್ಣು & ಹವಾಮಾನ ಆಧಾರಿತ ML ಬೆಳೆ ಮುನ್ಸೂಚನೆ (RandomForest)'
                      : 'Trained ML Crop Suitability Predictor (RandomForest Classifier)'}
                  </span>
                </h3>
                <p className="text-xs text-stone-500 mt-0.5">
                  Trained on 2,200 soil-climate records (22 crops) • Test Accuracy:{' '}
                  <strong>
                    {mlMetrics?.crop_recommender?.test_accuracy
                      ? `${(mlMetrics.crop_recommender.test_accuracy * 100).toFixed(2)}%`
                      : 'Loading...'}
                  </strong>
                </p>
              </div>
              {soilProfile && (
                <button
                  type="button"
                  onClick={handleAutofillSoil}
                  className="text-xs bg-krishi-50 hover:bg-krishi-100 text-krishi-800 font-semibold px-3 py-1.5 rounded-xl border border-krishi-200 transition"
                >
                  Auto-Fill from {selectedDistrict} Soil Profile
                </button>
              )}
            </div>

            <form onSubmit={handlePredictCropML} className="space-y-4">
              <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-7 gap-3 text-xs">
                <div>
                  <label className="block text-stone-600 font-semibold mb-1">Nitrogen (N)</label>
                  <input type="number" step="1" min="0" max="300" value={mlN} onChange={(e) => setMlN(Number(e.target.value))} className="w-full px-2.5 py-2 bg-stone-50 border border-stone-200 rounded-lg font-mono" />
                </div>
                <div>
                  <label className="block text-stone-600 font-semibold mb-1">Phosphorus (P)</label>
                  <input type="number" step="1" min="0" max="300" value={mlP} onChange={(e) => setMlP(Number(e.target.value))} className="w-full px-2.5 py-2 bg-stone-50 border border-stone-200 rounded-lg font-mono" />
                </div>
                <div>
                  <label className="block text-stone-600 font-semibold mb-1">Potassium (K)</label>
                  <input type="number" step="1" min="0" max="350" value={mlK} onChange={(e) => setMlK(Number(e.target.value))} className="w-full px-2.5 py-2 bg-stone-50 border border-stone-200 rounded-lg font-mono" />
                </div>
                <div>
                  <label className="block text-stone-600 font-semibold mb-1">Temp (°C)</label>
                  <input type="number" step="0.1" min="-5" max="55" value={mlTemp} onChange={(e) => setMlTemp(Number(e.target.value))} className="w-full px-2.5 py-2 bg-stone-50 border border-stone-200 rounded-lg font-mono" />
                </div>
                <div>
                  <label className="block text-stone-600 font-semibold mb-1">Humidity (%)</label>
                  <input type="number" step="0.5" min="0" max="100" value={mlHum} onChange={(e) => setMlHum(Number(e.target.value))} className="w-full px-2.5 py-2 bg-stone-50 border border-stone-200 rounded-lg font-mono" />
                </div>
                <div>
                  <label className="block text-stone-600 font-semibold mb-1">Soil pH</label>
                  <input type="number" step="0.1" min="0" max="14" value={mlPh} onChange={(e) => setMlPh(Number(e.target.value))} className="w-full px-2.5 py-2 bg-stone-50 border border-stone-200 rounded-lg font-mono" />
                </div>
                <div>
                  <label className="block text-stone-600 font-semibold mb-1">Rainfall (mm)</label>
                  <input type="number" step="1" min="0" max="5000" value={mlRain} onChange={(e) => setMlRain(Number(e.target.value))} className="w-full px-2.5 py-2 bg-stone-50 border border-stone-200 rounded-lg font-mono" />
                </div>
              </div>

              {mlCropError && (
                <div className="bg-rose-50 border border-rose-200 text-rose-800 p-3 rounded-xl text-xs flex items-center space-x-2">
                  <AlertCircle className="w-4 h-4 shrink-0" />
                  <span>{mlCropError}</span>
                </div>
              )}

              <button
                type="submit"
                disabled={mlCropLoading}
                className="bg-krishi-700 hover:bg-krishi-800 disabled:opacity-50 text-white font-bold px-5 py-2.5 rounded-xl text-xs flex items-center space-x-2 transition"
              >
                {mlCropLoading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Sparkles className="w-4 h-4" />}
                <span>{mlCropLoading ? 'Running ML Inference...' : 'Predict Best Crops with ML'}</span>
              </button>
            </form>

            {mlCropResult && (
              <div className="bg-emerald-50/70 border border-emerald-200 rounded-2xl p-4 space-y-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="text-sm font-black text-emerald-900">
                    Top ML Prediction: {mlCropResult.recommended_crop} ({mlCropResult.confidence_pct}% confidence)
                  </span>
                  <span className="text-[11px] bg-white px-2.5 py-1 rounded-full border border-emerald-300 text-emerald-800 font-semibold">
                    Model: {mlCropResult.model_used}
                  </span>
                </div>
                <p className="text-xs text-stone-700 leading-relaxed">{mlCropResult.explanation}</p>
                <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                  {mlCropResult.top_candidates?.map((cand: any, i: number) => (
                    <div key={i} className="bg-white p-3 rounded-xl border border-emerald-100 text-xs space-y-1.5">
                      <div className="flex items-center justify-between font-bold text-stone-900">
                        <span>#{i + 1} {cand.crop}</span>
                        <span className="text-emerald-700">{cand.confidence_pct}%</span>
                      </div>
                      <ul className="list-disc pl-4 text-[11px] text-stone-600 space-y-0.5">
                        {cand.nutrient_gap_advice?.map((adv: string, j: number) => (
                          <li key={j}>{adv}</li>
                        ))}
                      </ul>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>

          {/* 2. Disease Classifier & Yield Estimator Grid */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Disease Symptom Classifier */}
            <div className="bg-white p-6 rounded-2xl border border-stone-200 shadow-xs space-y-4">
              <div className="border-b border-stone-100 pb-3">
                <h3 className="font-bold text-base text-stone-900 flex items-center space-x-2">
                  <Stethoscope className="w-5 h-5 text-rose-600" />
                  <span>ICAR Crop Disease Symptom Classifier</span>
                </h3>
                <p className="text-xs text-stone-500 mt-0.5">
                  Word+Char TF-IDF + LogisticRegression (31 ICAR disease classes)
                </p>
              </div>

              <form onSubmit={handlePredictDiseaseML} className="space-y-3 text-xs">
                <div>
                  <label className="block text-stone-600 font-semibold mb-1">Crop (Optional Hint)</label>
                  <input
                    type="text"
                    value={diseaseCrop}
                    onChange={(e) => setDiseaseCrop(e.target.value)}
                    placeholder="e.g. Tomato, Paddy, Ragi, Pomegranate"
                    className="w-full px-3 py-2 bg-stone-50 border border-stone-200 rounded-lg"
                  />
                </div>
                <div>
                  <label className="block text-stone-600 font-semibold mb-1">Observed Symptoms (English / ಕನ್ನಡ / हिन्दी)</label>
                  <textarea
                    rows={3}
                    value={diseaseSymptoms}
                    onChange={(e) => setDiseaseSymptoms(e.target.value)}
                    placeholder="Describe leaf spots, wilting, curling, lesions..."
                    className="w-full px-3 py-2 bg-stone-50 border border-stone-200 rounded-lg"
                    required
                  />
                </div>
                {mlDiseaseError && (
                  <div className="bg-rose-50 border border-rose-200 text-rose-800 p-2.5 rounded-xl">{mlDiseaseError}</div>
                )}
                <button
                  type="submit"
                  disabled={mlDiseaseLoading}
                  className="bg-rose-700 hover:bg-rose-800 disabled:opacity-50 text-white font-bold px-4 py-2 rounded-xl flex items-center space-x-2 transition"
                >
                  {mlDiseaseLoading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Stethoscope className="w-4 h-4" />}
                  <span>{mlDiseaseLoading ? 'Diagnosing...' : 'Diagnose Disease'}</span>
                </button>
              </form>

              {mlDiseaseResult && (
                <div className="bg-rose-50/60 border border-rose-200 rounded-xl p-4 space-y-2 text-xs">
                  <div className="font-bold text-rose-900">
                    {mlDiseaseResult.predicted_crop} — {mlDiseaseResult.predicted_disease} ({mlDiseaseResult.confidence_pct}%)
                  </div>
                  {mlDiseaseResult.top_matches?.[0]?.cultural_and_biological_control && (
                    <p className="text-stone-700">
                      <strong>Bio/IPM Control:</strong> {mlDiseaseResult.top_matches[0].cultural_and_biological_control}
                    </p>
                  )}
                  {mlDiseaseResult.top_matches?.[0]?.chemical_management && (
                    <p className="text-stone-700">
                      <strong>ICAR Management:</strong> {mlDiseaseResult.top_matches[0].chemical_management}
                    </p>
                  )}
                </div>
              )}
            </div>

            {/* District Yield Estimator */}
            <div className="bg-white p-6 rounded-2xl border border-stone-200 shadow-xs space-y-4">
              <div className="border-b border-stone-100 pb-3">
                <h3 className="font-bold text-base text-stone-900 flex items-center space-x-2">
                  <TrendingUp className="w-5 h-5 text-amber-600" />
                  <span>District Crop Yield Estimator (Regression)</span>
                </h3>
                <p className="text-xs text-stone-500 mt-0.5">
                  Trained on DES/UPAg APY + NBSS&LUP Soil Profiles • Test R²:{' '}
                  <strong>{mlMetrics?.yield_estimator?.test_r2 ?? 'Loading...'}</strong>
                </p>
              </div>

              <form onSubmit={handlePredictYieldML} className="space-y-3 text-xs">
                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="block text-stone-600 font-semibold mb-1">Crop</label>
                    <select
                      value={yieldCrop}
                      onChange={(e) => setYieldCrop(e.target.value)}
                      className="w-full px-3 py-2 bg-stone-50 border border-stone-200 rounded-lg"
                    >
                      <option value="Finger Millet (Ragi)">Finger Millet (Ragi)</option>
                      <option value="Paddy (Rice)">Paddy (Rice)</option>
                      <option value="Sugarcane">Sugarcane</option>
                      <option value="Maize">Maize</option>
                      <option value="Red Gram (Tur)">Red Gram (Tur)</option>
                      <option value="Tomato">Tomato</option>
                      <option value="Soybean">Soybean</option>
                      <option value="Groundnut">Groundnut</option>
                    </select>
                  </div>
                  <div>
                    <label className="block text-stone-600 font-semibold mb-1">Farm Area (Acres)</label>
                    <input
                      type="number"
                      step="0.5"
                      min="0.1"
                      value={yieldArea}
                      onChange={(e) => setYieldArea(Number(e.target.value) || 1)}
                      className="w-full px-3 py-2 bg-stone-50 border border-stone-200 rounded-lg font-mono"
                    />
                  </div>
                </div>
                {mlYieldError && (
                  <div className="bg-rose-50 border border-rose-200 text-rose-800 p-2.5 rounded-xl">{mlYieldError}</div>
                )}
                <button
                  type="submit"
                  disabled={mlYieldLoading}
                  className="bg-amber-600 hover:bg-amber-700 disabled:opacity-50 text-white font-bold px-4 py-2 rounded-xl flex items-center space-x-2 transition"
                >
                  {mlYieldLoading ? <Loader2 className="w-4 h-4 animate-spin" /> : <TrendingUp className="w-4 h-4" />}
                  <span>{mlYieldLoading ? 'Estimating...' : `Estimate Yield for ${selectedDistrict}`}</span>
                </button>
              </form>

              {mlYieldResult && (
                <div className="bg-amber-50/70 border border-amber-200 rounded-xl p-4 space-y-2 text-xs">
                  <div className="grid grid-cols-3 gap-2 text-center">
                    <div className="bg-white p-2 rounded-lg border border-amber-100">
                      <span className="text-[10px] text-stone-400 block">Yield (kg/ha)</span>
                      <span className="font-bold text-stone-900">{mlYieldResult.predicted_yield_kg_per_ha.toLocaleString()}</span>
                    </div>
                    <div className="bg-white p-2 rounded-lg border border-amber-100">
                      <span className="text-[10px] text-stone-400 block">Quintals / Acre</span>
                      <span className="font-bold text-stone-900">{mlYieldResult.predicted_yield_quintals_per_acre}</span>
                    </div>
                    <div className="bg-white p-2 rounded-lg border border-amber-100">
                      <span className="text-[10px] text-stone-400 block">Total ({yieldArea} ac)</span>
                      <span className="font-bold text-emerald-700">{mlYieldResult.estimated_total_quintals} Qnt</span>
                    </div>
                  </div>
                  <p className="text-[11px] text-stone-600">
                    Model: {mlYieldResult.model_used} • Soil pH used: {mlYieldResult.soil_context_used?.soil_ph_mid}
                  </p>
                </div>
              )}
            </div>
          </div>

          {/* 3. Authentic Saved Model Evaluation Metrics */}
          {mlMetrics && (
            <div className="bg-white p-6 rounded-2xl border border-stone-200 shadow-xs space-y-3">
              <h3 className="font-bold text-sm text-stone-900 flex items-center space-x-2">
                <BarChart3 className="w-4 h-4 text-krishi-700" />
                <span>Verified Model Evaluation Report (Held-Out Test Metrics)</span>
              </h3>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs">
                <div className="bg-stone-50 p-3.5 rounded-xl border border-stone-200 space-y-1">
                  <span className="font-bold text-stone-900 block">1. Crop Classifier ({mlMetrics.crop_recommender?.selected_model})</span>
                  <div>Test Accuracy: <strong>{(mlMetrics.crop_recommender?.test_accuracy * 100).toFixed(2)}%</strong></div>
                  <div>Macro F1-Score: <strong>{(mlMetrics.crop_recommender?.test_f1_macro * 100).toFixed(2)}%</strong></div>
                  <div>Precision / Recall: <strong>{(mlMetrics.crop_recommender?.test_precision_macro * 100).toFixed(2)}% / {(mlMetrics.crop_recommender?.test_recall_macro * 100).toFixed(2)}%</strong></div>
                  <div className="text-[11px] text-stone-500">Train: {mlMetrics.crop_recommender?.train_samples} | Test: {mlMetrics.crop_recommender?.test_samples}</div>
                </div>
                <div className="bg-stone-50 p-3.5 rounded-xl border border-stone-200 space-y-1">
                  <span className="font-bold text-stone-900 block">2. Disease Classifier (TF-IDF + LogReg)</span>
                  <div>Holdout Accuracy: <strong>{(mlMetrics.disease_classifier?.test_accuracy * 100).toFixed(2)}%</strong></div>
                  <div>Top-3 Accuracy: <strong>{(mlMetrics.disease_classifier?.test_top3_accuracy * 100).toFixed(2)}%</strong></div>
                  <div>Macro F1-Score: <strong>{(mlMetrics.disease_classifier?.test_f1_macro * 100).toFixed(2)}%</strong></div>
                  <div className="text-[11px] text-stone-500">Classes: {mlMetrics.disease_classifier?.num_disease_classes} | Held-out clauses: {mlMetrics.disease_classifier?.test_clause_samples}</div>
                </div>
                <div className="bg-stone-50 p-3.5 rounded-xl border border-stone-200 space-y-1">
                  <span className="font-bold text-stone-900 block">3. District Yield Regressor ({mlMetrics.yield_estimator?.selected_model})</span>
                  <div>Test R²: <strong>{mlMetrics.yield_estimator?.test_r2}</strong></div>
                  <div>Test MAE: <strong>{mlMetrics.yield_estimator?.test_mae_kg_per_ha} kg/ha</strong></div>
                  <div className="text-[11px] text-stone-500">Train: {mlMetrics.yield_estimator?.train_samples} | Test: {mlMetrics.yield_estimator?.test_samples}</div>
                </div>
              </div>
            </div>
          )}
        </div>
      )}

      {/* TAB 2: DISTRICT APY STATISTICS */}
      {activeTab === 'district_apy' && (
        <div className="space-y-4">
          <div className="bg-white p-5 rounded-2xl border border-stone-200 shadow-xs flex items-center justify-between">
            <div>
              <h3 className="font-bold text-stone-900 text-sm sm:text-base flex items-center space-x-2">
                <BarChart3 className="w-5 h-5 text-krishi-600" />
                <span>
                  {language === 'kn'
                    ? `${selectedDistrict} ಜಿಲ್ಲೆಯ ಬೆಳೆ ವಿಸ್ತೀರ್ಣ, ಉತ್ಪಾದನೆ ಮತ್ತು ಇಳುವರಿ (APY)`
                    : `District-Wise Area, Production & Yield (APY) — ${selectedDistrict}`}
                </span>
              </h3>
              <p className="text-xs text-stone-500 mt-0.5">
                {language === 'kn'
                  ? `ವರದಿ ವರ್ಷ: ${apyData?.reporting_year || '2022-23'} | ಒಟ್ಟು ದಾಖಲಾದ ಬೆಳೆಗಳು: ${apyData?.total_crops_recorded || 0}`
                  : `Reporting Period: ${apyData?.reporting_year || '2022-23'} | Cultivated Crops Documented: ${apyData?.total_crops_recorded || 0}`}
              </p>
            </div>
            <a
              href="https://data.desagri.gov.in/website/crops-apy-report-web"
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center space-x-1 text-xs text-krishi-700 hover:text-krishi-800 font-bold bg-krishi-50 px-3 py-1.5 rounded-xl border border-krishi-200"
            >
              <span>{language === 'kn' ? 'ಅಧಿಕೃತ DES ವರದಿ' : 'DES / UPAg Portal'}</span>
              <ExternalLink className="w-3.5 h-3.5" />
            </a>
          </div>

          {isLoadingStructured ? (
            <div className="text-center py-12 text-stone-500 text-sm bg-white rounded-2xl border border-stone-200 p-8">
              <Database className="w-8 h-8 text-krishi-600 animate-pulse mx-auto mb-2" />
              <span>Loading district crop statistics...</span>
            </div>
          ) : apyData && apyData.major_crops && apyData.major_crops.length > 0 ? (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {apyData.major_crops.map((c: any) => (
                <div
                  key={c.id}
                  className="bg-white p-5 rounded-2xl border border-stone-200 shadow-xs hover:border-krishi-300 transition"
                >
                  <div className="flex items-start justify-between">
                    <div>
                      <span className="font-bold text-stone-900 text-base block">
                        {language === 'kn' ? c.crop_name_kn || c.crop_name : c.crop_name}
                      </span>
                      <span className="text-[11px] font-semibold text-krishi-700 bg-krishi-50 px-2 py-0.5 rounded-md border border-krishi-200 mt-1 inline-block">
                        {c.season} | #{c.rank_in_district || 1} {language === 'kn' ? 'ಸ್ಥಾನ' : 'Rank'}
                      </span>
                    </div>
                    <span className="text-[11px] text-stone-400 font-mono">{c.reporting_year}</span>
                  </div>

                  <div className="mt-4 pt-3 border-t border-stone-100 grid grid-cols-3 gap-2 text-center">
                    <div className="bg-stone-50 p-2 rounded-xl">
                      <span className="text-[10px] text-stone-400 block font-medium">
                        {language === 'kn' ? 'ವಿಸ್ತೀರ್ಣ (ಹೆ)' : 'Area (Ha)'}
                      </span>
                      <span className="text-xs font-bold text-stone-800">
                        {c.cultivated_area_ha ? Number(c.cultivated_area_ha).toLocaleString() : 'N/A'}
                      </span>
                    </div>

                    <div className="bg-stone-50 p-2 rounded-xl">
                      <span className="text-[10px] text-stone-400 block font-medium">
                        {language === 'kn' ? 'ಉತ್ಪಾದನೆ (ಟನ್)' : 'Production (T)'}
                      </span>
                      <span className="text-xs font-bold text-stone-800">
                        {c.production_tonnes ? Number(c.production_tonnes).toLocaleString() : 'N/A'}
                      </span>
                    </div>

                    <div className="bg-stone-50 p-2 rounded-xl">
                      <span className="text-[10px] text-stone-400 block font-medium">
                        {language === 'kn' ? 'ಇಳುವರಿ (ಕೆಜಿ/ಹೆ)' : 'Yield (Kg/Ha)'}
                      </span>
                      <span className="text-xs font-bold text-emerald-700">
                        {c.yield_kg_per_ha ? Number(c.yield_kg_per_ha).toLocaleString() : 'N/A'}
                      </span>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="bg-white p-8 rounded-2xl border border-stone-200 text-center text-xs text-stone-500">
              No APY statistics found for {selectedDistrict} in this season.
            </div>
          )}
        </div>
      )}

      {/* TAB 3: ICAR / SAU VERIFIED CULTIVARS */}
      {activeTab === 'varieties' && (
        <div className="space-y-4">
          <div className="bg-white p-5 rounded-2xl border border-stone-200 shadow-xs flex items-center justify-between">
            <div>
              <h3 className="font-bold text-stone-900 text-sm sm:text-base flex items-center space-x-2">
                <Award className="w-5 h-5 text-amber-600" />
                <span>
                  {language === 'kn'
                    ? `${selectedDistrict} ಪ್ರದೇಶಕ್ಕೆ ICAR ಮತ್ತು ಕೃಷಿ ವಿವಿ ದೃಢೀಕೃತ ತಳಿಗಳು`
                    : `Verified Cultivars & Varieties for ${selectedDistrict} Region`}
                </span>
              </h3>
              <p className="text-xs text-stone-500 mt-0.5">
                {language === 'kn'
                  ? 'ICAR-IIHR, IIRR, IIMR, IIPR, IIOR ಮತ್ತು ಕೃಷಿ ವಿವಿ ಪ್ಯಾಕೇಜ್ ಆಫ್ ಪ್ರಾಕ್ಟೀಸಸ್ ದಾಖಲೆಗಳಿಂದ ಸಂಗ್ರಹಿಸಲಾಗಿದೆ'
                  : 'Documented from ICAR Research Institutes, SAU Package of Practices, and PPVFRA'}
              </p>
            </div>
          </div>

          {isLoadingStructured ? (
            <div className="text-center py-12 text-stone-500 text-sm bg-white rounded-2xl border border-stone-200 p-8">
              <Award className="w-8 h-8 text-amber-600 animate-pulse mx-auto mb-2" />
              <span>Loading verified cultivars...</span>
            </div>
          ) : cultivars && cultivars.length > 0 ? (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {cultivars.map((v: any) => {
                const badge = getEvidenceBadge(v.evidence_category);
                return (
                  <div
                    key={v.id}
                    className="bg-white p-5 rounded-2xl border border-stone-200 shadow-xs space-y-3 hover:border-amber-300 transition"
                  >
                    <div className="flex items-start justify-between">
                      <div>
                        <div className="flex items-center space-x-2">
                          <span className="font-bold text-base text-stone-900">{v.variety_name}</span>
                          <span className="text-xs font-semibold text-stone-500 bg-stone-100 px-2 py-0.5 rounded-md">
                            {v.crop_name}
                          </span>
                        </div>
                        <span className={`inline-block text-[10px] font-bold px-2 py-0.5 rounded-full border mt-1.5 ${badge.bg}`}>
                          {badge.label}
                        </span>
                      </div>
                      {v.release_year && (
                        <span className="text-[11px] font-mono text-stone-400 bg-stone-50 px-2 py-0.5 rounded-md border border-stone-100">
                          Rel. {v.release_year}
                        </span>
                      )}
                    </div>

                    <div className="grid grid-cols-2 gap-2 text-xs bg-stone-50 p-2.5 rounded-xl border border-stone-100">
                      <div>
                        <span className="text-stone-400 block text-[10px] font-medium">Duration:</span>
                        <span className="font-semibold text-stone-800">{v.duration_text || `${v.duration_days_min || 110} days`}</span>
                      </div>
                      <div>
                        <span className="text-stone-400 block text-[10px] font-medium">Yield Potential:</span>
                        <span className="font-semibold text-stone-800">{v.yield_potential_text || 'Standard'}</span>
                      </div>
                    </div>

                    {v.resistance_tolerance && (
                      <div className="text-[11px] text-emerald-800 bg-emerald-50/70 p-2 rounded-xl border border-emerald-200/60 flex items-start space-x-1.5">
                        <CheckCircle className="w-3.5 h-3.5 text-emerald-600 shrink-0 mt-0.5" />
                        <div>
                          <strong className="block text-[10px] uppercase font-bold text-emerald-900">
                            {language === 'kn' ? 'ರೋಗ / ಹವಾಮಾನ ನಿರೋಧಕತೆ:' : 'Resistance Traits:'}
                          </strong>
                          <span>{v.resistance_tolerance}</span>
                        </div>
                      </div>
                    )}

                    <div className="pt-2 border-t border-stone-100 flex items-center justify-between text-[11px] text-stone-500">
                      <span>{v.publishing_org}</span>
                      <a
                        href={v.official_source_url}
                        target="_blank"
                        rel="noreferrer"
                        className="text-krishi-700 hover:underline flex items-center space-x-1 font-semibold"
                      >
                        <span>Official Source</span>
                        <ExternalLink className="w-3 h-3" />
                      </a>
                    </div>
                  </div>
                );
              })}
            </div>
          ) : (
            <div className="bg-white p-8 rounded-2xl border border-stone-200 text-center text-xs text-stone-500">
              No cultivars found for {selectedDistrict}.
            </div>
          )}
        </div>
      )}

      {/* TAB 4: DISTRICT SOIL & FERTILITY PROFILE */}
      {activeTab === 'soil_profile' && (
        <div className="space-y-4">
          <div className="bg-white p-5 rounded-2xl border border-stone-200 shadow-xs flex items-center justify-between">
            <div>
              <h3 className="font-bold text-stone-900 text-sm sm:text-base flex items-center space-x-2">
                <FlaskConical className="w-5 h-5 text-teal-600" />
                <span>
                  {language === 'kn'
                    ? `${selectedDistrict} ಜಿಲ್ಲೆಯ ಮಣ್ಣು ವರ್ಗೀಕರಣ & ಫಲವತ್ತತೆ ವರದಿ`
                    : `District Soil Resource & Health Card Profile — ${selectedDistrict}`}
                </span>
              </h3>
              <p className="text-xs text-stone-500 mt-0.5">
                {language === 'kn'
                  ? 'ICAR-NBSS&LUP ಭೂಮಿ ಜಿಯೋಪೋರ್ಟಲ್ ಮತ್ತು ಮಣ್ಣು ಆರೋಗ್ಯ ಕಾರ್ಡ್ (SHC) ಅಧಿಕೃತ ದಾಖಲೆಗಳು'
                  : 'Source: ICAR-NBSS&LUP BHOOMI Geoportal & Soil Health Card Portal (DAC&FW)'}
              </p>
            </div>
            <a
              href="https://soilhealth.dac.gov.in/"
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center space-x-1 text-xs text-teal-700 hover:text-teal-800 font-bold bg-teal-50 px-3 py-1.5 rounded-xl border border-teal-200"
            >
              <span>{language === 'kn' ? 'ಮಣ್ಣು ಆರೋಗ್ಯ ಪೋರ್ಟಲ್' : 'SHC Portal'}</span>
              <ExternalLink className="w-3.5 h-3.5" />
            </a>
          </div>

          {isLoadingStructured ? (
            <div className="text-center py-12 text-stone-500 text-sm bg-white rounded-2xl border border-stone-200 p-8">
              <FlaskConical className="w-8 h-8 text-teal-600 animate-pulse mx-auto mb-2" />
              <span>Loading district soil resource profile...</span>
            </div>
          ) : soilProfile ? (
            <div className="space-y-4">
              {/* Soil Taxonomy & Classification Card */}
              <div className="bg-white p-5 rounded-2xl border border-stone-200 shadow-xs space-y-3">
                <div className="flex items-center justify-between border-b border-stone-100 pb-2.5">
                  <span className="font-bold text-sm text-stone-900 flex items-center space-x-2">
                    <Layers className="w-4 h-4 text-stone-500" />
                    <span>{language === 'kn' ? 'ಮಣ್ಣಿನ ವರ್ಗೀಕರಣ (Soil Classification)' : 'Soil Taxonomy & Classification'}</span>
                  </span>
                  <span className="text-[10px] font-bold bg-teal-50 text-teal-800 border border-teal-200 px-2.5 py-0.5 rounded-full">
                    {soilProfile.measurement_type}
                  </span>
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4 gap-3 text-xs">
                  <div className="bg-stone-50 p-3 rounded-xl">
                    <span className="text-stone-400 block text-[10px] font-medium">Classification:</span>
                    <span className="font-bold text-stone-800">{soilProfile.soil_classification || 'Alfisols'}</span>
                  </div>
                  <div className="bg-stone-50 p-3 rounded-xl">
                    <span className="text-stone-400 block text-[10px] font-medium">Major Soil Group:</span>
                    <span className="font-bold text-stone-800">{soilProfile.major_soil_group}</span>
                  </div>
                  <div className="bg-stone-50 p-3 rounded-xl">
                    <span className="text-stone-400 block text-[10px] font-medium">Texture:</span>
                    <span className="font-bold text-stone-800">{soilProfile.soil_texture}</span>
                  </div>
                  <div className="bg-stone-50 p-3 rounded-xl">
                    <span className="text-stone-400 block text-[10px] font-medium">Depth:</span>
                    <span className="font-bold text-stone-800">{soilProfile.soil_depth}</span>
                  </div>
                </div>
              </div>

              {/* Fertility & Nutrient Benchmarks Card */}
              <div className="bg-white p-5 rounded-2xl border border-stone-200 shadow-xs space-y-3">
                <span className="font-bold text-sm text-stone-900 flex items-center space-x-2">
                  <FlaskConical className="w-4 h-4 text-emerald-600" />
                  <span>{language === 'kn' ? 'ಪೋಷಕಾಂಶಗಳ ಮಟ್ಟ (Nutrient Benchmarks)' : 'District Soil Fertility Benchmarks (SHC)'}</span>
                </span>

                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-center">
                  <div className="bg-stone-50 p-3 rounded-xl border border-stone-100">
                    <span className="text-[10px] text-stone-400 font-semibold block">Soil pH Range</span>
                    <span className="text-sm font-bold text-stone-800 block mt-0.5">
                      {soilProfile.soil_ph_min} - {soilProfile.soil_ph_max}
                    </span>
                    <span className="text-[10px] text-emerald-700 font-medium block">
                      {soilProfile.soil_ph_category}
                    </span>
                  </div>

                  <div className="bg-stone-50 p-3 rounded-xl border border-stone-100">
                    <span className="text-[10px] text-stone-400 font-semibold block">Organic Carbon (OC)</span>
                    <span className="text-sm font-bold text-stone-800 block mt-0.5">
                      {soilProfile.organic_carbon_pct}%
                    </span>
                    <span className="text-[10px] text-stone-600 font-medium block">
                      {soilProfile.organic_carbon_category}
                    </span>
                  </div>

                  <div className="bg-stone-50 p-3 rounded-xl border border-stone-100">
                    <span className="text-[10px] text-stone-400 font-semibold block">Available Nitrogen (N)</span>
                    <span className="text-sm font-bold text-stone-800 block mt-0.5">
                      {soilProfile.available_nitrogen_kg_ha} kg/ha
                    </span>
                    <span className="text-[10px] text-amber-700 font-medium block">
                      {soilProfile.nitrogen_status}
                    </span>
                  </div>

                  <div className="bg-stone-50 p-3 rounded-xl border border-stone-100">
                    <span className="text-[10px] text-stone-400 font-semibold block">Available Phosphorus (P)</span>
                    <span className="text-sm font-bold text-stone-800 block mt-0.5">
                      {soilProfile.available_phosphorus_kg_ha} kg/ha
                    </span>
                    <span className="text-[10px] text-stone-600 font-medium block">
                      {soilProfile.phosphorus_status}
                    </span>
                  </div>
                </div>

                {soilProfile.secondary_micronutrients && (
                  <div className="pt-2 border-t border-stone-100">
                    <span className="text-[11px] font-bold text-stone-700 block mb-1.5">
                      {language === 'kn' ? 'ಲಘು ಪೋಷಕಾಂಶಗಳ ಸ್ಥಿತಿ (Micronutrients):' : 'Micronutrient Status (Zn, B, Fe, S):'}
                    </span>
                    <div className="flex flex-wrap gap-2 text-xs">
                      {Object.entries(soilProfile.secondary_micronutrients).map(([k, v]) => (
                        <span key={k} className="bg-stone-100 text-stone-800 px-2.5 py-1 rounded-lg text-[11px]">
                          <strong>{k.replace(/_/g, ' ').toUpperCase()}:</strong> {String(v)}
                        </span>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            </div>
          ) : (
            <div className="bg-white p-8 rounded-2xl border border-stone-200 text-center text-xs text-stone-500">
              No soil profile records found for {selectedDistrict}.
            </div>
          )}
        </div>
      )}
    </div>
  );
};
