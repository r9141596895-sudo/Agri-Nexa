import React, { useState } from 'react';
import { Calculator, Download, TrendingUp, FileText, AlertCircle } from 'lucide-react';
import { Language, CostBreakdown, ProfitabilityResponse } from '../types';
import { translations } from '../i18n/translations';
import { calculateProfitability, downloadReport } from '../services/api';

interface CalculatorViewProps {
  language: Language;
  currentUser?: any;
}

export const CalculatorView: React.FC<CalculatorViewProps> = ({ language, currentUser }) => {
  const t = translations[language];

  const [cropName, setCropName] = useState('Finger Millet (Ragi)');
  const [farmArea, setFarmArea] = useState(2.0);
  const [expectedYield, setExpectedYield] = useState(18.0);
  const [pricePerUnit, setPricePerUnit] = useState(3800.0);

  const [costs, setCosts] = useState<CostBreakdown>({
    seeds: 2000,
    land_preparation: 3500,
    fertilizers_and_manure: 4500,
    crop_protection_and_pesticides: 1200,
    irrigation_electricity: 1500,
    labor: 5500,
    machinery_rent: 2800,
    harvesting: 3500,
    packaging_and_bags: 600,
    transportation: 1400,
    storage_and_market_cess: 500,
  });

  const [result, setResult] = useState<ProfitabilityResponse | null>(null);
  const [isCalculating, setIsCalculating] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const handleCalculate = async () => {
    setIsCalculating(true);
    setErrorMsg(null);
    try {
      const data = await calculateProfitability({
        crop_name: cropName,
        farm_area: farmArea,
        area_unit: 'Acres',
        expected_yield_per_acre: expectedYield,
        yield_unit: 'Quintals',
        farm_gate_price_per_unit: pricePerUnit,
        costs: costs,
      });
      setResult(data);
    } catch (e: any) {
      setErrorMsg(e?.message || 'Unable to calculate profitability right now.');
    } finally {
      setIsCalculating(false);
    }
  };

  const handleExport = async (format: 'pdf' | 'txt') => {
    if (!result) return;
    const reportData = {
      title: `${cropName} Farm Profitability Report`,
      farmer_name: currentUser?.full_name || 'Farmer',
      location: currentUser?.district ? `${currentUser.district}, ${currentUser?.state || 'Karnataka'}` : 'Karnataka',
      language,
      details: {
        'Crop Name': result.crop_name,
        'Farm Area': `${result.farm_area} ${result.area_unit}`,
        'Gross Revenue': `₹${result.gross_revenue.toLocaleString('en-IN')}`,
        'Total Production Costs': `₹${result.total_cost.toLocaleString('en-IN')}`,
        'Estimated Net Return': `₹${result.net_return.toLocaleString('en-IN')}`,
        'Break-Even Price': `₹${result.break_even_price.toLocaleString('en-IN')} / Quintal`,
        'Break-Even Yield': `${result.break_even_yield} Quintals`,
        'Return on Investment (ROI)': `${result.roi_percentage}%`,
      },
    };
    await downloadReport(reportData, format);
  };

  return (
    <div className="max-w-6xl mx-auto space-y-6">
      {/* Header */}
      <div className="bg-white p-6 rounded-2xl border border-stone-200 shadow-sm flex items-center justify-between">
        <div className="flex items-center space-x-3">
          <div className="w-12 h-12 rounded-xl bg-krishi-100 flex items-center justify-center text-krishi-800">
            <Calculator className="w-6 h-6" />
          </div>
          <div>
            <h2 className="text-xl font-bold text-stone-900">{t.calculator.title}</h2>
            <p className="text-sm text-stone-500">{t.calculator.subtitle}</p>
          </div>
        </div>
      </div>

      {errorMsg && (
        <div className="p-3 bg-rose-50 border border-rose-200 rounded-xl flex items-center space-x-2 text-xs text-rose-800">
          <AlertCircle className="w-4 h-4 text-rose-600 shrink-0" />
          <span>{errorMsg}</span>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Input Form Column (7 cols) */}
        <div className="lg:col-span-7 bg-white p-6 rounded-2xl border border-stone-200 shadow-sm space-y-5">
          <h3 className="font-bold text-stone-800 text-sm uppercase tracking-wider pb-2 border-b border-stone-100">
            ಮೂಲ ಬೆಳೆ ಮತ್ತು ಜಮೀನಿನ ಮಾಹಿತಿ (Crop & Area)
          </h3>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-medium text-stone-600 mb-1">{t.calculator.cropName}</label>
              <select
                value={cropName}
                onChange={(e) => setCropName(e.target.value)}
                className="w-full px-3 py-2 bg-stone-50 border border-stone-200 rounded-lg text-sm"
              >
                <option value="Finger Millet (Ragi)">Finger Millet (ರಾಗಿ)</option>
                <option value="Paddy (Rice)">Paddy (ಭತ್ತ)</option>
                <option value="Red Gram (Tur)">Red Gram (ತೊಗರಿ)</option>
                <option value="Chia Seeds">Chia Seeds (ಚಿಯಾ ಬೀಜಗಳು)</option>
                <option value="Tomato">Tomato (ಟೊಮೇಟೊ)</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium text-stone-600 mb-1">{t.calculator.farmArea}</label>
              <input
                type="number"
                step="0.5"
                value={farmArea}
                onChange={(e) => setFarmArea(parseFloat(e.target.value) || 1)}
                className="w-full px-3 py-2 bg-stone-50 border border-stone-200 rounded-lg text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-stone-600 mb-1">{t.calculator.expectedYield}</label>
              <input
                type="number"
                step="0.5"
                value={expectedYield}
                onChange={(e) => setExpectedYield(parseFloat(e.target.value) || 1)}
                className="w-full px-3 py-2 bg-stone-50 border border-stone-200 rounded-lg text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-stone-600 mb-1">{t.calculator.pricePerUnit}</label>
              <input
                type="number"
                step="50"
                value={pricePerUnit}
                onChange={(e) => setPricePerUnit(parseFloat(e.target.value) || 0)}
                className="w-full px-3 py-2 bg-stone-50 border border-stone-200 rounded-lg text-sm"
              />
            </div>
          </div>

          <h3 className="font-bold text-stone-800 text-sm uppercase tracking-wider pt-3 pb-2 border-b border-stone-100">
            {t.calculator.costsTitle}
          </h3>

          <div className="grid grid-cols-2 sm:grid-cols-3 gap-3 text-xs">
            {Object.keys(costs).map((key) => (
              <div key={key}>
                <label className="block text-stone-500 capitalize mb-1 truncate">
                  {key.replace(/_/g, ' ')}
                </label>
                <input
                  type="number"
                  value={(costs as any)[key]}
                  onChange={(e) =>
                    setCosts({ ...costs, [key]: parseFloat(e.target.value) || 0 })
                  }
                  className="w-full px-2.5 py-1.5 bg-stone-50 border border-stone-200 rounded-md text-xs font-mono"
                />
              </div>
            ))}
          </div>

          <button
            onClick={handleCalculate}
            disabled={isCalculating}
            className="w-full bg-krishi-700 hover:bg-krishi-800 text-white font-medium py-3 rounded-xl transition shadow-xs flex items-center justify-center space-x-2"
          >
            <Calculator className="w-4 h-4" />
            <span>{isCalculating ? 'ಲೆಕ್ಕಹಾಕಲಾಗುತ್ತಿದೆ...' : t.calculator.calculateBtn}</span>
          </button>
        </div>

        {/* Results & Scenarios Column (5 cols) */}
        <div className="lg:col-span-5 space-y-5">
          {result ? (
            <div className="bg-white p-6 rounded-2xl border border-stone-200 shadow-sm space-y-5">
              <div className="flex items-center justify-between pb-3 border-b border-stone-100">
                <h3 className="font-bold text-stone-900">{t.calculator.resultsTitle}</h3>
                <span className="text-xs bg-krishi-100 text-krishi-800 font-semibold px-2.5 py-0.5 rounded-full">
                  ROI: {result.roi_percentage}%
                </span>
              </div>

              {/* Key Metric Cards */}
              <div className="grid grid-cols-2 gap-3">
                <div className="bg-stone-50 p-3 rounded-xl border border-stone-200">
                  <span className="text-xs text-stone-500 block">{t.calculator.grossRevenue}</span>
                  <span className="text-base font-bold text-stone-900 font-mono">
                    ₹{result.gross_revenue.toLocaleString('en-IN')}
                  </span>
                </div>
                <div className="bg-stone-50 p-3 rounded-xl border border-stone-200">
                  <span className="text-xs text-stone-500 block">{t.calculator.totalCosts}</span>
                  <span className="text-base font-bold text-rose-700 font-mono">
                    ₹{result.total_cost.toLocaleString('en-IN')}
                  </span>
                </div>
              </div>

              {/* Net Return Highlight */}
              <div className={`p-4 rounded-xl border ${result.net_return >= 0 ? 'bg-emerald-50 border-emerald-200' : 'bg-rose-50 border-rose-200'}`}>
                <span className="text-xs font-semibold text-stone-600 block">{t.calculator.netReturn}</span>
                <span className={`text-2xl font-black font-mono ${result.net_return >= 0 ? 'text-emerald-800' : 'text-rose-800'}`}>
                  ₹{result.net_return.toLocaleString('en-IN')}
                </span>
                <p className="text-[11px] text-stone-500 mt-1">
                  ಎಕರೆಗೆ ಅಂದಾಜು ನಿವ್ವಳ ಲಾಭ: ₹{(result.net_return / result.farm_area).toLocaleString('en-IN')}
                </p>
              </div>

              {/* Break-even Metrics */}
              <div className="text-xs space-y-2 pt-2 border-t border-stone-100">
                <div className="flex justify-between text-stone-600">
                  <span>{t.calculator.breakEvenPrice}:</span>
                  <span className="font-bold font-mono text-stone-900">₹{result.break_even_price} / Quintal</span>
                </div>
                <div className="flex justify-between text-stone-600">
                  <span>{t.calculator.breakEvenYield}:</span>
                  <span className="font-bold font-mono text-stone-900">{result.break_even_yield} Quintals</span>
                </div>
              </div>

              {/* 3 Sensitivity Scenarios */}
              <div className="pt-3 border-t border-stone-100">
                <h4 className="text-xs font-bold text-stone-800 mb-2 flex items-center">
                  <TrendingUp className="w-3.5 h-3.5 mr-1 text-krishi-600" />
                  {t.calculator.scenariosTitle}
                </h4>
                <div className="space-y-2">
                  {result.scenarios.map((sc, idx) => (
                    <div key={idx} className="bg-stone-50 p-2.5 rounded-lg border border-stone-200 text-xs">
                      <div className="flex justify-between font-semibold">
                        <span>{sc.scenario}</span>
                        <span className={sc.net_return >= 0 ? 'text-emerald-700 font-mono' : 'text-rose-700 font-mono'}>
                          ₹{sc.net_return.toLocaleString('en-IN')}
                        </span>
                      </div>
                      <div className="text-[11px] text-stone-500 mt-0.5">
                        ಇಳುವರಿ: {sc.yield_amount} Qnt | ದರ: ₹{sc.price_per_unit} | ROI: {sc.roi_percentage}%
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              {/* Export Buttons */}
              <div className="pt-2 flex items-center space-x-2">
                <button
                  onClick={() => handleExport('pdf')}
                  className="flex-1 bg-stone-100 hover:bg-stone-200 text-stone-800 py-2 rounded-lg text-xs font-medium flex items-center justify-center space-x-1.5 transition"
                >
                  <Download className="w-3.5 h-3.5" />
                  <span>{t.calculator.exportPdf}</span>
                </button>
                <button
                  onClick={() => handleExport('txt')}
                  className="flex-1 bg-stone-100 hover:bg-stone-200 text-stone-800 py-2 rounded-lg text-xs font-medium flex items-center justify-center space-x-1.5 transition"
                >
                  <FileText className="w-3.5 h-3.5" />
                  <span>{t.calculator.exportTxt}</span>
                </button>
              </div>

              <p className="text-[11px] text-stone-400 italic">
                * {result.disclaimer}
              </p>
            </div>
          ) : (
            <div className="bg-white p-8 rounded-2xl border border-stone-200 shadow-sm text-center text-stone-500 space-y-3">
              <Calculator className="w-10 h-10 text-krishi-300 mx-auto" />
              <p className="text-sm">
                ಎಡಭಾಗದಲ್ಲಿ ನಿಮ್ಮ ಬೆಳೆ ಮತ್ತು ವೆಚ್ಚಗಳನ್ನು ನಮೂದಿಸಿ "ಲೆಕ್ಕಾಚಾರ ಮಾಡಿ" ಬಟನ್ ಒತ್ತಿ.
              </p>
            </div>
          )}
        </div>
      </div>

      {errorMsg && (
        <div className="p-3 bg-rose-50 border border-rose-200 rounded-xl flex items-center space-x-2 text-xs text-rose-800">
          <AlertCircle className="w-4 h-4 text-rose-600 shrink-0" />
          <span>{errorMsg}</span>
        </div>
      )}
    </div>
  );
};
