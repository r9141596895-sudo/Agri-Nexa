import {
  FarmerProfile,
  ProfitabilityResponse,
  CostBreakdown,
  CropPlan,
  WeatherData,
  NasaPowerWeatherData,
  CommodityQualityStandard,
  ProduceLotPrivate,
  PublicProduceLot,
} from '../types';
import { cacheData, getCachedData } from '../offline/indexedDB';

const API_ORIGIN = (
  import.meta.env.VITE_BACKEND_URL ||
  import.meta.env.VITE_API_BASE_URL ||
  ''
)
  .trim()
  .replace(/\/+$/, '');

const BASE_URL = API_ORIGIN
  ? API_ORIGIN.endsWith('/api/v1')
    ? API_ORIGIN
    : `${API_ORIGIN}/api/v1`
  : '/api/v1';

export function getAuthHeaders(): Record<string, string> {
  const token = localStorage.getItem('krishi_mitra_token');
  const headers: Record<string, string> = { 'Content-Type': 'application/json' };
  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }
  return headers;
}

export function getStoredUser() {
  const u = localStorage.getItem('krishi_mitra_user');
  return u ? JSON.parse(u) : null;
}

export function logoutFarmer() {
  localStorage.removeItem('krishi_mitra_token');
  localStorage.removeItem('krishi_mitra_user');
}

export async function farmerLoginOrRegister(data: Record<string, any>) {
  const res = await fetch(`${BASE_URL}/auth/farmer-login`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    if (res.status === 404 && !err.detail) {
      throw new Error(
        'Backend API not reachable (404). Deploy the FastAPI backend and set VITE_BACKEND_URL in Vercel.'
      );
    }
    throw new Error(err.detail || 'Login failed. Please check mobile number or password.');
  }
  const result = await res.json();
  if (result.access_token) {
    localStorage.setItem('krishi_mitra_token', result.access_token);
    localStorage.setItem('krishi_mitra_user', JSON.stringify(result.user));
  }
  return result;
}

export async function checkBackendHealth() {
  try {
    const res = await fetch(`${BASE_URL}/health`);
    return await res.json();
  } catch (err) {
    return { status: 'offline', groq_configured: false };
  }
}

export async function sendChatMessage(
  message: string,
  conversationId?: string,
  language: string = 'kn',
  farmProfileId?: number,
  allowExternalLlm: boolean = false
) {
  const res = await fetch(`${BASE_URL}/chat`, {
    method: 'POST',
    headers: getAuthHeaders(),
    body: JSON.stringify({
      message,
      conversation_id: conversationId || null,
      language,
      farm_profile_id: farmProfileId || null,
      allow_external_llm: allowExternalLlm,
    }),
  });
  if (!res.ok) {
    throw new Error(`Chat request failed: ${res.statusText}`);
  }
  return await res.json();
}

export async function getFarmerProfile(): Promise<FarmerProfile | null> {
  try {
    const res = await fetch(`${BASE_URL}/profile`, {
      headers: getAuthHeaders(),
    });
    if (res.ok) {
      const data = await res.json();
      if (data) {
        await cacheData('farmer_profile', data);
        return data;
      }
    }
  } catch (e) {
    console.warn('Network error fetching profile, reading from offline cache...');
  }
  return await getCachedData('farmer_profile');
}

export async function saveFarmerProfile(profile: Partial<FarmerProfile>): Promise<FarmerProfile> {
  const res = await fetch(`${BASE_URL}/profile`, {
    method: 'POST',
    headers: getAuthHeaders(),
    body: JSON.stringify(profile),
  });
  if (!res.ok) {
    throw new Error('Failed to save profile');
  }
  const data = await res.json();
  await cacheData('farmer_profile', data);
  return data;
}

