import React from 'react';
import { AlertTriangle } from 'lucide-react';
import { useLanguage } from '../../hooks/useLanguage';

export const DisclaimerBanner: React.FC = () => {
  const { t } = useLanguage();

  return (
    <aside
      aria-label="Educational Prototype Notice"
      className="no-print bg-amber-50 border-b border-amber-200 text-amber-900 px-4 py-2 text-xs md:text-sm font-medium flex items-center justify-between shadow-xs transition-colors"
    >
      <div className="max-w-7xl mx-auto flex items-center gap-2.5">
        <AlertTriangle className="w-4 h-4 text-amber-600 shrink-0" aria-hidden="true" />
        <div>
          <span className="font-bold tracking-wide uppercase text-amber-800">
            {t.disclaimerBanner}:
          </span>{' '}
          <span className="text-amber-700">
            {t.disclaimerDetail}
          </span>
        </div>
      </div>
      <div className="hidden lg:flex items-center gap-2 text-2xs uppercase tracking-wider bg-amber-100/80 px-2 py-0.5 rounded text-amber-800 font-semibold border border-amber-300/60">
        Academic Demo
      </div>
    </aside>
  );
};

