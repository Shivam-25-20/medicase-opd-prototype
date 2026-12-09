import React from 'react';
import { ShieldCheck, Heart, ExternalLink } from 'lucide-react';
import { useLanguage } from '../../hooks/useLanguage';

export const Footer: React.FC = () => {
  const { t } = useLanguage();

  return (
    <footer className="no-print bg-slate-900 text-slate-400 py-10 mt-auto border-t border-slate-800 text-xs">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="grid grid-cols-1 md:grid-cols-3 gap-8 mb-8 pb-8 border-b border-slate-800">
          <div>
            <div className="flex items-center gap-2 text-white font-bold text-base mb-2">
              <ShieldCheck className="w-5 h-5 text-brand-400" />
              <span>MediCare Prototype</span>
            </div>
            <p className="text-slate-400 leading-relaxed">
              An advanced educational case-taking assistant built for general Indian hospital OPD healthcare environments.
              Demonstrates bilingual triage, voice accessibility, client-side OCR, and structured doctor summaries.
            </p>
          </div>

          <div>
            <h4 className="text-white font-semibold text-sm mb-3">Compliance & Connectivity Status</h4>
            <ul className="space-y-1.5 text-slate-400">
              <li className="flex items-center gap-2">
                <span className="w-2 h-2 rounded-full bg-amber-400"></span>
                <span>ABHA & ABDM Gateway: <strong className="text-slate-300">Disconnected (Demo)</strong></span>
              </li>
              <li className="flex items-center gap-2">
                <span className="w-2 h-2 rounded-full bg-amber-400"></span>
                <span>Hospital HIS/EMR: <strong className="text-slate-300">Disconnected</strong></span>
              </li>
              <li className="flex items-center gap-2">
                <span className="w-2 h-2 rounded-full bg-emerald-400"></span>
                <span>Synthetic Patient Records: <strong className="text-slate-300">100% Non-PHI</strong></span>
              </li>
              <li className="flex items-center gap-2">
                <span className="w-2 h-2 rounded-full bg-emerald-400"></span>
                <span>Tesseract.js OCR: <strong className="text-slate-300">Client-Side Isolation</strong></span>
              </li>
            </ul>
          </div>

          <div>
            <h4 className="text-white font-semibold text-sm mb-3">Academic Demonstration</h4>
            <p className="text-slate-400 leading-relaxed mb-2">
              Designed as a CA prototype project. Not certified under Indian Medical Device Rules (MDR 2017) or CDSCO.
              Never input identifiable personal information.
            </p>
            <div className="inline-flex items-center gap-1.5 text-brand-400 font-medium">
              <span>FastAPI + SQLite / PostgreSQL + React + Gemini GenAI</span>
            </div>
          </div>
        </div>

        <div className="flex flex-col sm:flex-row items-center justify-between gap-4 text-slate-500">
          <p>© {new Date().getFullYear()} MediCare Academic Prototype. For educational evaluation only.</p>
          <p className="flex items-center gap-1">
            Built with care for accessible Indian clinical history-taking.
          </p>
        </div>
      </div>
    </footer>
  );
};