export async function getCropRecommendations(season?: string, district?: string, language: string = 'kn') {
  try {
    const params = new URLSearchParams();
    if (season) params.append('season', season);
    if (district) params.append('district', district);
    if (language) params.append('language', language);

    const res = await fetch(`${BASE_URL}/crops/recommendations?${params.toString()}`, {
      headers: getAuthHeaders(),
    });
    if (res.ok) {
      const data = await res.json();
      await cacheData(`crop_recommendations_${district || 'default'}_${season || 'Kharif'}`, data);
      return data;
    }
  } catch (e) {
    console.warn('Offline mode: reading crop recommendations from cache...');
  }
  return await getCachedData(`crop_recommendations_${district || 'default'}_${season || 'Kharif'}`);
}

export async function calculateProfitability(payload: {
  crop_name: string;
  farm_area: number;
  area_unit: string;
  expected_yield_per_acre: number;
  yield_unit: string;
  farm_gate_price_per_unit: number;
  costs: CostBreakdown;
}): Promise<ProfitabilityResponse> {
  const res = await fetch(`${BASE_URL}/calculator/profitability`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    throw new Error('Calculation request failed');
  }
  return await res.json();
}

export async function getSchemesAssessment(extraAnswers?: Record<string, any>) {
  try {
    const res = await fetch(`${BASE_URL}/schemes/evaluate`, {
      method: 'POST',
      headers: getAuthHeaders(),
      body: JSON.stringify(extraAnswers || {}),
    });
    if (res.ok) {
      const data = await res.json();
      await cacheData('schemes_assessment', data);
      return data;
    }
  } catch (e) {
    console.warn('Offline mode: reading schemes from cache...');
  }
  return await getCachedData('schemes_assessment');
}

export async function getMarketPrices(commodity?: string, district?: string) {
  try {
    const params = new URLSearchParams();
    if (commodity) params.append('commodity', commodity);
    if (district) params.append('district', district);

    const res = await fetch(`${BASE_URL}/market/prices?${params.toString()}`);
    if (res.ok) {
      const data = await res.json();
      await cacheData('market_prices', data);
      return data;
    }
  } catch (e) {
    console.warn('Offline mode: reading market prices from cache...');
  }
  return (await getCachedData('market_prices')) || [];
}

export async function refreshMarketPrices(state: string = 'Karnataka', commodity?: string) {
  const params = new URLSearchParams({ state });
  if (commodity && commodity.trim()) {
    params.append('commodity', commodity.trim());
  }
  const res = await fetch(`${BASE_URL}/market/refresh?${params.toString()}`, {
    method: 'POST',
    headers: getAuthHeaders(),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || 'Failed to refresh market prices');
  }
  return await res.json();
}

export async function createCropPlan(payload: { crop_id: number; planting_date: string; total_area: number; notes?: string }) {
  const res = await fetch(`${BASE_URL}/calendar/plans`, {
    method: 'POST',
    headers: getAuthHeaders(),
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || 'Failed to create crop plan');
  }
  const data = await res.json();
  try {
    const existing = (await getCachedData('crop_plans')) || [];
    await cacheData('crop_plans', [data, ...existing]);
  } catch {}
  return data;
}

export async function getCropPlans(): Promise<CropPlan[]> {
  try {
    const res = await fetch(`${BASE_URL}/calendar/plans`, {
      headers: getAuthHeaders(),
    });
    if (res.ok) {
      const data = await res.json();
      await cacheData('crop_plans', data);
      return data;
    }
  } catch (e) {
    console.warn('Offline mode: reading crop plans from cache...');
  }
  return (await getCachedData('crop_plans')) || [];
}

export async function updateCropTaskStatus(taskId: number, status: string) {
  const res = await fetch(`${BASE_URL}/calendar/tasks/${taskId}/status?status=${status}`, {
    method: 'PUT',
    headers: getAuthHeaders(),
  });
  if (!res.ok) throw new Error('Failed to update task');
  return await res.json();
}

export async function deleteCropPlan(planId: number) {
  const res = await fetch(`${BASE_URL}/calendar/plans/${planId}`, {
    method: 'DELETE',
    headers: getAuthHeaders(),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || 'Failed to delete crop plan');
  }
  return await res.json();
}

