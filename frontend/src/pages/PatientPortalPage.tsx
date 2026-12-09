import React, { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  User,
  CalendarPlus,
  KeyRound,
  CheckCircle2,
  AlertCircle,
  Stethoscope,
  Clock,
  MapPin,
  Search,
  XCircle,
  Sparkles,
  FileText,
  ArrowRight,
  FileDown,
  MonitorCheck,
  Ticket,
  Globe,
  Printer,
} from 'lucide-react';
import { QRCodeSVG } from 'qrcode.react';
import { useAuth } from '../hooks/useAuth';
import { useLanguage } from '../hooks/useLanguage';
import { api, setKioskToken } from '../services/api';
import { AppointmentOut, DoctorPublic, KioskVisitCodeSlip, PrescriptionOut, SlotItem, Specialty } from '../types';

function todayIso(): string {
  const now = new Date();
  const y = now.getFullYear();
  const m = String(now.getMonth() + 1).padStart(2, '0');
  const d = String(now.getDate()).padStart(2, '0');
  return `${y}-${m}-${d}`;
}

export const PatientPortalPage: React.FC = () => {
  const { user, refreshUser } = useAuth();
  const { t } = useLanguage();
  const pp = t.patientPortal;
  const navigate = useNavigate();
  const [startingIntakeId, setStartingIntakeId] = useState<number | null>(null);
  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [pwMsg, setPwMsg] = useState<string | null>(null);
  const [pwErr, setPwErr] = useState<string | null>(null);

  const [specialties, setSpecialties] = useState<Specialty[]>([]);
  const [doctors, setDoctors] = useState<DoctorPublic[]>([]);
  const [selectedSpecialtyId, setSelectedSpecialtyId] = useState<string>('');
  const [searchTerm, setSearchTerm] = useState<string>('');
  const [selectedDoctor, setSelectedDoctor] = useState<DoctorPublic | null>(null);

  const [selectedDate, setSelectedDate] = useState<string>(todayIso());
  const [slots, setSlots] = useState<SlotItem[]>([]);
  const [slotsLoading, setSlotsLoading] = useState(false);
  const [selectedSlotStart, setSelectedSlotStart] = useState<string>('');
  const [reason, setReason] = useState<string>('');
  const [preferKioskMachine, setPreferKioskMachine] = useState<boolean>(false);

  const [bookingLoading, setBookingLoading] = useState(false);
  const [bookingMsg, setBookingMsg] = useState<string | null>(null);
  const [bookingErr, setBookingErr] = useState<string | null>(null);
  const [activeKioskSlip, setActiveKioskSlip] = useState<KioskVisitCodeSlip | null>(null);
  const [issuingCodeForId, setIssuingCodeForId] = useState<number | null>(null);

  const [appointments, setAppointments] = useState<AppointmentOut[]>([]);
  const [myPrescriptions, setMyPrescriptions] = useState<PrescriptionOut[]>([]);
  const [apptLoading, setApptLoading] = useState(true);
  const [cancelConfirmId, setCancelConfirmId] = useState<number | null>(null);

  const loadInitialData = async () => {
    setApptLoading(true);
    try {
      const [specs, docs, myAppts, myRxs] = await Promise.all([
        api.getSpecialties(),
        api.listPublicDoctors(),
        api.listMyAppointments(),
        api.getMyPrescriptions().catch(() => []),
      ]);
      setSpecialties(specs);
      setDoctors(docs);
      setAppointments(myAppts);
      setMyPrescriptions(myRxs);
      if (docs.length > 0) {
        setSelectedDoctor((prev) => prev || docs[0]);
      }
    } catch (err: any) {
      setBookingErr(err.message || 'Unable to load doctors and appointments.');
    } finally {
      setApptLoading(false);
    }
  };

  useEffect(() => {
    loadInitialData();
  }, []);

  useEffect(() => {
    const loadDoctorsFiltered = async () => {
      try {
        const docs = await api.listPublicDoctors({
          specialtyId: selectedSpecialtyId ? Number(selectedSpecialtyId) : undefined,
          search: searchTerm.trim() || undefined,
        });
        setDoctors(docs);
        if (docs.length > 0 && (!selectedDoctor || !docs.some((d) => d.id === selectedDoctor.id))) {
          setSelectedDoctor(docs[0]);
        } else if (docs.length === 0) {
          setSelectedDoctor(null);
        }
      } catch {
        // Keep current list on transient filter error
      }
    };
    loadDoctorsFiltered();
  }, [selectedSpecialtyId, searchTerm]);

  const loadSlots = async (doctorId: number, dateStr: string) => {
    setSlotsLoading(true);
    setSelectedSlotStart('');
    try {
      const res = await api.getDoctorSlots(doctorId, dateStr);
      setSlots(res);
    } catch (err: any) {
      setSlots([]);
      setBookingErr(err.message || 'Could not load slots for the selected date.');
    } finally {
      setSlotsLoading(false);
    }
  };

  useEffect(() => {
    if (selectedDoctor && selectedDate) {
      loadSlots(selectedDoctor.id, selectedDate);
    } else {
      setSlots([]);
    }
  }, [selectedDoctor?.id, selectedDate]);

  const handlePasswordChange = async (e: React.FormEvent) => {
    e.preventDefault();
    setPwMsg(null);
    setPwErr(null);
    try {
      await api.changePassword({ current_password: currentPassword, new_password: newPassword });
      setPwMsg('Password updated successfully.');
      setCurrentPassword('');
      setNewPassword('');
      await refreshUser();
    } catch (err: any) {
      setPwErr(err.message || 'Could not update password.');
    }
  };

  const handleBookSlot = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedDoctor || !selectedSlotStart) return;
    setBookingErr(null);
    setBookingMsg(null);
    setBookingLoading(true);
    try {
      const booked = await api.bookAppointment({
        doctor_id: selectedDoctor.id,
        date: selectedDate,
        start_time: selectedSlotStart,
        reason,
        issue_kiosk_code: preferKioskMachine,
      });
      if (booked.issued_kiosk_slip) {
        setActiveKioskSlip(booked.issued_kiosk_slip);
      }
      setBookingMsg(
        `Appointment confirmed (${booked.appointment_ref} • Token ${booked.token_number}) with ${booked.doctor_name} on ${booked.date} at ${booked.start_time}.`
      );
      setReason('');
      setSelectedSlotStart('');
      const myAppts = await api.listMyAppointments();
      setAppointments(myAppts);
      await loadSlots(selectedDoctor.id, selectedDate);
    } catch (err: any) {
      setBookingErr(err.message || 'Booking failed.');
    } finally {
      setBookingLoading(false);
    }
  };

  const handleGetKioskCode = async (apptId: number) => {
    setBookingErr(null);
    setBookingMsg(null);
    setIssuingCodeForId(apptId);
    try {
      const slip = await api.patientIssueKioskCode(apptId);
      setActiveKioskSlip(slip);
      setBookingMsg(
        `Single-use Hospital Digital Machine code (${slip.kiosk_code}) issued for ${slip.appointment_ref}.`
      );
      const myAppts = await api.listMyAppointments();
      setAppointments(myAppts);
    } catch (err: any) {
      setBookingErr(err.message || 'Could not generate kiosk code.');
    } finally {
      setIssuingCodeForId(null);
    }
  };

  const handleCancel = async (appointmentId: number) => {
    setBookingErr(null);
    setBookingMsg(null);
    try {
      await api.cancelAppointment(appointmentId);
      setCancelConfirmId(null);
      if (activeKioskSlip?.appointment_id === appointmentId) {
        setActiveKioskSlip(null);
      }
      setBookingMsg('Appointment cancelled and slot released.');
      const myAppts = await api.listMyAppointments();
      setAppointments(myAppts);
      if (selectedDoctor && selectedDate) {
        await loadSlots(selectedDoctor.id, selectedDate);
      }
    } catch (err: any) {
      setBookingErr(err.message || 'Could not cancel appointment.');
    }
  };

  const handleStartOnlineIntake = async (appt: AppointmentOut) => {
    setBookingErr(null);
    setStartingIntakeId(appt.id);
    try {
      setKioskToken(null);
      const sess = await api.startOnlineAppointmentIntake(
        appt.id,
        user?.patient_profile?.preferred_language
      );
      if (sess.summary_ready) {
        navigate(`/kiosk/summary/${sess.encounter_id}`);
      } else if (sess.has_active_consent) {
        navigate(`/kiosk/interview/${sess.encounter_id}`);
      } else {
        navigate(`/kiosk/check-in/${sess.encounter_id}`);
      }
    } catch (err: any) {
      setBookingErr(err.message || 'Could not start online pre-visit interview.');
    } finally {
      setStartingIntakeId(null);
    }
  };

  return (
    <div className="space-y-6">
      {/* Patient Header Card */}
      <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-2xs flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div className="flex items-center gap-3.5">
          <div className="w-12 h-12 rounded-xl bg-brand-100 text-brand-700 flex items-center justify-center">
            <User className="w-6 h-6" />
          </div>
          <div>
            <h1 className="text-xl font-black text-slate-900">
              {pp.portalTitle} — {user?.full_name}
            </h1>
            <p className="text-xs text-slate-500">
              Synthetic Ref: <strong>{user?.patient_profile?.patient_ref || 'Linked'}</strong> •{' '}
              Age: {user?.patient_profile?.age ?? 'N/A'} • Gender: {user?.patient_profile?.gender ?? 'N/A'}
            </p>
          </div>
        </div>
        <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-brand-50 text-brand-800 border border-brand-200 text-xs font-bold self-start sm:self-auto">
          <CalendarPlus className="w-3.5 h-3.5" />
          <span>{appointments.length} {pp.appointmentsCountLabel}</span>
        </span>
      </div>

      {/* Temporary Password Notice */}
      {user?.must_change_password && (
        <div className="bg-amber-50 border border-amber-200 rounded-2xl p-5 space-y-3">
          <h3 className="text-sm font-bold text-amber-900 flex items-center gap-2">
            <KeyRound className="w-4 h-4 text-amber-700" />
            Temporary Password Active — Update Your Portal Password
          </h3>
          {pwMsg && (
            <p className="text-xs text-emerald-700 font-semibold flex items-center gap-1">
              <CheckCircle2 className="w-4 h-4" /> {pwMsg}
            </p>
          )}
          {pwErr && (
            <p className="text-xs text-emergency-700 font-semibold flex items-center gap-1">
              <AlertCircle className="w-4 h-4" /> {pwErr}
            </p>
          )}
          <form onSubmit={handlePasswordChange} className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <input
              type="password"
              required
              value={currentPassword}
              onChange={(e) => setCurrentPassword(e.target.value)}
              placeholder="Current temporary password"
              className="rounded-xl border border-amber-300 p-2.5 text-xs bg-white"
            />
            <input
              type="password"
              required
              minLength={8}
              value={newPassword}
              onChange={(e) => setNewPassword(e.target.value)}
              placeholder="New password (8+ chars)"
              className="rounded-xl border border-amber-300 p-2.5 text-xs bg-white"
            />
            <button
              type="submit"
              className="rounded-xl bg-amber-700 hover:bg-amber-800 text-white font-bold text-xs px-4 py-2.5"
            >
              Update Password
            </button>
          </form>
        </div>
      )}

      {bookingErr && (
        <div role="alert" className="rounded-xl bg-emergency-50 border border-emergency-200 p-3.5 text-xs text-emergency-800 flex items-center gap-2">
          <AlertCircle className="w-4 h-4 shrink-0" />
          <span>{bookingErr}</span>
        </div>
      )}

      {bookingMsg && (
        <div className="no-print rounded-xl bg-emerald-50 border border-emerald-200 p-3.5 text-xs text-emerald-800 flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4 shrink-0" />
          <span>{bookingMsg}</span>
        </div>
      )}

      {activeKioskSlip && (
        <div className="print-card bg-white rounded-2xl border-2 border-brand-600 p-5 shadow-md space-y-4">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-slate-200 pb-3">
            <div>
              <p className="text-[11px] font-bold uppercase tracking-widest text-brand-700">
                {pp.kioskPassHeader}
              </p>
              <h3 className="text-base font-black text-slate-900">
                {activeKioskSlip.appointment_ref} • Token {activeKioskSlip.token_number || 'OPD'}
              </h3>
              <p className="text-xs text-slate-600">
                {activeKioskSlip.doctor_name} ({activeKioskSlip.room_number || 'OPD'}) • {activeKioskSlip.date} at{' '}
                {activeKioskSlip.start_time}
              </p>
            </div>
            <div className="no-print flex flex-wrap items-center gap-2">
              <Link
                to={`/kiosk?code=${encodeURIComponent(activeKioskSlip.kiosk_code)}`}
                onClick={() => setKioskToken(null)}
                className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-brand-700 hover:bg-brand-800 text-white text-xs font-bold"
              >
                <MonitorCheck className="w-4 h-4" />
                <span>{pp.openKioskNowBtn}</span>
              </Link>
              <button
                type="button"
                onClick={() => window.print()}
                className="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl border border-slate-300 bg-white hover:bg-slate-50 text-xs font-bold text-slate-800"
              >
                <Printer className="w-4 h-4" />
                <span>{pp.printPassBtn}</span>
              </button>
              <button
                type="button"
                onClick={() => setActiveKioskSlip(null)}
                className="px-3 py-2 rounded-xl border border-slate-200 text-xs font-semibold text-slate-600"
              >
                Dismiss
              </button>
            </div>
          </div>

          <div className="rounded-xl bg-slate-900 text-white p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
            <div className="flex items-center gap-4">
              <div className="bg-white p-1.5 rounded-xl shrink-0">
                <QRCodeSVG
                  value={`${window.location.origin}/kiosk?code=${activeKioskSlip.kiosk_code}`}
                  size={84}
                  level="M"
                  includeMargin={false}
                />
              </div>
              <div>
                <p className="text-[10px] uppercase tracking-widest text-brand-300 font-bold">
                  {pp.singleUseCodeLabel}
                </p>
                <p className="text-2xl font-mono font-black tracking-widest mt-0.5">{activeKioskSlip.kiosk_code}</p>
              </div>
            </div>
            <p className="text-[11px] text-slate-300 max-w-sm">
              Scan the QR code or enter this code at the Hospital Digital Machine. Valid until{' '}
              {new Date(activeKioskSlip.expires_at).toLocaleString()}.
            </p>
          </div>
        </div>
      )}

      {/* Main Two-Column Grid: Book Appointment & My Bookings */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        {/* Left: Online Doctor Selection & Slot Booking */}
        <div className="lg:col-span-7 bg-white rounded-2xl border border-slate-200 p-6 shadow-2xs space-y-5">
          <div className="border-b border-slate-100 pb-3">
            <h2 className="text-lg font-extrabold text-slate-900 flex items-center gap-2">
              <Stethoscope className="w-5 h-5 text-brand-700" />
              {pp.bookTitle}
            </h2>
            <p className="text-xs text-slate-500 mt-0.5">
              {pp.bookSubtitle}
            </p>
          </div>

          {/* Search & Specialty Filter */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div className="relative">
              <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
              <input
                type="text"
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                placeholder={pp.searchDoctorPlaceholder}
                className="w-full rounded-xl border border-slate-300 pl-9 pr-3 py-2 text-xs text-slate-800 focus:border-brand-600 focus:outline-none"
              />
            </div>
            <select
              value={selectedSpecialtyId}
              onChange={(e) => setSelectedSpecialtyId(e.target.value)}
              className="rounded-xl border border-slate-300 px-3 py-2 text-xs text-slate-800 bg-white focus:border-brand-600 focus:outline-none"
            >
              <option value="">{pp.allDepartments}</option>
              {specialties.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.name}
                </option>
              ))}
            </select>
          </div>

          {/* Doctor Cards */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 max-h-64 overflow-y-auto pr-1">
            {doctors.length === 0 ? (
              <p className="text-xs text-slate-500 col-span-2 py-4 text-center">
                No approved doctors match your current filter.
              </p>
            ) : (
              doctors.map((doc) => {
                const isSelected = selectedDoctor?.id === doc.id;
                return (
                  <button
                    key={doc.id}
                    type="button"
                    onClick={() => setSelectedDoctor(doc)}
                    className={`text-left rounded-xl border p-3.5 transition-all ${
                      isSelected
                        ? 'border-brand-600 bg-brand-50/70 ring-2 ring-brand-500/20'
                        : 'border-slate-200 bg-white hover:border-slate-300'
                    }`}
                  >
                    <div className="flex items-start justify-between gap-2">
                      <div>
                        <p className="text-xs font-extrabold text-slate-900">{doc.full_name}</p>
                        <p className="text-[11px] font-semibold text-brand-700">
                          {doc.specialty_name || 'General Medicine'}
                        </p>
                      </div>
                      <span className="text-[11px] font-bold text-slate-700 bg-slate-100 px-2 py-0.5 rounded-lg">
                        ₹{doc.fees}
                      </span>
                    </div>
                    <p className="text-[11px] text-slate-500 mt-1.5">{doc.qualification}</p>
                    <div className="flex items-center gap-3 text-[11px] text-slate-500 mt-2">
                      <span>{doc.experience_years} yrs exp</span>
                      {doc.room_number && (
                        <span className="inline-flex items-center gap-1">
                          <MapPin className="w-3 h-3" /> {doc.room_number}
                        </span>
                      )}
                    </div>
                  </button>
                );
              })
            )}
          </div>

          {/* Date Picker & Live Slot Grid */}
          {selectedDoctor && (
            <form onSubmit={handleBookSlot} className="space-y-4 pt-2 border-t border-slate-100">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                <div>
                  <label className="block text-[11px] font-bold uppercase tracking-wide text-slate-600 mb-1">
                    {pp.consultationDate}
                  </label>
                  <input
                    type="date"
                    min={todayIso()}
                    value={selectedDate}
                    onChange={(e) => setSelectedDate(e.target.value)}
                    className="rounded-xl border border-slate-300 px-3 py-2 text-xs font-semibold text-slate-800"
                  />
                </div>
                <p className="text-[11px] text-slate-500">
                  Selected: <strong className="text-slate-900">{selectedDoctor.full_name}</strong> ({selectedDoctor.room_number || 'OPD'})
                </p>
              </div>

              <div>
                <p className="text-[11px] font-bold uppercase tracking-wide text-slate-600 mb-2 flex items-center gap-1.5">
                  <Clock className="w-3.5 h-3.5 text-brand-600" /> {pp.availableSlots}
                </p>
                {slotsLoading ? (
                  <p className="text-xs text-slate-500 py-3">Checking live schedule...</p>
                ) : slots.length === 0 ? (
                  <p className="text-xs text-slate-500 py-3 bg-slate-50 rounded-xl px-3 border border-slate-200">
                    {pp.noSlotsDate}
                  </p>
                ) : (
                  <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
                    {slots.map((s) => {
                      const active = selectedSlotStart === s.start_time;
                      return (
                        <button
                          key={s.start_time}
                          type="button"
                          disabled={!s.is_available}
                          onClick={() => setSelectedSlotStart(s.start_time)}
                          className={`rounded-xl px-2.5 py-2 text-[11px] font-bold border transition-colors ${
                            !s.is_available
                              ? 'bg-slate-100 text-slate-400 border-slate-200 cursor-not-allowed line-through'
                              : active
                              ? 'bg-brand-700 text-white border-brand-700 shadow-2xs'
                              : 'bg-white text-slate-700 border-slate-300 hover:border-brand-500 hover:text-brand-800'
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
                  {pp.reasonLabel}
                </label>
                <textarea
                  rows={2}
                  maxLength={500}
                  value={reason}
                  onChange={(e) => setReason(e.target.value)}
                  placeholder={pp.reasonPlaceholder}
                  className="w-full rounded-xl border border-slate-300 px-3 py-2 text-xs text-slate-800 focus:border-brand-600 focus:outline-none"
                />
              </div>

              {/* Pre-Visit Interview Mode Selection */}
              <div className="space-y-2">
                <p className="text-[11px] font-bold uppercase tracking-wide text-slate-600">
                  {pp.intakeChoiceLabel}
                </p>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                  <button
                    type="button"
                    onClick={() => setPreferKioskMachine(false)}
                    className={`text-left rounded-xl border p-3 transition-all flex items-start gap-2.5 ${
                      !preferKioskMachine
                        ? 'border-brand-600 bg-brand-50/70 ring-2 ring-brand-500/20'
                        : 'border-slate-200 bg-white hover:border-slate-300'
                    }`}
                  >
                    <Globe className={`w-4 h-4 shrink-0 mt-0.5 ${!preferKioskMachine ? 'text-brand-700' : 'text-slate-500'}`} />
                    <div>
                      <p className="text-xs font-bold text-slate-900">{pp.optOnlineTitle}</p>
                      <p className="text-[11px] text-slate-500">{pp.optOnlineDesc}</p>
                    </div>
                  </button>
                  <button
                    type="button"
                    onClick={() => setPreferKioskMachine(true)}
                    className={`text-left rounded-xl border p-3 transition-all flex items-start gap-2.5 ${
                      preferKioskMachine
                        ? 'border-brand-600 bg-brand-50/70 ring-2 ring-brand-500/20'
                        : 'border-slate-200 bg-white hover:border-slate-300'
                    }`}
                  >
                    <MonitorCheck className={`w-4 h-4 shrink-0 mt-0.5 ${preferKioskMachine ? 'text-brand-700' : 'text-slate-500'}`} />
                    <div>
                      <p className="text-xs font-bold text-slate-900">{pp.optKioskTitle}</p>
                      <p className="text-[11px] text-slate-500">{pp.optKioskDesc}</p>
                    </div>
                  </button>
                </div>
              </div>

              <button
                type="submit"
                disabled={!selectedSlotStart || bookingLoading}
                className="w-full sm:w-auto inline-flex items-center justify-center gap-2 rounded-xl bg-brand-700 hover:bg-brand-800 disabled:opacity-50 text-white font-bold text-xs px-5 py-2.5 transition-colors"
              >
                <CalendarPlus className="w-4 h-4" />
                <span>{bookingLoading ? 'Booking...' : pp.confirmBookBtn}</span>
              </button>
            </form>
          )}
        </div>

        {/* Right: My Appointments List */}
        <div className="lg:col-span-5 bg-white rounded-2xl border border-slate-200 p-6 shadow-2xs space-y-4">
          <div className="border-b border-slate-100 pb-3">
            <h2 className="text-lg font-extrabold text-slate-900">{pp.scheduledVisitsTitle}</h2>
            <p className="text-xs text-slate-500 mt-0.5">
              {pp.scheduledVisitsSubtitle}
            </p>
          </div>

          {apptLoading ? (
            <p className="text-xs text-slate-500 py-4">Loading appointments...</p>
          ) : appointments.length === 0 ? (
            <div className="rounded-xl bg-slate-50 border border-slate-200 p-6 text-center text-xs text-slate-500">
              {pp.noBookingsYet}
            </div>
          ) : (
            <div className="space-y-3">
              {appointments.map((appt) => {
                const isCancellable = appt.status === 'confirmed';
                return (
                  <div
                    key={appt.id}
                    className="rounded-xl border border-slate-200 p-4 space-y-2.5 bg-slate-50/40"
                  >
                    <div className="flex items-start justify-between gap-2">
                      <div>
                        <p className="text-xs font-extrabold text-slate-900">
                          {appt.doctor_name}
                        </p>
                        <p className="text-[11px] text-slate-500">
                          {appt.specialty_name || 'OPD'} • {appt.room_number || 'OPD Room'}
                        </p>
                      </div>
                      <span
                        className={`px-2 py-0.5 rounded-full text-[10px] font-bold uppercase ${
                          appt.status === 'cancelled'
                            ? 'bg-slate-100 text-slate-500 border border-slate-200'
                            : appt.status === 'completed'
                            ? 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                            : 'bg-brand-50 text-brand-800 border border-brand-200'
                        }`}
                      >
                        {appt.status}
                      </span>
                    </div>

                    <div className="flex flex-wrap items-center gap-2 text-[11px] text-slate-700 font-medium">
                      <span className="font-mono bg-white border border-slate-200 px-2 py-0.5 rounded-md">
                        {appt.appointment_ref}
                      </span>
                      {appt.token_number && (
                        <span className="font-mono bg-white border border-slate-200 px-2 py-0.5 rounded-md">
                          {appt.token_number}
                        </span>
                      )}
                      <span>
                        {appt.date} • {appt.start_time}–{appt.end_time}
                      </span>
                      <span className="capitalize px-1.5 py-0.5 rounded bg-slate-100 text-slate-600 text-[10px]">
                        {appt.booking_channel}
                      </span>
                    </div>

                    {appt.reason && (
                      <p className="text-[11px] text-slate-600 italic">“{appt.reason}”</p>
                    )}

                    <div className="flex flex-wrap items-center justify-between gap-2 pt-2 border-t border-slate-200/70">
                      <div className="flex flex-wrap items-center gap-2">
                        <span
                          className={`inline-flex items-center gap-1 text-[10px] font-semibold px-2 py-0.5 rounded-full border ${
                            appt.intake_status === 'summary_ready'
                              ? 'bg-emerald-50 text-emerald-800 border-emerald-200'
                              : 'bg-amber-50 text-amber-800 border-amber-200'
                          }`}
                        >
                          <Sparkles className="w-3 h-3" />
                          Intake: {appt.intake_status}
                        </span>
                        {appt.prescription_status === 'issued' && (
                          <span className="inline-flex items-center gap-1 text-[10px] font-semibold px-2 py-0.5 rounded-full bg-emerald-50 text-emerald-700 border border-emerald-200">
                            <FileText className="w-3 h-3" />
                            Rx Issued
                          </span>
                        )}
                      </div>

                      <div className="flex flex-wrap items-center gap-2">
                        {appt.prescription_status === 'issued' && appt.prescription_id && (
                          <Link
                            to={`/prescriptions/${appt.prescription_id}`}
                            className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-emerald-700 hover:bg-emerald-800 text-white text-[11px] font-bold"
                          >
                            <FileText className="w-3 h-3" />
                            <span>{pp.prescriptionBtn}</span>
                          </Link>
                        )}
                        {appt.status !== 'cancelled' && appt.intake_status === 'summary_ready' && appt.encounter_id && (
                          <Link
                            to={`/kiosk/summary/${appt.encounter_id}`}
                            onClick={() => setKioskToken(null)}
                            className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white text-[11px] font-bold"
                          >
                            <FileText className="w-3 h-3" />
                            <span>{pp.viewSummaryBtn}</span>
                          </Link>
                        )}
                        {(appt.status === 'confirmed' || appt.status === 'in_consultation') &&
                          appt.intake_status !== 'summary_ready' && (
                            <>
                              <button
                                type="button"
                                disabled={startingIntakeId === appt.id}
                                onClick={() => handleStartOnlineIntake(appt)}
                                className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-brand-700 hover:bg-brand-800 disabled:opacity-50 text-white text-[11px] font-bold"
                              >
                                <span>
                                  {startingIntakeId === appt.id
                                    ? 'Opening...'
                                    : appt.intake_status === 'in_progress'
                                    ? pp.resumeOnlineBtn
                                    : pp.startOnlineBtn}
                                </span>
                                <ArrowRight className="w-3 h-3" />
                              </button>
                              <button
                                type="button"
                                disabled={issuingCodeForId === appt.id}
                                onClick={() => handleGetKioskCode(appt.id)}
                                className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg border border-brand-300 bg-brand-50 hover:bg-brand-100 disabled:opacity-50 text-brand-800 text-[11px] font-bold"
                                title={
                                  appt.active_kiosk_code_hint
                                    ? `Active pass: ${appt.active_kiosk_code_hint}`
                                    : 'Generate single-use code for Hospital Digital Machine'
                                }
                              >
                                <Ticket className="w-3 h-3" />
                                <span>
                                  {issuingCodeForId === appt.id
                                    ? 'Issuing...'
                                    : appt.active_kiosk_code_hint
                                    ? pp.reissueKioskBtn
                                    : pp.takeOnKioskBtn}
                                </span>
                              </button>
                            </>
                          )}

                        {isCancellable && (
                          <div>
                            {cancelConfirmId === appt.id ? (
                              <div className="inline-flex items-center gap-1.5">
                                <button
                                  type="button"
                                  onClick={() => handleCancel(appt.id)}
                                  className="px-2.5 py-1 rounded-lg bg-emergency-600 hover:bg-emergency-700 text-white text-[11px] font-bold"
                                >
                                  Confirm Cancel
                                </button>
                                <button
                                  type="button"
                                  onClick={() => setCancelConfirmId(null)}
                                  className="px-2 py-1 rounded-lg border border-slate-300 bg-white text-[11px] font-semibold text-slate-700"
                                >
                                  Keep
                                </button>
                              </div>
                            ) : (
                              <button
                                type="button"
                                onClick={() => setCancelConfirmId(appt.id)}
                                className="inline-flex items-center gap-1 text-[11px] font-semibold text-emergency-700 hover:text-emergency-800"
                              >
                                <XCircle className="w-3.5 h-3.5" /> Cancel
                              </button>
                            )}
                          </div>
                        )}
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>
          )}

          {/* Issued Digital Prescriptions Shelf */}
          <div className="pt-4 border-t border-slate-200 space-y-3">
            <div className="flex items-center justify-between">
              <h3 className="text-sm font-extrabold text-slate-900">{pp.issuedRxTitle}</h3>
              <span className="text-[11px] text-slate-500">{myPrescriptions.length}</span>
            </div>
            {myPrescriptions.length === 0 ? (
              <p className="text-xs text-slate-500">
                {pp.noIssuedRx}
              </p>
            ) : (
              <div className="space-y-2">
                {myPrescriptions.map((rx) => (
                  <div
                    key={rx.id}
                    className="rounded-xl border border-emerald-200 bg-emerald-50/40 p-3 flex items-center justify-between gap-2"
                  >
                    <div>
                      <p className="font-mono text-xs font-black text-slate-900">{rx.prescription_number}</p>
                      <p className="text-[11px] text-slate-600">
                        {rx.doctor_name} • {rx.appointment_date} • {rx.items.length} med(s)
                      </p>
                    </div>
                    <div className="flex items-center gap-1.5">
                      <Link
                        to={`/prescriptions/${rx.id}`}
                        className="px-2.5 py-1 rounded-lg border border-slate-300 bg-white hover:bg-slate-50 text-[11px] font-bold text-slate-800"
                      >
                        View
                      </Link>
                      <button
                        type="button"
                        onClick={() => api.openPrescriptionPdf(rx.id, rx.prescription_number)}
                        className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-brand-700 hover:bg-brand-800 text-white text-[11px] font-bold"
                      >
                        <FileDown className="w-3.5 h-3.5" />
                        <span>PDF</span>
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
