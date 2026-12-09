import React, { useEffect, useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { MonitorCheck, ArrowRight, AlertCircle, Languages, ShieldCheck, Ticket } from 'lucide-react';
import { useLanguage } from '../hooks/useLanguage';
import { api, setKioskToken } from '../services/api';

export const KioskCheckInCodePage: React.FC = () => {
  const { language, setLanguage } = useLanguage();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();

  const [code, setCode] = useState(() => (searchParams.get('code') || '').trim().toUpperCase());
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const qCode = (searchParams.get('code') || '').trim().toUpperCase();
    if (qCode) setCode(qCode);
  }, [searchParams]);

  const isHi = language === 'hi';

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    const cleaned = code.trim().toUpperCase();
    if (!cleaned) return;
    setError(null);
    setSubmitting(true);
    try {
      const session = await api.redeemKioskCode(cleaned, language);
      setKioskToken(session.kiosk_token || null);
      if (session.summary_ready) {
        navigate(`/kiosk/summary/${session.encounter_id}`);
      } else if (session.has_active_consent) {
        navigate(`/kiosk/interview/${session.encounter_id}`);
      } else {
        navigate(`/kiosk/check-in/${session.encounter_id}`);
      }
    } catch (err: any) {
      setError(
        err.message ||
          (isHi
            ? 'अमान्य या समाप्त कियोस्क कोड। कृपया रिसेप्शन से नई पर्ची प्राप्त करें।'
            : 'Invalid, expired, or already-used kiosk code. Please check your slip or alert Reception.')
      );
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="max-w-2xl mx-auto space-y-6">
      <div className="text-center space-y-2">
        <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-brand-100 text-brand-800 text-xs font-bold border border-brand-200">
          <MonitorCheck className="w-4 h-4" />
          <span>{isHi ? 'अस्पताल डिजिटल मशीन चेक-इन' : 'Hospital Digital Machine Check-In'}</span>
        </div>
        <h1 className="text-2xl sm:text-3xl font-black text-slate-900 tracking-tight">
          {isHi ? 'अपना कियोस्क चेक-इन कोड दर्ज करें' : 'Enter Your Reception Kiosk Code'}
        </h1>
        <p className="text-xs sm:text-sm text-slate-500 max-w-lg mx-auto">
          {isHi
            ? 'रिसेप्शन पर्ची पर दिया गया एकल-उपयोग कोड (MK-XXXX-XXXX) दर्ज करें ताकि डॉक्टर के परामर्श से पहले आपका लक्षण साक्षात्कार शुरू हो सके।'
            : 'Enter the single-use code (MK-XXXX-XXXX) from your OPD reception slip to complete your guided symptom history before seeing your doctor.'}
        </p>
      </div>

      <div className="bg-white rounded-3xl border border-slate-200 p-6 sm:p-10 shadow-sm space-y-6">
        {/* Big Touch Language Selector */}
        <div>
          <p className="text-xs font-bold uppercase tracking-wider text-slate-600 mb-2 flex items-center gap-1.5">
            <Languages className="w-4 h-4 text-brand-600" />
            <span>{isHi ? 'इंटरव्यू की भाषा चुनें' : 'Select Interview Language'}</span>
          </p>
          <div className="grid grid-cols-2 gap-3">
            <button
              type="button"
              onClick={() => setLanguage('en')}
              className={`py-3.5 px-4 rounded-2xl border-2 text-sm font-extrabold transition-all ${
                language === 'en'
                  ? 'border-brand-600 bg-brand-50 text-brand-900 shadow-2xs'
                  : 'border-slate-200 bg-white text-slate-600 hover:border-slate-300'
              }`}
            >
              English (India)
            </button>
            <button
              type="button"
              onClick={() => setLanguage('hi')}
              className={`py-3.5 px-4 rounded-2xl border-2 text-sm font-extrabold transition-all ${
                language === 'hi'
                  ? 'border-brand-600 bg-brand-50 text-brand-900 shadow-2xs'
                  : 'border-slate-200 bg-white text-slate-600 hover:border-slate-300'
              }`}
            >
              हिन्दी (Hindi)
            </button>
          </div>
        </div>

        {error && (
          <div role="alert" className="rounded-xl bg-emergency-50 border border-emergency-200 p-4 text-xs text-emergency-800 flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label htmlFor="kiosk-code-input" className="block text-xs font-bold uppercase tracking-wider text-slate-600 mb-2">
              {isHi ? 'कियोस्क विज़िट कोड' : 'Single-Use Kiosk Check-In Code'}
            </label>
            <input
              id="kiosk-code-input"
              type="text"
              required
              autoFocus
              value={code}
              onChange={(e) => setCode(e.target.value.toUpperCase())}
              placeholder="MK-XXXX-XXXX"
              className="w-full rounded-2xl border-2 border-slate-300 focus:border-brand-600 focus:outline-none px-5 py-4 text-center font-mono text-2xl sm:text-3xl font-black tracking-widest text-slate-900 placeholder:text-slate-300"
            />
          </div>

          <button
            type="submit"
            disabled={submitting || code.trim().length < 6}
            className="w-full py-4 rounded-2xl bg-brand-700 hover:bg-brand-800 disabled:opacity-50 text-white font-black text-base flex items-center justify-center gap-2 shadow-sm transition-colors"
          >
            <Ticket className="w-5 h-5" />
            <span>
              {submitting
                ? isHi
                  ? 'सत्यापन हो रहा है...'
                  : 'Verifying Single-Use Code...'
                : isHi
                ? 'साक्षात्कार शुरू करें'
                : 'Start Hospital Kiosk Interview'}
            </span>
            <ArrowRight className="w-5 h-5" />
          </button>
        </form>

        <div className="pt-4 border-t border-slate-100 flex flex-col sm:flex-row sm:items-center justify-between gap-3 text-xs text-slate-500">
          <span className="inline-flex items-center gap-1.5">
            <ShieldCheck className="w-4 h-4 text-emerald-600" />
            <span>
              {isHi
                ? 'कियोस्क कोड केवल एक बार उपयोग के लिए मान्य है'
                : 'Code expires automatically and works only once for privacy'}
            </span>
          </span>
          <Link
            to="/kiosk/register"
            onClick={() => setKioskToken(null)}
            className="font-bold text-brand-700 hover:text-brand-800 underline underline-offset-2"
          >
            {isHi ? 'बिना अपॉइंटमेंट डेमो चेक-इन →' : 'Standalone Walk-In Demo (No Slip) →'}
          </Link>
        </div>
      </div>
    </div>
  );
};
