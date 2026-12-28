import React, { useState, useEffect } from 'react';
import { TrendingUp, Search, ShieldCheck, RefreshCw, Award, AlertCircle } from 'lucide-react';
import { Language, MarketObservation } from '../types';
import { translations } from '../i18n/translations';
import { getMarketPrices, refreshMarketPrices } from '../services/api';
import { ProduceQualityPanel } from './ProduceQualityPanel';

interface MarketViewProps {
  language: Language;
  currentUser?: any;
}

export const MarketView: React.FC<MarketViewProps> = ({ language, currentUser }) => {
  const t = translations[language];
  const [subTab, setSubTab] = useState<'prices' | 'quality'>('prices');
  const [prices, setPrices] = useState<MarketObservation[]>([]);
  const [searchTerm, setSearchTerm] = useState('');
  const [selectedDistrict, setSelectedDistrict] = useState('All');
  const [isLoading, setIsLoading] = useState(true);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [syncNote, setSyncNote] = useState<string | null>(null);

  const fetchPrices = async () => {
    setIsLoading(true);
    setErrorMsg(null);
    try {
      const data = await getMarketPrices(searchTerm, selectedDistrict === 'All' ? undefined : selectedDistrict);
      setPrices(data || []);
    } catch (e: any) {
      setErrorMsg(e?.message || 'Unable to load market prices from database.');
    } finally {
      setIsLoading(false);
    }
  };

  const handleRefreshPrices = async () => {
    setIsLoading(true);
    setErrorMsg(null);
    setSyncNote(null);
    try {
      const res = await refreshMarketPrices('Karnataka', searchTerm || undefined);
      if (res?.message) {
        setSyncNote(res.message);
      }
      await fetchPrices();
    } catch (e: any) {
      setErrorMsg(e?.message || 'Unable to refresh market prices.');
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchPrices();
  }, [selectedDistrict]);

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    fetchPrices();
  };

  return (
    <div className="max-w-6xl mx-auto space-y-6">
      {/* Sub-navigation within Market experience */}
      <div className="flex flex-wrap items-center gap-2 bg-white p-2 rounded-2xl border border-stone-200 shadow-xs">
        <button
          type="button"
          onClick={() => setSubTab('prices')}
          className={`flex items-center space-x-2 px-4 py-2 rounded-xl text-xs sm:text-sm font-bold transition ${
            subTab === 'prices'
              ? 'bg-krishi-700 text-white shadow-xs'
              : 'text-stone-700 hover:bg-stone-100'
          }`}
        >
          <TrendingUp className="w-4 h-4" />
          <span>{t.market.tabPrices}</span>
        </button>

        <button
          type="button"
          onClick={() => setSubTab('quality')}
          className={`flex items-center space-x-2 px-4 py-2 rounded-xl text-xs sm:text-sm font-bold transition ${
            subTab === 'quality'
              ? 'bg-krishi-700 text-white shadow-xs'
              : 'text-stone-700 hover:bg-stone-100'
          }`}
        >
          <Award className="w-4 h-4" />
          <span>{t.market.tabQuality}</span>
        </button>
      </div>

      {subTab === 'quality' ? (
        <ProduceQualityPanel language={language} currentUser={currentUser} />
      ) : (
        <>
          {/* Header */}
          <div className="bg-white p-6 rounded-2xl border border-stone-200 shadow-sm flex items-center justify-between">
            <div className="flex items-center space-x-3">
              <div className="w-12 h-12 rounded-xl bg-krishi-100 flex items-center justify-center text-krishi-800">
                <TrendingUp className="w-6 h-6" />
              </div>
              <div>
                <h2 className="text-xl font-bold text-stone-900">{t.market.title}</h2>
                <p className="text-sm text-stone-500">{t.market.subtitle}</p>
              </div>
            </div>

            <button
              onClick={handleRefreshPrices}
              disabled={isLoading}
              className="flex items-center space-x-1 px-3 py-1.5 rounded-lg text-xs bg-stone-100 hover:bg-stone-200 disabled:opacity-60 text-stone-700 font-medium transition"
            >
              <RefreshCw className={`w-3.5 h-3.5 ${isLoading ? 'animate-spin' : ''}`} />
              <span className="hidden sm:inline">ನವೀಕರಿಸಿ</span>
            </button>
          </div>

          {errorMsg && (
            <div className="p-3 bg-rose-50 border border-rose-200 rounded-xl flex items-center space-x-2 text-xs text-rose-800">
              <AlertCircle className="w-4 h-4 text-rose-600 shrink-0" />
              <span>{errorMsg}</span>
            </div>
          )}

          {syncNote && (
            <div className="p-3 bg-sky-50 border border-sky-200 rounded-xl text-xs text-sky-900">
              {syncNote}
            </div>
          )}

          {/* Search & Filter Bar */}
          <div className="bg-white p-4 rounded-2xl border border-stone-200 shadow-sm">
            <form onSubmit={handleSearchSubmit} className="flex flex-col sm:flex-row gap-3">
              <div className="relative flex-1">
                <Search className="w-4 h-4 text-stone-400 absolute left-3 top-3" />
                <input
                  type="text"
                  value={searchTerm}
                  onChange={(e) => setSearchTerm(e.target.value)}
                  placeholder={t.market.searchPlaceholder}
                  className="w-full pl-9 pr-4 py-2 bg-stone-50 border border-stone-200 rounded-xl text-sm outline-none focus:border-krishi-500 focus:bg-white text-stone-900"
                />
              </div>

              <div className="sm:w-60">
                <select
                  value={selectedDistrict}
                  onChange={(e) => setSelectedDistrict(e.target.value)}
                  className="w-full px-3 py-2 bg-stone-50 border border-stone-200 rounded-xl text-sm text-stone-900"
                >
                  <option value="All">ಎಲ್ಲಾ ಜಿಲ್ಲೆಗಳು (All Districts)</option>
                  <option value="Mandya">Mandya (ಮಂಡ್ಯ)</option>
                  <option value="Mysuru">Mysuru (ಮೈಸೂರು)</option>
                  <option value="Kalaburagi">Kalaburagi (ಕಲಬುರಗಿ)</option>
                  <option value="Kolar">Kolar (ಕೋಲಾರ)</option>
                  <option value="Bengaluru Urban">Bengaluru Urban (ಬೆಂಗಳೂರು)</option>
                  <option value="Tumakuru">Tumakuru (ತುಮಕೂರು)</option>
                </select>
              </div>

              <button
                type="submit"
                className="bg-krishi-700 hover:bg-krishi-800 text-white font-medium px-5 py-2 rounded-xl text-sm transition"
              >
                ಹುಡುಕಿ
              </button>
            </form>
          </div>

          {/* Market Prices Table / Grid */}
          {isLoading ? (
            <div className="text-center py-12 text-stone-500 text-sm">
              ಮಾರುಕಟ್ಟೆ ದರಗಳನ್ನು ಪರಿಶೀಲಿಸಲಾಗುತ್ತಿದೆ...
            </div>
          ) : prices.length === 0 ? (
            <div className="bg-white p-12 text-center rounded-2xl border border-stone-200 text-stone-500 text-sm">
              ಯಾವುದೇ ದರ ದಾಖಲೆಗಳು ಕಂಡುಬಂದಿಲ್ಲ. ಫಾರ್ಮ್‌ಬ್ರಿಡ್ಜ್ AI ಕೃತಕ ದರಗಳನ್ನು ಸೃಷ್ಟಿಸುವುದಿಲ್ಲ.
            </div>
          ) : (
            <div className="bg-white rounded-2xl border border-stone-200 shadow-xs overflow-hidden">
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="bg-stone-50 border-b border-stone-200 text-stone-600 uppercase font-semibold">
                    <tr>
                      <th className="py-3 px-4">{t.market.commodity}</th>
                      <th className="py-3 px-4">{t.market.marketCenter}</th>
                      <th className="py-3 px-4">ಜಿಲ್ಲೆ (District)</th>
                      <th className="py-3 px-4 text-right">{t.market.minPrice}</th>
                      <th className="py-3 px-4 text-right font-bold text-krishi-900">{t.market.modalPrice}</th>
                      <th className="py-3 px-4 text-right">{t.market.maxPrice}</th>
                      <th className="py-3 px-4 text-right">{t.market.date}</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-stone-100">
                    {prices.map((p) => (
                      <tr key={p.id} className="hover:bg-stone-50/70 transition">
                        <td className="py-3.5 px-4 font-semibold text-stone-900">
                          <div>{language === 'kn' ? (p.commodity_name_kn || p.commodity_name) : p.commodity_name}</div>
                          <span className="text-[11px] font-normal text-stone-400">ತಳಿ: {p.variety}</span>
                        </td>
                        <td className="py-3.5 px-4 text-stone-700">{p.market_center}</td>
                        <td className="py-3.5 px-4 text-stone-600">{p.district}</td>
                        <td className="py-3.5 px-4 text-right text-stone-500 font-mono">₹{p.min_price}</td>
                        <td className="py-3.5 px-4 text-right font-bold text-krishi-800 text-sm font-mono bg-krishi-50/50">
                          ₹{p.modal_price}
                          <span className="block text-[10px] font-normal text-stone-400">{p.price_unit}</span>
                        </td>
                        <td className="py-3.5 px-4 text-right text-stone-500 font-mono">₹{p.max_price}</td>
                        <td className="py-3.5 px-4 text-right text-stone-500">{p.observation_date}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              <div className="p-3 bg-stone-50 border-t border-stone-200 text-[11px] text-stone-500 flex items-center justify-between flex-wrap gap-2">
                <span className="flex items-center space-x-1">
                  <ShieldCheck className="w-3.5 h-3.5 text-krishi-600" />
                  <span>ಅಧಿಕೃತ ಮೂಲ: AGMARKNET & ಕರ್ನಾಟಕ ರಾಜ್ಯ ಕೃಷಿ ಮಾರಾಟ ಮಂಡಳಿ</span>
                </span>
                <span>ದರ ಘಟಕ: ₹ ಪ್ರತಿ ಕ್ವಿಂಟಾಲ್ • {t.quality.marketContextDisclaimer}</span>
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
};