export async function uploadDocument(
  file: File,
  documentCategory: string,
  language: string,
  allowExternalLlm: boolean = false
) {
  const formData = new FormData();
  formData.append('file', file);
  formData.append('document_category', documentCategory);
  formData.append('language', language);
  formData.append('allow_external_llm', String(allowExternalLlm));

  const token = localStorage.getItem('krishi_mitra_token');
  const headers: Record<string, string> = {};
  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }

  const res = await fetch(`${BASE_URL}/documents/upload`, {
    method: 'POST',
    headers,
    body: formData,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || 'Document upload failed');
  }
  return await res.json();
}

export async function getDocuments() {
  const res = await fetch(`${BASE_URL}/documents`, {
    headers: getAuthHeaders(),
  });
  if (!res.ok) return [];
  return await res.json();
}

export async function deleteDocument(docId: number) {
  const res = await fetch(`${BASE_URL}/documents/${docId}`, {
    method: 'DELETE',
    headers: getAuthHeaders(),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || 'Failed to delete document');
  }
  return await res.json();
}

export async function getNearbyServices(district?: string, serviceType?: string) {
  const params = new URLSearchParams();
  if (district) params.append('district', district);
  if (serviceType) params.append('service_type', serviceType);

  const res = await fetch(`${BASE_URL}/nearby/services?${params.toString()}`);
  if (!res.ok) return [];
  return await res.json();
}

export async function downloadReport(payload: Record<string, any>, format: 'pdf' | 'txt') {
  const res = await fetch(`${BASE_URL}/reports/export`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ ...payload, format }),
  });
  if (!res.ok) throw new Error('Report generation failed');
  const blob = await res.blob();
  const url = window.URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = `farmbridge_ai_report.${format}`;
  document.body.appendChild(a);
  a.click();
  window.URL.revokeObjectURL(url);
  document.body.removeChild(a);
}

function mapWmoCondition(code: number, language: string): string {
  if (code === 0) {
    return language === 'kn' ? 'ಸ್ಪಷ್ಟ ಆಕಾಶ (Clear Sky)' : language === 'hi' ? 'साफ आसमान' : 'Clear Sky';
  }
  if (code === 1 || code === 2) {
    return language === 'kn' ? 'ಭಾಗಶಃ ಮೋಡ (Partly Cloudy)' : language === 'hi' ? 'आंशिक बादल' : 'Partly Cloudy';
  }
  if (code === 3) {
    return language === 'kn' ? 'ಮೋಡ ಕವಿದ ವಾತಾವರಣ (Overcast)' : language === 'hi' ? 'घने बादल' : 'Overcast';
  }
  if ((code >= 51 && code <= 67) || (code >= 80 && code <= 82)) {
    return language === 'kn' ? 'ಮಳೆ ಸಾಧ್ಯತೆ (Rain Showers)' : language === 'hi' ? 'बारिश की संभावना' : 'Rain Showers';
  }
  if (code >= 95) {
    return language === 'kn' ? 'ಗುಡುಗು ಸಹಿತ ಮಳೆ (Thunderstorm)' : language === 'hi' ? 'आंधी-तूफान' : 'Thunderstorm';
  }
  return language === 'kn' ? 'ಸಾಧಾರಣ ಹವಾಮಾನ (Mild Weather)' : language === 'hi' ? 'सामान्य मौसम' : 'Mild Weather';
}

