import React, { useEffect, useState } from 'react';
import { Activity, Save, CheckCircle2, AlertCircle } from 'lucide-react';
import { api } from '../../services/api';
import { AppointmentVitals } from '../../types';

interface VitalsCardProps {
  appointmentId: number;
  patientName?: string;
  canEdit?: boolean;
  onSaved?: (vitals: AppointmentVitals) => void;
}

export const VitalsCard: React.FC<VitalsCardProps> = ({
  appointmentId,
  patientName,
  canEdit = true,
  onSaved,
}) => {
  const [vitals, setVitals] = useState<AppointmentVitals | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [savedMsg, setSavedMsg] = useState<string | null>(null);

  const [systolic, setSystolic] = useState('');
  const [diastolic, setDiastolic] = useState('');
  const [pulse, setPulse] = useState('');
  const [tempF, setTempF] = useState('');
  const [spo2, setSpo2] = useState('');
  const [weightKg, setWeightKg] = useState('');
  const [heightCm, setHeightCm] = useState('');
  const [rr, setRr] = useState('');
  const [note, setNote] = useState('');

  useEffect(() => {
    setIsLoading(true);
    setError(null);
    api
      .getAppointmentVitals(appointmentId)
      .then((data) => {
        setVitals(data);
        if (data) {
          setSystolic(data.systolic_bp ? String(data.systolic_bp) : '');
          setDiastolic(data.diastolic_bp ? String(data.diastolic_bp) : '');
          setPulse(data.pulse_bpm ? String(data.pulse_bpm) : '');
          setTempF(data.temperature_f ? String(data.temperature_f) : '');
          setSpo2(data.spo2_pct ? String(data.spo2_pct) : '');
          setWeightKg(data.weight_kg ? String(data.weight_kg) : '');
          setHeightCm(data.height_cm ? String(data.height_cm) : '');
          setRr(data.respiratory_rate ? String(data.respiratory_rate) : '');
          setNote(data.clinical_note || '');
        }
      })
      .catch((err) => setError(err.message || 'Unable to load vitals.'))
      .finally(() => setIsLoading(false));
  }, [appointmentId]);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSavedMsg(null);
    setSaving(true);
    try {
      const payload: Partial<AppointmentVitals> = {
        systolic_bp: systolic ? Number(systolic) : null,
        diastolic_bp: diastolic ? Number(diastolic) : null,
        pulse_bpm: pulse ? Number(pulse) : null,
        temperature_f: tempF ? Number(tempF) : null,
        spo2_pct: spo2 ? Number(spo2) : null,
        weight_kg: weightKg ? Number(weightKg) : null,
        height_cm: heightCm ? Number(heightCm) : null,
        respiratory_rate: rr ? Number(rr) : null,
        clinical_note: note.trim() || null,
      };
      const updated = await api.saveAppointmentVitals(appointmentId, payload);
      setVitals(updated);
      setSavedMsg(`Vitals saved (${updated.recorded_by_name}). Automatically included on issued Rx PDF.`);
      onSaved?.(updated);
    } catch (err: any) {
      setError(err.message || 'Could not save vitals.');
    } finally {
      setSaving(false);
    }
  };

  if (isLoading) {
    return (
      <div className="bg-white rounded-2xl border border-slate-200 p-5 text-xs text-slate-500">
        Loading OPD triage vitals...
      </div>
    );
  }

  return (
    <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-2xs space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-3">
        <div className="flex items-center gap-2">
          <Activity className="w-4 h-4 text-brand-700" />
          <div>
            <h3 className="text-sm font-extrabold text-slate-900">
              OPD Vitals &amp; Triage Measurements {patientName ? `— ${patientName}` : ''}
            </h3>
            <p className="text-[11px] text-slate-500">
              Recorded manually by Reception Triage or Attending Physician (never AI-inferred).
            </p>
          </div>
        </div>
        {vitals && (
          <span className="text-[10px] font-semibold px-2.5 py-1 rounded-full bg-emerald-50 text-emerald-800 border border-emerald-200">
            Last recorded by {vitals.recorded_by_name}
          </span>
        )}
      </div>

      {error && (
        <div role="alert" className="rounded-xl bg-emergency-50 border border-emergency-200 p-3 text-xs text-emergency-800 flex items-center gap-2">
          <AlertCircle className="w-4 h-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {savedMsg && (
        <div className="rounded-xl bg-emerald-50 border border-emerald-200 p-3 text-xs text-emerald-800 flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4 shrink-0" />
          <span>{savedMsg}</span>
        </div>
      )}

      <form onSubmit={handleSave} className="space-y-3">
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
          <div>
            <label className="block text-[10px] font-bold uppercase text-slate-500 mb-1">Systolic BP (mmHg)</label>
            <input
              type="number"
              min={50}
              max={280}
              disabled={!canEdit}
              value={systolic}
              onChange={(e) => setSystolic(e.target.value)}
              placeholder="120"
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-xs disabled:bg-slate-50"
            />
          </div>
          <div>
            <label className="block text-[10px] font-bold uppercase text-slate-500 mb-1">Diastolic BP (mmHg)</label>
            <input
              type="number"
              min={30}
              max={180}
              disabled={!canEdit}
              value={diastolic}
              onChange={(e) => setDiastolic(e.target.value)}
              placeholder="80"
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-xs disabled:bg-slate-50"
            />
          </div>
          <div>
            <label className="block text-[10px] font-bold uppercase text-slate-500 mb-1">Pulse (bpm)</label>
            <input
              type="number"
              min={25}
              max={240}
              disabled={!canEdit}
              value={pulse}
              onChange={(e) => setPulse(e.target.value)}
              placeholder="76"
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-xs disabled:bg-slate-50"
            />
          </div>
          <div>
            <label className="block text-[10px] font-bold uppercase text-slate-500 mb-1">Temp (°F)</label>
            <input
              type="number"
              step="0.1"
              min={90}
              max={110}
              disabled={!canEdit}
              value={tempF}
              onChange={(e) => setTempF(e.target.value)}
              placeholder="98.6"
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-xs disabled:bg-slate-50"
            />
          </div>
          <div>
            <label className="block text-[10px] font-bold uppercase text-slate-500 mb-1">SpO₂ (%)</label>
            <input
              type="number"
              min={50}
              max={100}
              disabled={!canEdit}
              value={spo2}
              onChange={(e) => setSpo2(e.target.value)}
              placeholder="98"
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-xs disabled:bg-slate-50"
            />
          </div>
          <div>
            <label className="block text-[10px] font-bold uppercase text-slate-500 mb-1">Weight (kg)</label>
            <input
              type="number"
              step="0.1"
              min={1}
              max={350}
              disabled={!canEdit}
              value={weightKg}
              onChange={(e) => setWeightKg(e.target.value)}
              placeholder="68.5"
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-xs disabled:bg-slate-50"
            />
          </div>
          <div>
            <label className="block text-[10px] font-bold uppercase text-slate-500 mb-1">Height (cm)</label>
            <input
              type="number"
              step="0.1"
              min={30}
              max={250}
              disabled={!canEdit}
              value={heightCm}
              onChange={(e) => setHeightCm(e.target.value)}
              placeholder="170"
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-xs disabled:bg-slate-50"
            />
          </div>
          <div>
            <label className="block text-[10px] font-bold uppercase text-slate-500 mb-1">Resp Rate (/min)</label>
            <input
              type="number"
              min={6}
              max={60}
              disabled={!canEdit}
              value={rr}
              onChange={(e) => setRr(e.target.value)}
              placeholder="16"
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-xs disabled:bg-slate-50"
            />
          </div>
        </div>

        <div className="flex flex-col sm:flex-row sm:items-center gap-3">
          <input
            type="text"
            maxLength={500}
            disabled={!canEdit}
            value={note}
            onChange={(e) => setNote(e.target.value)}
            placeholder="Optional triage observation (e.g., Patient seated comfortably, afebrile)..."
            className="flex-1 rounded-xl border border-slate-300 px-3 py-2 text-xs disabled:bg-slate-50"
          />
          {canEdit && (
            <button
              type="submit"
              disabled={saving}
              className="inline-flex items-center justify-center gap-1.5 rounded-xl bg-brand-700 hover:bg-brand-800 disabled:opacity-50 text-white font-bold text-xs px-4 py-2.5 shrink-0"
            >
              <Save className="w-3.5 h-3.5" />
              <span>{saving ? 'Saving...' : 'Save Vitals'}</span>
            </button>
          )}
        </div>
      </form>
    </div>
  );
};
