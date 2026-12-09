import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Stethoscope,
  AlertTriangle,
  Sparkles,
  Play,
  CheckCircle2,
  Search,
  RefreshCw,
  FileText,
  Clock,
  MonitorCheck,
  Globe,
} from 'lucide-react';
import { api } from '../../services/api';
import { DoctorQueueRow } from '../../types';

export const ConsultationQueuePanel: React.FC = () => {
  const [rows, setRows] = useState<DoctorQueueRow[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<string | null>(null);

  const [search, setSearch] = useState('');
  const [dateFilter, setDateFilter] = useState('');
  const [intakeFilter, setIntakeFilter] = useState('');
  const [redFlagsOnly, setRedFlagsOnly] = useState(false);

  const loadQueue = async () => {
    setIsLoading(true);
    setError(null);
    try {
      const data = await api.getDoctorConsultationQueue({
        date: dateFilter || undefined,
        intake_status: intakeFilter || undefined,
        has_red_flags: redFlagsOnly ? true : undefined,
        search: search.trim() || undefined,
      });
      setRows(data);
    } catch (err: any) {
      setError(err.message || 'Could not load consultation queue.');
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    loadQueue();
  }, [dateFilter, intakeFilter, redFlagsOnly]);

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    loadQueue();
  };

  const handleStartConsult = async (apptId: number) => {
    setError(null);
    setFeedback(null);
    try {
      const updated = await api.startConsultation(apptId);
      setRows((prev) => prev.map((r) => (r.appointment_id === apptId ? updated : r)));
      setFeedback(`Consultation marked in progress for ${updated.patient_name} (${updated.appointment_ref}).`);
    } catch (err: any) {
      setError(err.message || 'Could not start consultation.');
    }
  };

  const handleCompleteConsult = async (apptId: number) => {
    setError(null);
    setFeedback(null);
    try {
      const updated = await api.completeConsultation(apptId);
      setRows((prev) => prev.map((r) => (r.appointment_id === apptId ? updated : r)));
      setFeedback(`Consultation marked completed for ${updated.patient_name}.`);
    } catch (err: any) {
      setError(err.message || 'Could not complete consultation.');
    }
  };

  const deliveredCount = rows.filter((r) => r.intake_status === 'summary_ready').length;
  const emergencyCount = rows.filter((r) => r.has_red_flags).length;
  const activeCount = rows.filter((r) => r.status === 'in_consultation').length;

  return (
    <div className="space-y-5">
      {/* Summary Strip */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
        <div className="bg-white rounded-2xl border border-slate-200 p-4">
          <p className="text-[11px] font-bold uppercase text-slate-500">Assigned Queue</p>
          <p className="text-2xl font-black text-slate-900 mt-1">{rows.length}</p>
        </div>
        <div className="bg-white rounded-2xl border border-emerald-200 p-4">
          <p className="text-[11px] font-bold uppercase text-emerald-700">Summaries Delivered</p>
          <p className="text-2xl font-black text-emerald-800 mt-1">{deliveredCount}</p>
        </div>
        <div className="bg-white rounded-2xl border border-brand-200 p-4">
          <p className="text-[11px] font-bold uppercase text-brand-700">In Consultation</p>
          <p className="text-2xl font-black text-brand-800 mt-1">{activeCount}</p>
        </div>
        <div className={`bg-white rounded-2xl border p-4 ${emergencyCount > 0 ? 'border-emergency-300 bg-emergency-50/40' : 'border-slate-200'}`}>
          <p className="text-[11px] font-bold uppercase text-emergency-700">Emergency Flags</p>
          <p className="text-2xl font-black text-emergency-800 mt-1">{emergencyCount}</p>
        </div>
      </div>

      {/* Filters */}
      <div className="bg-white rounded-2xl border border-slate-200 p-4 flex flex-wrap items-center justify-between gap-3">
        <form onSubmit={handleSearchSubmit} className="flex items-center gap-2 flex-1 min-w-[220px]">
          <div className="relative flex-1">
            <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search patient name, SYN-P-..., or APT ref..."
              className="w-full rounded-xl border border-slate-300 pl-9 pr-3 py-2 text-xs"
            />
          </div>
          <button
            type="submit"
            className="px-3.5 py-2 rounded-xl bg-slate-900 hover:bg-slate-800 text-white text-xs font-bold"
          >
            Search
          </button>
        </form>

        <div className="flex flex-wrap items-center gap-2">
          <input
            type="date"
            value={dateFilter}
            onChange={(e) => setDateFilter(e.target.value)}
            className="rounded-xl border border-slate-300 px-3 py-1.5 text-xs"
          />
          <select
            value={intakeFilter}
            onChange={(e) => setIntakeFilter(e.target.value)}
            className="rounded-xl border border-slate-300 px-3 py-1.5 text-xs bg-white"
          >
            <option value="">All Intake States</option>
            <option value="summary_ready">Summary Delivered</option>
            <option value="in_progress">Intake In Progress</option>
            <option value="pending">Awaiting Intake</option>
          </select>

          <label className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl border border-slate-200 bg-slate-50 text-xs font-semibold text-slate-700 cursor-pointer">
            <input
              type="checkbox"
              checked={redFlagsOnly}
              onChange={(e) => setRedFlagsOnly(e.target.checked)}
              className="rounded border-slate-300 text-emergency-600"
            />
            <span>Red Flags Only</span>
          </label>

          <button
            type="button"
            onClick={loadQueue}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl border border-slate-200 hover:bg-slate-50 text-xs font-bold text-slate-700"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${isLoading ? 'animate-spin' : ''}`} />
            <span>Sync</span>
          </button>
        </div>
      </div>

      {error && (
        <div role="alert" className="rounded-xl bg-emergency-50 border border-emergency-200 p-3 text-xs text-emergency-800 flex items-center gap-2">
          <AlertTriangle className="w-4 h-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {feedback && (
        <div className="rounded-xl bg-emerald-50 border border-emerald-200 p-3 text-xs text-emerald-800 flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4 shrink-0" />
          <span>{feedback}</span>
        </div>
      )}

      {/* Consultation Queue List */}
      {isLoading ? (
        <div className="bg-white rounded-2xl border border-slate-200 p-10 text-center text-xs text-slate-500">
          <Clock className="w-7 h-7 animate-spin text-brand-600 mx-auto mb-2" />
          Loading assigned consultations...
        </div>
      ) : rows.length === 0 ? (
        <div className="bg-white rounded-2xl border border-slate-200 p-10 text-center text-xs text-slate-500">
          No appointments found in your assigned OPD queue matching these filters.
        </div>
      ) : (
        <div className="space-y-3">
          {rows.map((row) => (
            <div
              key={row.appointment_id}
              className={`bg-white rounded-2xl border p-5 shadow-2xs space-y-3 ${
                row.has_red_flags ? 'border-emergency-300 ring-1 ring-emergency-200' : 'border-slate-200'
              }`}
            >
              <div className="flex flex-col md:flex-row md:items-center justify-between gap-3">
                <div className="space-y-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-mono text-xs font-black px-2 py-0.5 rounded bg-slate-900 text-white">
                      {row.token_number || row.appointment_ref}
                    </span>
                    <span className="text-sm font-black text-slate-900">{row.patient_name}</span>
                    <span className="font-mono text-[11px] text-slate-500">({row.patient_ref})</span>
                    {row.has_red_flags && (
                      <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-[11px] font-bold bg-emergency-100 text-emergency-800 border border-emergency-300">
                        <AlertTriangle className="w-3.5 h-3.5" /> Emergency Triage Alert
                      </span>
                    )}
                  </div>
                  <p className="text-xs text-slate-500">
                    {row.patient_age} yrs • {row.patient_gender} • Preferred: {row.preferred_language.toUpperCase()} • Slot:{' '}
                    <strong className="text-slate-700">
                      {row.date} ({row.start_time}–{row.end_time})
                    </strong>
                  </p>
                </div>

                <div className="flex flex-wrap items-center gap-2">
                  {/* Intake Delivery Badge */}
                  {row.intake_status === 'summary_ready' ? (
                    <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-bold bg-emerald-50 text-emerald-800 border border-emerald-200">
                      <Sparkles className="w-3.5 h-3.5" />
                      <span>Summary Delivered ({row.summary_status || 'draft'})</span>
                    </span>
                  ) : row.intake_status === 'in_progress' ? (
                    <span className="inline-flex items-center gap-1 px-3 py-1 rounded-full text-xs font-bold bg-amber-50 text-amber-800 border border-amber-200">
                      Intake In Progress
                    </span>
                  ) : (
                    <span className="inline-flex items-center gap-1 px-3 py-1 rounded-full text-xs font-semibold bg-slate-100 text-slate-600 border border-slate-200">
                      Awaiting Pre-Visit Intake
                    </span>
                  )}

                  {/* Intake Source Chip */}
                  {row.intake_channel && (
                    <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-[11px] font-semibold bg-brand-50 text-brand-800 border border-brand-200">
                      {row.intake_channel === 'kiosk_machine' ? (
                        <>
                          <MonitorCheck className="w-3 h-3" /> Hospital Kiosk
                        </>
                      ) : (
                        <>
                          <Globe className="w-3 h-3" /> Online Intake
                        </>
                      )}
                    </span>
                  )}

                  {/* Appointment Status Badge */}
                  <span className="px-2.5 py-1 rounded-full text-[11px] font-bold uppercase bg-slate-100 text-slate-800">
                    {row.status.replace('_', ' ')}
                  </span>
                </div>
              </div>

              {(row.chief_complaint_preview || row.reason) && (
                <div className="rounded-xl bg-slate-50 border border-slate-200/80 p-3 text-xs text-slate-700 space-y-1">
                  {row.chief_complaint_preview && (
                    <p>
                      <strong className="text-slate-900">Pre-Visit Intake Chief Complaint: </strong>
                      {row.chief_complaint_preview}
                    </p>
                  )}
                  {row.reason && (
                    <p className="text-slate-500">
                      <strong>Booking Note: </strong>
                      {row.reason}
                    </p>
                  )}
                </div>
              )}

              <div className="flex flex-wrap items-center justify-between gap-2 pt-2 border-t border-slate-100">
                <div className="text-[11px] text-slate-500 font-mono">
                  {row.appointment_ref}
                  {row.encounter_ref ? ` • ${row.encounter_ref}` : ''}
                  {row.summary_delivered_at
                    ? ` • Delivered ${new Date(row.summary_delivered_at).toLocaleString()}`
                    : ''}
                </div>

                <div className="flex flex-wrap items-center gap-2">
                  {row.encounter_id && (
                    <Link
                      to={`/doctor/encounters/${row.encounter_id}`}
                      className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-xl bg-brand-700 hover:bg-brand-800 text-white text-xs font-bold transition-colors"
                    >
                      <FileText className="w-3.5 h-3.5" />
                      <span>Open Clinical Summary &amp; Review</span>
                    </Link>
                  )}
                  {row.prescription_status === 'issued' && row.prescription_id ? (
                    <Link
                      to={`/prescriptions/${row.prescription_id}`}
                      className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-bold transition-colors"
                    >
                      <FileText className="w-3.5 h-3.5" />
                      <span>Issued Rx / PDF</span>
                    </Link>
                  ) : (
                    row.encounter_id &&
                    (row.status === 'in_consultation' || row.status === 'completed') && (
                      <Link
                        to={`/doctor/encounters/${row.encounter_id}?tab=prescription`}
                        className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-xl border border-brand-300 bg-brand-50 hover:bg-brand-100 text-brand-800 text-xs font-bold transition-colors"
                      >
                        <FileText className="w-3.5 h-3.5" />
                        <span>{row.prescription_status === 'draft' ? 'Edit Rx Draft' : 'Write Prescription'}</span>
                      </Link>
                    )
                  )}
                  {row.status === 'confirmed' && (
                    <button
                      type="button"
                      onClick={() => handleStartConsult(row.appointment_id)}
                      className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-xl bg-slate-900 hover:bg-slate-800 text-white text-xs font-bold transition-colors"
                    >
                      <Play className="w-3.5 h-3.5" />
                      <span>Start Consultation</span>
                    </button>
                  )}
                  {row.status === 'in_consultation' && (
                    <button
                      type="button"
                      onClick={() => handleCompleteConsult(row.appointment_id)}
                      className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-bold transition-colors"
                    >
                      <Stethoscope className="w-3.5 h-3.5" />
                      <span>Mark Consultation Complete</span>
                    </button>
                  )}
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
