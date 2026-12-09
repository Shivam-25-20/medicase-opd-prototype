import React from 'react';
import { Link } from 'react-router-dom';
import { ChevronRight, Clock, AlertTriangle, FileText, Sparkles } from 'lucide-react';
import { Encounter } from '../../types';
import { StatusBadge } from '../common/StatusBadge';
import { useLanguage } from '../../hooks/useLanguage';

interface EncounterTableProps {
  encounters: Encounter[];
  isLoading: boolean;
}

export const EncounterTable: React.FC<EncounterTableProps> = ({ encounters, isLoading }) => {
  const { t } = useLanguage();

  if (isLoading) {
    return (
      <div className="bg-white rounded-2xl border border-slate-200 p-12 text-center text-slate-500 text-sm">
        <Clock className="w-8 h-8 text-brand-600 animate-spin mx-auto mb-2" />
        <p>{t.common.loading}</p>
      </div>
    );
  }

  if (encounters.length === 0) {
    return (
      <div className="bg-white rounded-2xl border border-slate-200 p-12 text-center text-slate-500 text-sm">
        <FileText className="w-8 h-8 text-slate-300 mx-auto mb-2" />
        <p className="font-semibold text-slate-700">No encounters found matching criteria</p>
        <p className="text-xs text-slate-400 mt-1">Try clearing active search or filters.</p>
      </div>
    );
  }

  return (
    <div className="bg-white rounded-2xl border border-slate-200 shadow-2xs overflow-hidden">
      <div className="overflow-x-auto">
        <table className="w-full text-left text-xs sm:text-sm">
          <thead className="bg-slate-50 border-b border-slate-200 text-slate-500 font-semibold uppercase text-3xs tracking-wider">
            <tr>
              <th className="py-3.5 px-4">{t.doctor.patientRef}</th>
              <th className="py-3.5 px-4">{t.doctor.patientName}</th>
              <th className="py-3.5 px-4">{t.doctor.status}</th>
              <th className="py-3.5 px-4">{t.doctor.language}</th>
              <th className="py-3.5 px-4">{t.doctor.duration}</th>
              <th className="py-3.5 px-4">{t.doctor.redFlag}</th>
              <th className="py-3.5 px-4 text-right">{t.doctor.actions}</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100 text-slate-700 font-medium">
            {encounters.map((enc) => {
              const mins = enc.duration_seconds
                ? `${Math.round(enc.duration_seconds / 60)} min`
                : 'In Progress';

              return (
                <tr key={enc.id} className="hover:bg-slate-50/70 transition-colors">
                  <td className="py-3.5 px-4 font-mono font-bold text-slate-900">
                    <div>{enc.encounter_ref}</div>
                    <div className="text-2xs text-slate-400 font-normal">
                      {enc.patient?.patient_ref || `P-${enc.patient_id}`}
                    </div>
                  </td>
                  <td className="py-3.5 px-4">
                    <div className="font-bold text-slate-900">
                      {enc.patient?.full_name || 'Synthetic Patient'}
                    </div>
                    <div className="text-2xs text-slate-400">
                      Age: {enc.patient?.age || 'N/A'} • {enc.patient?.gender || 'N/A'}
                    </div>
                  </td>
                  <td className="py-3.5 px-4">
                    <StatusBadge status={enc.status} />
                  </td>
                  <td className="py-3.5 px-4">
                    <span className="font-semibold text-2xs uppercase px-2 py-0.5 rounded bg-slate-100 text-slate-700">
                      {enc.language === 'hi' ? 'हिन्दी' : 'English'}
                    </span>
                  </td>
                  <td className="py-3.5 px-4 text-slate-600 font-mono text-xs">
                    {mins}
                  </td>
                  <td className="py-3.5 px-4">
                    {enc.has_red_flags ? (
                      <span className="inline-flex items-center gap-1 text-2xs font-extrabold text-emergency-700 bg-emergency-100 px-2 py-0.5 rounded-full border border-emergency-200">
                        <AlertTriangle className="w-3 h-3 text-emergency-600" />
                        Warning
                      </span>
                    ) : (
                      <span className="text-2xs text-slate-400">None</span>
                    )}
                  </td>
                  <td className="py-3.5 px-4 text-right">
                    <Link
                      to={`/doctor/encounters/${enc.id}`}
                      className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg text-xs font-bold text-brand-700 bg-brand-50 hover:bg-brand-100 border border-brand-200 transition-colors"
                    >
                      <span>{t.doctor.viewDetails}</span>
                      <ChevronRight className="w-3.5 h-3.5" />
                    </Link>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
};

