import React from 'react';
import { AlertOctagon, PhoneCall, CheckCircle2, ShieldAlert } from 'lucide-react';
import { RedFlagAlert } from '../../types';
import { useLanguage } from '../../hooks/useLanguage';

interface EmergencyAlertModalProps {
  isOpen: boolean;
  alerts: RedFlagAlert[];
  onDismiss: () => void;
}

export const EmergencyAlertModal: React.FC<EmergencyAlertModalProps> = ({
  isOpen,
  alerts,
  onDismiss,
}) => {
  const { language, t } = useLanguage();

  if (!isOpen || alerts.length === 0) return null;

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="emergency-alert-title"
      className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/80 backdrop-blur-xs animate-in fade-in duration-200"
    >
      <div className="bg-white rounded-2xl max-w-xl w-full border-4 border-emergency-600 shadow-2xl overflow-hidden">
        {/* Red header banner */}
        <div className="bg-emergency-600 text-white p-5 flex items-center gap-3.5">
          <div className="p-2.5 bg-emergency-700/60 rounded-xl shrink-0">
            <AlertOctagon className="w-8 h-8 animate-pulse text-white" />
          </div>
          <div>
            <h2 id="emergency-alert-title" className="text-xl font-black uppercase tracking-wide">
              {t.emergency.alertTitle}
            </h2>
            <p className="text-emergency-100 text-xs sm:text-sm font-medium">
              {t.emergency.alertSubtitle}
            </p>
          </div>
        </div>

        {/* Content body */}
        <div className="p-6 space-y-4">
          <div className="bg-emergency-50 border border-emergency-200 rounded-xl p-4 text-emergency-900 text-sm">
            <p className="font-semibold mb-1 flex items-center gap-1.5 text-emergency-800">
              <ShieldAlert className="w-4 h-4 text-emergency-600 shrink-0" />
              {t.emergency.triageInstruction}
            </p>
          </div>

          {/* List of triggered alerts */}
          <div className="space-y-3">
            <h4 className="text-xs font-bold uppercase tracking-wider text-slate-500">
              Triggered Warning Conditions:
            </h4>
            {alerts.map((alert, idx) => (
              <div
                key={idx}
                className="bg-slate-50 border border-slate-200 rounded-xl p-3.5 text-slate-800 text-xs sm:text-sm"
              >
                <div className="flex items-center justify-between gap-2 mb-1">
                  <span className="font-bold text-emergency-700">
                    {language === 'hi' ? alert.title_hi : alert.title_en}
                  </span>
                  <span className="bg-emergency-100 text-emergency-800 px-2 py-0.5 rounded text-2xs font-extrabold uppercase">
                    {alert.rule_id}
                  </span>
                </div>
                <p className="text-slate-600 text-xs mb-2">
                  {language === 'hi' ? alert.message_hi : alert.message_en}
                </p>
                <div className="text-xs font-semibold text-emergency-800 bg-white p-2 rounded-lg border border-emergency-100 flex items-start gap-1.5">
                  <span className="shrink-0 font-bold">Action Required:</span>
                  <span>{language === 'hi' ? alert.action_hi : alert.action_en}</span>
                </div>
              </div>
            ))}
          </div>

          {/* Emergency call box */}
          <div className="bg-slate-900 text-white rounded-xl p-4 flex flex-col sm:flex-row items-center justify-between gap-3 text-center sm:text-left">
            <div className="flex items-center gap-2.5">
              <PhoneCall className="w-5 h-5 text-brand-400 shrink-0" />
              <div>
                <p className="font-bold text-sm">{t.emergency.callEmergency}</p>
                <p className="text-2xs text-slate-400">Emergency Ambulances & Police Dispatch in India</p>
              </div>
            </div>
            <a
              href="tel:112"
              className="px-4 py-2 bg-emergency-600 hover:bg-emergency-500 text-white text-xs font-bold rounded-lg shadow transition-colors"
            >
              Dial 112 / 108
            </a>
          </div>
        </div>

        {/* Modal footer */}
        <div className="bg-slate-50 px-6 py-4 border-t border-slate-200 flex justify-between items-center text-xs">
          <span className="text-slate-400 italic">Academic prototype simulation notice</span>
          <button
            type="button"
            onClick={onDismiss}
            className="px-4 py-2 bg-slate-200 hover:bg-slate-300 text-slate-800 font-semibold rounded-lg transition-colors focus:ring-2 focus:ring-slate-400"
          >
            {t.emergency.dismissForDemo}
          </button>
        </div>
      </div>
    </div>
  );
};

