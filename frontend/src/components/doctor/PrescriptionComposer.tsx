import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  FileText,
  Plus,
  Trash2,
  Save,
  Lock,
  Printer,
  CheckCircle2,
  AlertCircle,
  Play,
  ExternalLink,
} from 'lucide-react';
import { api } from '../../services/api';
import { PrescriptionItem, PrescriptionOut } from '../../types';

interface PrescriptionComposerProps {
  appointmentId: number;
  appointmentRef?: string | null;
  onPrescriptionUpdated?: (rx: PrescriptionOut) => void;
}

const EMPTY_MED: PrescriptionItem = {
  medicine_name: '',
  dosage: '',
  frequency: '',
  duration: '',
  instructions: '',
};

export const PrescriptionComposer: React.FC<PrescriptionComposerProps> = ({
  appointmentId,
  appointmentRef,
  onPrescriptionUpdated,
}) => {
  const [prescription, setPrescription] = useState<PrescriptionOut | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [confirmIssue, setConfirmIssue] = useState(false);
  const [needsConsultStart, setNeedsConsultStart] = useState(false);

  const [diagnosis, setDiagnosis] = useState('');
  const [notes, setNotes] = useState('');
  const [followUpDate, setFollowUpDate] = useState('');
  const [items, setItems] = useState<PrescriptionItem[]>([{ ...EMPTY_MED }]);

  const [error, setError] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<string | null>(null);

  const loadExistingRx = async () => {
    setIsLoading(true);
    setError(null);
    try {
      const rx = await api.getAppointmentPrescription(appointmentId);
      setPrescription(rx);
      setDiagnosis(rx.diagnosis || '');
      setNotes(rx.notes || '');
      setFollowUpDate(rx.follow_up_date || '');
      setItems(rx.items.length > 0 ? rx.items : [{ ...EMPTY_MED }]);
    } catch (err: any) {
      // 404 is expected when no draft/issued Rx exists yet
      if (err.message && !err.message.toLowerCase().includes('no prescription')) {
        setError(err.message);
      }
      setPrescription(null);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    loadExistingRx();
  }, [appointmentId]);

  const handleAddRow = () => {
    setItems((prev) => [...prev, { ...EMPTY_MED }]);
  };

  const handleRemoveRow = (idx: number) => {
    setItems((prev) => (prev.length > 1 ? prev.filter((_, i) => i !== idx) : prev));
  };

  const handleItemChange = (idx: number, field: keyof PrescriptionItem, value: string) => {
    setItems((prev) => prev.map((it, i) => (i === idx ? { ...it, [field]: value } : it)));
  };

  const handleStartConsultFirst = async () => {
    setError(null);
    try {
      await api.startConsultation(appointmentId);
      setNeedsConsultStart(false);
      setFeedback('Consultation started. You may now compose and issue the digital prescription.');
    } catch (err: any) {
      setError(err.message || 'Could not start consultation.');
    }
  };

  const submitRx = async (action: 'draft' | 'issue') => {
    setError(null);
    setFeedback(null);
    const cleanedItems = items.filter((it) => it.medicine_name.trim().length > 0);
    if (action === 'issue' && cleanedItems.length === 0) {
      setError('Add at least one complete medicine before officially issuing.');
      return;
    }

    setSaving(true);
    try {
      const updated = await api.saveOrIssuePrescription(appointmentId, {
        diagnosis,
        notes,
        follow_up_date: followUpDate || null,
        items: cleanedItems,
        action,
      });
      setPrescription(updated);
      setConfirmIssue(false);
      setNeedsConsultStart(false);
      onPrescriptionUpdated?.(updated);
      setFeedback(
        updated.status === 'issued'
          ? `Prescription ${updated.prescription_number} officially issued and permanently locked.`
          : `Draft ${updated.prescription_number} saved.`
      );
    } catch (err: any) {
      const msg = err.message || 'Failed to save prescription.';
      if (msg.toLowerCase().includes('start or complete the consultation')) {
        setNeedsConsultStart(true);
      }
      setError(msg);
    } finally {
      setSaving(false);
    }
  };

  if (isLoading) {
    return (
      <div className="bg-white rounded-2xl border border-slate-200 p-8 text-center text-xs text-slate-500">
        Loading digital prescription workspace...
      </div>
    );
  }

  // Immutable Issued View
  if (prescription?.status === 'issued') {
    return (
      <div className="bg-white rounded-2xl border-2 border-emerald-200 p-6 shadow-2xs space-y-5">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-slate-100 pb-4">
          <div className="space-y-1">
            <div className="flex items-center gap-2">
              <span className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-[11px] font-bold bg-emerald-100 text-emerald-800 border border-emerald-200">
                <Lock className="w-3.5 h-3.5" /> ISSUED &amp; PERMANENTLY LOCKED
              </span>
              <span className="font-mono text-sm font-black text-slate-900">
                {prescription.prescription_number}
              </span>
            </div>
            <p className="text-xs text-slate-500">
              Issued on {prescription.issued_at ? new Date(prescription.issued_at).toLocaleString() : 'N/A'} for{' '}
              <strong>{prescription.appointment_ref}</strong>. Cannot be modified after issue.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={() => api.openPrescriptionPdf(prescription.id, prescription.prescription_number)}
              className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-brand-700 hover:bg-brand-800 text-white text-xs font-bold"
            >
              <Printer className="w-4 h-4" />
              <span>Download Official PDF</span>
            </button>
            <Link
              to={`/prescriptions/${prescription.id}`}
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl border border-slate-300 bg-white hover:bg-slate-50 text-slate-800 text-xs font-bold"
            >
              <ExternalLink className="w-3.5 h-3.5" />
              <span>Full Print View</span>
            </Link>
          </div>
        </div>

        <div className="rounded-xl bg-slate-50 border border-slate-200 p-4 text-xs space-y-1">
          <p className="font-bold uppercase tracking-wider text-slate-500 text-[10px]">
            Clinical Impression / Diagnosis
          </p>
          <p className="text-sm font-bold text-slate-900">{prescription.diagnosis}</p>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse text-xs">
            <thead>
              <tr className="bg-brand-700 text-white">
                <th className="py-2 px-3 rounded-tl-lg">#</th>
                <th className="py-2 px-3">Medicine</th>
                <th className="py-2 px-3">Dosage</th>
                <th className="py-2 px-3">Frequency</th>
                <th className="py-2 px-3">Duration</th>
                <th className="py-2 px-3 rounded-tr-lg">Instructions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200 border border-slate-200">
              {prescription.items.map((item, idx) => (
                <tr key={item.id || idx} className="bg-white">
                  <td className="py-2.5 px-3 font-bold text-slate-600">{idx + 1}</td>
                  <td className="py-2.5 px-3 font-bold text-slate-900">{item.medicine_name}</td>
                  <td className="py-2.5 px-3 text-slate-700">{item.dosage}</td>
                  <td className="py-2.5 px-3 text-slate-700">{item.frequency}</td>
                  <td className="py-2.5 px-3 text-slate-700">{item.duration}</td>
                  <td className="py-2.5 px-3 text-slate-500">{item.instructions || 'As directed'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
          <div className="rounded-xl bg-slate-50 border border-slate-200 p-3.5">
            <p className="font-bold text-slate-600 uppercase text-[10px] mb-1">Advice &amp; Precautions</p>
            <p className="text-slate-800">{prescription.notes || 'None specified.'}</p>
          </div>
          <div className="rounded-xl bg-slate-50 border border-slate-200 p-3.5">
            <p className="font-bold text-slate-600 uppercase text-[10px] mb-1">Follow-Up Date</p>
            <p className="text-slate-800 font-semibold">
              {prescription.follow_up_date || 'As advised by physician'}
            </p>
          </div>
        </div>
      </div>
    );
  }

  // Editable Draft Composer
  return (
    <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-2xs space-y-5">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b border-slate-100 pb-4">
        <div className="flex items-center gap-2.5">
          <FileText className="w-5 h-5 text-brand-700" />
          <div>
            <h3 className="text-base font-extrabold text-slate-900">
              Digital Prescription Composer {prescription ? `(${prescription.prescription_number})` : ''}
            </h3>
            <p className="text-xs text-slate-500">
              Appointment {appointmentRef || `#${appointmentId}`} • Save as draft while consulting, then officially issue &amp; lock for patient &amp; reception printing.
            </p>
          </div>
        </div>
        {prescription && (
          <span className="px-2.5 py-1 rounded-full text-[11px] font-bold bg-amber-50 text-amber-800 border border-amber-200 self-start">
            DRAFT — Editable
          </span>
        )}
      </div>

      {error && (
        <div role="alert" className="rounded-xl bg-emergency-50 border border-emergency-200 p-3.5 text-xs text-emergency-800 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <span className="flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </span>
          {needsConsultStart && (
            <button
              type="button"
              onClick={handleStartConsultFirst}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-slate-900 text-white font-bold shrink-0"
            >
              <Play className="w-3.5 h-3.5" />
              <span>Start Consultation Now</span>
            </button>
          )}
        </div>
      )}

      {feedback && (
        <div className="rounded-xl bg-emerald-50 border border-emerald-200 p-3.5 text-xs text-emerald-800 flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4 shrink-0" />
          <span>{feedback}</span>
        </div>
      )}

      <div>
        <label className="block text-xs font-bold uppercase tracking-wide text-slate-600 mb-1.5">
          Clinical Impression / Diagnosis (Required to Issue)
        </label>
        <textarea
          rows={2}
          maxLength={2000}
          value={diagnosis}
          onChange={(e) => setDiagnosis(e.target.value)}
          placeholder="e.g. Acute viral upper respiratory syndrome (Synthetic Demo Case)"
          className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-xs text-slate-900 focus:border-brand-600 focus:outline-none"
        />
      </div>

      {/* Medications Table Composer */}
      <div className="space-y-3">
        <div className="flex items-center justify-between">
          <label className="text-xs font-bold uppercase tracking-wide text-slate-600">
            Medications
          </label>
          <button
            type="button"
            onClick={handleAddRow}
            className="inline-flex items-center gap-1 px-3 py-1.5 rounded-xl bg-brand-50 hover:bg-brand-100 text-brand-800 border border-brand-200 text-xs font-bold"
          >
            <Plus className="w-3.5 h-3.5" />
            <span>Add Medicine</span>
          </button>
        </div>

        <div className="space-y-2.5">
          {items.map((item, idx) => (
            <div
              key={idx}
              className="grid grid-cols-1 md:grid-cols-12 gap-2 p-3 rounded-xl bg-slate-50 border border-slate-200 items-center"
            >
              <div className="md:col-span-3">
                <input
                  type="text"
                  value={item.medicine_name}
                  onChange={(e) => handleItemChange(idx, 'medicine_name', e.target.value)}
                  placeholder="Medicine (e.g. Tab Paracetamol 650mg)"
                  className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-2 text-xs"
                />
              </div>
              <div className="md:col-span-2">
                <input
                  type="text"
                  value={item.dosage}
                  onChange={(e) => handleItemChange(idx, 'dosage', e.target.value)}
                  placeholder="Dosage (1 tab)"
                  className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-2 text-xs"
                />
              </div>
              <div className="md:col-span-2">
                <input
                  type="text"
                  value={item.frequency}
                  onChange={(e) => handleItemChange(idx, 'frequency', e.target.value)}
                  placeholder="Frequency (1-0-1)"
                  className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-2 text-xs"
                />
              </div>
              <div className="md:col-span-2">
                <input
                  type="text"
                  value={item.duration}
                  onChange={(e) => handleItemChange(idx, 'duration', e.target.value)}
                  placeholder="Duration (5 days)"
                  className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-2 text-xs"
                />
              </div>
              <div className="md:col-span-2">
                <input
                  type="text"
                  value={item.instructions || ''}
                  onChange={(e) => handleItemChange(idx, 'instructions', e.target.value)}
                  placeholder="After meals..."
                  className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-2 text-xs"
                />
              </div>
              <div className="md:col-span-1 text-right">
                <button
                  type="button"
                  onClick={() => handleRemoveRow(idx)}
                  disabled={items.length === 1}
                  title="Remove medicine row"
                  className="p-2 rounded-lg text-emergency-600 hover:bg-emergency-50 disabled:opacity-30"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            </div>
          ))}
        </div>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <div className="sm:col-span-2">
          <label className="block text-xs font-bold uppercase tracking-wide text-slate-600 mb-1.5">
            Physician Advice &amp; Red-Flag Precautions
          </label>
          <textarea
            rows={2}
            maxLength={2000}
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
            placeholder="Oral hydration, light diet, return immediately if red-flag symptoms develop..."
            className="w-full rounded-xl border border-slate-300 px-3.5 py-2 text-xs"
          />
        </div>
        <div>
          <label className="block text-xs font-bold uppercase tracking-wide text-slate-600 mb-1.5">
            Follow-Up Date
          </label>
          <input
            type="date"
            value={followUpDate}
            onChange={(e) => setFollowUpDate(e.target.value)}
            className="w-full rounded-xl border border-slate-300 px-3 py-2 text-xs"
          />
        </div>
      </div>

      <div className="flex flex-wrap items-center justify-between gap-3 pt-3 border-t border-slate-100">
        <button
          type="button"
          disabled={saving}
          onClick={() => submitRx('draft')}
          className="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-xl border border-slate-300 bg-white hover:bg-slate-50 text-slate-800 text-xs font-bold disabled:opacity-50"
        >
          <Save className="w-4 h-4" />
          <span>{saving ? 'Saving...' : 'Save Draft'}</span>
        </button>

        {confirmIssue ? (
          <div className="flex flex-wrap items-center gap-2 bg-amber-50 border border-amber-200 px-3 py-2 rounded-xl">
            <span className="text-xs font-bold text-amber-900">
              Lock permanently &amp; make printable for patient/reception?
            </span>
            <button
              type="button"
              disabled={saving}
              onClick={() => submitRx('issue')}
              className="px-3.5 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-bold"
            >
              Confirm Issue &amp; Lock
            </button>
            <button
              type="button"
              onClick={() => setConfirmIssue(false)}
              className="px-2.5 py-1.5 rounded-lg border border-slate-300 bg-white text-xs font-semibold text-slate-700"
            >
              Cancel
            </button>
          </div>
        ) : (
          <button
            type="button"
            disabled={saving}
            onClick={() => setConfirmIssue(true)}
            className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-brand-700 hover:bg-brand-800 text-white text-xs font-bold shadow-2xs disabled:opacity-50"
          >
            <Lock className="w-4 h-4" />
            <span>Officially Issue &amp; Lock Prescription</span>
          </button>
        )}
      </div>
    </div>
  );
};