function buildAgrometAdvisory(temp: number, rainProb: number, language: string): string {
  if (rainProb >= 60) {
    if (language === 'kn') {
      return 'ಮುಂದಿನ 24 ಗಂಟೆಗಳಲ್ಲಿ ಮಳೆ ಸಾಧ್ಯತೆ ಹೆಚ್ಚು: ಕೀಟನಾಶಕ ಸಿಂಪಡಣೆ ಮುಂದೂಡಿ ಮತ್ತು ಹೊಲದಲ್ಲಿ ನೀರು ನಿಲ್ಲದಂತೆ ಬಸಿಗಾಲುವೆ ಸ್ವಚ್ಛಗೊಳಿಸಿ.';
    }
    if (language === 'hi') {
      return 'बारिश की अधिक संभावना है: छिड़काव टालें और खेत में जल निकासी की व्यवस्था करें।';
    }
    return 'High rain probability: postpone foliar sprays and clear field drainage channels to prevent waterlogging.';
  }
  if (temp >= 34) {
    if (language === 'kn') {
      return 'ಹೆಚ್ಚಿನ ತಾಪಮಾನ: ಆವಿಯಾಗುವಿಕೆ ತಪ್ಪಿಸಲು ಸಂಜೆ ವೇಳೆ ನೀರಾವರಿ ನೀಡಿ ಮತ್ತು ಮಲ್ಚಿಂಗ್ (ಹೊದಿಕೆ) ಬಳಸಿ.';
    }
    if (language === 'hi') {
      return 'उच्च तापमान: वाष्पीकरण कम करने के लिए शाम के समय सिंचाई करें।';
    }
    return 'High daytime temperature: irrigate during evening hours and use crop residue mulching to conserve soil moisture.';
  }
  if (language === 'kn') {
    return 'ಕೃಷಿ ಚಟುವಟಿಕೆಗಳಿಗೆ ಅನುಕೂಲಕರ ಹವಾಮಾನ: ಅಂತರ-ಬೇಸಾಯ, ಕಳೆ ನಿಯಂತ್ರಣ ಮತ್ತು ಸಮತೋಲಿತ ಪೋಷಕಾಂಶ ನೀಡಿಕೆಗೆ ಉತ್ತಮ ಸಮಯ.';
  }
  if (language === 'hi') {
    return 'कृषि कार्यों के लिए अनुकूल मौसम: निराई-गुड़ाई और संतुलित उर्वरक प्रबंधन के लिए उपयुक्त समय।';
  }
  return 'Favorable weather conditions for field inter-cultivation, weeding, and balanced nutrient application.';
}

async function fetchDirectOpenMeteoWeather(
  latitude: number,
  longitude: number,
  locationName: string,
  language: string
): Promise<WeatherData | null> {
  try {
    const omParams = new URLSearchParams({
      latitude: latitude.toString(),
      longitude: longitude.toString(),
      current: 'temperature_2m,relative_humidity_2m,wind_speed_10m,weather_code,precipitation',
      daily: 'temperature_2m_max,temperature_2m_min,precipitation_probability_max,weather_code',
      forecast_days: '4',
      timezone: 'auto',
    });
    const res = await fetch(`https://api.open-meteo.com/v1/forecast?${omParams.toString()}`);
    if (!res.ok) return null;
    const om = await res.json();
    const current = om?.current;
    const daily = om?.daily;
    if (!current || typeof current.temperature_2m !== 'number') return null;

    const temp = Number(current.temperature_2m);
    const humidity = Number(current.relative_humidity_2m);
    const wind = Number(current.wind_speed_10m);
    const code = Number(current.weather_code);
    const rainValues: Array<number | null> = Array.isArray(daily?.precipitation_probability_max)
      ? daily.precipitation_probability_max
      : [];
    const todayRain = typeof rainValues[0] === 'number' ? rainValues[0] : undefined;
    const dates: string[] = Array.isArray(daily?.time) ? daily.time : [];
    const tmaxs: Array<number | null> = Array.isArray(daily?.temperature_2m_max) ? daily.temperature_2m_max : [];
    const tmins: Array<number | null> = Array.isArray(daily?.temperature_2m_min) ? daily.temperature_2m_min : [];
    const wcodes: Array<number | null> = Array.isArray(daily?.weather_code) ? daily.weather_code : [];

    const forecast = [];
    for (let i = 1; i < Math.min(4, dates.length); i++) {
      const wcode = typeof wcodes[i] === 'number' ? Number(wcodes[i]) : undefined;
      forecast.push({
        date: dates[i],
        temp_max: typeof tmaxs[i] === 'number' ? Number(tmaxs[i]) : null,
        temp_min: typeof tmins[i] === 'number' ? Number(tmins[i]) : null,
        rain_probability: typeof rainValues[i] === 'number' ? Number(rainValues[i]) : null,
        condition: wcode !== undefined ? mapWmoCondition(wcode, language) : 'Unknown',
        weather_code: wcode,
      });
    }

    return {
      available: true,
      location_name: locationName,
      latitude,
      longitude,
      temperature_celsius: temp,
      humidity_pct: humidity,
      condition: mapWmoCondition(code, language),
      weather_code: code,
      wind_speed_kmh: Math.round(wind * 10) / 10,
      precipitation_mm: typeof current.precipitation === 'number' ? current.precipitation : undefined,
      rainfall_probability: todayRain,
      forecast,
      agricultural_advisory:
        todayRain !== undefined ? buildAgrometAdvisory(temp, Math.round(todayRain), language) : undefined,
      source: 'Open-Meteo Forecast API',
      current_source: 'Open-Meteo Current Conditions',
      forecast_source: forecast.length ? 'Open-Meteo Daily Forecast' : null,
      forecast_period_start: forecast[0]?.date ?? null,
      forecast_period_end: forecast[forecast.length - 1]?.date ?? null,
      source_kind: 'forecast',
      is_live: true,
      freshness: 'live',
      observation_time: typeof current.time === 'string' ? current.time : undefined,
      updated_at: new Date().toISOString(),
    };
  } catch {
    return null;
  }
}

