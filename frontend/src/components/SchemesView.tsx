import React, { useState, useEffect } from 'react';
import { ShieldCheck, CheckCircle2, XCircle, AlertCircle, HelpCircle, ExternalLink, RefreshCw, FileText } from 'lucide-react';
import { Language, SchemeResult } from '../types';
import { translations } from '../i18n/translations';
import { getSchemesAssessment } from '../services/api';

interface SchemesViewProps {
  language: Language;
}

export const SchemesView: React.FC<SchemesViewProps> = ({ language }) => {
  const t = translations[language];
  const [schemes, setSchemes] = useState<SchemeResult[]>([]);
  const [disclaimer, setDisclaimer] = useState('');
  const [isLoading, setIsLoading] = useState(true);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const fetchAssessment = async () => {
    setIsLoading(true);
    setErrorMsg(null);
    try {
      const data = await getSchemesAssessment();
      if (data) {
        setSchemes(data.schemes || []);
        setDisclaimer(data.disclaimer || '');
      }
    } catch (e: any) {
      setErrorMsg(e?.message || 'Unable to load government schemes assessment.');
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchAssessment();
  }, []);

  const getStatusBadge = (status: string) => {
    switch (status) {
      case 'POTENTIALLY_ELIGIBLE':
        return (
          <span className="inline-flex items-center px-2.5 py-1 rounded-full text-xs font-bold bg-emerald-100 text-emerald-800 border border-emerald-300">
            <CheckCircle2 className="w-3.5 h-3.5 mr-1 text-emerald-600" />
            {t.schemes.eligible}
          </span>
        );
      case 'POTENTIALLY_INELIGIBLE':
        return (
          <span className="inline-flex items-center px-2.5 py-1 rounded-full text-xs font-bold bg-rose-100 text-rose-800 border border-rose-300">
            <XCircle className="w-3.5 h-3.5 mr-1 text-rose-600" />
            {t.schemes.ineligible}
          </span>
        );
      default:
        return (
          <span className="inline-flex items-center px-2.5 py-1 rounded-full text-xs font-bold bg-amber-100 text-amber-800 border border-amber-300">
            <HelpCircle className="w-3.5 h-3.5 mr-1 text-amber-600" />
            {t.schemes.moreInfo}
          </span>
        );
    }
  };

  return (
    <div className="max-w-5xl mx-auto space-y-6">
      {/* Header */}
      <div className="bg-white p-6 rounded-2xl border border-stone-200 shadow-sm flex items-center justify-between">
        <div className="flex items-center space-x-3">
          <div className="w-12 h-12 rounded-xl bg-krishi-100 flex items-center justify-center text-krishi-800">
            <ShieldCheck className="w-6 h-6" />
          </div>
          <div>
            <h2 className="text-xl font-bold text-stone-900">{t.schemes.title}</h2>
            <p className="text-sm text-stone-500">{t.schemes.subtitle}</p>
          </div>
        </div>

        <button
          onClick={fetchAssessment}
          disabled={isLoading}
          className="flex items-center space-x-1.5 px-3 py-1.5 rounded-lg text-xs bg-stone-100 hover:bg-stone-200 text-stone-700 font-medium transition"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${isLoading ? 'animate-spin' : ''}`} />
          <span className="hidden sm:inline">{t.schemes.checkEligibility}</span>
        </button>
      </div>

      {errorMsg && (
        <div className="p-3 bg-rose-50 border border-rose-200 rounded-xl flex items-center space-x-2 text-xs text-rose-800">
          <AlertCircle className="w-4 h-4 text-rose-600 shrink-0" />
          <span>{errorMsg}</span>
        </div>
      )}

      {isLoading ? (
        <div className="text-center py-12 text-stone-500 text-sm">
          ಸರ್ಕಾರಿ ಯೋಜನೆಗಳ ಅರ್ಹತಾ ನಿಯಮಗಳನ್ನು ಮೌಲ್ಯಮಾಪನ ಮಾಡಲಾಗುತ್ತಿದೆ...
        </div>
      ) : (
        <div className="space-y-5">
          {schemes.map((scheme) => (
            <div
              key={scheme.scheme_id}
              className="bg-white rounded-2xl border border-stone-200 shadow-xs overflow-hidden"
            >
              {/* Scheme Header */}
              <div className="p-5 sm:p-6 bg-stone-50/70 border-b border-stone-100 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                <div>
                  <h3 className="font-bold text-base sm:text-lg text-stone-900">
                    {language === 'kn' ? scheme.scheme_name_kn : scheme.scheme_name}
                  </h3>
                  <p className="text-xs text-stone-500 mt-0.5">
                    {scheme.administering_authority} • ಕೊನೆಯ ಪರಿಶೀಲನೆ: {scheme.last_verified_date}
                  </p>
                </div>
                <div>{getStatusBadge(scheme.overall_status)}</div>
              </div>

              {/* Scheme Body */}
              <div className="p-5 sm:p-6 space-y-4 text-xs">
                {/* Benefits */}
                <div className="bg-krishi-50/60 border border-krishi-200/60 p-3.5 rounded-xl">
                  <span className="font-semibold text-krishi-900 block mb-1">{t.schemes.benefits}</span>
                  <p className="text-stone-700 leading-relaxed">{scheme.benefits_summary}</p>
                </div>

                {/* Explicit Rule Conditions Evaluation */}
                <div>
                  <span className="font-bold text-stone-800 uppercase tracking-wider block mb-2 text-[11px]">
                    ಅರ್ಹತಾ ಷರತ್ತುಗಳ ಪರಿಶೀಲನೆ (Rule-Based Evaluation):
                  </span>
                  <div className="space-y-2">
                    {scheme.conditions.map((cond, idx) => (
                      <div
                        key={idx}
                        className={`p-3 rounded-lg border flex items-start space-x-2.5 ${
                          cond.status === 'SATISFIED'
                            ? 'bg-emerald-50/50 border-emerald-200 text-emerald-900'
                            : cond.status === 'NOT_SATISFIED'
                            ? 'bg-rose-50/50 border-rose-200 text-rose-900'
                            : 'bg-amber-50/50 border-amber-200 text-amber-900'
                        }`}
                      >
                        {cond.status === 'SATISFIED' ? (
                          <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0 mt-0.5" />
                        ) : cond.status === 'NOT_SATISFIED' ? (
                          <XCircle className="w-4 h-4 text-rose-600 shrink-0 mt-0.5" />
                        ) : (
                          <AlertCircle className="w-4 h-4 text-amber-600 shrink-0 mt-0.5" />
                        )}
                        <div>
                          <div className="font-semibold">{cond.description}</div>
                          <div className="text-[11px] opacity-80 mt-0.5">{cond.explanation}</div>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>

                {/* Required Documents */}
                {scheme.required_documents && scheme.required_documents.length > 0 && (
                  <div className="pt-2">
                    <span className="font-bold text-stone-800 uppercase tracking-wider block mb-1.5 text-[11px]">
                      {t.schemes.documents}
                    </span>
                    <div className="flex flex-wrap gap-2">
                      {scheme.required_documents.map((doc, dIdx) => (
                        <span
                          key={dIdx}
                          className="bg-stone-100 text-stone-700 px-2.5 py-1 rounded-md text-[11px] font-medium border border-stone-200 flex items-center space-x-1"
                        >
                          <FileText className="w-3 h-3 text-stone-400" />
                          <span>{doc}</span>
                        </span>
                      ))}
                    </div>
                  </div>
                )}

                {/* Application Link */}
                {scheme.official_url && (
                  <div className="pt-3 border-t border-stone-100 flex items-center justify-between">
                    <span className="text-[11px] text-stone-400">
                      ಅರ್ಜಿ ಸಲ್ಲಿಕೆ: ಸ್ಥಳೀಯ ರೈತ ಸಂಪರ್ಕ ಕೇಂದ್ರ (RSK) ಅಥವಾ ಆನ್‌ಲೈನ್ ಪೋರ್ಟಲ್
                    </span>
                    <a
                      href={scheme.official_url}
                      target="_blank"
                      rel="noreferrer"
                      className="text-krishi-700 hover:text-krishi-900 font-semibold inline-flex items-center space-x-1 hover:underline"
                    >
                      <span>{t.schemes.officialLink}</span>
                      <ExternalLink className="w-3 h-3" />
                    </a>
                  </div>
                )}
              </div>
            </div>
          ))}

          {/* Official Rule Notice */}
          {disclaimer && (
            <div className="bg-stone-50 border border-stone-200 p-4 rounded-xl text-xs text-stone-500 leading-relaxed">
              <strong>ಅಧಿಕೃತ ಸೂಚನೆ (Notice):</strong> {disclaimer}
            </div>
          )}
        </div>
      )}
    </div>
  );
};
