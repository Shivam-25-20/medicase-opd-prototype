import React, { useState } from 'react';
import { ShieldCheck, FileCheck, AlertCircle } from 'lucide-react';
import { useLanguage } from '../../hooks/useLanguage';

interface ConsentCardProps {
  onConsentGranted: (consentText: string) => void;
  isLoading?: boolean;
}

export const ConsentCard: React.FC<ConsentCardProps> = ({ onConsentGranted, isLoading = false }) => {
  const { language, t } = useLanguage();
  const [agreed, setAgreed] = useState(false);

  const consentText =
    language === 'hi'
      ? 'मैं डॉक्टर की समीक्षा के लिए प्रारंभिक नैदानिक सारांश तैयार करने के उद्देश्य से अपने लक्षणों, चिकित्सा इतिहास और दवा विवरण प्रदान करने की स्पष्ट सहमति देता/देती हूँ। मैं समझता/समझती हूँ कि यह एक शैक्षणिक प्रोटोटाइप है और चिकित्सीय निदान या उपचार प्रदान नहीं करता है।'
      : 'I explicitly consent to providing my medical symptoms, history, and medication details for the purpose of generating a preliminary clinical summary draft for healthcare provider review. I understand this is an educational prototype and does not provide medical diagnosis or treatment.';

  return (
    <div className="bg-white rounded-2xl border border-slate-200 shadow-sm p-6 sm:p-8 max-w-2xl mx-auto">
      <div className="flex items-center gap-3.5 mb-6">
        <div className="w-12 h-12 rounded-xl bg-brand-100 flex items-center justify-center text-brand-700 shrink-0">
          <ShieldCheck className="w-7 h-7" />
        </div>
        <div>
          <h2 className="text-xl font-bold text-slate-900">{t.consent.title}</h2>
          <p className="text-xs sm:text-sm text-slate-500">{t.consent.subtitle}</p>
        </div>
      </div>

      <div className="bg-slate-50 border border-slate-200 rounded-xl p-5 mb-6 text-sm text-slate-700 leading-relaxed">
        <h4 className="font-semibold text-slate-900 mb-2 flex items-center gap-1.5">
          <FileCheck className="w-4 h-4 text-brand-600" />
          {t.consent.statementTitle}
        </h4>
        <p className="italic text-slate-600 mb-3">"{consentText}"</p>
        <div className="text-xs text-amber-800 bg-amber-50 p-2.5 rounded-lg border border-amber-200 flex items-start gap-2">
          <AlertCircle className="w-4 h-4 text-amber-600 shrink-0 mt-0.5" />
          <span>{t.consent.withdrawalNotice}</span>
        </div>
      </div>

      <div className="mb-6">
        <label className="flex items-start gap-3 cursor-pointer select-none">
          <input
            type="checkbox"
            checked={agreed}
            onChange={(e) => setAgreed(e.target.checked)}
            className="mt-1 h-5 w-5 rounded border-slate-300 text-brand-600 focus:ring-brand-500 cursor-pointer"
          />
          <span className="text-sm font-medium text-slate-800 leading-snug">
            {t.consent.agreeCheckbox}
          </span>
        </label>
      </div>

      <button
        type="button"
        disabled={!agreed || isLoading}
        onClick={() => onConsentGranted(consentText)}
        className={`w-full py-3.5 px-6 rounded-xl font-bold text-sm sm:text-base flex items-center justify-center gap-2 shadow-sm transition-all ${
          agreed && !isLoading
            ? 'bg-brand-700 hover:bg-brand-800 text-white hover:shadow active:scale-98'
            : 'bg-slate-200 text-slate-400 cursor-not-allowed'
        }`}
      >
        <ShieldCheck className="w-5 h-5" />
        <span>{isLoading ? t.common.loading : t.consent.proceedBtn}</span>
      </button>
    </div>
  );
};