export async function getWeatherData(
  district?: string,
  latitude?: number,
  longitude?: number,
  language: string = 'kn'
): Promise<WeatherData> {
  const coordinatesKey =
    typeof latitude === 'number' &&
    typeof longitude === 'number' &&
    Number.isFinite(latitude) &&
    Number.isFinite(longitude)
      ? `${latitude.toFixed(3)}_${longitude.toFixed(3)}`
      : null;
  const locationKey = coordinatesKey
    ? `coords_${coordinatesKey}`
    : `district_${(district || 'default').trim().toLowerCase().replace(/\s+/g, '_')}`;
  const cacheKey = `latest_weather_v2_${locationKey}_${language}`;
  let unavailableMessage: string | undefined;
  let resolvedLat = typeof latitude === 'number' && Number.isFinite(latitude) ? latitude : undefined;
  let resolvedLon = typeof longitude === 'number' && Number.isFinite(longitude) ? longitude : undefined;
  let resolvedLocation = district || 'Farm Location';
  try {
    const params = new URLSearchParams();
    if (district) params.append('district', district);
    if (latitude !== undefined && latitude !== null) params.append('latitude', latitude.toString());
    if (longitude !== undefined && longitude !== null) params.append('longitude', longitude.toString());
    if (language) params.append('language', language);

    const res = await fetch(`${BASE_URL}/weather?${params.toString()}`, {
      headers: getAuthHeaders(),
    });
    if (res.ok) {
      const data = await res.json();
      if (data && data.available) {
        data.is_live = data.is_live === true;
        data.freshness = data.is_live ? 'live' : 'unavailable';
        await cacheData(cacheKey, data);
        return data;
      }
      if (typeof data?.latitude === 'number' && Number.isFinite(data.latitude)) {
        resolvedLat = data.latitude;
      }
      if (typeof data?.longitude === 'number' && Number.isFinite(data.longitude)) {
        resolvedLon = data.longitude;
      }
      if (typeof data?.location_name === 'string' && data.location_name.trim()) {
        resolvedLocation = data.location_name.trim();
      }
      unavailableMessage = data?.message;
    } else {
      unavailableMessage = `Weather request failed (${res.status}).`;
    }
  } catch (e) {
    console.warn('Weather request failed; checking direct/cached fallback.', e);
  }

  if (resolvedLat !== undefined && resolvedLon !== undefined) {
    const directData = await fetchDirectOpenMeteoWeather(
      resolvedLat,
      resolvedLon,
      resolvedLocation,
      language
    );
    if (directData) {
      await cacheData(cacheKey, directData);
      return directData;
    }
  }

  const cached = await getCachedData(cacheKey);
  const cachedAt = cached?.updated_at ? Date.parse(cached.updated_at) : NaN;
  const cacheAgeMs = Date.now() - cachedAt;
  const maxCacheAgeMs = 6 * 60 * 60 * 1000;
  if (
    cached?.available &&
    (cached.source_kind === 'forecast' || cached.source_kind === 'current_observation') &&
    Number.isFinite(cacheAgeMs) &&
    cacheAgeMs >= 0 &&
    cacheAgeMs <= maxCacheAgeMs
  ) {
    return {
      ...cached,
      is_live: false,
      freshness: 'cached',
      message: language === 'kn'
        ? 'ಆಫ್‌ಲೈನ್‌ನಲ್ಲಿ ಉಳಿಸಿದ ಹವಾಮಾನ ವರದಿ. ಇದು ಈಗಿನ ನೇರ ವರದಿ ಅಲ್ಲ.'
        : language === 'hi'
        ? 'सहेजी गई मौसम रिपोर्ट दिखाई जा रही है; यह लाइव रिपोर्ट नहीं है।'
        : 'Showing a recently saved weather report; this is not live data.',
    };
  }

  return {
    available: false,
    location_name: district || 'Farm Location',
    source: 'Live weather unavailable',
    source_kind: 'unavailable',
    is_live: false,
    freshness: 'unavailable',
    message: unavailableMessage || (language === 'kn'
      ? 'ಹೊಸ ಹವಾಮಾನ ಮಾಹಿತಿ ಲಭ್ಯವಿಲ್ಲ. ದಯವಿಟ್ಟು ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ.'
      : language === 'hi'
      ? 'ताज़ा मौसम जानकारी उपलब्ध नहीं है। कृपया फिर से प्रयास करें।'
      : 'Fresh weather information is unavailable. Please try again.'),
    updated_at: new Date().toISOString()
  };
}

