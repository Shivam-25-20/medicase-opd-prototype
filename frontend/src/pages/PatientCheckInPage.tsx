import React, { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { ShieldCheck, User, Clock, AlertTriangle, ArrowRight } from 'lucide-react';
import { useLanguage } from '../hooks/useLanguage';
import { api } from '../services/api';
import { EncounterDetail } from '../types';
import { ConsentCard } from '../components/patient/ConsentCard';

export const PatientCheckInPage: React.FC = () => {
  const { encounterId } = useParams<{ encounterId: string }>();
  const navigate = useNavigate();
  const { language, t } = useLanguage();

  const [encounter, setEncounter] = useState<EncounterDetail | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isGranting, setIsGranting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!encounterId) return;
    setIsLoading(true);
    api.getEncounter(Number(encounterId))
      .then((data) => {
        setEncounter(data);
        // If consent is already active, user can skip straight to interview
        if (data.has_active_consent) {
          navigate(`/kiosk/interview/${data.id}`);
        }
      })
      .catch((err) => setError(err.message || 'Failed to load encounter.'))
      .finally(() => setIsLoading(false));
  }, [encounterId, navigate]);

  const handleConsentGranted = async (consentText: string) => {
    if (!encounter) return;
    setIsGranting(true);
    setError(null);
    try {
      await api.grantConsent({
        patient_id: encounter.patient_id,
        encounter_id: encounter.id,
        consent_type: 'intake_and_history',
        language: encounter.language,
        consent_text: consentText,
      });

      // Proceed immediately to guided interview
      navigate(`/kiosk/interview/${encounter.id}`);
    } catch (err: any) {
      setError(err.message || 'Could not record consent.');
    } finally {
      setIsGranting(false);
    }
  };

  if (isLoading) {
    return (
      <div className="text-center py-20">
        <Clock className="w-8 h-8 text-brand-600 animate-spin mx-auto mb-3" />
        <p className="text-sm font-semibold text-slate-600">{t.common.loading}</p>
      </div>
    );
  }

  if (error || !encounter) {
    return (
      <div className="max-w-md mx-auto bg-white p-8 rounded-2xl border border-slate-200 text-center space-y-4">
        <AlertTriangle className="w-10 h-10 text-emergency-500 mx-auto" />
        <h3 className="text-base font-bold text-slate-900">Encounter Check-in Error</h3>
        <p className="text-xs text-slate-500">{error || 'Encounter record could not be found.'}</p>
        <button
          type="button"
          onClick={() => navigate('/kiosk/register')}
          className="px-4 py-2 bg-brand-700 text-white rounded-xl text-xs font-bold"
        >
          Return to Patient Check-in
        </button>
      </div>
    );
  }

  return (
    <div className="max-w-2xl mx-auto space-y-6">
      {/* Patient Header Card */}
      <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-2xs flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-brand-50 flex items-center justify-center text-brand-700">
            <User className="w-5 h-5" />
          </div>
          <div>
            <h3 className="text-sm font-bold text-slate-900">
              {encounter.patient?.full_name || 'Synthetic Patient'}
            </h3>
            <p className="text-2xs text-slate-400">
              Ref: <strong className="text-slate-700">{encounter.encounter_ref}</strong> • Age:{' '}
              {encounter.patient?.age} • Gender: {encounter.patient?.gender}
            </p>
            {encounter.appointment_ref && (
              <p className="text-2xs text-brand-700 font-semibold mt-0.5">
                Appointment: {encounter.appointment_ref}
                {encounter.token_number ? ` (${encounter.token_number})` : ''} • {encounter.doctor_name}{' '}
                {encounter.room_number ? `(${encounter.room_number})` : ''}
              </p>
            )}
          </div>
        </div>

        <span className="text-2xs font-extrabold uppercase bg-brand-50 text-brand-700 px-2 py-1 rounded border border-brand-200">
          {encounter.language === 'hi' ? 'हिन्दी' : 'English'}
        </span>
      </div>

      {/* Explicit Consent Module */}
      <ConsentCard onConsentGranted={handleConsentGranted} isLoading={isGranting} />
    </div>
  );
};

