import React, { useState, useEffect, useRef } from 'react';
import {
  CloudSun,
  Droplets,
  Wind,
  CloudRain,
  RefreshCw,
  MapPin,
  Calendar,
  AlertTriangle,
  ChevronDown,
  ChevronUp,
  Sun,
  Cloud,
  CloudLightning,
  Sparkles,
  Search,
  X,
} from 'lucide-react';
import { Language, NasaPowerWeatherData, WeatherData } from '../types';
import { translations } from '../i18n/translations';
import { getWeatherData, getFarmerProfile, getNasaPowerObservations } from '../services/api';
import {
  KARNATAKA_DISTRICTS,
  INDIAN_STATES_AND_REGIONS,
  findLocationCoordinates,
  matchKarnatakaDistrict,
} from '../utils/karnatakaGeo';

interface WeatherWidgetProps {
  language: Language;
  currentUser?: any;
}

export const WeatherWidget: React.FC<WeatherWidgetProps> = ({ language, currentUser }) => {
  const t = translations[language];
  const [activeDistrict, setActiveDistrict] = useState<string>(
    matchKarnatakaDistrict(currentUser?.district) || currentUser?.district || 'Mandya'
  );
  const [activeLat, setActiveLat] = useState<number | undefined>(currentUser?.latitude);
  const [activeLon, setActiveLon] = useState<number | undefined>(currentUser?.longitude);
  const [weather, setWeather] = useState<WeatherData | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [isExpanded, setIsExpanded] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [nasaWeather, setNasaWeather] = useState<NasaPowerWeatherData | null>(null);
  const [isNasaLoading, setIsNasaLoading] = useState(false);
  const [nasaError, setNasaError] = useState<string | null>(null);
  const nasaRequestVersion = useRef(0);

  // Search input modal/inline state for any Indian city or district
  const [isSearchOpen, setIsSearchOpen] = useState(false);
  const [searchInput, setSearchInput] = useState('');

  // Sync with user profile on login or profile update
  useEffect(() => {
    if (currentUser?.district) {
      const canonical = matchKarnatakaDistrict(currentUser.district) || currentUser.district;
      setActiveDistrict(canonical);
      const coords = findLocationCoordinates(canonical);
      setActiveLat(currentUser.latitude || coords?.lat);
      setActiveLon(currentUser.longitude || coords?.lon);
    } else {
      getFarmerProfile().then((p) => {
        if (p?.district) {
          const canonical = matchKarnatakaDistrict(p.district) || p.district;
          setActiveDistrict(canonical);
          const coords = findLocationCoordinates(canonical);
          setActiveLat(p.latitude || coords?.lat);
          setActiveLon(p.longitude || coords?.lon);
        }
      });
    }
  }, [currentUser]);

  const fetchWeather = async (district: string, lat?: number, lon?: number) => {
    setIsLoading(true);
    setErrorMsg(null);
    try {
      const data = await getWeatherData(district, lat, lon, language);
      if (data && data.available) {
        setWeather(data);
        setErrorMsg(null);
      } else {
        setWeather(data);
        setErrorMsg(
          data?.message ||
          (language === 'kn'
            ? 'ಹವಾಮಾನ ಮಾಹಿತಿ ಲಭ್ಯವಿಲ್ಲ'
            : language === 'hi'
            ? 'मौसम की जानकारी उपलब्ध नहीं है'
            : 'Weather information unavailable')
        );
      }
    } catch (err) {
      console.error('Weather widget fetch error:', err);
      setErrorMsg(
        language === 'kn'
          ? 'ಹವಾಮಾನ ಮಾಹಿತಿ ಪಡೆಯಲು ಸಾಧ್ಯವಾಗುತ್ತಿಲ್ಲ.'
          : language === 'hi'
          ? 'मौसम की जानकारी प्राप्त करने में असमर्थ।'
          : 'Unable to retrieve live weather data.'
      );
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchWeather(activeDistrict, activeLat, activeLon);
  }, [activeDistrict, activeLat, activeLon, language]);

  useEffect(() => {
    nasaRequestVersion.current += 1;
    setNasaWeather(null);
    setNasaError(null);
    setIsNasaLoading(false);
  }, [activeDistrict, activeLat, activeLon]);

  const loadNasaObservations = async () => {
    const mappedCoordinates = findLocationCoordinates(activeDistrict);
    const latitude = activeLat ?? mappedCoordinates?.lat;
    const longitude = activeLon ?? mappedCoordinates?.lon;
    if (latitude === undefined || longitude === undefined) {
      setNasaWeather(null);
      setNasaError(
        language === 'kn'
          ? 'NASA POWER ಡೇಟಾಕ್ಕಾಗಿ ಸ್ಥಳದ ಅಕ್ಷಾಂಶ ಮತ್ತು ರೇಖಾಂಶ ಅಗತ್ಯವಿದೆ.'
          : language === 'hi'
          ? 'NASA POWER डेटा के लिए स्थान के अक्षांश और देशांतर की आवश्यकता है।'
          : 'A mapped location or farm coordinates are required for NASA POWER data.'
      );
      return;
    }

    const requestVersion = ++nasaRequestVersion.current;
    setIsNasaLoading(true);
    setNasaError(null);
    try {
      const data = await getNasaPowerObservations(latitude, longitude, activeDistrict);
      if (requestVersion === nasaRequestVersion.current) setNasaWeather(data);
    } catch (error) {
      if (requestVersion === nasaRequestVersion.current) {
        setNasaWeather(null);
        setNasaError(
          language === 'kn'
            ? 'NASA POWER ಡೇಟಾ ತಾತ್ಕಾಲಿಕವಾಗಿ ಲಭ್ಯವಿಲ್ಲ.'
            : language === 'hi'
            ? 'NASA POWER डेटा अस्थायी रूप से उपलब्ध नहीं है।'
            : error instanceof Error
            ? error.message
            : 'NASA POWER data is temporarily unavailable.'
        );
      }
    } finally {
      if (requestVersion === nasaRequestVersion.current) setIsNasaLoading(false);
    }
  };

  const handleDistrictChange = (dist: string) => {
    if (!dist || !dist.trim()) return;
    const cleanDist = dist.trim();
    setActiveDistrict(cleanDist);

    const coords = findLocationCoordinates(cleanDist);
    if (coords) {
      setActiveLat(coords.lat);
      setActiveLon(coords.lon);
    } else if (currentUser?.district && cleanDist.toLowerCase() === currentUser.district.toLowerCase()) {
      setActiveLat(currentUser.latitude);
      setActiveLon(currentUser.longitude);
    } else {
      setActiveLat(undefined);
      setActiveLon(undefined);
    }
  };

  const handleSearchSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    const query = searchInput.trim();
    if (query) {
      const knownCoordinates = findLocationCoordinates(query);
      if (knownCoordinates) {
        handleDistrictChange(query);
        setIsSearchOpen(false);
        setSearchInput('');
        return;
      }

      setIsLoading(true);
      setErrorMsg(null);
      try {
        const params = new URLSearchParams({ name: query, count: '10', language: 'en', format: 'json' });
        const response = await fetch(`https://geocoding-api.open-meteo.com/v1/search?${params.toString()}`);
        if (!response.ok) {
          throw new Error(
            language === 'kn'
              ? 'ಸ್ಥಳ ಹುಡುಕಾಟ ವಿಫಲವಾಗಿದೆ. ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ.'
              : language === 'hi'
              ? 'स्थान खोज विफल रही। कृपया फिर से प्रयास करें।'
              : 'Location search failed. Please try again.'
          );
        }
        const result = (await response.json()).results?.find(
          (item: { country_code?: string }) => item.country_code === 'IN'
        );
        if (!result) {
          throw new Error(
            language === 'kn'
              ? 'ಭಾರತದ ಸ್ಥಳ ಕಂಡುಬಂದಿಲ್ಲ. ಜಿಲ್ಲೆ ಅಥವಾ ನಗರವನ್ನು ಮತ್ತೊಮ್ಮೆ ಪರಿಶೀಲಿಸಿ.'
              : language === 'hi'
              ? 'भारत में स्थान नहीं मिला। शहर या जिले का नाम जाँचें।'
              : 'No matching Indian location was found. Check the city or district name.'
          );
        }
        const latitude = Number(result.latitude);
        const longitude = Number(result.longitude);
        if (
          !Number.isFinite(latitude) ||
          !Number.isFinite(longitude) ||
          latitude < -90 ||
          latitude > 90 ||
          longitude < -180 ||
          longitude > 180
        ) {
          throw new Error(
            language === 'kn'
              ? 'ಸ್ಥಳ ಸೇವೆಯಿಂದ ಅಮಾನ್ಯ ನಿರ್ದೇಶಾಂಕಗಳು ಬಂದಿವೆ.'
              : language === 'hi'
              ? 'स्थान सेवा ने अमान्य निर्देशांक दिए।'
              : 'The location service returned invalid coordinates.'
          );
        }
        const locationLabel = [result.name, result.admin1].filter(Boolean).join(', ');
        setActiveDistrict(locationLabel);
        setActiveLat(latitude);
        setActiveLon(longitude);
        setIsSearchOpen(false);
        setSearchInput('');
      } catch (error) {
        setErrorMsg(error instanceof Error ? error.message : 'Location search failed.');
      } finally {
        setIsLoading(false);
      }
    }
  };

  const getWeatherIcon = (code?: number) => {
    if (code === undefined) {
      const description = weather?.condition?.toLowerCase() || '';
      if (description.includes('thunder') || description.includes('storm')) {
        return <CloudLightning className="w-6 h-6 text-amber-400" />;
      }
      if (description.includes('rain') || description.includes('drizzle') || description.includes('shower')) {
        return <CloudRain className="w-6 h-6 text-sky-400" />;
      }
      if (description.includes('cloud') || description.includes('mist') || description.includes('fog') || description.includes('haze')) {
        return <Cloud className="w-6 h-6 text-stone-400" />;
      }
      return <Sun className="w-6 h-6 text-[#9ACD32] animate-spin-slow" />;
    }
    if (code === 0 || code === 1) {
      return <Sun className="w-6 h-6 text-[#9ACD32] animate-spin-slow" />;
    }
    if (code === 2 || code === 3) {
      return <CloudSun className="w-6 h-6 text-[#A8D44C]" />;
    }
    if (code >= 51 && code <= 82) {
      return <CloudRain className="w-6 h-6 text-sky-400" />;
    }
    if (code >= 95) {
      return <CloudLightning className="w-6 h-6 text-amber-400" />;
    }
    return <Cloud className="w-6 h-6 text-stone-400" />;
  };

  const formatUpdateTime = (isoString?: string) => {
    if (!isoString) return '';
    try {
      const d = new Date(isoString);
      return d.toLocaleString(language === 'kn' ? 'kn-IN' : language === 'hi' ? 'hi-IN' : 'en-IN', {
        year: 'numeric',
        month: 'short',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit',
      });
    } catch {
      return '';
    }
  };

  const formatObservationDate = (date: string) => {
    try {
      return new Date(`${date}T00:00:00Z`).toLocaleDateString(
        language === 'kn' ? 'kn-IN' : language === 'hi' ? 'hi-IN' : 'en-IN',
        { day: 'numeric', month: 'short' }
      );
    } catch {
      return date;
    }
  };

  // Check if activeDistrict is in predefined options
  const isCustomLocation =
    !KARNATAKA_DISTRICTS.some((d) => d.en.toLowerCase() === activeDistrict.toLowerCase()) &&
    !INDIAN_STATES_AND_REGIONS.some((d) => d.en.toLowerCase() === activeDistrict.toLowerCase());

  // Location selector component used in header & error view
  const renderLocationSelector = (customClass = '') => (
    <div className={`inline-flex items-center space-x-1.5 ${customClass}`}>
      <select
        value={activeDistrict}
        onChange={(e) => handleDistrictChange(e.target.value)}
        className="bg-[#0A0F0D] font-bold text-white text-xs sm:text-sm rounded-lg px-2.5 py-1 border border-[rgba(154,205,50,0.35)] focus:outline-none cursor-pointer hover:border-[#9ACD32] transition"
        title="Select state or district"
      >
        {isCustomLocation && (
          <option value={activeDistrict} className="bg-[#0A0F0D] text-[#9ACD32] font-bold">
            📍 {activeDistrict}
          </option>
        )}
        <optgroup label={language === 'kn' ? 'ಕರ್ನಾಟಕ ಜಿಲ್ಲೆಗಳು' : 'Karnataka Districts'}>
          {KARNATAKA_DISTRICTS.map((d) => (
            <option key={d.en} value={d.en} className="bg-[#0A0F0D] text-white">
              {d.en} ({d.kn})
            </option>
          ))}
        </optgroup>
        <optgroup label={language === 'kn' ? 'ಇತರ ರಾಜ್ಯಗಳು ಮತ್ತು ನಗರಗಳು' : 'Other Indian States & Regions'}>
          {INDIAN_STATES_AND_REGIONS.map((d) => (
            <option key={d.en} value={d.en} className="bg-[#0A0F0D] text-white">
              {d.en} ({d.kn})
            </option>
          ))}
        </optgroup>
      </select>

      {/* Quick Search Button */}
      <button
        type="button"
        onClick={() => setIsSearchOpen(!isSearchOpen)}
        className="p-1 rounded-lg text-stone-400 hover:text-[#9ACD32] hover:bg-white/5 transition"
        title={language === 'kn' ? 'ಇತರ ಸ್ಥಳ ಹುಡುಕಿ' : 'Search any Indian place'}
      >
        <Search className="w-3.5 h-3.5" />
      </button>
    </div>
  );

  // Error / Unavailable State
  if (errorMsg || (weather && !weather.available)) {
    return (
      <div className="bg-[#141A17]/85 backdrop-blur-md border border-[rgba(154,205,50,0.2)] rounded-2xl p-4 shadow-xl text-xs text-[#B0B0B0]">
        <div className="flex items-center justify-between mb-2">
          <div className="flex items-center space-x-2 text-white font-bold flex-wrap gap-y-1">
            <div className="w-7 h-7 rounded-lg bg-[#9ACD32]/10 border border-[#9ACD32]/30 flex items-center justify-center text-[#9ACD32]">
              <CloudSun className="w-4 h-4" />
            </div>
            <span>{t.weather?.title || 'Weather Report'}</span>
            <span className="text-stone-500">•</span>
            {renderLocationSelector()}
          </div>
          <button
            onClick={() => fetchWeather(activeDistrict, activeLat, activeLon)}
            disabled={isLoading}
            className="p-1.5 rounded-lg text-stone-400 hover:text-[#9ACD32] hover:bg-white/5 transition"
            title="Refresh"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${isLoading ? 'animate-spin text-[#9ACD32]' : ''}`} />
          </button>
        </div>

        {/* Search Input Bar if toggled */}
        {isSearchOpen && (
          <form onSubmit={handleSearchSubmit} className="mb-3 flex flex-wrap items-center gap-2">
            <input
              type="text"
              value={searchInput}
              onChange={(e) => setSearchInput(e.target.value)}
              placeholder={language === 'kn' ? 'ಯಾವುದೇ ರಾಜ್ಯ / ಜಿಲ್ಲೆ ನಮೂದಿಸಿ (उदा: Pune, Punjab, Jaipur)...' : 'Enter any Indian district or state...'}
              className="flex-1 bg-[#0A0F0D] border border-[#9ACD32]/40 rounded-xl px-3 py-1.5 text-xs text-white focus:outline-none focus:border-[#9ACD32]"
              autoFocus
            />
            <button
              type="submit"
              className="px-3 py-1.5 rounded-xl bg-[#9ACD32] text-[#0A0F0D] font-bold text-xs hover:bg-[#A8D44C]"
            >
              {language === 'kn' ? 'ಹುಡುಕಿ' : 'Search'}
            </button>
            <button
              type="button"
              onClick={() => setIsSearchOpen(false)}
              className="p-1 text-stone-400 hover:text-white"
            >
              <X className="w-4 h-4" />
            </button>
            <p className="w-full text-[10px] text-stone-500">
              {language === 'kn'
                ? 'ಸ್ಥಳದ ಹೆಸರನ್ನು Open-Meteo Geocoding API ಮೂಲಕ ನಿರ್ದಿಷ್ಟಾಂಕಗಳಿಗೆ ಹೊಂದಿಸಲಾಗುತ್ತದೆ.'
                : language === 'hi'
                ? 'स्थान का नाम निर्देशांक खोजने के लिए Open-Meteo Geocoding API को भेजा जाएगा।'
                : 'Submitting a search sends the place name to Open-Meteo Geocoding to resolve coordinates.'}
            </p>
          </form>
        )}

        <div className="bg-amber-950/40 border border-amber-600/30 rounded-xl p-3 flex items-start space-x-2 text-amber-200">
          <AlertTriangle className="w-4 h-4 text-amber-400 shrink-0 mt-0.5" />
          <div className="flex-1">
            <p className="leading-relaxed">
              {errorMsg || weather?.message || t.weather?.errorMsg || 'Weather data unavailable.'}
            </p>
            <button
              onClick={() => fetchWeather(activeDistrict, activeLat, activeLon)}
              disabled={isLoading}
              className="mt-2 inline-flex items-center space-x-1 text-xs font-bold text-[#9ACD32] hover:underline"
            >
              <RefreshCw className={`w-3 h-3 mr-0.5 ${isLoading ? 'animate-spin' : ''}`} />
              <span>{isLoading ? (language === 'kn' ? 'ಪಡೆಯಲಾಗುತ್ತಿದೆ...' : 'Refreshing...') : (t.weather?.retry || 'Retry')}</span>
            </button>
          </div>
        </div>
      </div>
    );
  }

  // Loading Placeholder
  if (isLoading && !weather) {
    return (
      <div className="bg-[#141A17]/85 backdrop-blur-md border border-[rgba(154,205,50,0.2)] rounded-2xl p-4 shadow-xl flex items-center justify-between text-xs text-[#B0B0B0] animate-pulse">
        <div className="flex items-center space-x-2.5">
          <div className="w-7 h-7 rounded-lg bg-[#9ACD32]/10 border border-[#9ACD32]/30 flex items-center justify-center text-[#9ACD32]">
            <CloudSun className="w-4 h-4" />
          </div>
          <span>{language === 'kn' ? 'ನೈಜ ಹವಾಮಾನ ವಿವರಗಳನ್ನು ಪಡೆಯಲಾಗುತ್ತಿದೆ...' : 'Fetching live agricultural weather...'}</span>
        </div>
        <RefreshCw className="w-3.5 h-3.5 animate-spin text-[#9ACD32]" />
      </div>
    );
  }

  if (!weather) return null;

  return (
    <div className="bg-[#141A17]/80 backdrop-blur-xl border border-[rgba(154,205,50,0.2)] rounded-2xl shadow-xl overflow-hidden transition-all duration-200 text-[#B0B0B0]">
      {/* Search Input Drawer when open */}
      {isSearchOpen && (
        <form onSubmit={handleSearchSubmit} className="p-3 bg-[#0A0F0D] border-b border-[rgba(154,205,50,0.25)] flex flex-wrap items-center gap-2 animate-in fade-in">
          <MapPin className="w-4 h-4 text-[#9ACD32] shrink-0" />
          <input
            type="text"
            value={searchInput}
            onChange={(e) => setSearchInput(e.target.value)}
            placeholder={language === 'kn' ? 'ಯಾವುದೇ ರಾಜ್ಯ ಅಥವಾ ಜಿಲ್ಲೆ ಹೆಸರನ್ನು ನಮೂದಿಸಿ (ಉದಾ: Pune, Punjab, Jaipur)...' : 'Type any Indian district, city or state name (e.g. Pune, Ludhiana, Jaipur)...'}
            className="flex-1 bg-transparent border-none text-xs sm:text-sm text-white focus:outline-none placeholder-stone-500"
            autoFocus
          />
          <button
            type="submit"
            className="px-3 py-1 rounded-lg bg-[#9ACD32] text-[#0A0F0D] font-bold text-xs hover:bg-[#A8D44C]"
          >
            {language === 'kn' ? 'ಹುಡುಕಿ' : 'Find Weather'}
          </button>
          <button
            type="button"
            onClick={() => setIsSearchOpen(false)}
            className="p-1 text-stone-400 hover:text-white"
          >
            <X className="w-4 h-4" />
          </button>
          <p className="w-full text-[10px] text-stone-500">
            {language === 'kn'
              ? 'ಸ್ಥಳದ ಹೆಸರನ್ನು Open-Meteo Geocoding API ಮೂಲಕ ನಿರ್ದಿಷ್ಟಾಂಕಗಳಿಗೆ ಹೊಂದಿಸಲಾಗುತ್ತದೆ.'
              : language === 'hi'
              ? 'स्थान का नाम निर्देशांक खोजने के लिए Open-Meteo Geocoding API को भेजा जाएगा।'
              : 'Submitting a search sends the place name to Open-Meteo Geocoding to resolve coordinates.'}
          </p>
        </form>
      )}

      {/* Compact Main Bar */}
      <div className="p-3.5 sm:p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        {/* Left: Location & Current Temperature */}
        <div className="flex items-center space-x-3.5">
          <div className="w-12 h-12 rounded-xl bg-[#0A0F0D] border border-[rgba(154,205,50,0.25)] flex items-center justify-center shrink-0 shadow-inner">
            {getWeatherIcon(weather.weather_code)}
          </div>
          <div>
            <div className="flex items-center space-x-1.5 flex-wrap gap-y-1">
              <span className="text-[10px] font-bold uppercase tracking-wider text-stone-300 mr-1">
                {language === 'kn' ? 'ಪ್ರಸ್ತುತ ಹವಾಮಾನ ಸ್ಥಿತಿ' : language === 'hi' ? 'वर्तमान मौसम स्थिति' : 'Current conditions'}
              </span>
              <MapPin className="w-3.5 h-3.5 text-[#9ACD32] shrink-0" />
              {/* Enhanced District / State Dropdown Selector */}
              {renderLocationSelector()}
              <span className="text-[10px] text-stone-400">
                ({formatUpdateTime(weather.observation_time || weather.updated_at)})
              </span>
              {weather.source && (
                <span
                  title={weather.current_source || weather.source}
                  className={`text-[10px] px-2 py-0.5 rounded-full border font-semibold ${
                    weather.freshness === 'cached'
                      ? 'bg-amber-500/15 text-amber-200 border-amber-400/35'
                      : 'bg-[#9ACD32]/10 text-[#9ACD32] border-[#9ACD32]/30'
                  }`}
                >
                  {weather.freshness === 'cached'
                    ? language === 'kn' ? 'ಉಳಿಸಿದ ವರದಿ · ನೇರವಲ್ಲ' : language === 'hi' ? 'सहेजी गई · लाइव नहीं' : 'Saved cache · not live'
                    : language === 'kn' ? 'ನೇರ ಸ್ಥಿತಿ' : language === 'hi' ? 'लाइव स्थिति' : 'Live observation'}
                  {' · '}
                  {(weather.current_source || weather.source).includes('OpenWeather')
                    ? 'OpenWeatherMap'
                    : 'Open-Meteo Current'}
                </span>
              )}
            </div>
            <div className="flex items-baseline space-x-2.5 mt-0.5">
              <span className="text-2xl sm:text-3xl font-black text-white tracking-tight">
                {weather.temperature_celsius?.toFixed(1)}°C
              </span>
              <span className="text-xs font-semibold text-[#9ACD32] capitalize">
                {weather.condition}
              </span>
            </div>
          </div>
        </div>

        {/* Center / Right: Key Agricultural Micro-Metrics */}
        <div className="flex items-center space-x-3 sm:space-x-5 text-xs border-t sm:border-t-0 pt-2 sm:pt-0 border-white/5">
          <div className="flex items-center space-x-1.5">
            <div className="w-6 h-6 rounded-lg bg-sky-500/10 border border-sky-500/20 flex items-center justify-center text-sky-400">
              <Droplets className="w-3.5 h-3.5" />
            </div>
            <div>
              <span className="text-[10px] text-stone-400 block leading-tight">{t.weather?.humidity || 'Humidity'}</span>
              <strong className="text-white font-bold">{weather.humidity_pct}%</strong>
            </div>
          </div>

          <div className="flex items-center space-x-1.5">
            <div className="w-6 h-6 rounded-lg bg-blue-500/10 border border-blue-500/20 flex items-center justify-center text-blue-400">
              <CloudRain className="w-3.5 h-3.5" />
            </div>
            <div>
              <span className="text-[10px] text-stone-400 block leading-tight">
                {weather.rainfall_probability != null
                  ? t.weather?.rainProbability || 'Rain Chance'
                  : t.weather?.rainfall || 'Rainfall'}
              </span>
              <strong className="text-white font-bold">
                {weather.rainfall_probability != null
                  ? `${weather.rainfall_probability}%`
                  : weather.precipitation_mm != null
                  ? `${Number(weather.precipitation_mm).toFixed(1)} mm`
                  : '—'}
              </strong>
            </div>
          </div>

          <div className="hidden md:flex items-center space-x-1.5">
            <div className="w-6 h-6 rounded-lg bg-[#9ACD32]/10 border border-[#9ACD32]/20 flex items-center justify-center text-[#9ACD32]">
              <Wind className="w-3.5 h-3.5" />
            </div>
            <div>
              <span className="text-[10px] text-stone-400 block leading-tight">{t.weather?.wind || 'Wind'}</span>
              <strong className="text-white font-bold">{weather.wind_speed_kmh} km/h</strong>
            </div>
          </div>

          {/* Action buttons */}
          <div className="flex items-center space-x-2 ml-auto">
            <button
              onClick={() => fetchWeather(activeDistrict, activeLat, activeLon)}
              disabled={isLoading}
              className="p-2 rounded-xl text-stone-400 hover:text-[#9ACD32] hover:bg-white/5 transition border border-white/5"
              title={t.weather?.refresh || 'Refresh'}
            >
              <RefreshCw className={`w-3.5 h-3.5 ${isLoading ? 'animate-spin text-[#9ACD32]' : ''}`} />
            </button>

            <button
              onClick={() => setIsExpanded(!isExpanded)}
              className="flex items-center space-x-1.5 px-3 py-1.5 rounded-xl text-xs font-semibold bg-white/5 hover:bg-white/10 text-stone-200 border border-white/10 transition"
            >
              <span className="hidden sm:inline">
                {isExpanded
                  ? language === 'kn'
                    ? 'ಮುಚ್ಚಿ'
                    : language === 'hi'
                    ? 'कम'
                    : 'Less'
                  : weather.forecast?.length
                  ? language === 'kn'
                    ? '3 ದಿನಗಳ ಮುನ್ಸೂಚನೆ + NASA ಡೇಟಾ'
                    : language === 'hi'
                    ? '3-दिन का पूर्वानुमान + NASA डेटा'
                    : '3-Day Forecast + NASA Data'
                  : language === 'kn'
                  ? 'NASA ಇತ್ತೀಚಿನ ಡೇಟಾ'
                  : language === 'hi'
                  ? 'NASA हाल का डेटा'
                  : 'NASA Recent Data'}
              </span>
              {isExpanded ? <ChevronUp className="w-3.5 h-3.5 text-[#9ACD32]" /> : <ChevronDown className="w-3.5 h-3.5 text-[#9ACD32]" />}
            </button>
          </div>
        </div>
      </div>

      {weather.freshness === 'cached' && (
        <div className="px-4 pb-3 text-[11px] text-amber-200">
          {weather.message}
        </div>
      )}

      {/* Expandable Section: 3-Day Upcoming Forecast & Advisory */}
      {isExpanded && (
        <div className="bg-[#0A0F0D]/80 border-t border-[rgba(154,205,50,0.15)] p-4 space-y-3 animate-in fade-in duration-150">
          {/* Advisory banner if available */}
          {weather.agricultural_advisory && (
            <div className="bg-[#9ACD32]/10 border border-[#9ACD32]/25 rounded-xl px-4 py-2.5 text-xs text-[#9ACD32] flex items-start space-x-2.5">
              <Sparkles className="w-4 h-4 shrink-0 text-[#9ACD32] mt-0.5" />
              <div>
                <strong className="text-white mr-1.5">{t.weather?.advisory || 'Agro-Advisory'}:</strong>
                <span className="leading-relaxed">{weather.agricultural_advisory}</span>
              </div>
            </div>
          )}

          {/* 3-Day Forecast Cards */}
          {weather.forecast && weather.forecast.length > 0 ? (
            <section>
              <div className="flex flex-wrap items-center justify-between gap-2 mb-2">
                <div className="text-[11px] font-bold text-stone-200 uppercase tracking-wider flex items-center space-x-1.5">
                  <Calendar className="w-3.5 h-3.5 text-[#9ACD32]" />
                  <span>
                    {language === 'kn' ? '3 ದಿನಗಳ ಮುನ್ಸೂಚನೆ' : language === 'hi' ? '3-दिन का पूर्वानुमान' : '3-day forecast'}
                  </span>
                </div>
                <div className="flex flex-wrap items-center gap-2 text-[10px] text-stone-400">
                  <span>
                    {weather.forecast_source || 'Open-Meteo Daily Forecast'}
                    {' · '}
                    {formatObservationDate(weather.forecast_period_start || weather.forecast[0].date)}
                    {' – '}
                    {formatObservationDate(weather.forecast_period_end || weather.forecast[weather.forecast.length - 1].date)}
                  </span>
                  <span
                    className={`px-2 py-0.5 rounded-full border font-semibold ${
                      weather.freshness === 'cached'
                        ? 'bg-amber-500/15 text-amber-200 border-amber-400/35'
                        : 'bg-white/5 text-stone-300 border-white/10'
                    }`}
                  >
                    {weather.freshness === 'cached'
                      ? language === 'kn' ? 'ಉಳಿಸಿದ ಮುನ್ಸೂಚನೆ · ನೇರವಲ್ಲ' : language === 'hi' ? 'सहेजा गया पूर्वानुमान · लाइव नहीं' : 'Cached forecast · not live'
                      : `${language === 'kn' ? 'ನವೀಕರಣ' : language === 'hi' ? 'अपडेट' : 'Updated'} ${formatUpdateTime(weather.updated_at)}`}
                  </span>
                </div>
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                {weather.forecast.map((day, idx) => (
                  <div
                    key={idx}
                    className="bg-[#141A17]/90 border border-white/10 hover:border-[#9ACD32]/40 rounded-xl p-3 shadow-md flex flex-col justify-between transition"
                  >
                    <div className="flex items-center justify-between mb-1.5">
                      <span className="text-xs font-bold text-white">
                        {new Date(`${day.date}T00:00:00Z`).toLocaleDateString(
                          language === 'kn' ? 'kn-IN' : language === 'hi' ? 'hi-IN' : 'en-IN',
                          {
                            weekday: 'short',
                            month: 'short',
                            day: 'numeric',
                          }
                        )}
                      </span>
                      {getWeatherIcon(day.weather_code)}
                    </div>
                    <div className="text-xs text-[#B0B0B0] line-clamp-1 mb-2 font-medium">
                      {day.condition}
                    </div>
                    <div className="flex items-center justify-between text-xs text-stone-400 pt-2 border-t border-white/5">
                      <span className="text-white font-medium">
                        🌡️ {day.temp_min?.toFixed(0)}° / {day.temp_max?.toFixed(0)}°C
                      </span>
                      <span className="font-bold text-sky-400">
                        🌧️ {day.rain_probability == null ? '—' : `${day.rain_probability}%`}
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            </section>
          ) : (
            <section className="rounded-xl border border-white/10 bg-[#141A17]/60 px-3 py-2 text-[11px] text-stone-400">
              <strong className="text-stone-200 mr-1.5">
                {language === 'kn' ? '3 ದಿನಗಳ ಮುನ್ಸೂಚನೆ:' : language === 'hi' ? '3-दिन का पूर्वानुमान:' : '3-day forecast:'}
              </strong>
              {language === 'kn'
                ? 'ಪ್ರಸ್ತುತ ಬ್ಯಾಕಪ್ ಹವಾಮಾನ ಪೂರೈಕೆದಾರರಿಂದ 3 ದಿನಗಳ ಮುನ್ಸೂಚನೆ ಲಭ್ಯವಿಲ್ಲ.'
                : language === 'hi'
                ? 'वर्तमान फ़ॉलबैक प्रदाता से 3-दिन का पूर्वानुमान उपलब्ध नहीं है।'
                : '3-day forecast is unavailable from the current conditions fallback provider.'}
            </section>
          )}

          <section className="rounded-xl border border-sky-500/20 bg-sky-950/20 p-3 space-y-2.5">
            <div className="flex flex-wrap items-start justify-between gap-2">
              <div>
                <h3 className="text-xs font-bold text-white">
                  {language === 'kn'
                    ? 'NASA POWER ದೈನಂದಿನ ಅವಲೋಕನಗಳು'
                    : language === 'hi'
                    ? 'NASA POWER दैनिक अवलोकन'
                    : 'NASA POWER daily observations'}
                </h3>
                <p className="mt-1 text-[10px] text-stone-300">
                  {language === 'kn'
                    ? 'ಇದು ನೇರ ಹವಾಮಾನ ಅಥವಾ ಮುನ್ಸೂಚನೆ ಅಲ್ಲ; ವಿಳಂಬವಾಗಬಹುದಾದ ಸರ್ಕಾರಿ ಉಪಗ್ರಹ/ಮಾದರಿ ದೈನಂದಿನ ಡೇಟಾ. ಲೋಡ್ ಮಾಡಿದಾಗ ಆಯ್ದ ಸ್ಥಳದ ನಿರ್ದಿಷ್ಟಾಂಕಗಳನ್ನು NASA POWER API ಗೆ ಕಳುಹಿಸಲಾಗುತ್ತದೆ.'
                    : language === 'hi'
                    ? 'यह लाइव मौसम या पूर्वानुमान नहीं है; यह देरी से आने वाला दैनिक सरकारी डेटा है। लोड करने पर चुने स्थान के निर्देशांक NASA POWER API को भेजे जाएंगे।'
                    : 'Not live conditions or a forecast; satellite/model-derived government daily data can be delayed. Loading sends the selected location coordinates to the NASA POWER Daily API.'}
                </p>
                <div className="mt-1 flex flex-wrap items-center gap-x-3 gap-y-1 text-[10px] text-sky-300/90">
                  <a
                    href={nasaWeather?.source_url || 'https://power.larc.nasa.gov/docs/services/api/temporal/daily/'}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="underline hover:text-sky-200"
                  >
                    Official NASA POWER Daily API (AG)
                  </a>
                  {nasaWeather?.location_name && (
                    <span>
                      {nasaWeather.location_name} ({nasaWeather.latitude.toFixed(3)}°, {nasaWeather.longitude.toFixed(3)}°)
                    </span>
                  )}
                  {nasaWeather?.observation_start && nasaWeather?.observation_end && (
                    <span>
                      Range: {formatObservationDate(nasaWeather.observation_start)} – {formatObservationDate(nasaWeather.observation_end)}
                    </span>
                  )}
                </div>
              </div>
              {nasaWeather?.observed_through && (
                <div className="text-right text-[10px] text-sky-200">
                  <div className="font-semibold">
                    {language === 'kn' ? 'ಕೊನೆಯ ದಾಖಲೆ ದಿನಾಂಕ:' : language === 'hi' ? 'नवीनतम अवलोकन तिथि:' : 'Observed through:'}{' '}
                    {formatObservationDate(nasaWeather.observed_through)}
                    {nasaWeather.data_lag_days != null && ` · ${nasaWeather.data_lag_days}d lag`}
                  </div>
                  {nasaWeather.updated_at && (
                    <div className="text-stone-400">
                      Fetched {formatUpdateTime(nasaWeather.updated_at)}
                    </div>
                  )}
                </div>
              )}
            </div>

            {isNasaLoading && (
              <p className="py-2 text-xs text-stone-400">
                {language === 'kn' ? 'NASA POWER ಡೇಟಾ ಪಡೆಯಲಾಗುತ್ತಿದೆ…' : language === 'hi' ? 'NASA POWER डेटा लोड हो रहा है…' : 'Loading NASA POWER data…'}
              </p>
            )}
            <button
              type="button"
              onClick={loadNasaObservations}
              disabled={isNasaLoading}
              className="rounded-lg border border-sky-500/30 bg-sky-500/10 px-3 py-1.5 text-[10px] font-semibold text-sky-200 hover:bg-sky-500/20 disabled:opacity-50"
            >
              {isNasaLoading
                ? language === 'kn' ? 'ಲೋಡ್ ಆಗುತ್ತಿದೆ…' : language === 'hi' ? 'लोड हो रहा है…' : 'Loading…'
                : nasaWeather
                ? language === 'kn' ? 'ಮತ್ತೆ ಪಡೆಯಿರಿ' : language === 'hi' ? 'ताज़ा करें' : 'Refresh NASA data'
                : language === 'kn' ? 'NASA POWER ಡೇಟಾ ಲೋಡ್ ಮಾಡಿ' : language === 'hi' ? 'NASA POWER डेटा लोड करें' : 'Load NASA POWER data'}
            </button>
            {!isNasaLoading && nasaError && (
              <p className="py-2 text-xs text-amber-200">{nasaError}</p>
            )}
            {!isNasaLoading && nasaWeather?.available && (
              <>
                <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-2">
                  {nasaWeather.observations.slice(-7).map((day) => (
                    <div key={day.date} className="rounded-lg border border-white/10 bg-[#141A17] p-2.5 text-[10px] space-y-1">
                      <strong className="block text-white text-[11px]">{formatObservationDate(day.date)}</strong>
                      <span className="block text-stone-200">
                        {language === 'kn' ? 'ಸರಾಸರಿ' : language === 'hi' ? 'औसत' : 'Mean'} {day.temperature_mean_c.toFixed(1)}°C
                        {(day.temperature_min_c != null || day.temperature_max_c != null) && (
                          <span className="text-stone-400">
                            {' '}({day.temperature_min_c?.toFixed(1) ?? '—'}° / {day.temperature_max_c?.toFixed(1) ?? '—'}°C)
                          </span>
                        )}
                      </span>
                      <span className="block text-sky-300">
                        {language === 'kn' ? 'ಮಳೆ' : language === 'hi' ? 'वर्षा' : 'Rain'}: {day.precipitation_mm == null ? '—' : `${day.precipitation_mm.toFixed(1)} mm`}
                        {' · '}
                        {language === 'kn' ? 'ಆರ್ದ್ರತೆ' : language === 'hi' ? 'नमी' : 'RH'}: {day.humidity_pct == null ? '—' : `${day.humidity_pct.toFixed(0)}%`}
                      </span>
                      <span className="block text-stone-300">
                        {language === 'kn' ? 'ಗಾಳಿ' : language === 'hi' ? 'हवा' : 'Wind'}: {day.wind_speed_kmh == null ? '—' : `${day.wind_speed_kmh.toFixed(1)} km/h`}
                      </span>
                    </div>
                  ))}
                </div>
                <p className="text-[10px] text-stone-400">
                  {nasaWeather.wind_unit_conversion || 'Wind converted from NASA POWER WS2M (m/s × 3.6) to km/h'}. Fill values (-999) omitted.
                </p>
              </>
            )}
            {nasaWeather && !nasaWeather.available && !nasaError && (
              <p className="py-2 text-xs text-stone-300">
                {language === 'kn' ? 'ಈ ಸ್ಥಳಕ್ಕೆ ಇತ್ತೀಚಿನ ಉಪಯುಕ್ತ NASA POWER ಅವಲೋಕನಗಳು ಲಭ್ಯವಿಲ್ಲ.' : language === 'hi' ? 'इस स्थान के लिए कोई उपयोगी NASA POWER दैनिक अवलोकन उपलब्ध नहीं हैं।' : 'No usable recent NASA POWER observations are available for this location.'}
              </p>
            )}
          </section>
        </div>
      )}
    </div>
  );
};
