import React, { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { ArrowLeft, Printer, FileDown, Lock, AlertCircle, ShieldAlert, Activity } from 'lucide-react';
import { getRoleHomePath, useAuth } from '../hooks/useAuth';
import { useLanguage } from '../hooks/useLanguage';
import { api } from '../services/api';
import { PrescriptionOut } from '../types';

export const PrescriptionViewPage: React.FC = () => {
  const { prescriptionId } = useParams<{ prescriptionId: string }>();
  const { user } = useAuth();
  const { t } = useLanguage();
  const prx = t.prescription;

  const [rx, setRx] = useState<PrescriptionOut | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [pdfError, setPdfError] = useState<string | null>(null);

  useEffect(() => {
    if (!prescriptionId) return;
    setIsLoading(true);
    api
      .getPrescriptionById(Number(prescriptionId))
      .then(setRx)
      .catch((err) => setError(err.message || 'Unable to load prescription.'))
      .finally(() => setIsLoading(false));
  }, [prescriptionId]);

  const homePath = user ? getRoleHomePath(user.role) : '/';

  const handleOpenPdf = async () => {
    if (!rx) return;
    setPdfError(null);
    try {
      await api.openPrescriptionPdf(rx.id, rx.prescription_number);
    } catch (err: any) {
      setPdfError(err.message || 'Could not generate PDF.');
    }
  };

  if (isLoading) {
    return (
      <div className="text-center py-20 text-xs font-semibold text-slate-500">
        Loading digital prescription...
      </div>
    );
  }

  if (error || !rx) {
    return (
      <div className="max-w-md mx-auto bg-white rounded-2xl border border-slate-200 p-8 text-center space-y-4">
        <AlertCircle className="w-10 h-10 text-emergency-500 mx-auto" />
        <h2 className="text-base font-bold text-slate-900">Prescription Unavailable</h2>
        <p className="text-xs text-slate-500">{error || 'Record not found or access denied.'}</p>
        <Link
          to={homePath}
          className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-brand-700 text-white text-xs font-bold"
        >
          <ArrowLeft className="w-4 h-4" />
          <span>Return to Portal</span>
        </Link>
      </div>
    );
  }

  return (
    <div className="max-w-4xl mx-auto space-y-5">
      {/* Action Bar */}
      <div className="no-print flex flex-wrap items-center justify-between gap-3">
        <Link
          to={homePath}
          className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl border border-slate-200 bg-white hover:bg-slate-50 text-xs font-bold text-slate-700"
        >
          <ArrowLeft className="w-4 h-4" />
          <span>{prx.backToPortal}</span>
        </Link>

        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={() => window.print()}
            className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl border border-slate-300 bg-white hover:bg-slate-50 text-slate-800 text-xs font-bold"
          >
            <Printer className="w-4 h-4" />
            <span>{prx.printPageBtn}</span>
          </button>
          {rx.status === 'issued' && (
            <button
              type="button"
              onClick={handleOpenPdf}
              className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-brand-700 hover:bg-brand-800 text-white text-xs font-bold shadow-2xs"
            >
              <FileDown className="w-4 h-4" />
              <span>{prx.downloadPdfBtn}</span>
            </button>
          )}
        </div>
      </div>

      {pdfError && (
        <div role="alert" className="no-print rounded-xl bg-emergency-50 border border-emergency-200 p-3 text-xs text-emergency-800">
          {pdfError}
        </div>
      )}

      {/* Printable Official Rx Sheet */}
      <div className="print-card bg-white rounded-2xl border border-slate-300 p-6 sm:p-10 shadow-sm space-y-6">
        {/* Academic Prototype Disclaimer */}
        <div className="rounded-xl bg-amber-50 border border-amber-300 px-4 py-2.5 text-center text-[11px] font-bold text-amber-900 flex items-center justify-center gap-2">
          <ShieldAlert className="w-4 h-4 text-amber-700 shrink-0" />
          <span>{prx.disclaimer}</span>
        </div>

        {/* Hospital Header */}
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b-2 border-brand-700 pb-4">
          <div>
            <h1 className="text-2xl font-black text-brand-800 tracking-tight">{prx.hospitalTitle}</h1>
            <p className="text-xs font-bold uppercase tracking-widest text-slate-600">
              {prx.recordSubtitle}
            </p>
          </div>
          <div className="sm:text-right space-y-1">
            <p className="font-mono text-base font-black text-slate-900">{rx.prescription_number}</p>
            <span
              className={`inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-[11px] font-bold ${
                rx.status === 'issued'
                  ? 'bg-emerald-100 text-emerald-800 border border-emerald-300'
                  : 'bg-amber-100 text-amber-800 border border-amber-300'
              }`}
            >
              <Lock className="w-3 h-3" />
              {rx.status === 'issued' ? prx.issuedLocked : prx.draftBadge}
            </span>
          </div>
        </div>

        {/* Metadata Grid */}
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 bg-slate-50 rounded-xl border border-slate-200 p-4 text-xs">
          <div className="space-y-1">
            <p className="text-[10px] font-bold uppercase tracking-wider text-slate-500">{prx.patientHeading}</p>
            <p className="text-sm font-extrabold text-slate-900">{rx.patient_name}</p>
            <p className="text-slate-600">
              Ref: <span className="font-mono font-bold">{rx.patient_ref}</span> • {rx.patient_age} yrs •{' '}
              {rx.patient_gender}
              {rx.blood_group ? ` • Blood: ${rx.blood_group}` : ''}
            </p>
          </div>

          <div className="space-y-1">
            <p className="text-[10px] font-bold uppercase tracking-wider text-slate-500">{prx.doctorHeading}</p>
            <p className="text-sm font-extrabold text-slate-900">{rx.doctor_name}</p>
            <p className="text-slate-600">
              {rx.doctor_qualification} • {rx.specialty_name || 'General OPD'} ({rx.room_number || 'OPD'})
            </p>
            <p className="text-[11px] text-slate-500 font-mono">
              {rx.appointment_ref} ({rx.token_number || 'OPD'}) • {rx.appointment_date}
            </p>
          </div>
        </div>

        {/* Recorded OPD Vitals (When captured at Triage/Consult) */}
        {rx.vitals &&
          Boolean(
            (rx.vitals.systolic_bp && rx.vitals.diastolic_bp) ||
              rx.vitals.pulse_bpm ||
              rx.vitals.temperature_f ||
              rx.vitals.spo2_pct ||
              rx.vitals.weight_kg ||
              rx.vitals.height_cm ||
              rx.vitals.respiratory_rate ||
              rx.vitals.clinical_note
          ) && (
            <div className="space-y-1.5">
              <h2 className="text-xs font-black uppercase tracking-wider text-brand-800 flex items-center gap-1.5">
                <Activity className="w-3.5 h-3.5" />
                <span>{prx.vitalsHeading}</span>
              </h2>
              <div className="rounded-xl border border-slate-200 bg-slate-50 px-4 py-3 text-xs text-slate-800 flex flex-wrap gap-4">
                {rx.vitals.systolic_bp && rx.vitals.diastolic_bp && (
                  <span>
                    <strong>BP:</strong> {rx.vitals.systolic_bp}/{rx.vitals.diastolic_bp} mmHg
                  </span>
                )}
                {rx.vitals.pulse_bpm && (
                  <span>
                    <strong>Pulse:</strong> {rx.vitals.pulse_bpm} bpm
                  </span>
                )}
                {rx.vitals.temperature_f && (
                  <span>
                    <strong>Temp:</strong> {rx.vitals.temperature_f} °F
                  </span>
                )}
                {rx.vitals.spo2_pct && (
                  <span>
                    <strong>SpO₂:</strong> {rx.vitals.spo2_pct}%
                  </span>
                )}
                {rx.vitals.weight_kg && (
                  <span>
                    <strong>Weight:</strong> {rx.vitals.weight_kg} kg
                  </span>
                )}
                {rx.vitals.height_cm && (
                  <span>
                    <strong>Height:</strong> {rx.vitals.height_cm} cm
                  </span>
                )}
                {rx.vitals.respiratory_rate && (
                  <span>
                    <strong>RR:</strong> {rx.vitals.respiratory_rate}/min
                  </span>
                )}
                {rx.vitals.clinical_note && (
                  <span className="basis-full text-slate-600 italic">Note: {rx.vitals.clinical_note}</span>
                )}
              </div>
            </div>
          )}

        {/* Diagnosis */}
        <div className="space-y-1.5">
          <h2 className="text-xs font-black uppercase tracking-wider text-brand-800">
            {prx.diagnosisHeading}
          </h2>
          <div className="rounded-xl border border-slate-200 p-3.5 text-sm font-semibold text-slate-900 bg-white">
            {rx.diagnosis || 'Not specified'}
          </div>
        </div>

        {/* Medications Table */}
        <div className="space-y-2">
          <h2 className="text-xs font-black uppercase tracking-wider text-brand-800">
            {prx.medsHeading}
          </h2>
          <div className="overflow-x-auto rounded-xl border border-slate-200">
            <table className="w-full text-left border-collapse text-xs">
              <thead>
                <tr className="bg-brand-700 text-white">
                  <th className="py-2.5 px-3">#</th>
                  <th className="py-2.5 px-3">{prx.colMedicine}</th>
                  <th className="py-2.5 px-3">{prx.colDosage}</th>
                  <th className="py-2.5 px-3">{prx.colFrequency}</th>
                  <th className="py-2.5 px-3">{prx.colDuration}</th>
                  <th className="py-2.5 px-3">{prx.colInstructions}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200">
                {rx.items.map((item, idx) => (
                  <tr key={item.id || idx} className="even:bg-slate-50/70">
                    <td className="py-2.5 px-3 font-bold text-slate-600">{idx + 1}</td>
                    <td className="py-2.5 px-3 font-bold text-slate-900">{item.medicine_name}</td>
                    <td className="py-2.5 px-3 text-slate-700">{item.dosage}</td>
                    <td className="py-2.5 px-3 text-slate-700">{item.frequency}</td>
                    <td className="py-2.5 px-3 text-slate-700">{item.duration}</td>
                    <td className="py-2.5 px-3 text-slate-600">{item.instructions || 'As directed'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        {/* Advice & Follow-Up */}
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs pt-2">
          <div className="rounded-xl bg-slate-50 border border-slate-200 p-4">
            <p className="text-[10px] font-bold uppercase tracking-wider text-slate-500 mb-1">
              {prx.adviceHeading}
            </p>
            <p className="text-slate-800 whitespace-pre-wrap">
              {rx.notes || 'Maintain adequate hydration and rest as advised.'}
            </p>
          </div>
          <div className="rounded-xl bg-slate-50 border border-slate-200 p-4">
            <p className="text-[10px] font-bold uppercase tracking-wider text-slate-500 mb-1">
              {prx.followUpHeading}
            </p>
            <p className="text-slate-900 font-bold">
              Follow-Up Date: {rx.follow_up_date || 'As advised by physician'}
            </p>
            <p className="text-slate-500 mt-1 text-[11px]">
              Issued: {rx.issued_at ? new Date(rx.issued_at).toLocaleString() : 'Pending Official Issue'}
            </p>
          </div>
        </div>

        <div className="pt-4 border-t border-slate-200 text-center text-[11px] text-slate-500">
          Demo Physician Reg: {rx.doctor_license_number} • {rx.prescription_number}
        </div>
      </div>
    </div>
  );
};
