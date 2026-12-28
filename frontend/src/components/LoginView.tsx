import React, { useState, useEffect } from 'react';
import heroFarmerImg from '../assets/farmer_zenze_hero.jpg';
import {
  MapPin,
  Lock,
  Phone,
  User as UserIcon,
  CheckCircle2,
  AlertCircle,
  Compass,
  Layers,
  Droplets,
  Sparkles,
  ArrowRight,
  Eye,
  EyeOff,
  Languages,
  Sprout,
  Check,
  RefreshCw,
  TrendingUp,
  Activity,
  ShieldCheck,
  Smartphone
} from 'lucide-react';
import { Language } from '../types';
import { translations } from '../i18n/translations';
import { farmerLoginOrRegister } from '../services/api';
import {
  reverseGeocodeLocation,
  matchKarnatakaDistrict,
  resolveNearestKarnatakaDistrict,
} from '../utils/karnatakaGeo';

interface LoginViewProps {
  language: Language;
  setLanguage: (lang: Language) => void;
  onLoginSuccess: (user: any) => void;
}

interface RegionalAgroData {
  state: string;
  district: string;
  taluk: string;
  village: string;
  soil_type: string;
  soil_ph: number;
  water_source: string;
  irrigation_type: string;
  current_crops: string[];
}

function getAgroDetailsForDistrict(districtName: string): RegionalAgroData {
  const norm = (matchKarnatakaDistrict(districtName) || districtName).toLowerCase();

  // Coastal & Malnad Zone
  if (
    norm.includes('shivamogga') ||
    norm.includes('shimoga') ||
    norm.includes('chikkamagaluru') ||
    norm.includes('chikmagalur') ||
    norm.includes('kodagu') ||
    norm.includes('dakshina kannada') ||
    norm.includes('udupi') ||
    norm.includes('uttara kannada')
  ) {
    return {
      state: 'Karnataka',
      district: matchKarnatakaDistrict(districtName) || 'Shivamogga',
      taluk: 'Thirthahalli',
      village: 'Megaravalli',
      soil_type: 'Laterite & Coastal Alluvial Soil (ಲ್ಯಾಟರೈಟ್ ಮತ್ತು ಕೆಂಪು ಮಣ್ಣು)',
      soil_ph: 5.8,
      water_source: 'Natural Rainfall & Mountain Stream / Open Well',
      irrigation_type: 'Gravity Flow & Sprinkler (ನೈಸರ್ಗಿಕ ಹರಿವು ಮತ್ತು ತುಂತುರು)',
      current_crops: ['Paddy', 'Arecanut', 'Ginger', 'Pepper'],
    };
  }

  // Central Dry Zone
  if (norm.includes('chitradurga') || norm.includes('davanagere')) {
    return {
      state: 'Karnataka',
      district: matchKarnatakaDistrict(districtName) || 'Chitradurga',
      taluk: 'Hiriyur',
      village: 'Dharmapura',
      soil_type: 'Medium Black & Red Loam (ಮಧ್ಯಮ ಕಪ್ಪು ಮತ್ತು ಕೆಂಪು ಮಣ್ಣು)',
      soil_ph: 7.2,
      water_source: 'Borewell & Vani Vilasa Sagara Basin',
      irrigation_type: 'Drip Irrigation (ಹನಿ ನೀರಾವರಿ)',
      current_crops: ['Maize', 'Groundnut', 'Pomegranate', 'Onion'],
    };
  }

  // North-East / Hyderabad Karnataka
  if (
    norm.includes('kalaburagi') ||
    norm.includes('gulbarga') ||
    norm.includes('bidar') ||
    norm.includes('raichur') ||
    norm.includes('yadgir') ||
    norm.includes('vijayapura') ||
    norm.includes('bijapur') ||
    norm.includes('ballari') ||
    norm.includes('bellary') ||
    norm.includes('vijayanagara')
  ) {
    return {
      state: 'Karnataka',
      district: matchKarnatakaDistrict(districtName) || 'Kalaburagi',
      taluk: 'Sedam',
      village: 'Kukanur',
      soil_type: 'Deep Black Cotton Soil (ಕಪ್ಪು ಹತ್ತಿ ಮಣ್ಣು)',
      soil_ph: 7.8,
      water_source: 'Borewell & Krishna Basin',
      irrigation_type: 'Canal & Borewell',
      current_crops: ['Red Gram', 'Cotton', 'Bengal Gram', 'Jowar'],
    };
  }

  // Eastern Dry Zone (Kolar, Chikkaballapura, Bengaluru, Tumakuru)
  if (
    norm.includes('bengaluru') ||
    norm.includes('bangalore') ||
    norm.includes('kolar') ||
    norm.includes('chikkaballapura') ||
    norm.includes('tumakuru') ||
    norm.includes('tumkur')
  ) {
    return {
      state: 'Karnataka',
      district: matchKarnatakaDistrict(districtName) || 'Kolar',
      taluk: 'Srinivaspur',
      village: 'Yeldur',
      soil_type: 'Red Sandy Loam (ಕೆಂಪು ಮರಳು ಮಣ್ಣು)',
      soil_ph: 6.5,
      water_source: 'Deep Borewell (ಕೊಳವೆ ಬಾವಿ)',
      irrigation_type: 'Drip & Sprinkler (ಹನಿ ನೀರಾವರಿ)',
      current_crops: ['Ragi', 'Tomato', 'Mango', 'Vegetables'],
    };
  }

  // Default: Mandya / Southern Dry Zone
  return {
    state: 'Karnataka',
    district: matchKarnatakaDistrict(districtName) || 'Mandya',
    taluk: 'Pandavapura',
    village: 'Chinya',
    soil_type: 'Red Clay Loam (ಕೆಂಪು ಜೇಡಿ ಮಣ್ಣು)',
    soil_ph: 6.8,
    water_source: 'KRS Dam Canal & Borewell',
    irrigation_type: 'Furrow & Drip Irrigation (ಹನಿ ನೀರಾವರಿ)',
    current_crops: ['Paddy', 'Sugarcane', 'Ragi'],
  };
}

