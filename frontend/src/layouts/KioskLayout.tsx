import React from 'react';
import { Outlet, Link } from 'react-router-dom';
import { HeartPulse, ArrowLeft, Home, HelpCircle } from 'lucide-react';
import { DisclaimerBanner } from '../components/common/DisclaimerBanner';
import { LanguageSelector } from '../components/common/LanguageSelector';
import { useLanguage } from '../hooks/useLanguage';

export const KioskLayout: React.FC = () => {
  const { t } = useLanguage();

  return (
    <div className="min-h-screen flex flex-col bg-slate-100 text-slate-900 font-sans antialiased">
      <DisclaimerBanner />

      {/* Kiosk Dedicated Header */}
      <header className="no-print bg-white border-b border-slate-200 px-4 sm:px-8 py-3.5 sticky top-0 z-30 shadow-xs">
        <div className="max-w-5xl mx-auto flex items-center justify-between">
          <Link to="/" className="flex items-center gap-3 group">
            <div className="w-10 h-10 rounded-xl bg-brand-700 flex items-center justify-center text-white shadow-xs">
              <HeartPulse className="w-6 h-6" />
            </div>
            <div>
              <span className="text-lg font-bold text-slate-900 flex items-center gap-1.5">
                MediCare
                <span className="text-3xs uppercase font-extrabold bg-brand-100 text-brand-800 px-1.5 py-0.5 rounded">
                  Touch Kiosk
                </span>
              </span>
              <p className="text-2xs text-slate-500 font-medium">Bilingual Patient Terminal</p>
            </div>
          </Link>

          <div className="flex items-center gap-3">
            <LanguageSelector />
            <Link
              to="/"
              className="p-2 rounded-lg text-slate-500 hover:text-slate-900 hover:bg-slate-100 transition-colors"
              title="Return to Home"
            >
              <Home className="w-5 h-5" />
            </Link>
          </div>
        </div>
      </header>

      {/* Kiosk Content Area */}
      <main className="flex-1 w-full max-w-4xl mx-auto px-4 sm:px-6 py-6 sm:py-10">
        <Outlet />
      </main>

      {/* Kiosk Assistance Footer */}
      <footer className="no-print bg-white border-t border-slate-200 py-3 text-center text-2xs text-slate-500">
        <div className="max-w-4xl mx-auto px-4 flex items-center justify-between">
          <span>Need help? Alert hospital reception or kiosk attendant.</span>
          <span className="font-semibold text-brand-800">Academic Prototype • Synthetic Records</span>
        </div>
      </footer>
    </div>
  );
};