export async function getNasaPowerObservations(
  latitude: number,
  longitude: number,
  locationName: string,
  days: number = 7
): Promise<NasaPowerWeatherData> {
  const params = new URLSearchParams({
    latitude: latitude.toString(),
    longitude: longitude.toString(),
    location_name: locationName,
    days: days.toString(),
  });
  const response = await fetch(`${BASE_URL}/weather/nasa-power?${params.toString()}`, {
    headers: getAuthHeaders(),
  });
  if (!response.ok) {
    const error = await response.json().catch(() => ({}));
    throw new Error(error.detail || `NASA POWER request failed (${response.status}).`);
  }
  return response.json();
}

// --- District-Wise Agricultural Data Endpoints ---

export async function getDistrictCropStatistics(
  district: string = 'Mandya',
  season?: string,
  year?: string
) {
  const params = new URLSearchParams();
  if (district) params.append('district', district);
  if (season) params.append('season', season);
  if (year) params.append('year', year);

  const res = await fetch(`${BASE_URL}/agriculture/district-crops?${params.toString()}`);
  if (!res.ok) throw new Error('Failed to load district crop statistics');
  return await res.json();
}

export async function getCropVarieties(
  crop?: string,
  district?: string,
  evidenceCategory?: string
) {
  const params = new URLSearchParams();
  if (crop) params.append('crop', crop);
  if (district) params.append('district', district);
  if (evidenceCategory) params.append('evidence_category', evidenceCategory);

  const res = await fetch(`${BASE_URL}/agriculture/crop-varieties?${params.toString()}`);
  if (!res.ok) throw new Error('Failed to load crop varieties');
  return await res.json();
}

export async function getDistrictSoilProfile(district: string = 'Mandya') {
  const params = new URLSearchParams({ district });
  const res = await fetch(`${BASE_URL}/agriculture/soil-profile?${params.toString()}`);
  if (!res.ok) return null;
  return await res.json();
}

