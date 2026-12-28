import React, { useEffect, useState } from 'react';
import {
  ShieldCheck,
  ShieldAlert,
  FileText,
  ExternalLink,
  PlusCircle,
  QrCode,
  Trash2,
  Eye,
  EyeOff,
  Copy,
  Check,
  AlertTriangle,
  Info,
  X,
  Pencil,
} from 'lucide-react';
import {
  Language,
  CommodityQualityStandard,
  ProduceLotPrivate,
  QualityCriterionDefinition,
  UploadedDocument,
} from '../types';
import { translations } from '../i18n/translations';
import {
  getProduceQualityStandards,
  getMyProduceLots,
  createProduceLot,
  updateProduceLot,
  deleteProduceLot,
  getDocuments,
} from '../services/api';
import { KARNATAKA_DISTRICTS, matchKarnatakaDistrict } from '../utils/karnatakaGeo';
import { PublicLotView } from './PublicLotView';

interface ProduceQualityPanelProps {
  language: Language;
  currentUser?: any;
}

const VARIETY_SUGGESTIONS: Record<string, string[]> = {
  Tomato: ['Arka Rakshak', 'Arka Samrat', 'Nattu / Local'],
  Onion: ['Bellary Red', 'Arka Kalyan', 'Bhima Super'],
  Mango: ['Alphonso (Badami)', 'Mallika', 'Totapuri', 'Kesar'],
  Banana: ['Yelakki Bale', 'Robusta', 'Grand Naine (G9)'],
  Pomegranate: ['Bhagwa', 'Kesar', 'Ganesh'],
  'Table Grapes': ['Thompson Seedless', 'Sonaka', 'Sharad Seedless'],
};

function todayIsoDate(): string {
  return new Date().toISOString().slice(0, 10);
}

function getCriterionLabel(c: QualityCriterionDefinition, lang: Language): string {
  if (lang === 'kn') return c.label_kn || c.label_en;
  if (lang === 'hi') return c.label_hi || c.label_en;
  return c.label_en;
}

function getCriterionGuidance(c: QualityCriterionDefinition, lang: Language): string {
  if (lang === 'kn') return c.guidance_kn || c.guidance_en;
  if (lang === 'hi') return c.guidance_hi || c.guidance_en;
  return c.guidance_en;
}

function getStandardNotes(std: CommodityQualityStandard, lang: Language): string {
  if (lang === 'kn') return std.notes_kn || std.notes_en;
  if (lang === 'hi') return std.notes_hi || std.notes_en;
  return std.notes_en;
}

function getCommodityLabel(std: CommodityQualityStandard, lang: Language): string {
  if (lang === 'kn') return `${std.commodity_kn} (${std.commodity})`;
  if (lang === 'hi') return `${std.commodity_hi} (${std.commodity})`;
  return std.commodity;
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
    return lang === 'kn'
      ? 'ಅಪೂರ್ಣ ವಿವರಗಳು'
      : 'अधूरा विवरण';
  }
  return grade;
}

