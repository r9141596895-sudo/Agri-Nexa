import React, { useEffect, useState } from 'react';
import { FileText, Upload, Sparkles, CheckCircle2, Layers, AlertCircle, Trash2 } from 'lucide-react';
import { Language, UploadedDocument } from '../types';
import { translations } from '../i18n/translations';
import { deleteDocument, getDocuments, uploadDocument } from '../services/api';

interface DocumentViewProps {
  language: Language;
}

export const DocumentView: React.FC<DocumentViewProps> = ({ language }) => {
  const t = translations[language];
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [category, setCategory] = useState('Soil Health Card');
  const [allowExternalLlm, setAllowExternalLlm] = useState(false);
  const [isUploading, setIsUploading] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [documentResult, setDocumentResult] = useState<UploadedDocument | null>(null);
  const [savedDocuments, setSavedDocuments] = useState<UploadedDocument[]>([]);

  useEffect(() => {
    getDocuments()
      .then((docs) => {
        if (Array.isArray(docs)) setSavedDocuments(docs);
      })
      .catch(() => {});
  }, []);

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    setErrorMsg(null);
    if (e.target.files && e.target.files[0]) {
      setSelectedFile(e.target.files[0]);
    }
  };

  const handleUpload = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedFile) return;

    setIsUploading(true);
    setErrorMsg(null);
    try {
      const result = await uploadDocument(selectedFile, category, language, allowExternalLlm);
      setDocumentResult(result);
      setSavedDocuments((prev) => [result, ...prev.filter((d) => d.id !== result.id)]);
    } catch (err: any) {
      setErrorMsg(err?.message || 'Document processing failed. Please check file format and backend connection.');
    } finally {
      setIsUploading(false);
    }
  };

  const handleDeleteDocument = async (docId: number) => {
    setErrorMsg(null);
    try {
      await deleteDocument(docId);
      setSavedDocuments((prev) => prev.filter((d) => d.id !== docId));
      if (documentResult?.id === docId) {
        setDocumentResult(null);
      }
    } catch (err: any) {
      setErrorMsg(err?.message || 'Failed to delete document.');
    }
  };

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      <div className="bg-white p-6 rounded-2xl border border-stone-200 shadow-sm flex items-center justify-between">
        <div className="flex items-center space-x-3">
          <div className="w-12 h-12 rounded-xl bg-krishi-100 flex items-center justify-center text-krishi-800">
            <FileText className="w-6 h-6" />
          </div>
          <div>
            <h2 className="text-xl font-bold text-stone-900">{t.documents.title}</h2>
            <p className="text-sm text-stone-500">{t.documents.subtitle}</p>
          </div>
        </div>
      </div>

      <form onSubmit={handleUpload} className="bg-white p-6 rounded-2xl border border-stone-200 shadow-sm space-y-4">
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-medium text-stone-600 mb-1">ದಾಖಲೆಯ ಪ್ರಕಾರ (Document Type)</label>
            <select
              value={category}
              onChange={(e) => setCategory(e.target.value)}
              className="w-full px-3 py-2 bg-stone-50 border border-stone-200 rounded-xl text-sm text-stone-800"
            >
              <option value="Soil Health Card">Soil Health Card (ಮಣ್ಣು ಆರೋಗ್ಯ ಪತ್ರಿಕೆ)</option>
              <option value="Pahani / RTC (7/12)">Pahani / RTC (ಪಹಣಿ ಭೂದಾಖಲೆ)</option>
              <option value="Scheme Sanction Letter">Scheme Sanction Letter (ಯೋಜನಾ ಪತ್ರ)</option>
            </select>
          </div>

          <div>
            <label className="block text-xs font-medium text-stone-600 mb-1">
              {t.documents.uploadPrompt} (PDF, TXT, CSV, JSON, PNG, JPG)
            </label>
            <input
              type="file"
              accept=".pdf,.txt,.csv,.json,.png,.jpg,.jpeg"
              onChange={handleFileChange}
              className="w-full px-3 py-1.5 bg-stone-50 border border-stone-200 rounded-xl text-xs text-stone-700 file:mr-3 file:py-1.5 file:px-3 file:rounded-md file:border-0 file:text-xs file:font-semibold file:bg-krishi-100 file:text-krishi-800"
            />
          </div>
        </div>

        <label className="flex items-start space-x-2 text-xs text-stone-600 cursor-pointer">
          <input
            type="checkbox"
            checked={allowExternalLlm}
            onChange={(e) => setAllowExternalLlm(e.target.checked)}
            className="mt-0.5 rounded border-stone-300 text-krishi-700 focus:ring-krishi-600"
          />
          <span>
            {language === 'kn'
              ? 'ಐಚ್ಛಿಕ: ಸಾರಾಂಶಕ್ಕಾಗಿ ಪಠ್ಯವನ್ನು Groq Cloud AI ಗೆ ಕಳುಹಿಸಲು ಅನುಮತಿಸಿ (ಡೀಫಾಲ್ಟ್ ಆಫ್ — ಸ್ಥಳೀಯ ML ಮತ್ತು ಮಣ್ಣಿನ ವಿಶ್ಲೇಷಣೆ ಆಫ್‌ಲೈನ್‌ನಲ್ಲಿ ನಡೆಯುತ್ತದೆ).'
              : 'Optional: share extracted document text with Groq Cloud AI for summarization (off by default; local nutrient parsing & ML crop prediction run locally).'}
          </span>
        </label>

        {errorMsg && (
          <div className="bg-rose-50 border border-rose-200 text-rose-800 px-4 py-3 rounded-xl text-xs flex items-center space-x-2">
            <AlertCircle className="w-4 h-4 text-rose-600 shrink-0" />
            <span>{errorMsg}</span>
          </div>
        )}

        <button
          type="submit"
          disabled={!selectedFile || isUploading}
          className="w-full bg-krishi-700 hover:bg-krishi-800 disabled:opacity-50 text-white font-medium py-2.5 rounded-xl text-sm transition shadow-xs flex items-center justify-center space-x-2"
        >
          <Upload className="w-4 h-4" />
          <span>{isUploading ? 'ದಾಖಲೆಯನ್ನು ವಿಶ್ಲೇಷಿಸಲಾಗುತ್ತಿದೆ...' : t.documents.uploadBtn}</span>
        </button>
      </form>

      {documentResult && (
        <div className="bg-white rounded-2xl border border-stone-200 shadow-sm p-6 space-y-5">
          <div className="flex items-center justify-between pb-3 border-b border-stone-100">
            <div>
              <h3 className="font-bold text-base text-stone-900">{documentResult.file_name}</h3>
              <p className="text-xs text-stone-500">
                ಪ್ರವರ್ಗ: {documentResult.document_category} • ಸ್ಥಿತಿ: {documentResult.ocr_status}
              </p>
            </div>
            <div className="flex items-center space-x-2">
              <span
                className={`text-xs font-bold px-3 py-1 rounded-full border flex items-center space-x-1 ${
                  documentResult.ocr_status === 'SUCCESS'
                    ? 'bg-emerald-100 text-emerald-800 border-emerald-300'
                    : 'bg-amber-100 text-amber-800 border-amber-300'
                }`}
              >
                <CheckCircle2 className="w-3.5 h-3.5" />
                <span>{documentResult.ocr_status}</span>
              </span>
              <button
                type="button"
                onClick={() => handleDeleteDocument(documentResult.id)}
                className="inline-flex items-center space-x-1 px-2.5 py-1 rounded-lg text-xs font-medium text-rose-700 bg-rose-50 hover:bg-rose-100 border border-rose-200 transition"
                title="Delete uploaded document"
              >
                <Trash2 className="w-3.5 h-3.5" />
                <span>Delete</span>
              </button>
            </div>
          </div>

          {documentResult.structured_data && Object.keys(documentResult.structured_data).length > 0 && (
            <div>
              <h4 className="text-xs font-bold text-stone-800 uppercase tracking-wider mb-2 flex items-center">
                <Layers className="w-3.5 h-3.5 mr-1 text-krishi-600" />
                {t.documents.extractedTitle}
              </h4>
              <div className="grid grid-cols-2 sm:grid-cols-3 gap-3">
                {Object.entries(documentResult.structured_data).map(([key, val]) => (
                  <div key={key} className="bg-stone-50 p-2.5 rounded-lg border border-stone-200 text-xs">
                    <span className="text-stone-500 block truncate capitalize">{key.replace(/_/g, ' ')}</span>
                    <span className="text-sm font-bold text-stone-900 font-mono">{String(val)}</span>
                  </div>
                ))}
              </div>
            </div>
          )}

          {documentResult.plain_explanation && (
            <div className="bg-krishi-50/60 border border-krishi-200 p-4 rounded-xl">
              <h4 className="text-xs font-bold text-krishi-900 mb-1.5 flex items-center">
                <Sparkles className="w-3.5 h-3.5 mr-1 text-krishi-600" />
                {t.documents.explanationTitle}
              </h4>
              <div className="text-xs text-stone-800 whitespace-pre-wrap leading-relaxed">
                {documentResult.plain_explanation}
              </div>
            </div>
          )}
        </div>
      )}

      {savedDocuments.length > 0 && (
        <div className="bg-white rounded-2xl border border-stone-200 shadow-sm p-6 space-y-3">
          <h3 className="font-bold text-sm text-stone-900">
            {language === 'kn' ? 'ಉಳಿಸಲಾದ ದಾಖಲೆಗಳು' : 'Saved Agricultural Documents'}
          </h3>
          <div className="divide-y divide-stone-100">
            {savedDocuments.map((doc) => (
              <div key={doc.id} className="py-2.5 flex items-center justify-between text-xs gap-3">
                <button
                  type="button"
                  onClick={() => setDocumentResult(doc)}
                  className="text-left flex-1 hover:text-krishi-700"
                >
                  <span className="font-semibold text-stone-900">{doc.file_name}</span>
                  <span className="text-stone-500 ml-2">
                    ({doc.document_category} • {doc.ocr_status})
                  </span>
                </button>
                <button
                  type="button"
                  onClick={() => handleDeleteDocument(doc.id)}
                  className="inline-flex items-center space-x-1 px-2 py-1 rounded-md text-rose-700 hover:bg-rose-50 border border-rose-200"
                >
                  <Trash2 className="w-3 h-3" />
                  <span>Delete</span>
                </button>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};