export async function getDatasetCatalog() {
  const res = await fetch(`${BASE_URL}/agriculture/dataset-catalog`);
  if (!res.ok) return [];
  return await res.json();
}

// --- Trained AI/ML Prediction Endpoints ---

export async function predictCropML(payload: {
  nitrogen: number;
  phosphorus: number;
  potassium: number;
  temperature: number;
  humidity: number;
  ph: number;
  rainfall: number;
  top_k?: number;
  language?: string;
}) {
  const res = await fetch(`${BASE_URL}/ml/predict-crop`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || 'ML crop prediction failed');
  }
  return await res.json();
}

export async function predictDiseaseML(payload: {
  symptoms: string;
  crop?: string;
  language?: string;
}) {
  const res = await fetch(`${BASE_URL}/ml/predict-disease`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || 'ML disease diagnosis failed');
  }
  return await res.json();
}

export async function predictYieldML(payload: {
  crop_name: string;
  district: string;
  season: string;
  farm_area_acres: number;
}) {
  const res = await fetch(`${BASE_URL}/ml/predict-yield`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || 'ML yield prediction failed');
  }
  return await res.json();
}

export async function getMLMetrics() {
  const res = await fetch(`${BASE_URL}/ml/metrics`);
  if (!res.ok) throw new Error('Failed to fetch ML evaluation metrics');
  return await res.json();
}

// --- Produce Quality & Trust Endpoints ---

function getCurrentOriginParam(): string {
  if (typeof window !== 'undefined' && window.location?.origin) {
    return `?origin=${encodeURIComponent(window.location.origin)}`;
  }
  return '';
}

export async function getProduceQualityStandards(): Promise<CommodityQualityStandard[]> {
  const res = await fetch(`${BASE_URL}/market/quality-standards`);
  if (!res.ok) throw new Error('Failed to load commodity quality standards');
  return await res.json();
}

export async function getMyProduceLots(): Promise<ProduceLotPrivate[]> {
  const res = await fetch(`${BASE_URL}/market/lots/mine${getCurrentOriginParam()}`, {
    headers: getAuthHeaders(),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || 'Failed to load produce lots');
  }
  return await res.json();
}

export async function createProduceLot(payload: {
  commodity: string;
  variety: string;
  harvest_date: string;
  quantity_value?: number | null;
  quantity_unit?: string;
  approximate_origin_state: string;
  approximate_origin_district: string;
  quality_observations: Record<string, any>;
  evidence_notes?: string;
  supporting_document_id?: number | null;
  is_public?: boolean;
}): Promise<ProduceLotPrivate> {
  const res = await fetch(`${BASE_URL}/market/lots${getCurrentOriginParam()}`, {
    method: 'POST',
    headers: getAuthHeaders(),
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || 'Failed to create produce lot');
  }
  return await res.json();
}

export async function updateProduceLot(
  lotId: number,
  payload: Record<string, any>
): Promise<ProduceLotPrivate> {
  const res = await fetch(`${BASE_URL}/market/lots/${lotId}${getCurrentOriginParam()}`, {
    method: 'PATCH',
    headers: getAuthHeaders(),
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || 'Failed to update produce lot');
  }
  return await res.json();
}

export async function deleteProduceLot(lotId: number): Promise<{ deleted: boolean; id: number; lot_code: string }> {
  const res = await fetch(`${BASE_URL}/market/lots/${lotId}`, {
    method: 'DELETE',
    headers: getAuthHeaders(),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || 'Failed to delete produce lot');
  }
  return await res.json();
}

export async function getPublicProduceLot(shareToken: string): Promise<PublicProduceLot> {
  const res = await fetch(
    `${BASE_URL}/market/lots/public/${encodeURIComponent(shareToken)}${getCurrentOriginParam()}`
  );
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || 'Shared produce lot not found or is private');
  }
  return await res.json();
}
