import React, { useEffect, useState } from 'react';
import {
  ShieldCheck,
  ShieldAlert,
  FileText,
  ExternalLink,
  Copy,
  Check,
  Download,
  QrCode,
  MapPin,
  Calendar,
  Scale,
  ArrowLeft,
  Languages,
  Sprout,
  Info,
  AlertTriangle,
} from 'lucide-react';
import {
  Language,
  PublicProduceLot,
  ProduceLotPrivate,
  CriterionEvaluationItem,
} from '../types';
import { translations } from '../i18n/translations';
import { getPublicProduceLot } from '../services/api';

interface PublicLotViewProps {
  shareToken?: string;
  initialLot?: PublicProduceLot | ProduceLotPrivate | null;
  language: Language;
  setLanguage?: (lang: Language) => void;
  onClose?: () => void;
  isStandalone?: boolean;
}

function getLocalizedCriterionLabel(c: CriterionEvaluationItem, lang: Language): string {
  if (lang === 'kn') return c.label_kn || c.label_en;
  if (lang === 'hi') return c.label_hi || c.label_en;
  return c.label_en;
}

function getLocalizedCriterionExplanation(c: CriterionEvaluationItem, lang: Language): string {
  if (lang === 'kn') return c.explanation_kn || c.explanation_en;
  if (lang === 'hi') return c.explanation_hi || c.explanation_en;
  return c.explanation_en;
}

function getLocalizedIndicativeGrade(grade: string, lang: Language): string {
  if (lang === 'en') return grade;
  if (grade.startsWith('Extra Class')) {
    return lang === 'kn'
      ? 'ಎಕ್ಸ್‌ಟ್ರಾ ಕ್ಲಾಸ್ (Extra Class — ಸೂಚ್ಯ)'
      : 'एक्स्ट्रा क्लास (Extra Class — संकेतक)';
  }
  if (grade.startsWith('Class I ')) {
    return lang === 'kn'
      ? 'ಕ್ಲಾಸ್ I (Class I — ಸೂಚ್ಯ)'
      : 'क्लास I (Class I — संकेतक)';
  }
  if (grade.startsWith('Class II')) {
    return lang === 'kn'
      ? 'ಕ್ಲಾಸ್ II (Class II — ಸೂಚ್ಯ)'
      : 'क्लास II (Class II — संकेतक)';
  }
  if (grade.startsWith('Below Minimum')) {
    return lang === 'kn'
      ? 'ಕನಿಷ್ಠ ಮಾನದಂಡಕ್ಕಿಂತ ಕಡಿಮೆ (ವಿಂಗಡಣೆ ಅಗತ್ಯ)'
      : 'न्यूनतम मानक से कम (छंटाई आवश्यक)';
  }
  if (grade.startsWith('Incomplete')) {
    return lang === 'kn' ? 'ಅಪೂರ್ಣ ವಿವರಗಳು' : 'अधूरा विवरण';
  }
  return grade;
}

