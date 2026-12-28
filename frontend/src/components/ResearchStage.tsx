import React from 'react';
import { Activity, Cpu, Database, Sprout } from 'lucide-react';
import { Language } from '../types';

interface ResearchStageProps {
  language: Language;
  evaluationReady: boolean;
}

const copy = {
  en: {
    eyebrow: 'FARMBRIDGE AI • RESEARCH WORKSPACE',
    title: 'Evidence first. Better farming decisions.',
    description:
      'Explore the project’s existing crop, symptom-text, and yield models. Their saved evaluation results are shown below when available.',
    reportReady: 'Saved evaluation report connected',
    reportPending: 'Saved evaluation report not loaded',
    crop: 'Crop suitability',
    cropDetail: 'Soil + climate',
    disease: 'Disease classifier',
    diseaseDetail: 'Symptoms • text model',
    yield: 'Yield estimator',
    yieldDetail: 'District-level',
    imageTitle: 'Leaf-photo diagnosis',
    imageStatus: 'Not available — verified image data and validation are still required.',
    note: 'The current disease model uses symptom text; it does not diagnose a leaf photo.',
  },
  kn: {
    eyebrow: 'ಫಾರ್ಮ್‌ಬ್ರಿಡ್ಜ್ AI • ಸಂಶೋಧನಾ ಕಾರ್ಯಕ್ಷೇತ್ರ',
    title: 'ಮೊದಲು ಸಾಕ್ಷ್ಯ. ಉತ್ತಮ ಕೃಷಿ ನಿರ್ಧಾರಗಳು.',
    description:
      'ಯೋಜನೆಯಲ್ಲಿರುವ ಬೆಳೆ, ಲಕ್ಷಣ-ಪಠ್ಯ ಮತ್ತು ಇಳುವರಿ ಮಾದರಿಗಳನ್ನು ಪರಿಶೀಲಿಸಿ. ಉಳಿಸಿದ ಮೌಲ್ಯಮಾಪನ ಫಲಿತಾಂಶಗಳು ಲಭ್ಯವಿದ್ದಾಗ ಕೆಳಗೆ ಕಾಣುತ್ತವೆ.',
    reportReady: 'ಉಳಿಸಿದ ಮೌಲ್ಯಮಾಪನ ವರದಿ ಸಂಪರ್ಕಗೊಂಡಿದೆ',
    reportPending: 'ಮೌಲ್ಯಮಾಪನ ವರದಿ ಲೋಡ್ ಆಗಿಲ್ಲ',
    crop: 'ಬೆಳೆ ಸೂಕ್ತತೆ',
    cropDetail: 'ಮಣ್ಣು + ಹವಾಮಾನ',
    disease: 'ರೋಗ ವರ್ಗೀಕರಣ',
    diseaseDetail: 'ಲಕ್ಷಣಗಳು • ಪಠ್ಯ ಮಾದರಿ',
    yield: 'ಇಳುವರಿ ಅಂದಾಜು',
    yieldDetail: 'ಜಿಲ್ಲಾ ಮಟ್ಟದಲ್ಲಿ',
    imageTitle: 'ಎಲೆ-ಚಿತ್ರ ರೋಗ ಗುರುತಿಸುವಿಕೆ',
    imageStatus: 'ಲಭ್ಯವಿಲ್ಲ — ಪರಿಶೀಲಿತ ಚಿತ್ರ ಡೇಟಾ ಮತ್ತು ಮೌಲ್ಯಮಾಪನ ಅಗತ್ಯವಿದೆ.',
    note: 'ಪ್ರಸ್ತುತ ರೋಗ ಮಾದರಿ ಲಕ್ಷಣ ಪಠ್ಯವನ್ನು ಬಳಸುತ್ತದೆ; ಎಲೆ ಫೋಟೋವನ್ನು ರೋಗನಿರ್ಣಯ ಮಾಡುವುದಿಲ್ಲ.',
  },
  hi: {
    eyebrow: 'FARMBRIDGE AI • रिसर्च वर्कस्पेस',
    title: 'पहले प्रमाण। फिर बेहतर खेती के फैसले।',
    description:
      'प्रोजेक्ट के मौजूदा फसल, लक्षण-पाठ और उपज मॉडल देखें। सहेजे गए मूल्यांकन परिणाम उपलब्ध होने पर नीचे दिखेंगे।',
    reportReady: 'सहेजी गई मूल्यांकन रिपोर्ट जुड़ी है',
    reportPending: 'मूल्यांकन रिपोर्ट लोड नहीं हुई',
    crop: 'फसल उपयुक्तता',
    cropDetail: 'मिट्टी + जलवायु',
    disease: 'रोग वर्गीकरण',
    diseaseDetail: 'लक्षण • टेक्स्ट मॉडल',
    yield: 'उपज अनुमान',
    yieldDetail: 'जिला स्तर',
    imageTitle: 'पत्ती-फोटो रोग पहचान',
    imageStatus: 'उपलब्ध नहीं — सत्यापित इमेज डेटा और मूल्यांकन अभी आवश्यक हैं।',
    note: 'मौजूदा रोग मॉडल लक्षण-पाठ का उपयोग करता है; यह पत्ती की फोटो का निदान नहीं करता।',
  },
} satisfies Record<Language, Record<string, string>>;

export const ResearchStage: React.FC<ResearchStageProps> = ({ language, evaluationReady }) => {
  const text = copy[language];
  const models = [
    { title: text.crop, detail: text.cropDetail, icon: Sprout, className: 'research-stage__model--crop' },
    { title: text.disease, detail: text.diseaseDetail, icon: Activity, className: 'research-stage__model--disease' },
    { title: text.yield, detail: text.yieldDetail, icon: Cpu, className: 'research-stage__model--yield' },
  ];

  return (
    <section className="research-stage" aria-labelledby="research-stage-title">
      <div className="research-stage__copy">
        <p className="research-stage__eyebrow">
          <Database aria-hidden="true" size={14} />
          {text.eyebrow}
        </p>
        <h2 id="research-stage-title">{text.title}</h2>
        <p className="research-stage__description">{text.description}</p>
        <div className="research-stage__report" role="status" aria-live="polite">
          <span className={`research-stage__status-dot${evaluationReady ? ' is-ready' : ''}`} />
          {evaluationReady ? text.reportReady : text.reportPending}
        </div>
      </div>

      <div className="research-stage__scene" aria-hidden="true">
        <div className="research-stage__orbit research-stage__orbit--outer" />
        <div className="research-stage__orbit research-stage__orbit--inner" />
        <div className="research-stage__field">
          <span />
          <span />
          <span />
          <span />
          <span />
        </div>
        <div className="research-stage__plant">
          <Sprout size={82} strokeWidth={1.2} />
        </div>
        {models.map(({ title, detail, icon: Icon, className }) => (
          <div className={`research-stage__model ${className}`} key={title}>
            <Icon size={16} aria-hidden="true" />
            <span>
              <strong>{title}</strong>
              <small>{detail}</small>
            </span>
          </div>
        ))}
        <div className="research-stage__ground" />
      </div>

      <div className="research-stage__boundary">
        <div>
          <strong>{text.imageTitle}</strong>
          <p>{text.imageStatus}</p>
        </div>
        <p className="research-stage__note">{text.note}</p>
      </div>
    </section>
  );
};
