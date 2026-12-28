import React, { useState, useEffect } from 'react';
import { MapPin, Phone, CheckCircle, AlertCircle } from 'lucide-react';
import { Language } from '../types';
import { translations } from '../i18n/translations';
import { getNearbyServices } from '../services/api';

interface NearbyViewProps {
  language: Language;
}

export const NearbyView: React.FC<NearbyViewProps> = ({ language }) => {
  const t = translations[language];
  const [services, setServices] = useState<any[]>([]);
  const [selectedDistrict, setSelectedDistrict] = useState('Mandya');
  const [selectedType, setSelectedType] = useState('All');
  const [isLoading, setIsLoading] = useState(true);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const fetchServices = async () => {
    setIsLoading(true);
    setErrorMsg(null);
    try {
      const data = await getNearbyServices(
        selectedDistrict === 'All' ? undefined : selectedDistrict,
        selectedType === 'All' ? undefined : selectedType
      );
      setServices(data || []);
    } catch (e: any) {
      setErrorMsg(e?.message || 'Unable to load agricultural directory.');
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchServices();
  }, [selectedDistrict, selectedType]);

  return (
    <div className="max-w-5xl mx-auto space-y-6">
      {/* Header */}
      <div className="bg-white p-6 rounded-2xl border border-stone-200 shadow-sm flex items-center justify-between">
        <div className="flex items-center space-x-3">
          <div className="w-12 h-12 rounded-xl bg-krishi-100 flex items-center justify-center text-krishi-800">
            <MapPin className="w-6 h-6" />
          </div>
          <div>
            <h2 className="text-xl font-bold text-stone-900">{t.services.title}</h2>
            <p className="text-sm text-stone-500">{t.services.subtitle}</p>
          </div>
        </div>
      </div>

      {/* Filter Row */}
      <div className="bg-white p-4 rounded-2xl border border-stone-200 shadow-sm flex flex-col sm:flex-row gap-3">
        <div className="flex-1">
          <label className="block text-xs font-medium text-stone-600 mb-1">ಜಿಲ್ಲೆ (District)</label>
          <select
            value={selectedDistrict}
            onChange={(e) => setSelectedDistrict(e.target.value)}
            className="w-full px-3 py-2 bg-stone-50 border border-stone-200 rounded-xl text-sm"
          >
            <option value="All">ಎಲ್ಲಾ ಜಿಲ್ಲೆಗಳು (All)</option>
            <option value="Mandya">Mandya (ಮಂಡ್ಯ)</option>
            <option value="Mysuru">Mysuru (ಮೈಸೂರು)</option>
            <option value="Bengaluru Urban">Bengaluru Urban (ಬೆಂಗಳೂರು)</option>
          </select>
        </div>

        <div className="flex-1">
          <label className="block text-xs font-medium text-stone-600 mb-1">{t.services.filterType}</label>
          <select
            value={selectedType}
            onChange={(e) => setSelectedType(e.target.value)}
            className="w-full px-3 py-2 bg-stone-50 border border-stone-200 rounded-xl text-sm"
          >
            <option value="All">ಎಲ್ಲಾ ಕೇಂದ್ರಗಳು (All Types)</option>
            <option value="Krishi Vigyan Kendra">Krishi Vigyan Kendra (KVK)</option>
            <option value="Soil Testing Laboratory">Soil Testing Lab (ಮಣ್ಣು ಪರೀಕ್ಷಾ ಕೇಂದ್ರ)</option>
            <option value="Raitha Samparka Kendra">Raitha Samparka Kendra (RSK)</option>
            <option value="APMC Market Yard">APMC Mandi (ಮಾರುಕಟ್ಟೆ ಯಾರ್ಡ್)</option>
          </select>
        </div>
      </div>

      {errorMsg && (
        <div className="p-3 bg-rose-50 border border-rose-200 rounded-xl flex items-center space-x-2 text-xs text-rose-800">
          <AlertCircle className="w-4 h-4 text-rose-600 shrink-0" />
          <span>{errorMsg}</span>
        </div>
      )}

      {/* Directory Grid */}
      {isLoading ? (
        <div className="text-center py-12 text-stone-500 text-sm">
          ಕೃಷಿ ಕೇಂದ್ರಗಳನ್ನು ಪರಿಶೀಲಿಸಲಾಗುತ್ತಿದೆ...
        </div>
      ) : services.length === 0 ? (
        <div className="bg-white p-12 text-center rounded-2xl border border-stone-200 text-stone-500 text-sm">
          ಯಾವುದೇ ಸೇವಾ ಕೇಂದ್ರಗಳು ಕಂಡುಬಂದಿಲ್ಲ.
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {services.map((item) => (
            <div
              key={item.id}
              className="bg-white p-5 rounded-2xl border border-stone-200 shadow-xs space-y-3 hover:border-krishi-300 transition"
            >
              <div className="flex items-start justify-between">
                <div>
                  <span className="text-[11px] font-semibold text-krishi-700 bg-krishi-50 px-2.5 py-0.5 rounded-full border border-krishi-200">
                    {item.service_type}
                  </span>
                  <h3 className="font-bold text-sm text-stone-900 mt-1.5">{item.name}</h3>
                </div>
                {item.verified && (
                  <span className="text-emerald-700 text-xs flex items-center font-semibold bg-emerald-50 px-2 py-0.5 rounded-full border border-emerald-200">
                    <CheckCircle className="w-3.5 h-3.5 mr-1 text-emerald-600" /> {t.services.verified}
                  </span>
                )}
              </div>

              <div className="text-xs text-stone-600 space-y-1.5 pt-2 border-t border-stone-100">
                <div className="flex items-start space-x-1.5">
                  <MapPin className="w-3.5 h-3.5 text-stone-400 shrink-0 mt-0.5" />
                  <span>{item.address}</span>
                </div>
                {item.phone && (
                  <div className="flex items-center space-x-1.5 text-krishi-800 font-medium">
                    <Phone className="w-3.5 h-3.5 text-stone-400 shrink-0" />
                    <a href={`tel:${item.phone}`} className="hover:underline">{item.phone}</a>
                  </div>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
