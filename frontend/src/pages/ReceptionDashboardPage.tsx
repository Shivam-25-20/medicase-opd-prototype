import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  ClipboardCheck,
  Ticket,
  UserPlus,
  Search,
  Printer,
  RefreshCw,
  Ban,
  XCircle,
  CheckCircle2,
  AlertCircle,
  CalendarPlus,
  KeyRound,
  ShieldAlert,
  FileDown,
  Activity,
} from 'lucide-react';
import { QRCodeSVG } from 'qrcode.react';
import { useAuth } from '../hooks/useAuth';
import { useLanguage } from '../hooks/useLanguage';
import { api } from '../services/api';
import { VitalsCard } from '../components/doctor/VitalsCard';
import {
  DoctorPublic,
  KioskVisitCodeSlip,
  ReceptionQueueRow,
  SlotItem,
  WalkInPatient,
} from '../types';

function todayIso(): string {
  const now = new Date();
  const y = now.getFullYear();
  const m = String(now.getMonth() + 1).padStart(2, '0');
  const d = String(now.getDate()).padStart(2, '0');
  return `${y}-${m}-${d}`;
}

export const ReceptionDashboardPage: React.FC = () => {
  const { user } = useAuth();
  const { t } = useLanguage();
  const rt = t.reception;

  const [error, setError] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<string | null>(null);

  // Step A: Patient Search & Walk-in Registration
  const [patientQuery, setPatientQuery] = useState('');
  const [patients, setPatients] = useState<WalkInPatient[]>([]);
  const [selectedPatient, setSelectedPatient] = useState<WalkInPatient | null>(null);
  const [showWalkInForm, setShowWalkInForm] = useState(false);

  const [walkInName, setWalkInName] = useState('');
  const [walkInAge, setWalkInAge] = useState<number>(30);
  const [walkInGender, setWalkInGender] = useState('Female');
  const [walkInLang, setWalkInLang] = useState<'en' | 'hi'>('en');
  const [walkInPhone, setWalkInPhone] = useState('');
  const [walkInBloodGroup, setWalkInBloodGroup] = useState('');
  const [walkInEmail, setWalkInEmail] = useState('');
  const [walkInTempPassword, setWalkInTempPassword] = useState('');
  const [registeringWalkIn, setRegisteringWalkIn] = useState(false);

  // Step B: OPD Appointment Booking
  const [doctors, setDoctors] = useState<DoctorPublic[]>([]);
  const [selectedDoctorId, setSelectedDoctorId] = useState<string>('');
  const [bookingDate, setBookingDate] = useState<string>(todayIso());
  const [slots, setSlots] = useState<SlotItem[]>([]);
  const [slotsLoading, setSlotsLoading] = useState(false);
  const [selectedSlotStart, setSelectedSlotStart] = useState('');
  const [reason, setReason] = useState('');
  const [issueKioskCode, setIssueKioskCode] = useState(true);
  const [bookingSubmitting, setBookingSubmitting] = useState(false);

  // Step C: Active Printable Single-Use Kiosk Slip
  const [activeSlip, setActiveSlip] = useState<KioskVisitCodeSlip | null>(null);

  // Step D: Queue Table
  const [queueDateFilter, setQueueDateFilter] = useState<string>('');
  const [queue, setQueue] = useState<ReceptionQueueRow[]>([]);
  const [queueLoading, setQueueLoading] = useState(true);
  const [cancelConfirmId, setCancelConfirmId] = useState<number | null>(null);
  const [vitalsRow, setVitalsRow] = useState<ReceptionQueueRow | null>(null);

  const loadPatients = async (q?: string) => {
    try {
      const list = await api.receptionSearchPatients(q);
      setPatients(list);
    } catch (err: any) {
      setError(err.message || 'Could not search patients.');
    }
  };

  const loadQueue = async (dateStr?: string) => {
    setQueueLoading(true);
    try {
      const rows = await api.receptionListQueue(dateStr || undefined);
      setQueue(rows);
    } catch (err: any) {
      setError(err.message || 'Could not load OPD queue.');
    } finally {
      setQueueLoading(false);
    }
  };

  useEffect(() => {
    Promise.all([loadPatients(), api.listPublicDoctors(), loadQueue('')])
      .then(([, docs]) => {
        setDoctors(docs);
        if (docs.length > 0) setSelectedDoctorId(String(docs[0].id));
      })
      .catch((err: any) => setError(err.message || 'Failed to initialize Reception Desk.'));
  }, []);

  useEffect(() => {
    if (!selectedDoctorId || !bookingDate) {
      setSlots([]);
      return;
    }
    setSlotsLoading(true);
    setSelectedSlotStart('');
    api
      .getDoctorSlots(Number(selectedDoctorId), bookingDate)
      .then(setSlots)
      .catch(() => setSlots([]))
      .finally(() => setSlotsLoading(false));
  }, [selectedDoctorId, bookingDate]);

  const handlePatientSearch = (e: React.FormEvent) => {
    e.preventDefault();
    loadPatients(patientQuery);
  };

  const handleRegisterWalkIn = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setFeedback(null);
    setRegisteringWalkIn(true);
    try {
      const created = await api.receptionRegisterWalkIn({
        full_name: walkInName,
        age: Number(walkInAge),
        gender: walkInGender,
        preferred_language: walkInLang,
        contact_phone: walkInPhone || undefined,
        blood_group: walkInBloodGroup || undefined,
        email: walkInEmail.trim() || undefined,
        temporary_password: walkInTempPassword,
      });
      setSelectedPatient(created);
      setShowWalkInForm(false);
      setWalkInName('');
      setWalkInPhone('');
      setWalkInBloodGroup('');
      setWalkInEmail('');
      setWalkInTempPassword('');
      setFeedback(
        `Registered walk-in patient ${created.full_name} (${created.patient_ref}). Communicate their temporary portal password privately; printed kiosk slips intentionally omit passwords.`
      );
      await loadPatients();
    } catch (err: any) {
      setError(err.message || 'Could not register walk-in patient.');
    } finally {
      setRegisteringWalkIn(false);
    }
  };

  const handleBookForPatient = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedPatient || !selectedDoctorId || !selectedSlotStart) return;
    setError(null);
    setFeedback(null);
    setBookingSubmitting(true);
    try {
      const res = await api.receptionBookAppointment({
        patient_id: selectedPatient.patient_id,
        doctor_id: Number(selectedDoctorId),
        date: bookingDate,
        start_time: selectedSlotStart,
        reason,
        issue_kiosk_code: issueKioskCode,
      });
      if (res.kiosk_code_slip) {
        setActiveSlip(res.kiosk_code_slip);
      }
      setFeedback(
        `Scheduled OPD visit for ${selectedPatient.full_name} (${selectedPatient.patient_ref}).`
      );
      setReason('');
      setSelectedSlotStart('');
      const refreshedSlots = await api.getDoctorSlots(Number(selectedDoctorId), bookingDate);
      setSlots(refreshedSlots);
      await loadQueue(queueDateFilter);
    } catch (err: any) {
      setError(err.message || 'Appointment booking failed.');
    } finally {
      setBookingSubmitting(false);
    }
  };

  const handleIssueCode = async (appointmentId: number) => {
    setError(null);
    setFeedback(null);
    try {
      const slip = await api.receptionIssueKioskCode(appointmentId);
      setActiveSlip(slip);
      setFeedback(`Issued new single-use kiosk check-in code for ${slip.appointment_ref}.`);
      await loadQueue(queueDateFilter);
    } catch (err: any) {
      setError(err.message || 'Could not issue kiosk code.');
    }
  };

  const handleRevokeCode = async (codeId: number) => {
    setError(null);
    setFeedback(null);
    try {
      await api.receptionRevokeKioskCode(codeId);
      if (activeSlip?.code_id === codeId) {
        setActiveSlip(null);
      }
      setFeedback('Active kiosk code revoked.');
      await loadQueue(queueDateFilter);
    } catch (err: any) {
      setError(err.message || 'Could not revoke kiosk code.');
    }
  };

  const handleCancelAppointment = async (appointmentId: number) => {
    setError(null);
    setFeedback(null);
    try {
      await api.cancelAppointment(appointmentId);
      setCancelConfirmId(null);
      setFeedback('Appointment cancelled.');
      await loadQueue(queueDateFilter);
      if (selectedDoctorId && bookingDate) {
        const refreshed = await api.getDoctorSlots(Number(selectedDoctorId), bookingDate);
        setSlots(refreshed);
      }
    } catch (err: any) {
      setError(err.message || 'Could not cancel appointment.');
    }
  };

  return (
    <div className="space-y-6">
      {/* Header (Hidden when printing slip) */}
      <div className="no-print bg-white rounded-2xl border border-slate-200 p-6 shadow-2xs flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div className="flex items-center gap-3.5">
          <div className="w-12 h-12 rounded-xl bg-brand-100 text-brand-700 flex items-center justify-center">
            <ClipboardCheck className="w-6 h-6" />
          </div>
          <div>
            <h1 className="text-xl font-black text-slate-900">{rt.title}</h1>
            <p className="text-xs text-slate-500">
              {user?.full_name} ({user?.email}) • {rt.subtitle}
            </p>
          </div>
        </div>
        <button
          type="button"
          onClick={() => loadQueue(queueDateFilter)}
          className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-white hover:bg-slate-50 border border-slate-200 text-xs font-bold text-slate-700 self-start sm:self-auto"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${queueLoading ? 'animate-spin' : ''}`} />
          <span>{rt.refreshQueue}</span>
        </button>
      </div>

      {error && (
        <div role="alert" className="no-print rounded-xl bg-emergency-50 border border-emergency-200 p-3.5 text-xs text-emergency-800 flex items-center gap-2">
          <AlertCircle className="w-4 h-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {feedback && (
        <div className="no-print rounded-xl bg-emerald-50 border border-emerald-200 p-3.5 text-xs text-emerald-800 flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4 shrink-0" />
          <span>{feedback}</span>
        </div>
      )}

      {/* Printable Single-Use Kiosk Slip Modal/Card (No Password Ever Printed!) */}
      {activeSlip && (
        <div className="print-card bg-white rounded-2xl border-2 border-brand-600 p-6 shadow-md space-y-4">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-slate-200 pb-3">
            <div>
              <p className="text-[11px] font-bold uppercase tracking-widest text-brand-700">
                {rt.slipHeader}
              </p>
              <h2 className="text-lg font-black text-slate-900">
                Token {activeSlip.token_number || activeSlip.appointment_ref}
              </h2>
            </div>
            <div className="no-print flex items-center gap-2">
              <button
                type="button"
                onClick={() => window.print()}
                className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-brand-700 hover:bg-brand-800 text-white text-xs font-bold"
              >
                <Printer className="w-4 h-4" />
                <span>{rt.printSlipBtn}</span>
              </button>
              <button
                type="button"
                onClick={() => setActiveSlip(null)}
                className="px-3 py-2 rounded-xl border border-slate-300 text-xs font-semibold text-slate-700 hover:bg-slate-50"
              >
                Dismiss
              </button>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-12 gap-4 items-center">
            <div className="md:col-span-6 grid grid-cols-2 gap-3 text-xs">
              <div>
                <p className="text-slate-500">Patient</p>
                <p className="font-bold text-slate-900">{activeSlip.patient_name}</p>
                <p className="font-mono text-[11px] text-slate-600">{activeSlip.patient_ref}</p>
              </div>
              <div>
                <p className="text-slate-500">Appointment Reference</p>
                <p className="font-mono font-bold text-slate-900">{activeSlip.appointment_ref}</p>
                <p className="text-[11px] text-slate-600">
                  {activeSlip.date} at {activeSlip.start_time}
                </p>
              </div>
              <div>
                <p className="text-slate-500">Consulting Doctor</p>
                <p className="font-bold text-slate-900">{activeSlip.doctor_name}</p>
              </div>
              <div>
                <p className="text-slate-500">OPD Room</p>
                <p className="font-bold text-slate-900">{activeSlip.room_number || 'Main OPD'}</p>
              </div>
            </div>

            <div className="md:col-span-6 rounded-xl bg-slate-900 text-white p-4 flex flex-col sm:flex-row items-center justify-between gap-4">
              <div className="text-center sm:text-left space-y-1">
                <p className="text-[10px] uppercase tracking-widest text-brand-300 font-bold">
                  {rt.singleUseCodeTitle}
                </p>
                <p className="text-2xl font-mono font-black tracking-widest">{activeSlip.kiosk_code}</p>
                <p className="text-[11px] text-slate-300">
                  Valid until {new Date(activeSlip.expires_at).toLocaleString()}
                </p>
              </div>
              <div className="bg-white p-2 rounded-xl shrink-0">
                <QRCodeSVG
                  value={`${window.location.origin}/kiosk?code=${activeSlip.kiosk_code}`}
                  size={96}
                  level="M"
                  includeMargin={false}
                />
              </div>
            </div>
          </div>

          <p className="text-[11px] text-slate-600 border-t border-slate-100 pt-2">
            {rt.slipFooterNote}
          </p>
        </div>
      )}

      {/* Main Two-Column Reception Workspace */}
      <div className="no-print grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        {/* Left: Search or Register Walk-In Patient */}
        <div className="lg:col-span-5 bg-white rounded-2xl border border-slate-200 p-5 shadow-2xs space-y-4">
          <div className="flex items-center justify-between gap-2 border-b border-slate-100 pb-3">
            <h2 className="text-base font-extrabold text-slate-900">{rt.findRegisterTitle}</h2>
            <button
              type="button"
              onClick={() => setShowWalkInForm((v) => !v)}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-brand-50 hover:bg-brand-100 text-brand-800 border border-brand-200 text-xs font-bold"
            >
              <UserPlus className="w-3.5 h-3.5" />
              <span>{showWalkInForm ? rt.backToSearchBtn : rt.newWalkInBtn}</span>
            </button>
          </div>

          {showWalkInForm ? (
            <form onSubmit={handleRegisterWalkIn} className="space-y-3">
              <div>
                <label className="block text-[11px] font-bold text-slate-600 mb-1">Full Name (Synthetic)</label>
                <input
                  type="text"
                  required
                  minLength={2}
                  value={walkInName}
                  onChange={(e) => setWalkInName(e.target.value)}
                  placeholder="e.g. Ramesh Kumar"
                  className="w-full rounded-xl border border-slate-300 px-3 py-2 text-xs"
                />
              </div>

              <div className="grid grid-cols-3 gap-2">
                <div>
                  <label className="block text-[11px] font-bold text-slate-600 mb-1">Age</label>
                  <input
                    type="number"
                    required
                    min={0}
                    max={125}
                    value={walkInAge}
                    onChange={(e) => setWalkInAge(Number(e.target.value))}
                    className="w-full rounded-xl border border-slate-300 px-3 py-2 text-xs"
                  />
                </div>
                <div>
                  <label className="block text-[11px] font-bold text-slate-600 mb-1">Gender</label>
                  <select
                    value={walkInGender}
                    onChange={(e) => setWalkInGender(e.target.value)}
                    className="w-full rounded-xl border border-slate-300 px-2.5 py-2 text-xs bg-white"
                  >
                    <option value="Female">Female</option>
                    <option value="Male">Male</option>
                    <option value="Other">Other</option>
                  </select>
                </div>
                <div>
                  <label className="block text-[11px] font-bold text-slate-600 mb-1">Language</label>
                  <select
                    value={walkInLang}
                    onChange={(e) => setWalkInLang(e.target.value as 'en' | 'hi')}
                    className="w-full rounded-xl border border-slate-300 px-2.5 py-2 text-xs bg-white"
                  >
                    <option value="en">English</option>
                    <option value="hi">Hindi</option>
                  </select>
                </div>
              </div>

              <div className="grid grid-cols-2 gap-2">
                <div>
                  <label className="block text-[11px] font-bold text-slate-600 mb-1">Synthetic Phone</label>
                  <input
                    type="text"
                    value={walkInPhone}
                    onChange={(e) => setWalkInPhone(e.target.value)}
                    placeholder="+91-9000000000"
                    className="w-full rounded-xl border border-slate-300 px-3 py-2 text-xs"
                  />
                </div>
                <div>
                  <label className="block text-[11px] font-bold text-slate-600 mb-1">Blood Group</label>
                  <select
                    value={walkInBloodGroup}
                    onChange={(e) => setWalkInBloodGroup(e.target.value)}
                    className="w-full rounded-xl border border-slate-300 px-2.5 py-2 text-xs bg-white"
                  >
                    <option value="">Select Group</option>
                    {['A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-', 'Unknown'].map((bg) => (
                      <option key={bg} value={bg}>
                        {bg}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              <div>
                <label className="block text-[11px] font-bold text-slate-600 mb-1">Email (Optional)</label>
                <input
                  type="email"
                  value={walkInEmail}
                  onChange={(e) => setWalkInEmail(e.target.value)}
                  placeholder="Auto-generated @medicare.demo if empty"
                  className="w-full rounded-xl border border-slate-300 px-3 py-2 text-xs"
                />
              </div>

              <div className="rounded-xl bg-amber-50 border border-amber-200 p-3 space-y-1.5">
                <label className="text-[11px] font-bold text-amber-900 flex items-center gap-1.5">
                  <KeyRound className="w-3.5 h-3.5 text-amber-700" />
                  Temporary Portal Password (Required, 8+ chars)
                </label>
                <input
                  type="password"
                  required
                  minLength={8}
                  value={walkInTempPassword}
                  onChange={(e) => setWalkInTempPassword(e.target.value)}
                  placeholder="Set temporary portal password..."
                  className="w-full rounded-xl border border-amber-300 bg-white px-3 py-2 text-xs"
                />
                <p className="text-[10px] text-amber-800">
                  Patient will be prompted to change this password on first portal login. It will never appear on printed kiosk slips.
                </p>
              </div>

              <button
                type="submit"
                disabled={registeringWalkIn}
                className="w-full rounded-xl bg-brand-700 hover:bg-brand-800 disabled:opacity-50 text-white font-bold text-xs py-2.5"
              >
                {registeringWalkIn ? 'Registering...' : rt.registerWalkInBtn}
              </button>
            </form>
          ) : (
            <div className="space-y-3">
              <form onSubmit={handlePatientSearch} className="flex gap-2">
                <div className="relative flex-1">
                  <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
                  <input
                    type="text"
                    value={patientQuery}
                    onChange={(e) => setPatientQuery(e.target.value)}
                    placeholder="Search SYN-P-..., name, or phone..."
                    className="w-full rounded-xl border border-slate-300 pl-9 pr-3 py-2 text-xs"
                  />
                </div>
                <button
                  type="submit"
                  className="px-3.5 py-2 rounded-xl bg-slate-900 hover:bg-slate-800 text-white text-xs font-bold"
                >
                  Find
                </button>
              </form>

              <div className="max-h-72 overflow-y-auto space-y-2 pr-1">
                {patients.length === 0 ? (
                  <p className="text-xs text-slate-500 text-center py-4">No matching synthetic patients found.</p>
                ) : (
                  patients.map((p) => {
                    const active = selectedPatient?.patient_id === p.patient_id;
                    return (
                      <button
                        key={p.patient_id}
                        type="button"
                        onClick={() => setSelectedPatient(p)}
                        className={`w-full text-left rounded-xl border p-3 transition-colors ${
                          active
                            ? 'border-brand-600 bg-brand-50/70'
                            : 'border-slate-200 bg-white hover:border-slate-300'
                        }`}
                      >
                        <div className="flex items-center justify-between gap-2">
                          <span className="text-xs font-extrabold text-slate-900">{p.full_name}</span>
                          <span className="font-mono text-[10px] font-bold bg-slate-100 text-slate-700 px-2 py-0.5 rounded">
                            {p.patient_ref}
                          </span>
                        </div>
                        <p className="text-[11px] text-slate-500 mt-0.5">
                          {p.age} yrs • {p.gender} • Lang: {p.preferred_language.toUpperCase()}
                          {p.contact_phone ? ` • ${p.contact_phone}` : ''}
                        </p>
                      </button>
                    );
                  })
                )}
              </div>
            </div>
          )}
        </div>

        {/* Right: Schedule Slot & Issue Kiosk Check-In Code */}
        <div className="lg:col-span-7 bg-white rounded-2xl border border-slate-200 p-5 shadow-2xs space-y-4">
          <div className="border-b border-slate-100 pb-3">
            <h2 className="text-base font-extrabold text-slate-900">
              {rt.scheduleTitle}
            </h2>
            <p className="text-xs text-slate-500 mt-0.5">
              {rt.scheduleSubtitle}
            </p>
          </div>

          {!selectedPatient ? (
            <div className="rounded-xl bg-slate-50 border border-slate-200 p-6 text-center text-xs text-slate-500">
              Select an existing patient or register a walk-in patient on the left to assign a consultation slot.
            </div>
          ) : (
            <form onSubmit={handleBookForPatient} className="space-y-4">
              <div className="rounded-xl bg-brand-50 border border-brand-200 px-3.5 py-2.5 flex items-center justify-between gap-2 text-xs">
                <div>
                  <span className="text-brand-700 font-semibold">Selected Patient: </span>
                  <strong className="text-slate-900">{selectedPatient.full_name}</strong>{' '}
                  <span className="font-mono text-[11px] text-slate-600">({selectedPatient.patient_ref})</span>
                </div>
                <button
                  type="button"
                  onClick={() => setSelectedPatient(null)}
                  className="text-[11px] font-bold text-slate-600 hover:text-slate-900"
                >
                  Change
                </button>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="block text-[11px] font-bold uppercase tracking-wide text-slate-600 mb-1">
                    {rt.doctorLabel}
                  </label>
                  <select
                    value={selectedDoctorId}
                    onChange={(e) => setSelectedDoctorId(e.target.value)}
                    className="w-full rounded-xl border border-slate-300 px-3 py-2 text-xs bg-white font-medium"
                  >
                    {doctors.map((d) => (
                      <option key={d.id} value={d.id}>
                        {d.full_name} — {d.specialty_name || 'OPD'} ({d.room_number || 'OPD'})
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label className="block text-[11px] font-bold uppercase tracking-wide text-slate-600 mb-1">
                    {rt.visitDateLabel}
                  </label>
                  <input
                    type="date"
                    min={todayIso()}
                    value={bookingDate}
                    onChange={(e) => setBookingDate(e.target.value)}
                    className="w-full rounded-xl border border-slate-300 px-3 py-2 text-xs font-medium"
                  />
                </div>
              </div>

              <div>
                <p className="text-[11px] font-bold uppercase tracking-wide text-slate-600 mb-2">
                  {rt.availableSlotsLabel}
                </p>
                {slotsLoading ? (
                  <p className="text-xs text-slate-500 py-2">Loading slots...</p>
                ) : slots.length === 0 ? (
                  <p className="text-xs text-slate-500 py-2 bg-slate-50 rounded-xl px-3 border border-slate-200">
                    {rt.noSlotsLabel}
                  </p>
                ) : (
                  <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
                    {slots.map((s) => {
                      const active = selectedSlotStart === s.start_time;
                      return (
                        <button
                          key={s.start_time}
                          type="button"
                          disabled={!s.is_available}
                          onClick={() => setSelectedSlotStart(s.start_time)}
                          className={`rounded-xl px-2 py-2 text-[11px] font-bold border transition-colors ${
                            !s.is_available
                              ? 'bg-slate-100 text-slate-400 border-slate-200 cursor-not-allowed line-through'
                              : active
                              ? 'bg-brand-700 text-white border-brand-700'
                              : 'bg-white text-slate-700 border-slate-300 hover:border-brand-500'
                          }`}
                        >
                          {s.display}
                        </button>
                      );
                    })}
                  </div>
                )}
              </div>

              <div>
                <label className="block text-[11px] font-bold uppercase tracking-wide text-slate-600 mb-1">
                  {rt.reasonLabel}
                </label>
                <input
                  type="text"
                  maxLength={500}
                  value={reason}
                  onChange={(e) => setReason(e.target.value)}
                  placeholder="e.g. Fever for 2 days, walk-in OPD checkup"
                  className="w-full rounded-xl border border-slate-300 px-3 py-2 text-xs"
                />
              </div>

              <label className="flex items-center gap-2 text-xs font-semibold text-slate-800 cursor-pointer">
                <input
                  type="checkbox"
                  checked={issueKioskCode}
                  onChange={(e) => setIssueKioskCode(e.target.checked)}
                  className="rounded border-slate-300 text-brand-700 focus:ring-brand-500"
                />
                <span>{rt.generateSlipCheck}</span>
              </label>

              <button
                type="submit"
                disabled={!selectedSlotStart || bookingSubmitting}
                className="inline-flex items-center gap-2 rounded-xl bg-brand-700 hover:bg-brand-800 disabled:opacity-50 text-white font-bold text-xs px-5 py-2.5"
              >
                <CalendarPlus className="w-4 h-4" />
                <span>{bookingSubmitting ? 'Scheduling...' : rt.confirmBookSlipBtn}</span>
              </button>
            </form>
          )}
        </div>
      </div>

      {/* Triage Vitals Panel (when toggled for a patient in queue) */}
      {vitalsRow && (
        <div className="no-print space-y-2">
          <div className="flex justify-end">
            <button
              type="button"
              onClick={() => setVitalsRow(null)}
              className="text-xs font-bold text-slate-600 hover:text-slate-900"
            >
              Close Vitals Panel ✕
            </button>
          </div>
          <VitalsCard
            appointmentId={vitalsRow.appointment_id}
            patientName={`${vitalsRow.patient_name} (${vitalsRow.token_number || vitalsRow.appointment_ref})`}
            canEdit={true}
            onSaved={() => {
              setFeedback(`OPD triage vitals recorded for ${vitalsRow.patient_name}.`);
              loadQueue(queueDateFilter);
            }}
          />
        </div>
      )}

      {/* OPD Queue Table */}
      <div className="no-print bg-white rounded-2xl border border-slate-200 p-5 shadow-2xs space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-slate-100 pb-3">
          <div>
            <h2 className="text-base font-extrabold text-slate-900">{rt.queueTitle}</h2>
            <p className="text-xs text-slate-500">
              {rt.queueSubtitle}
            </p>
          </div>
          <div className="flex items-center gap-2">
            <input
              type="date"
              value={queueDateFilter}
              onChange={(e) => {
                setQueueDateFilter(e.target.value);
                loadQueue(e.target.value);
              }}
              className="rounded-xl border border-slate-300 px-3 py-1.5 text-xs"
            />
            <button
              type="button"
              onClick={() => {
                const today = todayIso();
                setQueueDateFilter(today);
                loadQueue(today);
              }}
              className="px-2.5 py-1.5 rounded-xl border border-slate-200 text-xs font-semibold text-slate-700 hover:bg-slate-50"
            >
              Today
            </button>
            {queueDateFilter && (
              <button
                type="button"
                onClick={() => {
                  setQueueDateFilter('');
                  loadQueue('');
                }}
                className="px-2.5 py-1.5 rounded-xl border border-slate-200 text-xs font-semibold text-slate-700 hover:bg-slate-50"
              >
                All
              </button>
            )}
          </div>
        </div>

        {queueLoading ? (
          <p className="text-xs text-slate-500 py-4">Loading OPD appointments...</p>
        ) : queue.length === 0 ? (
          <p className="text-xs text-slate-500 py-6 text-center">No appointments found for the selected filter.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse text-xs">
              <thead>
                <tr className="border-b border-slate-200 text-slate-500 font-bold uppercase tracking-wider text-[11px]">
                  <th className="py-2.5 px-3">{rt.colTokenRef}</th>
                  <th className="py-2.5 px-3">{rt.colPatient}</th>
                  <th className="py-2.5 px-3">{rt.colDoctorRoom}</th>
                  <th className="py-2.5 px-3">{rt.colSchedule}</th>
                  <th className="py-2.5 px-3">{rt.colStatusIntake}</th>
                  <th className="py-2.5 px-3">{rt.colKioskCode}</th>
                  <th className="py-2.5 px-3 text-right">{rt.colActions}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {queue.map((row) => (
                  <tr key={row.appointment_id} className="hover:bg-slate-50/70">
                    <td className="py-2.5 px-3">
                      <p className="font-mono font-bold text-slate-900">{row.token_number || 'OPD'}</p>
                      <p className="font-mono text-[10px] text-slate-500">{row.appointment_ref}</p>
                    </td>
                    <td className="py-2.5 px-3">
                      <p className="font-bold text-slate-900">{row.patient_name}</p>
                      <p className="font-mono text-[10px] text-slate-500">{row.patient_ref}</p>
                    </td>
                    <td className="py-2.5 px-3">
                      <p className="font-semibold text-slate-800">{row.doctor_name}</p>
                      <p className="text-[10px] text-slate-500">
                        {row.specialty_name || 'OPD'} • {row.room_number || 'OPD'}
                      </p>
                    </td>
                    <td className="py-2.5 px-3">
                      <p className="font-medium text-slate-800">{row.date}</p>
                      <p className="text-[10px] text-slate-500">
                        {row.start_time}–{row.end_time} ({row.booking_channel})
                      </p>
                    </td>
                    <td className="py-2.5 px-3 space-y-1">
                      <span
                        className={`inline-block px-2 py-0.5 rounded-full text-[10px] font-bold uppercase ${
                          row.status === 'cancelled'
                            ? 'bg-slate-100 text-slate-500'
                            : row.status === 'completed'
                            ? 'bg-emerald-50 text-emerald-700'
                            : 'bg-brand-50 text-brand-800'
                        }`}
                      >
                        {row.status}
                      </span>
                      <div className="flex items-center gap-1 text-[10px] text-slate-600">
                        <span>Intake: {row.intake_status}</span>
                        {row.has_red_flags && (
                          <span className="inline-flex items-center gap-0.5 text-emergency-700 font-bold">
                            <ShieldAlert className="w-3 h-3" /> Alert
                          </span>
                        )}
                      </div>
                    </td>
                    <td className="py-2.5 px-3">
                      {row.active_kiosk_code_hint ? (
                        <span className="font-mono text-[11px] font-bold px-2 py-0.5 rounded bg-emerald-50 text-emerald-800 border border-emerald-200">
                          {row.active_kiosk_code_hint}
                        </span>
                      ) : (
                        <span className="text-[11px] text-slate-400">None</span>
                      )}
                    </td>
                    <td className="py-2.5 px-3 text-right whitespace-nowrap space-x-1.5">
                      {row.status !== 'cancelled' && (
                        <button
                          type="button"
                          onClick={() => setVitalsRow(row)}
                          className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg border border-slate-300 bg-white hover:bg-slate-50 text-slate-800 font-bold"
                        >
                          <Activity className="w-3.5 h-3.5 text-brand-700" />
                          <span>{rt.vitalsBtn}</span>
                        </button>
                      )}
                      {row.prescription_status === 'issued' && row.prescription_id && (
                        <>
                          <Link
                            to={`/prescriptions/${row.prescription_id}`}
                            className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg border border-emerald-300 bg-emerald-50 hover:bg-emerald-100 text-emerald-800 font-bold"
                          >
                            <Printer className="w-3.5 h-3.5" />
                            <span>{rt.printRxBtn}</span>
                          </Link>
                          <button
                            type="button"
                            onClick={() => api.openPrescriptionPdf(row.prescription_id!, row.appointment_ref)}
                            className="inline-flex items-center gap-1 px-2 py-1 rounded-lg bg-emerald-700 hover:bg-emerald-800 text-white font-bold"
                            title="Open Issued Prescription PDF"
                          >
                            <FileDown className="w-3.5 h-3.5" />
                            <span>PDF</span>
                          </button>
                        </>
                      )}
                      {row.status !== 'cancelled' && row.status !== 'completed' && (
                        <button
                          type="button"
                          onClick={() => handleIssueCode(row.appointment_id)}
                          className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg border border-brand-200 bg-brand-50 hover:bg-brand-100 text-brand-800 font-bold"
                        >
                          <Ticket className="w-3.5 h-3.5" />
                          <span>{row.active_kiosk_code_id ? rt.reissueCodeBtn : rt.issueCodeBtn}</span>
                        </button>
                      )}
                      {row.active_kiosk_code_id && (
                        <button
                          type="button"
                          onClick={() => handleRevokeCode(row.active_kiosk_code_id!)}
                          className="inline-flex items-center gap-1 px-2 py-1 rounded-lg border border-amber-200 bg-amber-50 hover:bg-amber-100 text-amber-800 font-semibold"
                        >
                          <Ban className="w-3.5 h-3.5" />
                          <span>{rt.revokeBtn}</span>
                        </button>
                      )}
                      {row.status === 'confirmed' && (
                        cancelConfirmId === row.appointment_id ? (
                          <span className="inline-flex items-center gap-1">
                            <button
                              type="button"
                              onClick={() => handleCancelAppointment(row.appointment_id)}
                              className="px-2 py-1 rounded-lg bg-emergency-600 text-white font-bold"
                            >
                              Confirm
                            </button>
                            <button
                              type="button"
                              onClick={() => setCancelConfirmId(null)}
                              className="px-2 py-1 rounded-lg border border-slate-300 bg-white text-slate-700"
                            >
                              No
                            </button>
                          </span>
                        ) : (
                          <button
                            type="button"
                            onClick={() => setCancelConfirmId(row.appointment_id)}
                            className="inline-flex items-center gap-1 px-2 py-1 rounded-lg border border-emergency-200 bg-emergency-50/40 hover:bg-emergency-50 text-emergency-700 font-semibold"
                          >
                            <XCircle className="w-3.5 h-3.5" />
                            <span>Cancel</span>
                          </button>
                        )
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
};