export const PublicLotView: React.FC<PublicLotViewProps> = ({
  shareToken,
  initialLot,
  language,
  setLanguage,
  onClose,
  isStandalone = false,
}) => {
  const t = translations[language];
  const q = t.quality;
  const [lot, setLot] = useState<PublicProduceLot | ProduceLotPrivate | null>(initialLot || null);
  const [loading, setLoading] = useState(!initialLot && Boolean(shareToken));
  const [error, setError] = useState<string>('');
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    if (initialLot) {
      setLot(initialLot);
      setLoading(false);
      return;
    }
    if (!shareToken) return;
    setLoading(true);
    setError('');
    getPublicProduceLot(shareToken)
      .then((data) => setLot(data))
      .catch((err: any) => setError(err?.message || q.lotNotFound))
      .finally(() => setLoading(false));
  }, [shareToken, initialLot]);

  const shareUrl =
    typeof window !== 'undefined' && lot
      ? `${window.location.origin}/?lot=${encodeURIComponent(lot.share_token)}`
      : '';

  const handleCopy = async () => {
    if (!shareUrl) return;
    try {
      await navigator.clipboard.writeText(shareUrl);
      setCopied(true);
      setTimeout(() => setCopied(false), 2500);
    } catch {
      // Fallback ignored if clipboard blocked
    }
  };

  const handleDownloadQr = () => {
    if (!lot?.qr_svg) return;
    const blob = new Blob([lot.qr_svg], { type: 'image/svg+xml;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${lot.lot_code}_qr.svg`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  };

  const tierBadge = (tier: CriterionEvaluationItem['tier_result']) => {
    switch (tier) {
      case 'PASS_EXTRA':
        return (
          <span className="px-2 py-0.5 rounded-full text-[11px] font-bold bg-emerald-50 text-emerald-800 border border-emerald-200">
            {q.tierExtra}
          </span>
        );
      case 'PASS_CLASS_I':
        return (
          <span className="px-2 py-0.5 rounded-full text-[11px] font-bold bg-sky-50 text-sky-800 border border-sky-200">
            {q.tierClass1}
          </span>
        );
      case 'PASS_CLASS_II':
        return (
          <span className="px-2 py-0.5 rounded-full text-[11px] font-bold bg-amber-50 text-amber-800 border border-amber-200">
            {q.tierClass2}
          </span>
        );
      case 'BELOW_MINIMUM':
        return (
          <span className="px-2 py-0.5 rounded-full text-[11px] font-bold bg-rose-50 text-rose-800 border border-rose-200">
            {q.tierBelow}
          </span>
        );
      default:
        return (
          <span className="px-2 py-0.5 rounded-full text-[11px] font-semibold bg-stone-100 text-stone-600 border border-stone-200">
            {q.tierMissing}
          </span>
        );
    }
  };

  const renderEvidenceBanner = (currentLot: PublicProduceLot | ProduceLotPrivate) => {
    if (currentLot.evidence_status === 'INDEPENDENTLY_VERIFIED') {
      return (
        <div className="bg-emerald-50 border border-emerald-300 rounded-2xl p-4 flex items-start space-x-3">
          <ShieldCheck className="w-5 h-5 text-emerald-700 shrink-0 mt-0.5" />
          <div className="text-xs text-emerald-900 space-y-1">
            <div className="font-bold text-sm">{q.verifiedBadge}</div>
            <div>
              {currentLot.verified_by_name} ({currentLot.verified_by_role})
              {currentLot.verification_reference ? ` • Ref: ${currentLot.verification_reference}` : ''}
              {currentLot.verified_at ? ` • ${new Date(currentLot.verified_at).toLocaleDateString()}` : ''}
            </div>
          </div>
        </div>
      );
    }

    if (currentLot.evidence_status === 'DOCUMENT_SUPPORTED') {
      return (
        <div className="bg-amber-50 border border-amber-300 rounded-2xl p-4 flex items-start space-x-3">
          <FileText className="w-5 h-5 text-amber-700 shrink-0 mt-0.5" />
          <div className="text-xs text-amber-950 space-y-1">
            <div className="font-bold text-sm">{q.docSupportedBadge}</div>
            <p className="text-amber-900">
              {language === 'en' ? currentLot.evidence_label : ''}
              {'supporting_document_category' in currentLot && currentLot.supporting_document_category
                ? `${language === 'en' ? ' ' : ''}(${currentLot.supporting_document_category})`
                : ''}
            </p>
          </div>
        </div>
      );
    }

    return (
      <div className="bg-amber-50/90 border border-amber-200 rounded-2xl p-4 flex items-start space-x-3">
        <ShieldAlert className="w-5 h-5 text-amber-700 shrink-0 mt-0.5" />
        <div className="text-xs text-amber-950 space-y-1">
          <div className="font-bold text-sm">{q.selfReportedBadge}</div>
          {language === 'en' && <p className="text-amber-900">{currentLot.evidence_label}</p>}
        </div>
      </div>
    );
  };

  const content = (
    <div className="max-w-4xl mx-auto space-y-5 text-stone-900">
      {/* Top Action Bar */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center space-x-2.5">
          {isStandalone && (
            <div className="w-9 h-9 rounded-xl bg-krishi-800 text-white flex items-center justify-center">
              <Sprout className="w-5 h-5" />
            </div>
          )}
          <div>
            <h1 className="text-lg sm:text-xl font-bold text-stone-900">{q.publicPageTitle}</h1>
            {lot && <p className="text-xs text-stone-500 font-mono">{lot.lot_code}</p>}
          </div>
        </div>

        <div className="flex items-center space-x-2">
          {setLanguage && (
            <div className="flex items-center space-x-1 bg-stone-100 border border-stone-200 p-1 rounded-xl">
              <Languages className="w-3.5 h-3.5 text-krishi-700 ml-1" />
              {(['kn', 'en', 'hi'] as Language[]).map((langCode) => (
                <button
                  key={langCode}
                  type="button"
                  onClick={() => setLanguage(langCode)}
                  className={`px-2 py-1 rounded-lg text-xs font-bold transition ${
                    language === langCode
                      ? 'bg-krishi-700 text-white'
                      : 'text-stone-600 hover:text-stone-900'
                  }`}
                >
                  {langCode === 'kn' ? 'ಕನ್ನಡ' : langCode === 'en' ? 'EN' : 'हिन्दी'}
                </button>
              ))}
            </div>
          )}
          {onClose && (
            <button
              type="button"
              onClick={onClose}
              className="inline-flex items-center space-x-1.5 px-3 py-2 rounded-xl text-xs font-bold bg-stone-100 hover:bg-stone-200 text-stone-800 transition"
            >
              <ArrowLeft className="w-3.5 h-3.5" />
              <span>{q.backToAppBtn}</span>
            </button>
          )}
        </div>
      </div>

      {loading ? (
        <div className="bg-white rounded-2xl border border-stone-200 p-10 text-center text-sm text-stone-500">
          {q.loadingLot}
        </div>
      ) : error || !lot ? (
        <div className="bg-white rounded-2xl border border-rose-200 p-10 text-center text-sm text-rose-700">
          {error || q.lotNotFound}
        </div>
      ) : (
        <>
          {/* Provenance Banner */}
          {renderEvidenceBanner(lot)}

          {/* Core Provenance & QR Split */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
            <div className="md:col-span-2 bg-white rounded-2xl border border-stone-200 p-5 shadow-xs space-y-4">
              <div className="flex flex-wrap items-start justify-between gap-2 border-b border-stone-100 pb-3">
                <div>
                  <span className="text-xs font-bold uppercase tracking-wider text-krishi-700">
                    {lot.commodity}
                  </span>
                  <h2 className="text-2xl font-extrabold text-stone-900">{lot.variety}</h2>
                </div>
                <div className="text-right">
                  <span className="block text-[11px] text-stone-500">{q.indicativeGradeLabel}</span>
                  <span className="inline-block mt-0.5 px-3 py-1 rounded-full text-xs font-bold bg-krishi-50 text-krishi-900 border border-krishi-200">
                    {getLocalizedIndicativeGrade(lot.indicative_grade, language)}
                  </span>
                </div>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs">
                <div className="bg-stone-50 p-3 rounded-xl border border-stone-200">
                  <div className="flex items-center space-x-1 text-stone-500 mb-1">
                    <MapPin className="w-3.5 h-3.5 text-krishi-700" />
                    <span>{q.approxOriginLabel}</span>
                  </div>
                  <div className="font-bold text-stone-900">
                    {lot.approximate_origin_district}, {lot.approximate_origin_state}
                  </div>
                </div>

                <div className="bg-stone-50 p-3 rounded-xl border border-stone-200">
                  <div className="flex items-center space-x-1 text-stone-500 mb-1">
                    <Calendar className="w-3.5 h-3.5 text-krishi-700" />
                    <span>{q.harvestDateLabel}</span>
                  </div>
                  <div className="font-bold text-stone-900 font-mono">{lot.harvest_date}</div>
                </div>

                <div className="bg-stone-50 p-3 rounded-xl border border-stone-200">
                  <div className="flex items-center space-x-1 text-stone-500 mb-1">
                    <Scale className="w-3.5 h-3.5 text-krishi-700" />
                    <span>{q.quantityLabel}</span>
                  </div>
                  <div className="font-bold text-stone-900">
                    {lot.quantity_value ? `${lot.quantity_value} ${lot.quantity_unit}` : '—'}
                  </div>
                </div>
              </div>

              {lot.evidence_notes && (
                <div className="text-xs bg-stone-50 border border-stone-200 rounded-xl p-3 text-stone-700">
                  <strong className="text-stone-900">{q.notesLabel}:</strong> {lot.evidence_notes}
                </div>
              )}

              {/* Standard Reference */}
              <div className="bg-krishi-50/50 border border-krishi-200 rounded-xl p-3.5 text-xs space-y-1.5">
                <div className="font-bold text-krishi-950 flex items-center justify-between flex-wrap gap-2">
                  <span>
                    {q.standardRefTitle}: {lot.standard_code}
                  </span>
                  <a
                    href={lot.standard_source_url}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center space-x-1 text-krishi-700 hover:underline font-semibold"
                  >
                    <span>{q.viewSource}</span>
                    <ExternalLink className="w-3 h-3" />
                  </a>
                </div>
                <p className="text-stone-700">{lot.standard_title}</p>
                <p className="text-[11px] text-stone-500">
                  {q.publishedLabel}: {lot.standard_version}
                  {'standard_license_info' in lot && lot.standard_license_info
                    ? ` • ${q.licenseLabel}: ${lot.standard_license_info}`
                    : ''}
                </p>
              </div>
            </div>

            {/* QR & Share Card */}
            <div className="bg-white rounded-2xl border border-stone-200 p-5 shadow-xs flex flex-col items-center justify-between space-y-3 text-center">
              <div className="flex items-center space-x-1.5 text-xs font-bold text-stone-700">
                <QrCode className="w-4 h-4 text-krishi-700" />
                <span>{lot.lot_code}</span>
              </div>

              {lot.qr_svg && (
                <div className="p-2 bg-white border border-stone-200 rounded-xl shadow-xs">
                  <img
                    src={`data:image/svg+xml;utf8,${encodeURIComponent(lot.qr_svg)}`}
                    alt={`QR code for ${lot.lot_code}`}
                    className="w-40 h-40 mx-auto"
                  />
                </div>
              )}

              <div className="w-full space-y-2">
                <button
                  type="button"
                  onClick={handleCopy}
                  className="w-full flex items-center justify-center space-x-1.5 px-3 py-2 rounded-xl text-xs font-bold bg-krishi-700 hover:bg-krishi-800 text-white transition"
                >
                  {copied ? <Check className="w-3.5 h-3.5" /> : <Copy className="w-3.5 h-3.5" />}
                  <span>{copied ? q.copiedMsg : q.copyLinkBtn}</span>
                </button>
                {lot.qr_svg && (
                  <button
                    type="button"
                    onClick={handleDownloadQr}
                    className="w-full flex items-center justify-center space-x-1.5 px-3 py-2 rounded-xl text-xs font-semibold bg-stone-100 hover:bg-stone-200 text-stone-800 transition"
                  >
                    <Download className="w-3.5 h-3.5" />
                    <span>{q.downloadQrBtn}</span>
                  </button>
                )}
              </div>

              <p className="text-[11px] text-stone-500 leading-relaxed flex items-start space-x-1 text-left">
                <AlertTriangle className="w-3.5 h-3.5 text-amber-600 shrink-0 mt-0.5" />
                <span>{q.qrDisclaimer}</span>
              </p>
            </div>
          </div>

          {/* Transparent Criterion-by-Criterion Evaluation */}
          <div className="bg-white rounded-2xl border border-stone-200 p-5 shadow-xs space-y-3">
            <h3 className="text-sm font-bold text-stone-900">{q.criteriaBreakdownTitle}</h3>
            <div className="divide-y divide-stone-100">
              {lot.criteria_evaluation.map((c) => (
                <div key={c.key} className="py-3 flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                  <div className="space-y-0.5">
                    <div className="text-xs font-bold text-stone-900">
                      {getLocalizedCriterionLabel(c, language)}
                    </div>
                    <div className="text-xs text-stone-600">
                      {getLocalizedCriterionExplanation(c, language)}
                    </div>
                    <div className="text-[11px] text-stone-400">
                      {c.standard_clause_ref}
                    </div>
                  </div>
                  <div className="shrink-0 self-start sm:self-center">
                    {tierBadge(c.tier_result)}
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Context-only AGMARKNET Market Price Snapshot */}
          {lot.market_context_snapshot && (
            <div className="bg-stone-50 rounded-2xl border border-stone-200 p-4 space-y-2 text-xs">
              <div className="flex items-center space-x-1.5 font-bold text-stone-800">
                <Info className="w-4 h-4 text-krishi-700" />
                <span>{q.marketContextTitle}</span>
              </div>
              {lot.market_context_snapshot.modal_price ? (
                <div className="text-stone-700">
                  <strong>{lot.market_context_snapshot.commodity_matched}</strong> —{' '}
                  {lot.market_context_snapshot.market_center} ({lot.market_context_snapshot.district}):{' '}
                  Modal <strong className="font-mono">₹{lot.market_context_snapshot.modal_price}</strong>{' '}
                  {lot.market_context_snapshot.price_unit} (Min ₹{lot.market_context_snapshot.min_price} – Max ₹
                  {lot.market_context_snapshot.max_price}) • {lot.market_context_snapshot.observation_date}
                </div>
              ) : (
                <div className="text-stone-500">{lot.market_context_snapshot.source}</div>
              )}
              <p className="text-[11px] text-stone-500">{q.marketContextDisclaimer}</p>
            </div>
          )}
        </>
      )}
    </div>
  );

  if (isStandalone) {
    return (
      <div className="min-h-screen bg-stone-100 p-4 sm:p-8">
        {content}
      </div>
    );
  }

  return content;
};
