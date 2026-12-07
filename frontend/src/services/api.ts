import {
  FarmerProfile,
  ProfitabilityResponse,
  CostBreakdown,
  CropPlan,
  WeatherData,
  NasaPowerWeatherData,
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
  a.download = `krishi_mitra_report.${format}`;
  document.body.appendChild(a);
  a.click();
  window.URL.revokeObjectURL(url);
  document.body.removeChild(a);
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
      unavailableMessage = data?.message;
    } else {
      unavailableMessage = `Weather request failed (${res.status}).`;
    }
  } catch (e) {
    console.warn('Weather request failed; checking for a recent saved report.', e);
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
