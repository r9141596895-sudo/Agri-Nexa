import React, { useState, useEffect } from 'react';
import { Calendar as CalendarIcon, CheckCircle2, Plus, Sparkles, AlertCircle, Loader2, Trash2 } from 'lucide-react';
import { Language, CropPlan } from '../types';
import { translations } from '../i18n/translations';
import { getCropPlans, createCropPlan, updateCropTaskStatus, deleteCropPlan } from '../services/api';

interface CalendarViewProps {
  language: Language;
}

const AVAILABLE_CROPS = [
  { id: 1, name_en: 'Finger Millet - Ragi', name_kn: 'ರಾಗಿ (Finger Millet)' },
  { id: 2, name_en: 'Paddy - Rice', name_kn: 'ಭತ್ತ (Paddy / Rice)' },
  { id: 3, name_en: 'Red Gram - Tur', name_kn: 'ತೊಗರಿ (Red Gram / Tur)' },
  { id: 4, name_en: 'Chia Seeds', name_kn: 'ಚಿಯಾ ಬೀಜಗಳು (Chia Seeds)' },
  { id: 5, name_en: 'Dragon Fruit', name_kn: 'ಡ್ರ್ಯಾಗನ್ ಹಣ್ಣು (Dragon Fruit)' },
  { id: 6, name_en: 'Maize - Corn', name_kn: 'ಮೆಕ್ಕೆಜೋಳ (Maize / Corn)' },
  { id: 7, name_en: 'Cotton', name_kn: 'ಹತ್ತಿ (Cotton)' },
  { id: 8, name_en: 'Sugarcane', name_kn: 'ಕಬ್ಬು (Sugarcane)' },
  { id: 9, name_en: 'Groundnut - Peanut', name_kn: 'ಕಡಲೆಕಾಯಿ (Groundnut)' },
  { id: 10, name_en: 'Bengal Gram - Chickpea', name_kn: 'ಕಡಲೆ (Bengal Gram / Chana)' },
  { id: 11, name_en: 'Soybean', name_kn: 'ಸೋಯಾಬೀನ್ (Soybean)' },
  { id: 12, name_en: 'Sorghum - Jowar', name_kn: 'ಜೋಳ (Sorghum / Jowar)' },
  { id: 13, name_en: 'Tomato', name_kn: 'ಟೊಮೆಟೊ (Tomato)' },
  { id: 14, name_en: 'Onion', name_kn: 'ಈರುಳ್ಳಿ (Onion)' },
  { id: 15, name_en: 'Chilli', name_kn: 'ಮೆಣಸಿನಕಾಯಿ (Chilli)' },
  { id: 16, name_en: 'Banana', name_kn: 'ಬಾಳೆ (Banana)' },
  { id: 17, name_en: 'Mango', name_kn: 'ಮಾವು (Mango)' },
  { id: 18, name_en: 'Pomegranate', name_kn: 'ದಾಳಿಂಬೆ (Pomegranate)' },
  { id: 19, name_en: 'Grapes', name_kn: 'ದ್ರಾಕ್ಷಿ (Grapes)' },
];