export const ProduceQualityPanel: React.FC<ProduceQualityPanelProps> = ({
  language,
  currentUser,
}) => {
  const t = translations[language];
  const q = t.quality;

  const [standards, setStandards] = useState<CommodityQualityStandard[]>([]);
  const [lots, setLots] = useState<ProduceLotPrivate[]>([]);
  const [docs, setDocs] = useState<UploadedDocument[]>([]);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [errorMsg, setErrorMsg] = useState('');
  const [successMsg, setSuccessMsg] = useState('');

  // Form state
  const defaultDistrict =
    matchKarnatakaDistrict(currentUser?.district) || currentUser?.district || 'Mandya';
  const [selectedCommodity, setSelectedCommodity] = useState('Tomato');
  const [variety, setVariety] = useState('Arka Rakshak');
  const [harvestDate, setHarvestDate] = useState(todayIsoDate());
  const [quantityValue, setQuantityValue] = useState<string>('10');
  const [quantityUnit, setQuantityUnit] = useState('Quintals');
  const [district, setDistrict] = useState(defaultDistrict);
  const [stateName, setStateName] = useState(currentUser?.state || 'Karnataka');
  const [observations, setObservations] = useState<Record<string, any>>({});
  const [supportingDocId, setSupportingDocId] = useState<string>('');
  const [evidenceNotes, setEvidenceNotes] = useState('');
  const [isPublic, setIsPublic] = useState(true);

  // Preview / QR Modal & Edit state
  const [previewLot, setPreviewLot] = useState<ProduceLotPrivate | null>(null);
  const [copiedId, setCopiedId] = useState<number | null>(null);
  const [editingLotId, setEditingLotId] = useState<number | null>(null);

  const loadInitialData = async () => {
    setLoading(true);
    setErrorMsg('');
    try {
      const [stds, myLots, userDocs] = await Promise.all([
        getProduceQualityStandards(),
        getMyProduceLots(),
        getDocuments().catch(() => []),
      ]);
      setStandards(stds || []);
      setLots(myLots || []);
      setDocs(userDocs || []);
    } catch (err: any) {
      setErrorMsg(err?.message || 'Unable to load produce quality data.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadInitialData();
  }, []);

  const currentStandard = standards.find((s) => s.commodity === selectedCommodity) || standards[0];

  // Reset commodity-specific defaults when switching commodity (skip when hydrating an edit)
  useEffect(() => {
    if (!currentStandard || editingLotId !== null) return;
    const defaults: Record<string, any> = {};
    for (const c of currentStandard.criteria) {
      if (c.input_type === 'boolean') {
        defaults[c.key] = true;
      } else if (c.input_type === 'select' && c.options.length > 0) {
        defaults[c.key] = c.options[0].value;
      } else if (c.key === 'equatorial_diameter_mm') {
        defaults[c.key] = currentStandard.commodity === 'Tomato' ? 45 : 50;
      } else if (c.key === 'average_fruit_weight_g') {
        defaults[c.key] = 250;
      }
    }
    setObservations(defaults);
    const suggestions = VARIETY_SUGGESTIONS[currentStandard.commodity];
    if (suggestions && suggestions.length > 0) {
      setVariety(suggestions[0]);
    }
  }, [currentStandard?.commodity, editingLotId]);

  const handleStartEdit = (lot: ProduceLotPrivate) => {
    setEditingLotId(lot.id);
    setSelectedCommodity(lot.commodity);
    setVariety(lot.variety);
    setHarvestDate(lot.harvest_date);
    setQuantityValue(lot.quantity_value != null ? String(lot.quantity_value) : '');
    setQuantityUnit(lot.quantity_unit || 'Quintals');
    setDistrict(lot.approximate_origin_district);
    setStateName(lot.approximate_origin_state);
    setObservations({ ...(lot.quality_observations || {}) });
    setSupportingDocId(lot.supporting_document_id ? String(lot.supporting_document_id) : '');
    setEvidenceNotes(lot.evidence_notes || '');
    setIsPublic(lot.is_public);
    setErrorMsg('');
    setSuccessMsg('');
  };

  const handleCancelEdit = () => {
    setEditingLotId(null);
    setEvidenceNotes('');
    setSupportingDocId('');
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!currentStandard) return;
    setErrorMsg('');
    setSuccessMsg('');
    setSubmitting(true);

    try {
      const parsedQty = quantityValue.trim() ? Number(quantityValue) : null;
      if (editingLotId !== null) {
        const updated = await updateProduceLot(editingLotId, {
          variety: variety.trim(),
          harvest_date: harvestDate,
          quantity_value: parsedQty && Number.isFinite(parsedQty) ? parsedQty : null,
          quantity_unit: quantityUnit,
          approximate_origin_state: stateName.trim() || 'Karnataka',
          approximate_origin_district: district.trim() || 'Mandya',
          quality_observations: observations,
          evidence_notes: evidenceNotes.trim(),
          supporting_document_id: supportingDocId ? Number(supportingDocId) : null,
          clear_supporting_document: !supportingDocId,
          is_public: isPublic,
        });
        setLots((prev) => prev.map((item) => (item.id === editingLotId ? updated : item)));
        setEditingLotId(null);
        setEvidenceNotes('');
        setSupportingDocId('');
        setSuccessMsg(`${updated.lot_code} (${updated.indicative_grade})`);
      } else {
        const created = await createProduceLot({
          commodity: currentStandard.commodity,
          variety: variety.trim(),
          harvest_date: harvestDate,
          quantity_value: parsedQty && Number.isFinite(parsedQty) ? parsedQty : null,
          quantity_unit: quantityUnit,
          approximate_origin_state: stateName.trim() || 'Karnataka',
          approximate_origin_district: district.trim() || 'Mandya',
          quality_observations: observations,
          evidence_notes: evidenceNotes.trim() || undefined,
          supporting_document_id: supportingDocId ? Number(supportingDocId) : null,
          is_public: isPublic,
        });
        setLots((prev) => [created, ...prev]);
        setEvidenceNotes('');
        setSupportingDocId('');
        setSuccessMsg(`${created.lot_code} (${created.indicative_grade})`);
      }
      setTimeout(() => setSuccessMsg(''), 5000);
    } catch (err: any) {
      setErrorMsg(err?.message || 'Failed to save produce lot.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleToggleVisibility = async (lot: ProduceLotPrivate) => {
    try {
      const updated = await updateProduceLot(lot.id, { is_public: !lot.is_public });
      setLots((prev) => prev.map((item) => (item.id === lot.id ? updated : item)));
    } catch (err: any) {
      setErrorMsg(err?.message || 'Failed to update visibility.');
    }
  };

  const handleDeleteLot = async (lotId: number) => {
    try {
      await deleteProduceLot(lotId);
      setLots((prev) => prev.filter((item) => item.id !== lotId));
      if (previewLot?.id === lotId) setPreviewLot(null);
    } catch (err: any) {
      setErrorMsg(err?.message || 'Failed to delete lot.');
    }
  };

  const handleCopyShareLink = async (lot: ProduceLotPrivate) => {
    const shareUrl = `${window.location.origin}/?lot=${encodeURIComponent(lot.share_token)}`;
    try {
      await navigator.clipboard.writeText(shareUrl);
      setCopiedId(lot.id);
      setTimeout(() => setCopiedId(null), 2000);
    } catch {
      // Ignore clipboard permission errors
    }
  };

  const renderEvidencePill = (lot: ProduceLotPrivate) => {
    if (lot.evidence_status === 'INDEPENDENTLY_VERIFIED') {
      return (
        <span className="inline-flex items-center space-x-1 px-2.5 py-1 rounded-full text-[11px] font-bold bg-emerald-50 text-emerald-800 border border-emerald-200">
          <ShieldCheck className="w-3.5 h-3.5" />
          <span>{q.verifiedBadge}</span>
        </span>
      );
    }
    if (lot.evidence_status === 'DOCUMENT_SUPPORTED') {
      return (
        <span className="inline-flex items-center space-x-1 px-2.5 py-1 rounded-full text-[11px] font-bold bg-amber-50 text-amber-900 border border-amber-200">
          <FileText className="w-3.5 h-3.5" />
          <span>{q.docSupportedBadge}</span>
        </span>
      );
    }
    return (
      <span className="inline-flex items-center space-x-1 px-2.5 py-1 rounded-full text-[11px] font-bold bg-amber-50/80 text-amber-900 border border-amber-200">
        <ShieldAlert className="w-3.5 h-3.5" />
        <span>{q.selfReportedBadge}</span>
      </span>
    );
  };

  return (
    <div className="space-y-6 text-stone-900">
      {/* Intro Banner */}
      <div className="bg-white p-5 rounded-2xl border border-stone-200 shadow-xs flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h3 className="text-lg font-bold text-stone-900">{q.title}</h3>
          <p className="text-xs sm:text-sm text-stone-600">{q.subtitle}</p>
        </div>
        <div className="text-[11px] bg-amber-50 text-amber-900 border border-amber-200 px-3 py-2 rounded-xl max-w-md">
          {q.privacyOriginNote}
        </div>
      </div>

      {errorMsg && (
        <div role="alert" className="bg-rose-50 border border-rose-200 text-rose-800 px-4 py-3 rounded-xl text-xs font-semibold">
          {errorMsg}
        </div>
      )}

      {successMsg && (
        <div role="status" aria-live="polite" className="bg-emerald-50 border border-emerald-200 text-emerald-900 px-4 py-3 rounded-xl text-xs font-semibold flex items-center space-x-2">
          <Check className="w-4 h-4 text-emerald-700" />
          <span>{successMsg}</span>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        {/* Left: Create Lot Form */}
        <form
          onSubmit={handleSubmit}
          className="lg:col-span-6 bg-white p-5 sm:p-6 rounded-2xl border border-stone-200 shadow-xs space-y-4"
        >
          <div className="flex items-center justify-between border-b border-stone-100 pb-3">
            <div className="flex items-center space-x-2">
              <PlusCircle className="w-4 h-4 text-krishi-700" />
              <h4 className="text-sm font-bold text-stone-900">
                {editingLotId !== null ? q.updateLotBtn : q.createLotTitle}
              </h4>
            </div>
            {editingLotId !== null && (
              <button
                type="button"
                onClick={handleCancelEdit}
                className="text-xs font-semibold text-stone-600 hover:text-stone-900"
              >
                {q.cancelEditBtn}
              </button>
            )}
          </div>

          {/* Commodity & Variety */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-stone-700 mb-1">
                {q.commodityLabel} *
              </label>
              <select
                value={selectedCommodity}
                disabled={editingLotId !== null}
                onChange={(e) => setSelectedCommodity(e.target.value)}
                className="w-full px-3 py-2 bg-stone-50 border border-stone-200 rounded-xl text-sm disabled:opacity-60"
              >
                {standards.map((std) => (
                  <option key={std.commodity} value={std.commodity}>
                    {getCommodityLabel(std, language)}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold text-stone-700 mb-1">
                {q.varietyLabel} *
              </label>
              <input
                type="text"
                required
                value={variety}
                onChange={(e) => setVariety(e.target.value)}
                placeholder={q.varietyPlaceholder}
                className="w-full px-3 py-2 bg-stone-50 border border-stone-200 rounded-xl text-sm"
              />
              {VARIETY_SUGGESTIONS[selectedCommodity] && (
                <div className="flex flex-wrap gap-1 mt-1.5">
                  {VARIETY_SUGGESTIONS[selectedCommodity].map((v) => (
                    <button
                      type="button"
                      key={v}
                      onClick={() => setVariety(v)}
                      className="text-[10px] px-2 py-0.5 rounded-full bg-stone-100 hover:bg-krishi-50 text-stone-700 border border-stone-200"
                    >
                      {v}
                    </button>
                  ))}
                </div>
              )}
            </div>
          </div>

          {/* Harvest Date, Quantity, Unit */}
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <div>
              <label className="block text-xs font-semibold text-stone-700 mb-1">
                {q.harvestDateLabel} *
              </label>
              <input
                type="date"
                required
                max={todayIsoDate()}
                value={harvestDate}
                onChange={(e) => setHarvestDate(e.target.value)}
                className="w-full px-3 py-2 bg-stone-50 border border-stone-200 rounded-xl text-sm"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-stone-700 mb-1">
                {q.quantityLabel}
              </label>
              <input
                type="number"
                step="0.1"
                min="0.1"
                value={quantityValue}
                onChange={(e) => setQuantityValue(e.target.value)}
                className="w-full px-3 py-2 bg-stone-50 border border-stone-200 rounded-xl text-sm"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-stone-700 mb-1">
                {q.unitLabel}
              </label>
              <select
                value={quantityUnit}
                onChange={(e) => setQuantityUnit(e.target.value)}
                className="w-full px-3 py-2 bg-stone-50 border border-stone-200 rounded-xl text-sm"
              >
                <option value="Quintals">Quintals</option>
                <option value="Kg">Kg</option>
                <option value="Crates">Crates</option>
                <option value="Boxes">Boxes</option>
              </select>
            </div>
          </div>

          {/* Approximate Origin (District + State ONLY) */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-stone-700 mb-1">
                {q.districtLabel} *
              </label>
              <select
                value={district}
                onChange={(e) => setDistrict(e.target.value)}
                className="w-full px-3 py-2 bg-stone-50 border border-stone-200 rounded-xl text-sm"
              >
                {!KARNATAKA_DISTRICTS.some((d) => d.en === district) && district && (
                  <option value={district}>{district}</option>
                )}
                {KARNATAKA_DISTRICTS.map((d) => (
                  <option key={d.en} value={d.en}>
                    {d.en} ({d.kn})
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold text-stone-700 mb-1">
                {q.stateLabel} *
              </label>
              <input
                type="text"
                required
                value={stateName}
                onChange={(e) => setStateName(e.target.value)}
                className="w-full px-3 py-2 bg-stone-50 border border-stone-200 rounded-xl text-sm"
              />
            </div>
          </div>

          {/* Published Standard Card */}
          {currentStandard && (
            <div className="bg-krishi-50/60 border border-krishi-200 rounded-xl p-3.5 text-xs space-y-1.5">
              <div className="flex items-center justify-between flex-wrap gap-2">
                <span className="font-bold text-krishi-900">
                  {q.standardRefTitle}: {currentStandard.standard_code}
                </span>
                <a
                  href={currentStandard.source_url}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center space-x-1 text-krishi-700 hover:underline font-semibold"
                >
                  <span>{q.viewSource}</span>
                  <ExternalLink className="w-3 h-3" />
                </a>
              </div>
              <p className="text-stone-700">{getStandardNotes(currentStandard, language)}</p>
              <p className="text-[11px] text-stone-500">
                {q.issuingBody}: {currentStandard.issuing_body} • {q.publishedLabel}:{' '}
                {currentStandard.publication_date}
              </p>
            </div>
          )}

          {/* Dynamic Commodity-Specific Criteria */}
          {currentStandard && (
            <div className="space-y-3 pt-1">
              <div className="text-xs font-bold text-stone-800 uppercase tracking-wide">
                {q.observationsTitle}
              </div>

              {currentStandard.criteria.map((crit) => (
                <div key={crit.key} className="bg-stone-50 border border-stone-200 rounded-xl p-3 space-y-1.5">
                  <div className="flex items-center justify-between gap-2">
                    <label className="text-xs font-semibold text-stone-900">
                      {getCriterionLabel(crit, language)}
                      {crit.required ? ' *' : ''}
                    </label>
                    <span className="text-[10px] text-stone-400 font-mono">
                      {crit.standard_clause_ref}
                    </span>
                  </div>

                  {crit.input_type === 'select' && (
                    <select
                      value={observations[crit.key] ?? ''}
                      onChange={(e) =>
                        setObservations((prev) => ({ ...prev, [crit.key]: e.target.value }))
                      }
                      className="w-full px-3 py-2 bg-white border border-stone-200 rounded-lg text-xs"
                    >
                      <option value="">{q.selectOption}</option>
                      {crit.options.map((opt) => (
                        <option key={opt.value} value={opt.value}>
                          {language === 'kn'
                            ? opt.label_kn
                            : language === 'hi'
                            ? opt.label_hi
                            : opt.label_en}
                        </option>
                      ))}
                    </select>
                  )}

                  {crit.input_type === 'number' && (
                    <input
                      type="number"
                      step="0.5"
                      min={crit.min_value ?? 0}
                      max={crit.max_value ?? 5000}
                      value={observations[crit.key] ?? ''}
                      onChange={(e) =>
                        setObservations((prev) => ({
                          ...prev,
                          [crit.key]: e.target.value === '' ? '' : Number(e.target.value),
                        }))
                      }
                      className="w-full px-3 py-2 bg-white border border-stone-200 rounded-lg text-xs"
                    />
                  )}

                  {crit.input_type === 'boolean' && (
                    <div className="flex items-center space-x-3">
                      <button
                        type="button"
                        onClick={() =>
                          setObservations((prev) => ({ ...prev, [crit.key]: true }))
                        }
                        className={`px-3 py-1.5 rounded-lg text-xs font-bold border transition ${
                          observations[crit.key] === true
                            ? 'bg-krishi-700 text-white border-krishi-700'
                            : 'bg-white text-stone-700 border-stone-200'
                        }`}
                      >
                        {q.yesLabel}
                      </button>
                      <button
                        type="button"
                        onClick={() =>
                          setObservations((prev) => ({ ...prev, [crit.key]: false }))
                        }
                        className={`px-3 py-1.5 rounded-lg text-xs font-bold border transition ${
                          observations[crit.key] === false
                            ? 'bg-rose-700 text-white border-rose-700'
                            : 'bg-white text-stone-700 border-stone-200'
                        }`}
                      >
                        {q.noLabel}
                      </button>
                    </div>
                  )}

                  <p className="text-[11px] text-stone-500">
                    {getCriterionGuidance(crit, language)}
                  </p>
                </div>
              ))}
            </div>
          )}

          {/* Supporting Document & Notes */}
          <div className="space-y-3 pt-1 border-t border-stone-100">
            <div>
              <label className="block text-xs font-semibold text-stone-700 mb-1">
                {q.supportingDocLabel}
              </label>
              <select
                value={supportingDocId}
                onChange={(e) => setSupportingDocId(e.target.value)}
                className="w-full px-3 py-2 bg-stone-50 border border-stone-200 rounded-xl text-xs"
              >
                <option value="">{q.noDocOption}</option>
                {docs.map((doc) => (
                  <option key={doc.id} value={doc.id}>
                    {doc.file_name} ({doc.document_category})
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold text-stone-700 mb-1">
                {q.notesLabel}
              </label>
              <textarea
                rows={2}
                value={evidenceNotes}
                onChange={(e) => setEvidenceNotes(e.target.value)}
                placeholder={q.notesPlaceholder}
                className="w-full px-3 py-2 bg-stone-50 border border-stone-200 rounded-xl text-xs"
              />
            </div>

            <label className="flex items-center space-x-2 text-xs text-stone-700 cursor-pointer">
              <input
                type="checkbox"
                checked={isPublic}
                onChange={(e) => setIsPublic(e.target.checked)}
                className="rounded border-stone-300 text-krishi-700 focus:ring-krishi-600"
              />
              <span>{q.publicShareToggle}</span>
            </label>
          </div>

          <div className="flex gap-2">
            <button
              type="submit"
              disabled={submitting}
              className="flex-1 bg-krishi-700 hover:bg-krishi-800 disabled:opacity-60 text-white font-bold py-2.5 px-4 rounded-xl text-sm transition"
            >
              {submitting
                ? q.submittingBtn
                : editingLotId !== null
                ? q.updateLotBtn
                : q.submitLotBtn}
            </button>
            {editingLotId !== null && (
              <button
                type="button"
                onClick={handleCancelEdit}
                className="px-4 py-2.5 rounded-xl text-sm font-semibold bg-stone-100 hover:bg-stone-200 text-stone-700 transition"
              >
                {q.cancelEditBtn}
              </button>
            )}
          </div>
        </form>

        {/* Right: My Produce Lots */}
        <div className="lg:col-span-6 space-y-4">
          <div className="flex items-center justify-between">
            <h4 className="text-sm font-bold text-stone-900">
              {q.myLotsTitle} ({lots.length})
            </h4>
          </div>

          {loading ? (
            <div className="bg-white rounded-2xl border border-stone-200 p-8 text-center text-xs text-stone-500">
              {q.loadingLot}
            </div>
          ) : lots.length === 0 ? (
            <div className="bg-white rounded-2xl border border-stone-200 p-8 text-center text-xs text-stone-500">
              {q.emptyLotsMsg}
            </div>
          ) : (
            <div className="space-y-4">
              {lots.map((lot) => (
                <div
                  key={lot.id}
                  className="bg-white rounded-2xl border border-stone-200 p-4 sm:p-5 shadow-xs space-y-3"
                >
                  <div className="flex flex-wrap items-start justify-between gap-2">
                    <div>
                      <div className="flex items-center space-x-2">
                        <span className="font-mono text-[11px] font-bold px-2 py-0.5 rounded bg-stone-100 text-stone-700">
                          {lot.lot_code}
                        </span>
                        <span className="text-xs font-bold text-krishi-800">
                          {lot.commodity}
                        </span>
                      </div>
                      <h5 className="text-base font-extrabold text-stone-900 mt-1">
                        {lot.variety}
                      </h5>
                      <p className="text-xs text-stone-500">
                        {lot.approximate_origin_district}, {lot.approximate_origin_state} •{' '}
                        {lot.harvest_date}
                        {lot.quantity_value ? ` • ${lot.quantity_value} ${lot.quantity_unit}` : ''}
                      </p>
                    </div>

                    <span className="px-2.5 py-1 rounded-full text-xs font-bold bg-krishi-50 text-krishi-900 border border-krishi-200">
                      {getLocalizedIndicativeGrade(lot.indicative_grade, language)}
                    </span>
                  </div>

                  {/* Provenance Distinction */}
                  <div>{renderEvidencePill(lot)}</div>

                  {/* Standard Link */}
                  <div className="text-[11px] text-stone-600 flex items-center justify-between flex-wrap gap-2 bg-stone-50 px-3 py-2 rounded-xl border border-stone-200">
                    <span>{lot.standard_code}</span>
                    <a
                      href={lot.standard_source_url}
                      target="_blank"
                      rel="noreferrer"
                      className="text-krishi-700 hover:underline font-semibold inline-flex items-center space-x-1"
                    >
                      <span>{q.viewSource}</span>
                      <ExternalLink className="w-3 h-3" />
                    </a>
                  </div>

                  {/* Context-only AGMARKNET snapshot */}
                  {lot.market_context_snapshot?.modal_price != null && (
                    <div className="text-[11px] text-stone-600 bg-stone-50 px-3 py-2 rounded-xl border border-stone-200 space-y-0.5">
                      <div className="flex items-center space-x-1 font-semibold text-stone-800">
                        <Info className="w-3.5 h-3.5 text-krishi-700" />
                        <span>
                          {lot.market_context_snapshot.market_center}: ₹
                          {lot.market_context_snapshot.modal_price}{' '}
                          {lot.market_context_snapshot.price_unit} (
                          {lot.market_context_snapshot.observation_date})
                        </span>
                      </div>
                      <p className="text-[10px] text-stone-500">{q.marketContextDisclaimer}</p>
                    </div>
                  )}

                  {/* Actions */}
                  <div className="flex flex-wrap items-center gap-2 pt-1 border-t border-stone-100">
                    <button
                      type="button"
                      onClick={() => setPreviewLot(lot)}
                      className="inline-flex items-center space-x-1 px-3 py-1.5 rounded-lg text-xs font-bold bg-krishi-700 hover:bg-krishi-800 text-white transition"
                    >
                      <QrCode className="w-3.5 h-3.5" />
                      <span>{q.shareBtn}</span>
                    </button>

                    {lot.is_public && (
                      <button
                        type="button"
                        onClick={() => handleCopyShareLink(lot)}
                        className="inline-flex items-center space-x-1 px-3 py-1.5 rounded-lg text-xs font-semibold bg-stone-100 hover:bg-stone-200 text-stone-800 transition"
                      >
                        {copiedId === lot.id ? (
                          <Check className="w-3.5 h-3.5 text-emerald-700" />
                        ) : (
                          <Copy className="w-3.5 h-3.5" />
                        )}
                        <span>{copiedId === lot.id ? q.copiedMsg : q.copyLinkBtn}</span>
                      </button>
                    )}

                    <button
                      type="button"
                      onClick={() => handleStartEdit(lot)}
                      className="inline-flex items-center space-x-1 px-3 py-1.5 rounded-lg text-xs font-semibold bg-stone-100 hover:bg-stone-200 text-stone-800 transition"
                    >
                      <Pencil className="w-3.5 h-3.5" />
                      <span>{q.editBtn}</span>
                    </button>

                    <button
                      type="button"
                      onClick={() => handleToggleVisibility(lot)}
                      className="inline-flex items-center space-x-1 px-3 py-1.5 rounded-lg text-xs font-semibold bg-stone-100 hover:bg-stone-200 text-stone-700 transition"
                    >
                      {lot.is_public ? (
                        <EyeOff className="w-3.5 h-3.5" />
                      ) : (
                        <Eye className="w-3.5 h-3.5" />
                      )}
                      <span>{lot.is_public ? q.makePrivateBtn : q.makePublicBtn}</span>
                    </button>

                    <button
                      type="button"
                      onClick={() => handleDeleteLot(lot.id)}
                      className="ml-auto inline-flex items-center space-x-1 px-2.5 py-1.5 rounded-lg text-xs font-semibold text-rose-700 hover:bg-rose-50 transition"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                      <span>{q.deleteBtn}</span>
                    </button>
                  </div>

                  <p className="text-[10px] text-stone-400 flex items-start space-x-1">
                    <AlertTriangle className="w-3 h-3 text-amber-600 shrink-0 mt-0.5" />
                    <span>{q.qrDisclaimer}</span>
                  </p>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* Shareable Lot & QR Preview Modal */}
      {previewLot && (
        <div className="fixed inset-0 z-50 bg-black/70 backdrop-blur-xs overflow-y-auto p-4 sm:p-6 flex items-start justify-center">
          <div className="bg-stone-100 rounded-3xl max-w-4xl w-full p-5 sm:p-6 relative shadow-2xl my-6">
            <button
              type="button"
              onClick={() => setPreviewLot(null)}
              aria-label="Close"
              className="absolute top-4 right-4 p-2 rounded-full bg-white border border-stone-200 text-stone-600 hover:text-stone-900"
            >
              <X className="w-4 h-4" />
            </button>
            <PublicLotView
              initialLot={previewLot}
              language={language}
              onClose={() => setPreviewLot(null)}
            />
          </div>
        </div>
      )}
    </div>
  );
};
