import React from 'react';
import { Languages } from 'lucide-react';
import { useLanguage } from '../../hooks/useLanguage';

export const LanguageSelector: React.FC<{ compact?: boolean }> = ({ compact = false }) => {
  const { language, setLanguage } = useLanguage();

  return (
    <div
      role="group"
      aria-label="Language selection"
      className="inline-flex items-center rounded-lg bg-slate-100 p-1 border border-slate-200"
    >
      <Languages className="w-4 h-4 text-slate-500 ml-1.5 mr-1" aria-hidden="true" />
      <button
        type="button"
        aria-pressed={language === 'en'}
        onClick={() => setLanguage('en')}
        className={`px-2.5 py-1 text-xs font-semibold rounded-md transition-all focus:outline-none focus:ring-2 focus:ring-brand-500 ${
          language === 'en'
            ? 'bg-white text-brand-800 shadow-xs'
            : 'text-slate-600 hover:text-slate-900'
        }`}
      >
        English
      </button>
      <button
        type="button"
        aria-pressed={language === 'hi'}
        onClick={() => setLanguage('hi')}
        className={`px-2.5 py-1 text-xs font-semibold rounded-md transition-all focus:outline-none focus:ring-2 focus:ring-brand-500 ${
          language === 'hi'
            ? 'bg-white text-brand-800 shadow-xs'
            : 'text-slate-600 hover:text-slate-900'
        }`}
      >
        हिन्दी
      </button>
    </div>
  );
};