export const CalendarView: React.FC<CalendarViewProps> = ({ language }) => {
  const t = translations[language];
  const [plans, setPlans] = useState<CropPlan[]>([]);
  const [selectedCropId, setSelectedCropId] = useState(1);
  const [plantingDate, setPlantingDate] = useState(() => {
    return new Date().toISOString().split('T')[0];
  });
  const [area, setArea] = useState(2.0);
  const [isLoading, setIsLoading] = useState(true);
  const [isCreating, setIsCreating] = useState(false);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const fetchPlans = async () => {
    setIsLoading(true);
    try {
      const data = await getCropPlans();
      setPlans(data || []);
    } catch (e) {
      console.error('Failed to load crop plans:', e);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchPlans();
  }, []);

  const handleCreatePlan = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!plantingDate) {
      setErrorMsg(
        language === 'kn'
          ? 'ದಯವಿಟ್ಟು ಮಾನ್ಯ ಬಿತ್ತನೆ ದಿನಾಂಕವನ್ನು ನಮೂದಿಸಿ.'
          : language === 'hi'
          ? 'कृपया बुवाई की मान्य तिथि दर्ज करें।'
          : 'Please select a valid planting date.'
      );
      return;
    }

    setIsCreating(true);
    setErrorMsg(null);
    setSuccessMsg(null);

    try {
      // Ensure ISO date string with midnight UTC
      const parsedDate = new Date(`${plantingDate}T00:00:00.000Z`);
      const isoDate = isNaN(parsedDate.getTime()) ? new Date().toISOString() : parsedDate.toISOString();

      const created = await createCropPlan({
        crop_id: Number(selectedCropId),
        planting_date: isoDate,
        total_area: Number(area) || 1.0,
      });

      setSuccessMsg(
        language === 'kn'
          ? `${created.crop_name || 'ಬೆಳೆ'} ಕ್ಯಾಲೆಂಡರ್ ಯಶಸ್ವಿಯಾಗಿ ರಚಿಸಲಾಗಿದೆ! 7 ಕೃಷಿ ಕಾರ್ಯಗಳನ್ನು ನಿಗದಿಪಡಿಸಲಾಗಿದೆ.`
          : language === 'hi'
          ? `${created.crop_name || 'फसल'} कैलेंडर सफलतापूर्वक तैयार किया गया! 7 कार्य निर्धारित किए गए।`
          : `Crop calendar for ${created.crop_name || 'selected crop'} created successfully! 7 agronomic tasks scheduled.`
      );

      await fetchPlans();
    } catch (err: any) {
      console.error('Failed to create crop calendar:', err);
      setErrorMsg(
        err?.message ||
        (language === 'kn'
          ? 'ಬೆಳೆ ಕ್ಯಾಲೆಂಡರ್ ರಚಿಸಲು ವಿಫಲವಾಗಿದೆ. ದಯವಿಟ್ಟು ಮತ್ತೊಮ್ಮೆ ಪ್ರಯತ್ನಿಸಿ.'
          : language === 'hi'
          ? 'फसल कैलेंडर बनाने में विफल। कृपया पुनः प्रयास करें।'
          : 'Failed to generate crop calendar. Please try again.')
      );
    } finally {
      setIsCreating(false);
    }
  };

  const handleToggleTask = async (taskId: number, currentStatus: string) => {
    const nextStatus = currentStatus === 'COMPLETED' ? 'PENDING' : 'COMPLETED';
    try {
      // Optimistic update
      setPlans((prev) =>
        prev.map((p) => ({
          ...p,
          tasks: (p.tasks || []).map((tsk) =>
            tsk.id === taskId ? { ...tsk, status: nextStatus as any } : tsk
          ),
        }))
      );
      await updateCropTaskStatus(taskId, nextStatus);
    } catch (e) {
      console.error('Task status update failed:', e);
      // Re-fetch on error to revert
      await fetchPlans();
    }
  };

  const handleDeletePlan = async (planId: number) => {
    setErrorMsg(null);
    try {
      await deleteCropPlan(planId);
      setPlans((prev) => prev.filter((p) => p.id !== planId));
    } catch (err: any) {
      setErrorMsg(err?.message || 'Failed to delete crop calendar.');
    }
  };

  const getCalendarTitleSuffix = () => {
    if (language === 'kn') return 'ಕ್ಯಾಲೆಂಡರ್';
    if (language === 'hi') return 'कैलेंडर';
    return 'Calendar';
  };

  return (
    <div className="max-w-5xl mx-auto space-y-6">
      {/* Header */}
      <div className="bg-white p-6 rounded-2xl border border-stone-200 shadow-sm flex items-center justify-between">
        <div className="flex items-center space-x-3">
          <div className="w-12 h-12 rounded-xl bg-krishi-100 flex items-center justify-center text-krishi-800">
            <CalendarIcon className="w-6 h-6" />
          </div>
          <div>
            <h2 className="text-xl font-bold text-stone-900">{t.calendar.title}</h2>
            <p className="text-sm text-stone-500">{t.calendar.subtitle}</p>
          </div>
        </div>
      </div>

      {/* Sowing Date Form */}
      <div className="bg-white p-6 rounded-2xl border border-stone-200 shadow-sm">
        <form onSubmit={handleCreatePlan} className="grid grid-cols-1 sm:grid-cols-4 gap-4 items-end">
          <div className="sm:col-span-1">
            <label className="block text-xs font-semibold text-stone-700 mb-1">{t.calendar.selectCrop}</label>
            <select
              value={selectedCropId}
              onChange={(e) => setSelectedCropId(parseInt(e.target.value))}
              className="w-full px-3 py-2 bg-stone-50 border border-stone-200 rounded-xl text-sm font-medium text-stone-800 focus:outline-none focus:ring-2 focus:ring-krishi-500"
            >
              {AVAILABLE_CROPS.map((crop) => (
                <option key={crop.id} value={crop.id}>
                  {language === 'kn' ? crop.name_kn : crop.name_en}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-xs font-semibold text-stone-700 mb-1">{t.calendar.sowingDate}</label>
            <input
              type="date"
              value={plantingDate}
              onChange={(e) => setPlantingDate(e.target.value)}
              className="w-full px-3 py-2 bg-stone-50 border border-stone-200 rounded-xl text-sm font-medium text-stone-800 focus:outline-none focus:ring-2 focus:ring-krishi-500"
              required
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-stone-700 mb-1">
              {language === 'kn' ? 'ವಿಸ್ತೀರ್ಣ (Acres)' : language === 'hi' ? 'क्षेत्रफल (Acres)' : 'Farm Area (Acres)'}
            </label>
            <input
              type="number"
              step="0.5"
              min="0.1"
              value={area}
              onChange={(e) => setArea(parseFloat(e.target.value) || 1)}
              className="w-full px-3 py-2 bg-stone-50 border border-stone-200 rounded-xl text-sm font-medium text-stone-800 focus:outline-none focus:ring-2 focus:ring-krishi-500"
            />
          </div>

          <button
            type="submit"
            disabled={isCreating}
            className="bg-krishi-700 hover:bg-krishi-800 disabled:opacity-60 text-white font-medium py-2 px-4 rounded-xl text-sm transition flex items-center justify-center space-x-1.5 shadow-sm"
          >
            {isCreating ? (
              <>
                <Loader2 className="w-4 h-4 animate-spin" />
                <span>{language === 'kn' ? 'ರಚಿಸಲಾಗುತ್ತಿದೆ...' : 'Generating...'}</span>
              </>
            ) : (
              <>
                <Plus className="w-4 h-4" />
                <span>{t.calendar.generateBtn}</span>
              </>
            )}
          </button>
        </form>

        {/* Feedback banners */}
        {successMsg && (
          <div className="mt-4 p-3 bg-emerald-50 border border-emerald-200 rounded-xl flex items-center space-x-2 text-xs text-emerald-800 animate-fadeIn">
            <Sparkles className="w-4 h-4 text-emerald-600 shrink-0" />
            <span className="font-medium">{successMsg}</span>
          </div>
        )}

        {errorMsg && (
          <div className="mt-4 p-3 bg-red-50 border border-red-200 rounded-xl flex items-center space-x-2 text-xs text-red-800 animate-fadeIn">
            <AlertCircle className="w-4 h-4 text-red-600 shrink-0" />
            <span className="font-medium">{errorMsg}</span>
          </div>
        )}
      </div>

      {/* Loading state */}
      {isLoading && (
        <div className="p-8 text-center bg-white rounded-2xl border border-stone-200 text-stone-500 text-sm flex items-center justify-center space-x-2">
          <Loader2 className="w-5 h-5 animate-spin text-krishi-700" />
          <span>{language === 'kn' ? 'ಕ್ಯಾಲೆಂಡರ್ ಲೋಡ್ ಆಗುತ್ತಿದೆ...' : 'Loading crop calendars...'}</span>
        </div>
      )}

      {/* Empty State */}
      {!isLoading && plans.length === 0 && (
        <div className="p-12 text-center bg-white rounded-2xl border border-dashed border-stone-300">
          <CalendarIcon className="w-12 h-12 text-stone-300 mx-auto mb-3" />
          <h3 className="text-base font-bold text-stone-700 mb-1">
            {language === 'kn' ? 'ಯಾವುದೇ ಬೆಳೆ ಕ್ಯಾಲೆಂಡರ್ ಇಲ್ಲ' : 'No Active Crop Calendars'}
          </h3>
          <p className="text-xs text-stone-500 max-w-md mx-auto">
            {language === 'kn'
              ? 'ಮೇಲಿನ ಫಾರ್ಮ್‌ನಲ್ಲಿ ನಿಮ್ಮ ಬೆಳೆ ಮತ್ತು ಬಿತ್ತನೆ ದಿನಾಂಕವನ್ನು ಆಯ್ಕೆಮಾಡಿ, "ಕ್ಯಾಲೆಂಡರ್ ರಚಿಸಿ" ಕ್ಲಿಕ್ ಮಾಡಿ.'
              : 'Select your crop and planting date above to generate an agronomic schedule with timely milestones.'}
          </p>
        </div>
      )}

      {/* Plans List */}
      {!isLoading && plans.length > 0 && (
        <div className="space-y-6">
          {plans.map((plan) => (
            <div key={plan.id} className="bg-white rounded-2xl border border-stone-200 shadow-xs overflow-hidden">
              <div className="p-5 bg-krishi-50/50 border-b border-krishi-100 flex items-center justify-between">
                <div>
                  <h3 className="font-bold text-base text-stone-900">
                    {plan.crop_name} {getCalendarTitleSuffix()}
                  </h3>
                  <p className="text-xs text-stone-500 mt-0.5">
                    {language === 'kn' ? 'ಬಿತ್ತನೆ ದಿನಾಂಕ' : language === 'hi' ? 'बुवाई तिथि' : 'Sowing Date'}:{' '}
                    <strong className="text-stone-700">
                      {new Date(plan.planting_date).toLocaleDateString()}
                    </strong>{' '}
                    • {language === 'kn' ? 'ವಿಸ್ತೀರ್ಣ' : language === 'hi' ? 'क्षेत्रफल' : 'Area'}:{' '}
                    <strong className="text-stone-700">
                      {plan.total_area} {plan.area_unit || 'Acres'}
                    </strong>
                  </p>
                </div>
                <div className="flex items-center space-x-2">
                  <span className="text-xs font-bold bg-white text-krishi-800 px-3 py-1 rounded-full border border-krishi-200 shadow-2xs">
                    {plan.status}
                  </span>
                  <button
                    type="button"
                    onClick={() => handleDeletePlan(plan.id)}
                    className="p-1.5 rounded-lg text-rose-600 hover:bg-rose-50 border border-transparent hover:border-rose-200 transition"
                    title={language === 'kn' ? 'ಕ್ಯಾಲೆಂಡರ್ ಅಳಿಸಿ' : 'Delete crop plan'}
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              </div>

              <div className="p-5 space-y-3">
                {plan.tasks && plan.tasks.length > 0 ? (
                  plan.tasks.map((task) => {
                    const isDone = task.status === 'COMPLETED';
                    return (
                      <div
                        key={task.id}
                        onClick={() => handleToggleTask(task.id, task.status)}
                        className={`p-3.5 rounded-xl border transition flex items-start space-x-3 cursor-pointer ${
                          isDone
                            ? 'bg-stone-50/80 border-stone-200 opacity-60'
                            : 'bg-white border-stone-200 hover:border-krishi-400 hover:shadow-xs'
                        }`}
                      >
                        <button
                          type="button"
                          className="mt-0.5 focus:outline-none"
                          onClick={(e) => {
                            e.stopPropagation();
                            handleToggleTask(task.id, task.status);
                          }}
                        >
                          {isDone ? (
                            <CheckCircle2 className="w-5 h-5 text-emerald-600" />
                          ) : (
                            <div className="w-5 h-5 rounded-full border-2 border-stone-300 hover:border-krishi-600 transition" />
                          )}
                        </button>

                        <div className="flex-1 text-xs">
                          <div className="flex items-center justify-between">
                            <span className={`font-bold ${isDone ? 'line-through text-stone-500' : 'text-stone-900'}`}>
                              {language === 'kn' ? task.task_title_kn : task.task_title_en}
                            </span>
                            <span className="text-[11px] text-stone-500 font-mono bg-stone-100 px-2 py-0.5 rounded-md">
                              {new Date(task.due_date).toLocaleDateString()}
                            </span>
                          </div>
                          {task.task_description && (
                            <p className="text-stone-600 mt-1 leading-relaxed">{task.task_description}</p>
                          )}
                          {task.rationale && (
                            <p className="text-[11px] text-krishi-700 mt-1 italic font-medium">
                              {language === 'kn' ? 'ಕಾರಣ / ಲಾಭ' : language === 'hi' ? 'कारण / लाभ' : 'Agronomic Rationale'}: {task.rationale}
                            </p>
                          )}
                        </div>
                      </div>
                    );
                  })
                ) : (
                  <p className="text-xs text-stone-400 italic text-center py-2">
                    {language === 'kn' ? 'ಯಾವುದೇ ಕಾರ್ಯಗಳು ನಿಗದಿಯಾಗಿಲ್ಲ.' : 'No tasks scheduled for this plan.'}
                  </p>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
