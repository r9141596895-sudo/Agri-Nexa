import React, { useState, useEffect } from 'react';
import { Language } from './types';
import { translations } from './i18n/translations';
import { LoginView } from './components/LoginView';
import { ChatView } from './components/ChatView';
import { ProfileView } from './components/ProfileView';
import { CropsView } from './components/CropsView';
import { CalculatorView } from './components/CalculatorView';
import { SchemesView } from './components/SchemesView';
import { MarketView } from './components/MarketView';
import { PublicLotView } from './components/PublicLotView';
import { CalendarView } from './components/CalendarView';
import { DocumentView } from './components/DocumentView';
import { NearbyView } from './components/NearbyView';
import { WeatherWidget } from './components/WeatherWidget';
import { checkBackendHealth, sendChatMessage, getStoredUser, logoutFarmer } from './services/api';
import { getQueuedQuestions, clearQueuedQuestion } from './offline/indexedDB';
import {
  MessageSquare,
  User,
  Calculator,
  ShieldCheck,
  TrendingUp,
  Calendar,
  LogOut,
  Sprout,
  Languages,
  Wifi,
  WifiOff,
  RefreshCw,
  Menu,
  X,
  FileText,
  Compass,
  ArrowLeft
} from 'lucide-react';

export const App: React.FC = () => {
  const [activeTab, setActiveTab] = useState('chat');
  const [language, setLanguage] = useState<Language>('kn');
  const [isOnline, setIsOnline] = useState(navigator.onLine);
  const [groqConfigured, setGroqConfigured] = useState(false);
  const [syncing, setSyncing] = useState(false);
  const [currentUser, setCurrentUser] = useState<any>(null);
  const [isCheckingSession, setIsCheckingSession] = useState(true);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [sharedLotToken, setSharedLotToken] = useState<string | null>(() => {
    if (typeof window !== 'undefined') {
      return new URLSearchParams(window.location.search).get('lot');
    }
    return null;
  });

  const t = translations[language];

  // Initialize stored user session if available
  useEffect(() => {
    const user = getStoredUser();
    if (user) {
      setCurrentUser(user);
    }
    setIsCheckingSession(false);
  }, []);

  // Network online/offline event listeners
  useEffect(() => {
    const handleOnline = () => {
      setIsOnline(true);
      syncOfflineQueue();
    };
    const handleOffline = () => setIsOnline(false);

    window.addEventListener('online', handleOnline);
    window.addEventListener('offline', handleOffline);

    checkBackendHealth().then((res) => {
      setGroqConfigured(Boolean(res.groq_configured));
    });

    return () => {
      window.removeEventListener('online', handleOnline);
      window.removeEventListener('offline', handleOffline);
    };
  }, []);

  const syncOfflineQueue = async () => {
    setSyncing(true);
    try {
      const queued = await getQueuedQuestions();
      for (const q of queued) {
        if (q.id) {
          await sendChatMessage(q.message, undefined, q.language);
          await clearQueuedQuestion(q.id);
        }
      }
    } catch (e) {
      console.error('Offline queue sync error:', e);
    } finally {
      setSyncing(false);
    }
  };

  const handleLoginSuccess = (user: any) => {
    setCurrentUser(user);
    setActiveTab('chat');
  };

  const handleProfileUpdated = (updatedProfile: any) => {
    setCurrentUser((prev: any) => ({
      ...prev,
      full_name: updatedProfile.full_name || prev?.full_name,
      district: updatedProfile.district || prev?.district,
      state: updatedProfile.state || prev?.state,
      latitude: updatedProfile.latitude ?? prev?.latitude,
      longitude: updatedProfile.longitude ?? prev?.longitude,
    }));
  };

  const handleLogout = () => {
    logoutFarmer();
    setCurrentUser(null);
  };

  const handleClearSharedLot = () => {
    setSharedLotToken(null);
    if (typeof window !== 'undefined') {
      const url = new URL(window.location.href);
      url.searchParams.delete('lot');
      window.history.replaceState({}, '', url.toString());
    }
  };

  // Public Shareable Produce Lot Page (accessible without login via QR / link)
  if (sharedLotToken) {
    return (
      <PublicLotView
        shareToken={sharedLotToken}
        language={language}
        setLanguage={setLanguage}
        onClose={handleClearSharedLot}
        isStandalone
      />
    );
  }

  // 1. Initial State: Unauthenticated Login Page Module
  if (!isCheckingSession && !currentUser) {
    return (
      <LoginView
        language={language}
        setLanguage={setLanguage}
        onLoginSuccess={handleLoginSuccess}
      />
    );
  }

  // Exact Requested Sidebar Navigation Links in sequence:
  // Product identity and navigation for FarmBridge AI.
  const navItems = [
    { id: 'chat', label: language === 'kn' ? 'AI ಸಂಭಾಷಣೆ' : 'AI Assistant', icon: MessageSquare },
    { id: 'profile', label: language === 'kn' ? 'ಪ್ರೊಫೈಲ್' : 'Profile', icon: User },
    { id: 'crops', label: language === 'kn' ? 'ಬೆಳೆ & AI/ML' : 'AI Crop & Disease Lab', icon: Sprout },
    { id: 'calculator', label: language === 'kn' ? 'ಲಾಭದಾಯಕತೆ' : 'Profitability', icon: Calculator },
    { id: 'schemes', label: language === 'kn' ? 'ಸರ್ಕಾರಿ ಯೋಜನೆಗಳು' : 'Govt Schemes', icon: ShieldCheck },
    { id: 'market', label: t.nav.market, icon: TrendingUp },
    { id: 'calendar', label: language === 'kn' ? 'ಬೆಳೆ ಕ್ಯಾಲೆಂಡರ್' : 'Crop Calendar', icon: Calendar },
    { id: 'documents', label: language === 'kn' ? 'ದಾಖಲೆ / ಮಣ್ಣು' : 'Soil & Docs', icon: FileText },
    { id: 'services', label: language === 'kn' ? 'ಸಮೀಪದ ಕೇಂದ್ರಗಳು' : 'KVK & Labs', icon: Compass },
  ];

  return (
    <div className="min-h-screen h-screen w-full bg-[#0A0F0D] text-[#B0B0B0] flex overflow-hidden font-sans">
      {/* ========================================================================= */}
      {/* 1. LEFT SIDEBAR                                                           */}
      {/* FarmBridge AI product identity and co-farmer assistant tagline.             */}
      {/*  Below that 'co-farmer Ai assistant'                                      */}
      {/*  Below that Just profile                                                  */}
      {/*  below that Profitability                                                 */}
      {/*  below that govt schemes                                                  */}
      {/*  below that mandi price                                                   */}
      {/*  below that crop calender                                                 */}
      {/*  below that logout."                                                      */}
      {/* ========================================================================= */}
      <aside
        className={`fixed lg:static inset-y-0 left-0 z-50 w-72 bg-[#141A17]/95 backdrop-blur-2xl border-r border-[rgba(154,205,50,0.18)] flex flex-col justify-between transition-transform duration-300 ${
          mobileMenuOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'
        }`}
      >
        {/* Top: Product Logo & Name & Tagline */}
        <div className="p-5 border-b border-white/10">
          <div className="flex items-center justify-between">
            <div
              className="flex items-center space-x-3 cursor-pointer"
              onClick={() => {
                setActiveTab('chat');
                setMobileMenuOpen(false);
              }}
            >
              <div className="w-10 h-10 rounded-xl bg-[#0A0F0D] border border-[#9ACD32]/50 flex items-center justify-center text-[#9ACD32] shadow-[0_0_15px_rgba(154,205,50,0.25)]">
                <Sprout className="w-6 h-6 animate-pulse" />
              </div>
              <div>
                <h1 className="font-extrabold text-xl tracking-tight text-white flex items-center gap-1.5">
                  <span>{language === 'kn' ? 'ಫಾರ್ಮ್‌ಬ್ರಿಡ್ಜ್ AI' : 'FarmBridge AI'}</span>
                </h1>
                <p className="text-xs text-[#9ACD32] font-semibold tracking-wide">
                  Co-Farmer AI Assistant
                </p>
              </div>
            </div>

            {/* Mobile close button */}
            <button
              onClick={() => setMobileMenuOpen(false)}
              className="lg:hidden text-stone-400 hover:text-white p-1 rounded-lg"
            >
              <X className="w-5 h-5" />
            </button>
          </div>
        </div>

        {/* Middle: Navigation Items List in Exact Order */}
        <nav className="flex-1 px-4 py-5 space-y-1.5 overflow-y-auto">
          {navItems.map((item) => {
            const Icon = item.icon;
            const isActive = activeTab === item.id;
            return (
              <button
                key={item.id}
                onClick={() => {
                  setActiveTab(item.id);
                  setMobileMenuOpen(false);
                }}
                className={`w-full flex items-center space-x-3 px-3.5 py-3 rounded-xl text-xs font-bold transition-all ${
                  isActive
                    ? 'bg-[#9ACD32] text-[#0A0F0D] shadow-[0_0_15px_rgba(154,205,50,0.3)] font-extrabold'
                    : 'text-[#B0B0B0] hover:text-white hover:bg-white/5'
                }`}
              >
                <Icon className={`w-4 h-4 ${isActive ? 'text-[#0A0F0D]' : 'text-[#9ACD32]'}`} />
                <span className="flex-1 text-left">{item.label}</span>
                {isActive && (
                  <span className="w-1.5 h-1.5 rounded-full bg-[#0A0F0D]" />
                )}
              </button>
            );
          })}
        </nav>

        {/* Bottom: Farmer Profile & Logout */}
        <div className="p-4 border-t border-white/10 space-y-3 bg-[#0A0F0D]/60">
          {/* Connected Farmer Chip */}
          <div className="flex items-center space-x-2.5 px-3 py-2 bg-white/5 rounded-xl border border-white/5">
            <div className="w-7 h-7 rounded-full bg-[#9ACD32]/20 border border-[#9ACD32]/40 flex items-center justify-center text-[#9ACD32] text-xs font-bold">
              {currentUser?.full_name ? currentUser.full_name.charAt(0).toUpperCase() : 'F'}
            </div>
            <div className="flex-1 min-w-0">
              <span className="text-xs font-bold text-white truncate block">
                {currentUser?.full_name || 'Shivananda Gowda'}
              </span>
              <span className="text-[10px] text-stone-400 truncate block">
                {currentUser?.district || 'Mandya'}, Karnataka
              </span>
            </div>
          </div>

          {/* Logout Button */}
          <button
            onClick={handleLogout}
            className="w-full flex items-center justify-center space-x-2 px-3 py-2.5 rounded-xl text-xs font-bold text-rose-400 hover:text-rose-300 hover:bg-rose-500/10 border border-rose-500/20 transition"
          >
            <LogOut className="w-4 h-4 text-rose-400" />
            <span>{language === 'kn' ? 'ನಿರ್ಗಮಿಸಿ (Logout)' : 'Logout'}</span>
          </button>
        </div>
      </aside>

      {/* Backdrop for mobile sidebar */}
      {mobileMenuOpen && (
        <div
          className="fixed inset-0 bg-black/60 backdrop-blur-sm z-40 lg:hidden"
          onClick={() => setMobileMenuOpen(false)}
        />
      )}

      {/* ========================================================================= */}
      {/* 2. MAIN WORKSPACE                                                         */}
      {/* "On right top corner language change.                                     */}
      {/*  Top of the screen will weather report.                                   */}
      {/*  below that other space occupy by the comminication                       */}
      {/*  below the page auto speak on , text mode , speech mode. New chat"        */}
      {/* ========================================================================= */}
      <div className="flex-1 flex flex-col h-screen overflow-hidden">
        {/* Top Header Bar across workspace */}
        <header className="px-4 sm:px-6 py-3 border-b border-[rgba(154,205,50,0.15)] bg-[#0A0F0D]/90 backdrop-blur-md flex items-center justify-between shrink-0 z-20">
          <div className="flex items-center space-x-3">
            {/* Mobile Hamburger button */}
            <button
              onClick={() => setMobileMenuOpen(true)}
              className="lg:hidden p-2 rounded-xl text-stone-400 hover:text-white bg-white/5 border border-white/10"
            >
              <Menu className="w-5 h-5 text-[#9ACD32]" />
            </button>

            {/* Active workspace title or back button if not in chat */}
            <div className="flex items-center space-x-2">
              {activeTab !== 'chat' && (
                <button
                  onClick={() => setActiveTab('chat')}
                  className="inline-flex items-center space-x-1 text-xs font-bold text-[#9ACD32] hover:text-[#A8D44C] bg-[#9ACD32]/10 border border-[#9ACD32]/30 px-2.5 py-1 rounded-lg transition mr-1"
                >
                  <ArrowLeft className="w-3.5 h-3.5" />
                  <span>{language === 'kn' ? 'ಸಂಭಾಷಣೆಗೆ ಹಿಂತಿರುಗಿ' : 'Back to Communication'}</span>
                </button>
              )}
              <span className="text-sm font-bold text-white hidden sm:inline">
                {activeTab === 'chat'
                  ? (language === 'kn' ? '🌾 ಕೃಷಿ ಸಂಭಾಷಣೆ ಮತ್ತು AI ಸಲಹೆ' : '🌾 Agricultural AI Communication')
                  : activeTab === 'profile'
                  ? (language === 'kn' ? 'ಜಮೀನಿನ ವಿವರ ಮತ್ತು ಸ್ಥಳ' : 'Farm Profile & Land')
                  : activeTab === 'calculator'
                  ? (language === 'kn' ? 'ಬೆಳೆ ಲಾಭದಾಯಕತೆ ಲೆಕ್ಕಾಚಾರ' : 'Crop Profitability Analysis')
                  : activeTab === 'schemes'
                  ? (language === 'kn' ? 'ಸರ್ಕಾರಿ ಯೋಜನೆಗಳ ಪರಿಶೀಲನೆ' : 'Government Agricultural Schemes')
                  : activeTab === 'market'
                  ? t.market.title
                  : activeTab === 'crops'
                  ? (language === 'kn' ? 'AI/ML ಬೆಳೆ ಮತ್ತು ರೋಗ ಮುನ್ಸೂಚನೆ' : 'AI/ML Crop, Disease & District Lab')
                  : activeTab === 'documents'
                  ? (language === 'kn' ? 'ಮಣ್ಣು ಆರೋಗ್ಯ ಕಾರ್ಡ್ ಮತ್ತು ದಾಖಲೆ ವಿಶ್ಲೇಷಣೆ' : 'Soil Health Card & Document Analyzer')
                  : activeTab === 'services'
                  ? (language === 'kn' ? 'ಸಮೀಪದ ಕೃಷಿ ವಿಜ್ಞಾನ ಕೇಂದ್ರಗಳು' : 'Nearby KVKs, Labs & Mandis')
                  : (language === 'kn' ? 'ಬೆಳೆ ವೇಳಾಪಟ್ಟಿ' : 'Crop Timetable & Tasks')}
              </span>
            </div>
          </div>

          {/* Right Top Corner: Language Change & Connectivity */}
          <div className="flex items-center space-x-2.5">
            {/* Offline warning indicator */}
            {!isOnline && (
              <div className="flex items-center space-x-1 text-[11px] font-bold text-amber-300 bg-amber-500/20 border border-amber-500/30 px-2.5 py-1 rounded-xl">
                <WifiOff className="w-3.5 h-3.5 text-amber-400" />
                <span className="hidden sm:inline">Offline</span>
                <button
                  onClick={syncOfflineQueue}
                  disabled={syncing}
                  className="ml-1 text-amber-200 hover:text-white"
                >
                  <RefreshCw className={`w-3 h-3 ${syncing ? 'animate-spin' : ''}`} />
                </button>
              </div>
            )}

            {/* Language Change Selector */}
            <div className="flex items-center space-x-1 bg-[#141A17] border border-[rgba(154,205,50,0.25)] p-1 rounded-xl">
              <Languages className="w-3.5 h-3.5 text-[#9ACD32] ml-1 mr-0.5 hidden sm:inline" />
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
          </div>
        </header>

        {/* Scrollable Body: Top Weather Report + Below Communication Area */}
        <div className="flex-1 overflow-y-auto p-4 sm:p-6 space-y-4">
          {/* Top of the Screen: Weather Report Widget */}
          <WeatherWidget language={language} currentUser={currentUser} />

          {/* Below that: Other space occupied by communication (or active tool tab) */}
          {activeTab === 'chat' && (
            <ChatView
              language={language}
              isOnline={isOnline}
              groqConfigured={groqConfigured}
            />
          )}

          {activeTab === 'profile' && (
            <div className="bg-[#141A17]/80 backdrop-blur-xl border border-[rgba(154,205,50,0.2)] rounded-3xl p-5 shadow-2xl">
              <ProfileView
                language={language}
                currentUser={currentUser}
                onProfileUpdated={handleProfileUpdated}
              />
            </div>
          )}

          {activeTab === 'calculator' && (
            <div className="bg-[#141A17]/80 backdrop-blur-xl border border-[rgba(154,205,50,0.2)] rounded-3xl p-5 shadow-2xl">
              <CalculatorView language={language} currentUser={currentUser} />
            </div>
          )}

          {activeTab === 'schemes' && (
            <div className="bg-[#141A17]/80 backdrop-blur-xl border border-[rgba(154,205,50,0.2)] rounded-3xl p-5 shadow-2xl">
              <SchemesView language={language} />
            </div>
          )}

          {activeTab === 'market' && (
            <div className="bg-[#141A17]/80 backdrop-blur-xl border border-[rgba(154,205,50,0.2)] rounded-3xl p-5 shadow-2xl">
              <MarketView language={language} currentUser={currentUser} />
            </div>
          )}

          {activeTab === 'calendar' && (
            <div className="bg-[#141A17]/80 backdrop-blur-xl border border-[rgba(154,205,50,0.2)] rounded-3xl p-5 shadow-2xl">
              <CalendarView language={language} />
            </div>
          )}

          {activeTab === 'documents' && (
            <div className="bg-[#141A17]/80 backdrop-blur-xl border border-[rgba(154,205,50,0.2)] rounded-3xl p-5 shadow-2xl">
              <DocumentView language={language} />
            </div>
          )}

          {activeTab === 'crops' && (
            <div className="bg-[#141A17]/80 backdrop-blur-xl border border-[rgba(154,205,50,0.2)] rounded-3xl p-5 shadow-2xl">
              <CropsView language={language} currentUser={currentUser} />
            </div>
          )}

          {activeTab === 'services' && (
            <div className="bg-[#141A17]/80 backdrop-blur-xl border border-[rgba(154,205,50,0.2)] rounded-3xl p-5 shadow-2xl">
              <NearbyView language={language} />
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default App;