export const LoginView: React.FC<LoginViewProps> = ({
  language,
  setLanguage,
  onLoginSuccess,
}) => {
  const t = translations[language];

  // 4 Core Inputs
  const [fullName, setFullName] = useState('');
  const [mobileNumber, setMobileNumber] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [latitude, setLatitude] = useState<number | null>(null);
  const [longitude, setLongitude] = useState<number | null>(null);
  const [locationStatus, setLocationStatus] = useState<
    'idle' | 'prompting' | 'allowed' | 'denied'
  >('idle');

  const [autoDetails, setAutoDetails] = useState<RegionalAgroData>(
    getAgroDetailsForDistrict('Mandya')
  );

  const [isLoading, setIsLoading] = useState(false);
  const [errorMessage, setErrorMessage] = useState('');

  useEffect(() => {
    requestLiveLocation();
  }, []);

  const requestLiveLocation = () => {
    if (!navigator.geolocation) {
      setLocationStatus('denied');
      return;
    }

    setLocationStatus('prompting');
    navigator.geolocation.getCurrentPosition(
      async (position) => {
        const lat = position.coords.latitude;
        const lon = position.coords.longitude;
        setLatitude(lat);
        setLongitude(lon);
        setLocationStatus('allowed');

        try {
          const geo = await reverseGeocodeLocation(lat, lon);
          const agro = getAgroDetailsForDistrict(geo.district);
          setAutoDetails({
            ...agro,
            state: geo.state,
            district: geo.district,
            taluk: geo.taluk || agro.taluk,
            village: geo.village || agro.village,
          });
          return;
        } catch (e) {
          console.warn('Online reverse geocode error, using coordinate lookup:', e);
        }

        const fallbackDistrict = resolveNearestKarnatakaDistrict(lat, lon);
        const agro = getAgroDetailsForDistrict(fallbackDistrict);
        setAutoDetails({
          ...agro,
          district: fallbackDistrict,
        });
      },
      (error) => {
        console.warn('Live location permission denied or timed out:', error.message);
        setLocationStatus('denied');
        setAutoDetails(getAgroDetailsForDistrict('Mandya'));
      },
      { timeout: 7000, enableHighAccuracy: true }
    );
  };

  const handleQuickDemo = async () => {
    setFullName('Shivananda Gowda (ಶಿವಾನಂದ ಗೌಡ)');
    setMobileNumber('9876543210');
    setPassword('farmer123');
    setLatitude(12.5218);
    setLongitude(76.8951);
    setLocationStatus('allowed');
    const demoAgro = getAgroDetailsForDistrict('Mandya');
    setAutoDetails(demoAgro);

    setIsLoading(true);
    try {
      const payload = {
        mobile_number: '9876543210',
        password: 'farmer123',
        full_name: 'Shivananda Gowda',
        preferred_language: language,
        state: demoAgro.state,
        district: demoAgro.district,
        taluk: demoAgro.taluk,
        village: demoAgro.village,
        latitude: 12.5218,
        longitude: 76.8951,
        farm_size: 3.5,
        farm_size_unit: 'Acres',
        soil_type: demoAgro.soil_type,
        soil_ph: demoAgro.soil_ph,
        irrigation_available: true,
        irrigation_type: demoAgro.irrigation_type,
        water_source: demoAgro.water_source,
        current_crops: demoAgro.current_crops,
        farming_season: 'Kharif',
      };
      const res = await farmerLoginOrRegister(payload);
      onLoginSuccess(res.user);
    } catch (err: any) {
      setErrorMessage(err.message || 'Demo login failed');
    } finally {
      setIsLoading(false);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMessage('');

    if (!mobileNumber.trim() || mobileNumber.length < 10) {
      setErrorMessage(
        language === 'kn'
          ? 'ದಯವಿಟ್ಟು 10 ಅಂಕಿಗಳ ಮೊಬೈಲ್ ಸಂಖ್ಯೆಯನ್ನು ನಮೂದಿಸಿ.'
          : 'Please enter a valid 10-digit mobile number.'
      );
      return;
    }

    if (!password.trim() || password.length < 4) {
      setErrorMessage(
        language === 'kn'
          ? 'ಪಾಸ್‌ವರ್ಡ್ ಕನಿಷ್ಠ 4 ಅಕ್ಷರಗಳಾಗಿರಬೇಕು.'
          : 'Password must be at least 4 characters.'
      );
      return;
    }

    setIsLoading(true);
    try {
      const payload = {
        mobile_number: mobileNumber.trim(),
        password: password.trim(),
        full_name: fullName.trim() || `Farmer ${mobileNumber.slice(-4)}`,
        preferred_language: language,
        state: autoDetails.state,
        district: autoDetails.district,
        taluk: autoDetails.taluk,
        village: autoDetails.village,
        latitude: latitude,
        longitude: longitude,
        farm_size: 2.5,
        farm_size_unit: 'Acres',
        soil_type: autoDetails.soil_type,
        soil_ph: autoDetails.soil_ph,
        irrigation_available: true,
        irrigation_type: autoDetails.irrigation_type,
        water_source: autoDetails.water_source,
        current_crops: autoDetails.current_crops,
        farming_season: 'Kharif',
      };

      const result = await farmerLoginOrRegister(payload);
      onLoginSuccess(result.user);
    } catch (err: any) {
      setErrorMessage(err.message || 'Login failed. Please check credentials.');
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="min-h-screen w-full bg-[#0A0F0D] text-white flex flex-col justify-between overflow-x-hidden">
      {/* Top Header Bar */}
      <header className="w-full px-6 py-4 flex items-center justify-between border-b border-[rgba(154,205,50,0.15)] bg-[#0A0F0D]/90 backdrop-blur-md z-30">
        <div className="flex items-center space-x-3">
          <div className="w-10 h-10 rounded-xl bg-[#141A17] border border-[#9ACD32]/40 flex items-center justify-center text-[#9ACD32] shadow-[0_0_15px_rgba(154,205,50,0.2)]">
            <Sprout className="w-6 h-6 animate-pulse" />
          </div>
          <div>
            <h1 className="font-extrabold text-xl tracking-tight text-white flex items-center gap-2">
              <span>{language === 'kn' ? 'ಫಾರ್ಮ್‌ಬ್ರಿಡ್ಜ್ AI' : 'FarmBridge AI'}</span>
              <span className="text-[11px] font-bold px-2 py-0.5 rounded-full bg-[#9ACD32]/10 text-[#9ACD32] border border-[#9ACD32]/30">
                AI Powered
              </span>
            </h1>
            <p className="text-[11px] text-[#9ACD32] font-medium tracking-wide">
              Co-Farmer AI Assistant
            </p>
          </div>
        </div>

        {/* Right Corner: Language Selector */}
        <div className="flex items-center space-x-2 bg-[#141A17] border border-[rgba(154,205,50,0.2)] px-2 py-1 rounded-xl">
          <Languages className="w-4 h-4 text-[#9ACD32]" />
          <button
            type="button"
            onClick={() => setLanguage('kn')}
            className={`px-2.5 py-1 rounded-lg text-xs font-bold transition ${
              language === 'kn' ? 'bg-[#9ACD32] text-[#0A0F0D] shadow-sm' : 'text-stone-400 hover:text-white'
            }`}
          >
            ಕನ್ನಡ
          </button>
          <button
            type="button"
            onClick={() => setLanguage('en')}
            className={`px-2.5 py-1 rounded-lg text-xs font-bold transition ${
              language === 'en' ? 'bg-[#9ACD32] text-[#0A0F0D] shadow-sm' : 'text-stone-400 hover:text-white'
            }`}
          >
            English
          </button>
          <button
            type="button"
            onClick={() => setLanguage('hi')}
            className={`px-2.5 py-1 rounded-lg text-xs font-bold transition ${
              language === 'hi' ? 'bg-[#9ACD32] text-[#0A0F0D] shadow-sm' : 'text-stone-400 hover:text-white'
            }`}
          >
            हिन्दी
          </button>
        </div>
      </header>

      {/* Main 2-Column Zenze Hero & Login Split */}
      <main className="flex-1 max-w-7xl w-full mx-auto p-4 sm:p-6 lg:p-8 grid grid-cols-1 lg:grid-cols-12 gap-8 items-center">
        {/* Left 7 Columns: User's Given Image WITHOUT ANY text content on it */}
        <div className="lg:col-span-7 h-full flex items-center justify-center">
          <div className="w-full h-full min-h-[460px] lg:min-h-[620px] rounded-3xl overflow-hidden border border-[rgba(154,205,50,0.25)] shadow-2xl relative bg-[#141A17] flex items-center justify-center group">
            <img
              src={heroFarmerImg}
              alt="Agricultural Technology Farmer"
              className="w-full h-full object-cover rounded-3xl transform transition-transform duration-700 group-hover:scale-[1.01]"
            />
          </div>
        </div>

        {/* Right 5 Columns: Glassmorphic Login Credentials with Live Location */}
        <div className="lg:col-span-5 bg-[rgba(20,30,25,0.85)] backdrop-blur-2xl border border-[rgba(154,205,50,0.25)] rounded-3xl p-6 sm:p-8 shadow-2xl space-y-5">
          {/* Card Header */}
          <div className="border-b border-white/10 pb-4">
            <div className="flex items-center justify-between">
              <span className="text-xs font-bold uppercase tracking-wider text-[#9ACD32] flex items-center gap-1.5">
                <ShieldCheck className="w-4 h-4 text-[#9ACD32]" />
                <span>Farmer Access Portal</span>
              </span>
              <button
                type="button"
                onClick={handleQuickDemo}
                disabled={isLoading}
                className="text-[11px] bg-[#9ACD32]/15 hover:bg-[#9ACD32]/25 text-[#9ACD32] border border-[#9ACD32]/40 px-3 py-1 rounded-full font-bold transition flex items-center gap-1"
                title="Mandya Farmer Demo"
              >
                <Sparkles className="w-3 h-3 text-[#9ACD32]" />
                <span>One-Click Demo</span>
              </button>
            </div>
            <h3 className="text-2xl font-black text-white mt-2">
              {language === 'kn' ? 'ರೈತರ ಪ್ರವೇಶ' : 'Login Credentials'}
            </h3>
            <p className="text-xs text-[#B0B0B0] mt-0.5">
              Enter your details or use auto-detected GPS coordinates.
            </p>
          </div>

          {/* Form */}
          <form onSubmit={handleSubmit} className="space-y-4">
            {errorMessage && (
              <div className="bg-rose-950/40 border border-rose-500/40 text-rose-300 p-3 rounded-xl text-xs flex items-center space-x-2">
                <AlertCircle className="w-4 h-4 text-rose-400 shrink-0" />
                <span>{errorMessage}</span>
              </div>
            )}

            {/* INPUT 1: Full Name */}
            <div>
              <label className="block text-xs font-bold text-stone-300 mb-1">
                {language === 'kn' ? 'ರೈತರ ಹೆಸರು (Farmer Name)' : 'Farmer Name'}
              </label>
              <div className="relative">
                <UserIcon className="w-4 h-4 text-[#9ACD32] absolute left-3.5 top-3" />
                <input
                  type="text"
                  placeholder={language === 'kn' ? 'ಉದಾ: ಶಿವಾನಂದ ಗೌಡ' : 'e.g. Shivananda Gowda'}
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  className="w-full pl-10 pr-3 py-2.5 bg-[#0A0F0D] border border-white/10 rounded-xl text-sm text-white placeholder-stone-500 outline-none focus:border-[#9ACD32] focus:ring-1 focus:ring-[#9ACD32] transition"
                />
              </div>
            </div>

            {/* INPUT 2: Mobile Number */}
            <div>
              <label className="block text-xs font-bold text-stone-300 mb-1">
                {language === 'kn' ? 'ಮೊಬೈಲ್ ಸಂಖ್ಯೆ (Mobile Number) *' : 'Mobile Number *'}
              </label>
              <div className="relative">
                <Phone className="w-4 h-4 text-[#9ACD32] absolute left-3.5 top-3" />
                <input
                  type="tel"
                  required
                  placeholder="9876543210"
                  value={mobileNumber}
                  onChange={(e) => setMobileNumber(e.target.value)}
                  className="w-full pl-10 pr-3 py-2.5 bg-[#0A0F0D] border border-white/10 rounded-xl text-sm text-white placeholder-stone-500 outline-none focus:border-[#9ACD32] focus:ring-1 focus:ring-[#9ACD32] transition"
                />
              </div>
            </div>

            {/* INPUT 3: Password */}
            <div>
              <label className="block text-xs font-bold text-stone-300 mb-1">
                {language === 'kn' ? 'ಪಾಸ್‌ವರ್ಡ್ (Password) *' : 'Password *'}
              </label>
              <div className="relative">
                <Lock className="w-4 h-4 text-[#9ACD32] absolute left-3.5 top-3" />
                <input
                  type={showPassword ? 'text' : 'password'}
                  required
                  placeholder="••••••••"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  className="w-full pl-10 pr-10 py-2.5 bg-[#0A0F0D] border border-white/10 rounded-xl text-sm text-white placeholder-stone-500 outline-none focus:border-[#9ACD32] focus:ring-1 focus:ring-[#9ACD32] transition"
                />
                <button
                  type="button"
                  onClick={() => setShowPassword(!showPassword)}
                  className="absolute right-3.5 top-3 text-stone-400 hover:text-white"
                >
                  {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                </button>
              </div>
            </div>

            {/* INPUT 4: Live Location with GPS auto-detection */}
            <div>
              <div className="flex items-center justify-between mb-1.5">
                <label className="block text-xs font-bold text-stone-300 flex items-center gap-1.5">
                  <MapPin className="w-3.5 h-3.5 text-[#9ACD32]" />
                  <span>{language === 'kn' ? 'ಲೈವ್ ಸ್ಥಳ (Live Location)' : 'Live Farm Location'}</span>
                </label>
                <button
                  type="button"
                  onClick={requestLiveLocation}
                  className="text-[11px] text-[#9ACD32] hover:text-[#A8D44C] font-semibold flex items-center space-x-1"
                >
                  <RefreshCw className="w-3 h-3" />
                  <span>{language === 'kn' ? 'ಮರು-ಪತ್ತೆ' : 'Refresh GPS'}</span>
                </button>
              </div>

              {locationStatus === 'prompting' && (
                <div className="bg-sky-950/40 border border-sky-500/30 text-sky-200 p-2.5 rounded-xl text-xs flex items-center space-x-2">
                  <Compass className="w-4 h-4 text-sky-400 animate-spin shrink-0" />
                  <span>
                    {language === 'kn'
                      ? 'ಬ್ರೌಸರ್ ಪಾಪ್-ಅಪ್‌ನಲ್ಲಿ "Allow" ಕ್ಲಿಕ್ ಮಾಡಿ. ಲೈವ್ ಸ್ಥಳ ಪತ್ತೆಹಚ್ಚಲಾಗುತ್ತಿದೆ...'
                      : 'Please allow location permission in your browser to detect farm location...'}
                  </span>
                </div>
              )}

              {/* Detected Agro-card */}
              <div className="bg-[#0A0F0D]/90 border border-white/10 rounded-xl p-3 space-y-2 text-xs">
                <div className="flex items-start justify-between">
                  <div className="flex items-start space-x-2">
                    <div className="w-2 h-2 rounded-full bg-[#9ACD32] animate-ping mt-1 shrink-0" />
                    <div>
                      <span className="font-bold text-white block">
                        {autoDetails.village}, {autoDetails.district}, {autoDetails.state}
                      </span>
                      <span className="text-[10px] text-stone-400">
                        {latitude && longitude
                          ? `GPS: ${latitude.toFixed(4)}, ${longitude.toFixed(4)}`
                          : 'Agro-climatic centroid active'}
                      </span>
                    </div>
                  </div>
                  <span className="bg-[#9ACD32]/10 text-[#9ACD32] text-[10px] font-bold px-2 py-0.5 rounded-full border border-[#9ACD32]/30 flex items-center space-x-0.5">
                    <Check className="w-3 h-3 text-[#9ACD32]" />
                    <span>Live GPS</span>
                  </span>
                </div>

                <div className="pt-2 border-t border-white/5 flex items-center justify-between text-[11px] text-stone-400">
                  <span>Soil: <strong className="text-white">{autoDetails.soil_type.split(' ')[0]}</strong></span>
                  <span>Water: <strong className="text-white">{autoDetails.water_source.split(' ')[0]}</strong></span>
                </div>
              </div>
            </div>

            {/* Big Lime Green Submit Button */}
            <button
              type="submit"
              disabled={isLoading}
              className="w-full bg-[#9ACD32] hover:bg-[#A8D44C] disabled:opacity-50 text-[#0A0F0D] font-extrabold py-3 px-6 rounded-2xl text-sm transition shadow-[0_0_20px_rgba(154,205,50,0.3)] flex items-center justify-center space-x-2 mt-2"
            >
              <span>
                {isLoading
                  ? (language === 'kn' ? 'ಪ್ರಕ್ರಿಯೆಗೊಳಿಸಲಾಗುತ್ತಿದೆ...' : 'Entering FarmBridge AI...')
                  : (language === 'kn' ? 'ಫಾರ್ಮ್‌ಬ್ರಿಡ್ಜ್ AI ಗೆ ಪ್ರವೇಶಿಸಿ' : 'Login to FarmBridge AI')}
              </span>
              <ArrowRight className="w-4 h-4 text-[#0A0F0D]" />
            </button>
          </form>
        </div>
      </main>

      {/* Footer */}
      <footer className="w-full py-4 text-center text-xs text-stone-500 border-t border-[rgba(154,205,50,0.1)]">
        <p>{language === 'kn' ? 'ಫಾರ್ಮ್‌ಬ್ರಿಡ್ಜ್ AI' : 'FarmBridge AI'} • Co-Farmer AI Assistant • Evidence-Grounded Agricultural Decision Support</p>
      </footer>
    </div>
  );
};
