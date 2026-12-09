import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  HeartPulse,
  UserPlus,
  LayoutDashboard,
  ShieldCheck,
  Languages,
  Mic,
  FileText,
  Sparkles,
  AlertTriangle,
  ArrowRight,
  ClipboardList,
  CheckCircle2,
  Activity,
} from 'lucide-react';
import { useLanguage } from '../hooks/useLanguage';
import { api } from '../services/api';

export const LandingPage: React.FC = () => {
  const { language, t } = useLanguage();
  const [healthData, setHealthData] = useState<any>(null);

  useEffect(() => {
    api.getHealth()
      .then(setHealthData)
      .catch((e) => console.warn('Health check fetch failed:', e));
  }, []);

  return (
    <div className="space-y-12 sm:space-y-16">
      {/* Hero Section */}
      <section className="relative overflow-hidden rounded-3xl bg-gradient-to-b from-brand-900 via-navy-900 to-slate-900 text-white p-8 sm:p-14 shadow-xl border border-brand-800/40">
        <div className="relative z-10 max-w-3xl space-y-6">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-brand-500/20 text-brand-300 text-xs font-semibold border border-brand-400/30">
            <Activity className="w-3.5 h-3.5 text-brand-400 animate-pulse" />
            <span>Academic CA Prototype • General Hospital OPD Setting</span>
          </div>

          <h1 className="text-3xl sm:text-5xl font-black tracking-tight leading-tight">
            AI-Powered Clinical Intake & Medical Document Assistant
          </h1>

          <p className="text-sm sm:text-lg text-slate-300 font-normal leading-relaxed">
            Designed to dramatically reduce manual history-taking time in Indian hospital OPDs.
            Features native English and Hindi guided intake, voice dictation, client-side OCR for
            prescriptions, structured HPI & systemic review, and clinician-verified drafts.
          </p>

          {/* Call to action buttons */}
          <div className="flex flex-col sm:flex-row items-stretch sm:items-center gap-4 pt-4">
            <Link
              to="/login"
              className="px-6 py-4 rounded-xl font-bold text-sm sm:text-base text-brand-950 bg-gradient-to-r from-brand-400 to-brand-300 hover:from-brand-300 hover:to-brand-200 shadow-md flex items-center justify-center gap-2.5 transition-all hover:scale-102 active:scale-98"
            >
              <UserPlus className="w-5 h-5 text-brand-950" />
              <span>Portal Sign In (Patient / Doctor / Reception / Admin)</span>
              <ArrowRight className="w-4 h-4 ml-1 text-brand-900" />
            </Link>

            <Link
              to="/kiosk"
              className="px-6 py-4 rounded-xl font-bold text-sm sm:text-base text-white bg-slate-800/80 hover:bg-slate-700/80 border border-slate-700 shadow flex items-center justify-center gap-2.5 transition-all active:scale-98"
            >
              <LayoutDashboard className="w-5 h-5 text-brand-400" />
              <span>Hospital Digital Machine (Kiosk Demo)</span>
            </Link>
          </div>
        </div>

        {/* Decorative background shapes */}
        <div className="absolute -right-10 -bottom-10 w-96 h-96 bg-brand-600/10 rounded-full blur-3xl pointer-events-none"></div>
      </section>

      {/* Prototype Status Bar */}
      <section className="bg-white rounded-2xl border border-slate-200 p-4 sm:p-5 shadow-2xs flex flex-wrap items-center justify-between gap-4 text-xs">
        <div className="flex items-center gap-2.5">
          <span className="flex h-3 w-3 relative">
            <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75"></span>
            <span className="relative inline-flex rounded-full h-3 w-3 bg-emerald-500"></span>
          </span>
          <span className="font-semibold text-slate-800">
            Backend API: {healthData ? 'Healthy & Connected' : 'Checking...'}
          </span>
        </div>

        <div className="flex items-center gap-4 text-slate-500">
          <span>
            Gemini GenAI:{' '}
            <strong className="text-slate-800">
              {healthData?.gemini_service_configured ? 'Active (gemini-2.5-flash)' : 'Demo Fallback Ready'}
            </strong>
          </span>
          <span className="hidden md:inline">•</span>
          <span>
            Database: <strong className="text-slate-800">{healthData?.database_engine || 'Checking...'}</strong>
          </span>
          <span className="hidden md:inline">•</span>
          <span>
            ABHA / ABDM: <strong className="text-amber-700">Disconnected (Demo)</strong>
          </span>
        </div>
      </section>

      {/* Core Architectural Pillars */}
      <section className="space-y-6">
        <div>
          <h2 className="text-xl sm:text-2xl font-bold text-slate-900 tracking-tight">
            Comprehensive Prototype Capabilities
          </h2>
          <p className="text-xs sm:text-sm text-slate-500 mt-1">
            Engineered to address practical pain points in busy general hospital outpatient departments.
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {/* Card 1: Bilingual & Voice */}
          <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-2xs space-y-3">
            <div className="w-12 h-12 rounded-xl bg-blue-50 text-blue-700 flex items-center justify-center">
              <Languages className="w-6 h-6" />
            </div>
            <h3 className="text-base font-bold text-slate-900">Bilingual English & Hindi Intake</h3>
            <p className="text-xs text-slate-600 leading-relaxed">
              Every question, button, validation message, and consent statement is translated in dedicated dictionaries.
              Includes browser Web Speech audio reading and voice dictation.
            </p>
          </div>

          {/* Card 2: Structured General OPD History */}
          <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-2xs space-y-3">
            <div className="w-12 h-12 rounded-xl bg-amber-50 text-amber-700 flex items-center justify-center">
              <ClipboardList className="w-6 h-6" />
            </div>
            <h3 className="text-base font-bold text-slate-900">Structured General OPD History</h3>
            <p className="text-xs text-slate-600 leading-relaxed">
              Captures chief complaint, HPI, past medical and surgical history, medications, allergies,
              lifestyle habits, systemic review, and prior investigations cleanly before physician review.
            </p>
          </div>

          {/* Card 3: Deterministic Red-Flags */}
          <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-2xs space-y-3">
            <div className="w-12 h-12 rounded-xl bg-emergency-50 text-emergency-700 flex items-center justify-center">
              <AlertTriangle className="w-6 h-6" />
            </div>
            <h3 className="text-base font-bold text-slate-900">Deterministic Red-Flag Rules</h3>
            <p className="text-xs text-slate-600 leading-relaxed">
              Never relies solely on AI for emergencies. Hardcoded rule engine catches acute chest pain, stroke signs (FAST),
              and airway compromise, alerting the patient immediately to dial 112/108.
            </p>
          </div>

          {/* Card 4: Tesseract.js Client OCR */}
          <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-2xs space-y-3">
            <div className="w-12 h-12 rounded-xl bg-purple-50 text-purple-700 flex items-center justify-center">
              <FileText className="w-6 h-6" />
            </div>
            <h3 className="text-base font-bold text-slate-900">Client-Side OCR Extraction</h3>
            <p className="text-xs text-slate-600 leading-relaxed">
              Runs Tesseract.js directly inside the browser for privacy-preserving prescription and lab report scanning.
              Provides manual editable fallback for patient verification.
            </p>
          </div>

          {/* Card 5: Gemini GenAI & Demo Fallback */}
          <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-2xs space-y-3">
            <div className="w-12 h-12 rounded-xl bg-emerald-50 text-emerald-700 flex items-center justify-center">
              <Sparkles className="w-6 h-6" />
            </div>
            <h3 className="text-base font-bold text-slate-900">AI Clinical Summary & Fallback</h3>
            <p className="text-xs text-slate-600 leading-relaxed">
              Backend uses official Google GenAI SDK to synthesize structured clinical notes. If quota is exhausted or offline,
              a deterministic demo engine seamlessly provides high-fidelity summaries.
            </p>
          </div>

          {/* Card 6: Doctor Review & Revisions */}
          <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-2xs space-y-3">
            <div className="w-12 h-12 rounded-xl bg-brand-50 text-brand-700 flex items-center justify-center">
              <ShieldCheck className="w-6 h-6" />
            </div>
            <h3 className="text-base font-bold text-slate-900">Physician Review & Audit Trail</h3>
            <p className="text-xs text-slate-600 leading-relaxed">
              Doctors verify drafts, record clinical observations, and sign off. Every edit creates an immutable revision
              with clear provenance labels (Patient-reported, OCR-extracted, AI-organized).
            </p>
          </div>
        </div>
      </section>
    </div>
  );
};

