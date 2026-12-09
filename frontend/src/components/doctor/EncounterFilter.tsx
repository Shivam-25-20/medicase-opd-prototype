import React from 'react';
import { Search, Filter, AlertTriangle } from 'lucide-react';
import { useLanguage } from '../../hooks/useLanguage';

interface EncounterFilterProps {
  searchQuery: string;
  onSearchChange: (q: string) => void;
  statusFilter: string;
  onStatusChange: (status: string) => void;
  hasRedFlags: boolean | null;
  onRedFlagsToggle: (val: boolean | null) => void;
  languageFilter: string;
  onLanguageChange: (lang: string) => void;
}

export const EncounterFilter: React.FC<EncounterFilterProps> = ({
  searchQuery,
  onSearchChange,
  statusFilter,
  onStatusChange,
  hasRedFlags,
  onRedFlagsToggle,
  languageFilter,
  onLanguageChange,
}) => {
  const { t } = useLanguage();

  return (
    <div className="bg-white rounded-2xl border border-slate-200 p-4 shadow-2xs space-y-3">
      <div className="flex flex-col md:flex-row items-center justify-between gap-3">
        {/* Search Input */}
        <div className="relative w-full md:w-80">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => onSearchChange(e.target.value)}
            placeholder={t.doctor.searchPlaceholder}
            className="w-full pl-9 pr-4 py-2 text-xs sm:text-sm rounded-xl border border-slate-200 focus:outline-none focus:ring-2 focus:ring-brand-500 focus:border-brand-500 bg-slate-50/50"
          />
        </div>

        {/* Dropdown & Toggle Filters */}
        <div className="flex flex-wrap items-center gap-2 w-full md:w-auto">
          {/* Status Dropdown */}
          <select
            value={statusFilter}
            onChange={(e) => onStatusChange(e.target.value)}
            className="px-3 py-2 text-xs font-medium rounded-xl border border-slate-200 bg-white text-slate-700 focus:ring-2 focus:ring-brand-500"
          >
            <option value="">{t.doctor.filterAll}</option>
            <option value="completed">{t.doctor.filterCompleted}</option>
            <option value="in_progress">{t.doctor.filterInProgress}</option>
          </select>

          {/* Language Dropdown */}
          <select
            value={languageFilter}
            onChange={(e) => onLanguageChange(e.target.value)}
            className="px-3 py-2 text-xs font-medium rounded-xl border border-slate-200 bg-white text-slate-700 focus:ring-2 focus:ring-brand-500"
          >
            <option value="">{t.doctor.filterLanguage}</option>
            <option value="en">English (en)</option>
            <option value="hi">हिन्दी (hi)</option>
          </select>

          {/* Red Flag Warning Toggle Button */}
          <button
            type="button"
            onClick={() => onRedFlagsToggle(hasRedFlags ? null : true)}
            className={`px-3 py-2 text-xs font-semibold rounded-xl border transition-all flex items-center gap-1.5 ${
              hasRedFlags
                ? 'bg-emergency-600 text-white border-emergency-600 shadow-xs'
                : 'bg-white hover:bg-slate-50 text-slate-700 border-slate-200'
            }`}
          >
            <AlertTriangle className={`w-3.5 h-3.5 ${hasRedFlags ? 'text-white' : 'text-emergency-500'}`} />
            <span>{t.doctor.filterWarning}</span>
          </button>
        </div>
      </div>
    </div>
  );
};

