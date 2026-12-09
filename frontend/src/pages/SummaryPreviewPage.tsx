import React, { useEffect, useState } from 'react';
import { useParams, Link, useNavigate } from 'react-router-dom';
import { AlertTriangle, Home, Sparkles, CheckCircle2, Stethoscope, ArrowLeft } from 'lucide-react';
import { useAuth } from '../hooks/useAuth';
import { api, hasActiveKioskToken, setKioskToken } from '../services/api';
import { ClinicalSummary, EncounterDetail } from '../types';
import { SummaryPrintView } from '../components/patient/SummaryPrintView';

export const SummaryPreviewPage: React.FC = () => {
  const { encounterId } = useParams<{ encounterId: string }>();
  const navigate = useNavigate();
  const { user } = useAuth();

  const [summary, setSummary] = useState<ClinicalSummary | null>(null);
  const [encounter, setEncounter] = useState<EncounterDetail | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!encounterId) return;
    setIsLoading(true);
    Promise.all([
      api.generateSummary(Number(encounterId), false),
      api.getEncounter(Number(encounterId)).catch(() => null),
    ])
      .then(([sumData, encData]) => {
        setSummary(sumData);
        setEncounter(encData);
      })
      .catch((err) => setError(err.message || 'Could not retrieve clinical summary.'))
      .finally(() => setIsLoading(false));
  }, [encounterId]);

  const isPatientPortalFlow = user?.role === 'patient' && !hasActiveKioskToken();

  const handleExitKiosk = () => {
    setKioskToken(null);
    navigate('/kiosk');
  };

  if (isLoading) {
    return (
      <div className="text-center py-20 space-y-4">
        <Sparkles className="w-10 h-10 text-brand-600 animate-pulse mx-auto" />
        <h3 className="text-base font-bold text-slate-800">Generating Clinical Intake Summary...</h3>
        <p className="text-xs text-slate-500 max-w-sm mx-auto">
          Synthesizing patient responses, verifying red-flag rules, and delivering draft to your consulting physician.
        </p>
      </div>
    );
  }

  if (error || !summary) {
    return (
      <div className="max-w-md mx-auto bg-white p-8 rounded-2xl border border-slate-200 text-center space-y-4">
        <AlertTriangle className="w-10 h-10 text-emergency-500 mx-auto" />
        <h3 className="text-base font-bold text-slate-900">Summary Retrieval Failed</h3>
        <p className="text-xs text-slate-500">{error || 'Clinical summary is unavailable.'}</p>
        <Link
          to={isPatientPortalFlow ? '/patient' : '/kiosk'}
          onClick={() => {
            if (!isPatientPortalFlow) setKioskToken(null);
          }}
          className="inline-block px-4 py-2 bg-brand-700 text-white rounded-xl text-xs font-bold"
        >
          {isPatientPortalFlow ? 'Return to Patient Portal' : 'Return to Kiosk Home'}
        </Link>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Top Banner Notice */}
      <div className="no-print bg-white rounded-2xl border border-slate-200 p-5 shadow-2xs flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
        <div className="flex items-start gap-3">
          <div className="w-10 h-10 rounded-xl bg-emerald-50 text-emerald-700 flex items-center justify-center shrink-0 mt-0.5">
            <CheckCircle2 className="w-6 h-6" />
          </div>
          <div className="space-y-1">
            <h2 className="text-base font-bold text-slate-900">
              Clinical Intake Complete &amp; Delivered to Doctor
            </h2>
            <p className="text-xs text-slate-500">
              Your reported symptoms and medical documents have been structured into a clinician-ready draft.
            </p>
            {encounter?.appointment_ref && (
              <div className="inline-flex flex-wrap items-center gap-1.5 px-2.5 py-1 rounded-lg bg-emerald-50 text-emerald-800 border border-emerald-200 text-[11px] font-semibold">
                <Stethoscope className="w-3.5 h-3.5" />
                <span>
                  Delivered to {encounter.doctor_name} ({encounter.appointment_ref}
                  {encounter.token_number ? ` • ${encounter.token_number}` : ''}
                  {encounter.room_number ? ` • ${encounter.room_number}` : ''})
                </span>
              </div>
            )}
          </div>
        </div>

        {isPatientPortalFlow ? (
          <Link
            to="/patient"
            className="inline-flex items-center gap-2 px-4 py-2.5 bg-brand-700 hover:bg-brand-800 text-white rounded-xl text-xs font-bold transition-colors shrink-0"
          >
            <ArrowLeft className="w-4 h-4" />
            <span>Return to Patient Portal</span>
          </Link>
        ) : (
          <button
            type="button"
            onClick={handleExitKiosk}
            className="inline-flex items-center gap-2 px-4 py-2.5 bg-slate-900 hover:bg-slate-800 text-white rounded-xl text-xs font-bold transition-colors shrink-0"
          >
            <Home className="w-4 h-4 text-slate-300" />
            <span>Finish &amp; Exit Kiosk</span>
          </button>
        )}
      </div>

      {/* Printable Sheet */}
      <SummaryPrintView summary={summary} />
    </div>
  );
};
