import { CalendarCheck, CheckCircle2, Printer, RefreshCw, Search, UserPlus, XCircle } from "lucide-react";
import { QRCodeSVG } from "qrcode.react";
import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { useAppContext } from "../context/AppContext";
import { apiClient, extractApiErrorMessage } from "../services/api";
import type {
  ApiEnvelope,
  AppointmentRecord,
  Department,
  DoctorSummary,
  DuplicateCheckResult,
  Encounter,
  LanguageCode,
  Patient,
  VisitCodeDetails,
  WalkInOrCheckInOut,
} from "../types/api";

function toLocalDateTimeInput(offsetMinutes: number): string {
  const dt = new Date(Date.now() + offsetMinutes * 60_000);
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${dt.getFullYear()}-${pad(dt.getMonth() + 1)}-${pad(dt.getDate())}T${pad(dt.getHours())}:${pad(dt.getMinutes())}`;
}

export function ReceptionPage() {
  const { t, language } = useAppContext();
  const navigate = useNavigate();

  const [searchQuery, setSearchQuery] = useState("");
  const [patients, setPatients] = useState<Patient[]>([]);
  const [selectedPatient, setSelectedPatient] = useState<Patient | null>(null);
  const [showRegister, setShowRegister] = useState(false);

  // New patient registration state
  const [fullName, setFullName] = useState("");
  const [dob, setDob] = useState("");
  const [ageYears, setAgeYears] = useState("");
  const [sex, setSex] = useState<"male" | "female" | "other" | "unspecified">("unspecified");
  const [phone, setPhone] = useState("");
  const [prefLang, setPrefLang] = useState<LanguageCode>("en");
  const [dupResult, setDupResult] = useState<DuplicateCheckResult | null>(null);
  const [confirmDistinct, setConfirmDistinct] = useState(false);
  const [dupNotes, setDupNotes] = useState("");

  // Walk-in & token state
  const [departments, setDepartments] = useState<Department[]>([]);
  const [doctors, setDoctors] = useState<DoctorSummary[]>([]);
  const [selectedDeptId, setSelectedDeptId] = useState<number | "">("");
  const [selectedDoctorId, setSelectedDoctorId] = useState<number | "">("");
  const [encounterLang, setEncounterLang] = useState<LanguageCode>("en");
  const [latestWalkIn, setLatestWalkIn] = useState<WalkInOrCheckInOut | null>(null);
  const [encounters, setEncounters] = useState<Encounter[]>([]);

  // Appointment scheduling & management state
  const [visitMode, setVisitMode] = useState<"walk_in" | "appointment">("walk_in");
  const [appointments, setAppointments] = useState<AppointmentRecord[]>([]);
  const [apptStart, setApptStart] = useState(() => toLocalDateTimeInput(15));
  const [apptEnd, setApptEnd] = useState(() => toLocalDateTimeInput(30));
  const [apptReason, setApptReason] = useState("");

  const [busy, setBusy] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [infoMsg, setInfoMsg] = useState<string | null>(null);

  const loadPatients = async (q = "") => {
    try {
      const res = await apiClient.get<ApiEnvelope<Patient[]>>("/patients", {
        params: q.trim() ? { q: q.trim() } : undefined,
      });
      setPatients(res.data.data);
    } catch (err) {
      setErrorMsg(extractApiErrorMessage(err));
    }
  };

  const loadEncounters = async () => {
    try {
      const res = await apiClient.get<ApiEnvelope<Encounter[]>>("/encounters");
      setEncounters(res.data.data);
    } catch (err) {
      setErrorMsg(extractApiErrorMessage(err));
    }
  };

  const loadAppointments = async () => {
    try {
      const res = await apiClient.get<ApiEnvelope<AppointmentRecord[]>>("/appointments");
      setAppointments(res.data.data);
    } catch (err) {
      setErrorMsg(extractApiErrorMessage(err));
    }
  };

  useEffect(() => {
    async function init() {
      try {
        const [deptRes, docRes, patRes, encRes, apptRes] = await Promise.all([
          apiClient.get<ApiEnvelope<Department[]>>("/departments"),
          apiClient.get<ApiEnvelope<DoctorSummary[]>>("/doctors"),
          apiClient.get<ApiEnvelope<Patient[]>>("/patients"),
          apiClient.get<ApiEnvelope<Encounter[]>>("/encounters"),
          apiClient.get<ApiEnvelope<AppointmentRecord[]>>("/appointments").catch(() => null),
        ]);
        setDepartments(deptRes.data.data);
        if (deptRes.data.data.length > 0) {
          setSelectedDeptId(deptRes.data.data[0].id);
        }
        setDoctors(docRes.data.data);
        setPatients(patRes.data.data);
        setEncounters(encRes.data.data);
        if (apptRes) {
          setAppointments(apptRes.data.data);
        }
      } catch (err) {
        setErrorMsg(extractApiErrorMessage(err));
      }
    }
    void init();
  }, []);

  const handleDuplicateCheck = async () => {
    setErrorMsg(null);
    setInfoMsg(null);
    if (!fullName.trim()) {
      setErrorMsg("Enter patient full name before checking duplicates.");
      return;
    }
    setBusy(true);
    try {
      const res = await apiClient.post<ApiEnvelope<DuplicateCheckResult>>("/patients/duplicate-check", {
        full_name: fullName.trim(),
        date_of_birth: dob || null,
        age_years: ageYears ? Number(ageYears) : null,
        sex,
        phone: phone.trim() || null,
      });
      setDupResult(res.data.data);
      setConfirmDistinct(false);
    } catch (err) {
      setErrorMsg(extractApiErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const handleRegisterPatient = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMsg(null);
    setInfoMsg(null);
    setBusy(true);
    try {
      const res = await apiClient.post<ApiEnvelope<Patient>>("/patients", {
        full_name: fullName.trim(),
        date_of_birth: dob || null,
        age_years: ageYears ? Number(ageYears) : null,
        sex,
        phone: phone.trim() || null,
        preferred_language: prefLang,
        confirm_new_after_duplicate_review: confirmDistinct,
        duplicate_review_notes: dupNotes.trim() || null,
      });
      const created = res.data.data;
      setSelectedPatient(created);
      setEncounterLang(created.preferred_language);
      setShowRegister(false);
      setDupResult(null);
      setFullName("");
      setDob("");
      setAgeYears("");
      setPhone("");
      setDupNotes("");
      setConfirmDistinct(false);
      setInfoMsg(`Registered synthetic patient ${created.uhid}`);
      await loadPatients(searchQuery);
    } catch (err) {
      setErrorMsg(extractApiErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const handleCreateWalkIn = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedPatient || !selectedDeptId) return;
    setErrorMsg(null);
    setInfoMsg(null);
    setBusy(true);
    try {
      const res = await apiClient.post<ApiEnvelope<WalkInOrCheckInOut>>("/encounters/walk-in", {
        patient_id: selectedPatient.id,
        department_id: Number(selectedDeptId),
        doctor_id: selectedDoctorId ? Number(selectedDoctorId) : null,
        selected_language: encounterLang,
        issue_visit_code: true,
      });
      setLatestWalkIn(res.data.data);
      setInfoMsg(`OPD Token ${res.data.data.encounter.token_display} issued.`);
      await loadEncounters();
    } catch (err) {
      setErrorMsg(extractApiErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const handleReissueCode = async () => {
    if (!latestWalkIn) return;
    setErrorMsg(null);
    setBusy(true);
    try {
      const res = await apiClient.post<ApiEnvelope<VisitCodeDetails>>(
        `/encounters/${latestWalkIn.encounter.id}/visit-code`
      );
      setLatestWalkIn({
        encounter: latestWalkIn.encounter,
        visit_code_details: res.data.data,
      });
      setInfoMsg("New single-use visit code issued (previous code revoked).");
    } catch (err) {
      setErrorMsg(extractApiErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const handleRevokeCode = async () => {
    if (!latestWalkIn?.visit_code_details) return;
    setErrorMsg(null);
    setBusy(true);
    try {
      await apiClient.post(`/visit-codes/${latestWalkIn.visit_code_details.visit_code_id}/revoke`);
      setLatestWalkIn({
        encounter: latestWalkIn.encounter,
        visit_code_details: null,
      });
      setInfoMsg("Visit check-in code revoked.");
    } catch (err) {
      setErrorMsg(extractApiErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const handleBookAppointment = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedPatient || !selectedDeptId) return;
    setErrorMsg(null);
    setInfoMsg(null);
    setBusy(true);
    try {
      const res = await apiClient.post<ApiEnvelope<AppointmentRecord>>("/appointments", {
        patient_id: selectedPatient.id,
        department_id: Number(selectedDeptId),
        doctor_id: selectedDoctorId ? Number(selectedDoctorId) : null,
        start_at: new Date(apptStart).toISOString(),
        end_at: new Date(apptEnd).toISOString(),
        reason: apptReason.trim() || null,
      });
      setApptReason("");
      setInfoMsg(`Appointment ${res.data.data.appointment_code} booked.`);
      await loadAppointments();
    } catch (err) {
      setErrorMsg(extractApiErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const handleConfirmAppointment = async (apptId: number) => {
    setErrorMsg(null);
    setInfoMsg(null);
    setBusy(true);
    try {
      await apiClient.post(`/appointments/${apptId}/confirm`);
      setInfoMsg("Appointment confirmed.");
      await loadAppointments();
    } catch (err) {
      setErrorMsg(extractApiErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const handleCancelAppointment = async (apptId: number) => {
    setErrorMsg(null);
    setInfoMsg(null);
    setBusy(true);
    try {
      await apiClient.post(`/appointments/${apptId}/cancel`);
      setInfoMsg("Appointment cancelled.");
      await loadAppointments();
    } catch (err) {
      setErrorMsg(extractApiErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const handleCheckInAppointment = async (appt: AppointmentRecord) => {
    setErrorMsg(null);
    setInfoMsg(null);
    setBusy(true);
    try {
      const res = await apiClient.post<ApiEnvelope<WalkInOrCheckInOut>>(
        `/appointments/${appt.id}/check-in`,
        {
          selected_language: encounterLang,
          issue_visit_code: true,
        }
      );
      setLatestWalkIn(res.data.data);
      setInfoMsg(
        `Appointment ${appt.appointment_code} checked in — OPD Token ${res.data.data.encounter.token_display} issued.`
      );
      await Promise.all([loadAppointments(), loadEncounters()]);
    } catch (err) {
      setErrorMsg(extractApiErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const filteredDoctors = doctors.filter((d) => !selectedDeptId || d.department_id === Number(selectedDeptId));

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-navy-900">{t.reception.title}</h1>
        <p className="text-sm text-slate-600">{t.reception.subtitle}</p>
      </div>

      {errorMsg && (
        <div role="alert" className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800">
          {errorMsg}
        </div>
      )}
      {infoMsg && (
        <div role="status" className="rounded-lg border border-teal-200 bg-teal-50 px-4 py-3 text-sm text-teal-900">
          {infoMsg}
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Patient Search & Registration */}
        <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm space-y-4">
          <div className="flex items-center justify-between gap-2">
            <h2 className="text-base font-bold text-navy-900">{t.reception.searchTitle}</h2>
            <button
              type="button"
              onClick={() => setShowRegister((prev) => !prev)}
              className="inline-flex items-center gap-1.5 rounded-lg border border-teal-700 px-3 py-1.5 text-xs font-semibold text-teal-800 hover:bg-teal-50"
            >
              <UserPlus className="h-4 w-4" aria-hidden="true" />
              <span>{t.reception.newPatientToggle}</span>
            </button>
          </div>

          <div className="flex gap-2">
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder={t.reception.searchPlaceholder}
              className="flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
            <button
              type="button"
              onClick={() => void loadPatients(searchQuery)}
              className="inline-flex items-center gap-1.5 rounded-lg bg-navy-800 px-4 py-2 text-sm font-semibold text-white hover:bg-navy-900"
            >
              <Search className="h-4 w-4" aria-hidden="true" />
              <span>{t.reception.searchButton}</span>
            </button>
          </div>

          {showRegister && (
            <form onSubmit={handleRegisterPatient} className="rounded-lg border border-slate-200 bg-slate-50 p-4 space-y-3">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div className="sm:col-span-2">
                  <label className="block text-xs font-semibold text-slate-700">{t.reception.fullName}</label>
                  <input
                    required
                    type="text"
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700">{t.reception.dob}</label>
                  <input
                    type="date"
                    value={dob}
                    onChange={(e) => setDob(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700">{t.reception.age}</label>
                  <input
                    type="number"
                    min={0}
                    max={125}
                    value={ageYears}
                    onChange={(e) => setAgeYears(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700">{t.reception.sex}</label>
                  <select
                    value={sex}
                    onChange={(e) => setSex(e.target.value as typeof sex)}
                    className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
                  >
                    <option value="unspecified">Unspecified</option>
                    <option value="female">Female</option>
                    <option value="male">Male</option>
                    <option value="other">Other</option>
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700">{t.reception.phone}</label>
                  <input
                    type="tel"
                    value={phone}
                    onChange={(e) => setPhone(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700">{t.reception.preferredLanguage}</label>
                  <select
                    value={prefLang}
                    onChange={(e) => setPrefLang(e.target.value as LanguageCode)}
                    className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
                  >
                    <option value="en">English</option>
                    <option value="hi">Hindi (हिन्दी)</option>
                  </select>
                </div>
              </div>

              {dupResult && dupResult.candidates.length > 0 && (
                <div className="rounded-lg border border-amber-300 bg-amber-50 p-3 space-y-2 text-xs">
                  <div className="font-bold text-amber-900">{t.reception.duplicateAlertTitle}</div>
                  <p className="text-amber-800">{dupResult.guidance}</p>
                  <ul className="space-y-1.5">
                    {dupResult.candidates.map((c) => (
                      <li key={c.patient.id} className="flex items-center justify-between rounded bg-white p-2 border border-amber-200">
                        <div>
                          <span className="font-semibold">{c.patient.full_name}</span> ({c.patient.uhid}) —{" "}
                          <span className="uppercase font-semibold text-amber-800">{c.match_level}</span>
                        </div>
                        <button
                          type="button"
                          onClick={() => {
                            setSelectedPatient(c.patient);
                            setShowRegister(false);
                            setDupResult(null);
                          }}
                          className="rounded bg-navy-800 px-2 py-1 text-[11px] font-semibold text-white"
                        >
                          Use Existing
                        </button>
                      </li>
                    ))}
                  </ul>
                  {!dupResult.has_exact_uhid && (
                    <div className="pt-1 space-y-2">
                      <label className="flex items-center gap-2 font-medium text-slate-800">
                        <input
                          type="checkbox"
                          checked={confirmDistinct}
                          onChange={(e) => setConfirmDistinct(e.target.checked)}
                        />
                        <span>{t.reception.confirmDistinctLabel}</span>
                      </label>
                      {confirmDistinct && (
                        <input
                          type="text"
                          required
                          value={dupNotes}
                          onChange={(e) => setDupNotes(e.target.value)}
                          placeholder={t.reception.duplicateNotesPlaceholder}
                          className="w-full rounded border border-slate-300 bg-white px-2.5 py-1.5 text-xs"
                        />
                      )}
                    </div>
                  )}
                </div>
              )}

              <div className="flex flex-wrap gap-2">
                <button
                  type="button"
                  disabled={busy}
                  onClick={() => void handleDuplicateCheck()}
                  className="rounded-lg border border-navy-800 bg-white px-3 py-2 text-xs font-semibold text-navy-900 hover:bg-slate-100"
                >
                  {t.reception.checkDuplicates}
                </button>
                <button
                  type="submit"
                  disabled={busy}
                  className="rounded-lg bg-teal-700 px-4 py-2 text-xs font-semibold text-white hover:bg-teal-800"
                >
                  {t.reception.registerPatient}
                </button>
              </div>
            </form>
          )}

          <div className="divide-y divide-slate-200 max-h-72 overflow-y-auto rounded-lg border border-slate-200">
            {patients.map((p) => {
              const selected = selectedPatient?.id === p.id;
              return (
                <button
                  key={p.id}
                  type="button"
                  onClick={() => {
                    setSelectedPatient(p);
                    setEncounterLang(p.preferred_language);
                  }}
                  className={`w-full text-left px-3.5 py-2.5 text-sm flex items-center justify-between transition-colors ${
                    selected ? "bg-teal-50 border-l-4 border-l-teal-700" : "hover:bg-slate-50"
                  }`}
                >
                  <div>
                    <div className="font-semibold text-navy-900">{p.full_name}</div>
                    <div className="text-xs text-slate-500">
                      {p.uhid} • {p.age_years ?? "-"}y • {p.sex} • {p.phone ?? "No phone"}
                    </div>
                  </div>
                  <span className="rounded bg-slate-100 px-2 py-0.5 text-[11px] font-semibold uppercase text-slate-700">
                    {p.preferred_language}
                  </span>
                </button>
              );
            })}
            {patients.length === 0 && (
              <div className="p-4 text-center text-sm text-slate-500">No synthetic patients found.</div>
            )}
          </div>
        </section>

        {/* Walk-in, Appointment Booking & Printable Token Slip */}
        <section className="space-y-6">
          <form
            onSubmit={visitMode === "walk_in" ? handleCreateWalkIn : handleBookAppointment}
            className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm space-y-4"
          >
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-base font-bold text-navy-900">{t.reception.visitSetupTitle}</h2>
              <div className="inline-flex rounded-lg border border-slate-200 bg-slate-50 p-0.5 text-xs font-semibold">
                <button
                  type="button"
                  onClick={() => setVisitMode("walk_in")}
                  className={`rounded-md px-2.5 py-1.5 transition-colors ${
                    visitMode === "walk_in" ? "bg-teal-700 text-white" : "text-slate-700 hover:bg-white"
                  }`}
                >
                  {t.reception.walkInTab}
                </button>
                <button
                  type="button"
                  onClick={() => setVisitMode("appointment")}
                  className={`rounded-md px-2.5 py-1.5 transition-colors ${
                    visitMode === "appointment" ? "bg-navy-800 text-white" : "text-slate-700 hover:bg-white"
                  }`}
                >
                  {t.reception.appointmentTab}
                </button>
              </div>
            </div>

            <div className="rounded-lg bg-slate-50 border border-slate-200 px-3.5 py-2.5 text-sm">
              <span className="font-semibold text-slate-700">{t.reception.selectedPatient}: </span>
              {selectedPatient ? (
                <span className="font-bold text-navy-900">
                  {selectedPatient.full_name} ({selectedPatient.uhid})
                </span>
              ) : (
                <span className="text-slate-500">{t.reception.selectPatientPrompt}</span>
              )}
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-semibold text-slate-700">{t.reception.department}</label>
                <select
                  value={selectedDeptId}
                  onChange={(e) => {
                    setSelectedDeptId(e.target.value ? Number(e.target.value) : "");
                    setSelectedDoctorId("");
                  }}
                  className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                >
                  {departments.map((d) => (
                    <option key={d.id} value={d.id}>
                      {language === "hi" ? d.name_hi : d.name}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700">{t.reception.doctorOptional}</label>
                <select
                  value={selectedDoctorId}
                  onChange={(e) => setSelectedDoctorId(e.target.value ? Number(e.target.value) : "")}
                  className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                >
                  <option value="">{t.reception.anyDoctor}</option>
                  {filteredDoctors.map((doc) => (
                    <option key={doc.id} value={doc.id}>
                      {doc.full_name} ({doc.consultation_room || "OPD"})
                    </option>
                  ))}
                </select>
              </div>

              {visitMode === "walk_in" ? (
                <div>
                  <label className="block text-xs font-semibold text-slate-700">{t.reception.preferredLanguage}</label>
                  <select
                    value={encounterLang}
                    onChange={(e) => setEncounterLang(e.target.value as LanguageCode)}
                    className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                  >
                    <option value="en">English</option>
                    <option value="hi">Hindi (हिन्दी)</option>
                  </select>
                </div>
              ) : (
                <>
                  <div>
                    <label className="block text-xs font-semibold text-slate-700">
                      {t.reception.appointmentStart}
                    </label>
                    <input
                      required
                      type="datetime-local"
                      value={apptStart}
                      onChange={(e) => setApptStart(e.target.value)}
                      className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-slate-700">
                      {t.reception.appointmentEnd}
                    </label>
                    <input
                      required
                      type="datetime-local"
                      value={apptEnd}
                      onChange={(e) => setApptEnd(e.target.value)}
                      className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                    />
                  </div>
                  <div className="sm:col-span-2">
                    <label className="block text-xs font-semibold text-slate-700">
                      {t.reception.appointmentReason}
                    </label>
                    <input
                      type="text"
                      value={apptReason}
                      onChange={(e) => setApptReason(e.target.value)}
                      placeholder="Follow-up consultation, fever evaluation, etc."
                      className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                    />
                  </div>
                </>
              )}
            </div>

            <button
              type="submit"
              disabled={busy || !selectedPatient || !selectedDeptId}
              className={`w-full min-h-[44px] rounded-lg px-4 py-2.5 text-sm font-semibold text-white disabled:opacity-50 ${
                visitMode === "walk_in" ? "bg-teal-700 hover:bg-teal-800" : "bg-navy-800 hover:bg-navy-900"
              }`}
            >
              {visitMode === "walk_in" ? t.reception.createWalkIn : t.reception.bookAppointmentButton}
            </button>
          </form>

          {latestWalkIn && (
            <div className="rounded-xl border-2 border-teal-700 bg-white p-5 shadow-sm space-y-4">
              <div className="flex items-center justify-between">
                <h2 className="text-base font-bold text-navy-900">{t.reception.tokenSlipTitle}</h2>
                <button
                  type="button"
                  onClick={() => window.print()}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                >
                  <Printer className="h-4 w-4" aria-hidden="true" />
                  <span>{t.reception.printSlip}</span>
                </button>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 items-center">
                <div className="sm:col-span-2 space-y-1.5 text-sm">
                  <div className="text-3xl font-extrabold text-teal-800">
                    {latestWalkIn.encounter.token_display}
                  </div>
                  <div className="font-semibold text-navy-900">
                    {latestWalkIn.encounter.department_name} ({latestWalkIn.encounter.room_number || "OPD"})
                  </div>
                  <div className="text-xs text-slate-600">
                    {latestWalkIn.encounter.patient_name} • {latestWalkIn.encounter.patient_uhid}
                  </div>
                  {latestWalkIn.visit_code_details ? (
                    <div className="pt-2">
                      <div className="text-xs font-semibold uppercase text-slate-500">
                        {t.reception.visitCode}
                      </div>
                      <div className="text-2xl font-mono font-bold tracking-wider text-navy-900">
                        {latestWalkIn.visit_code_details.visit_code}
                      </div>
                      <div className="text-xs text-slate-500">
                        {t.reception.expiresAt}:{" "}
                        {new Date(latestWalkIn.visit_code_details.expires_at).toLocaleTimeString()}
                      </div>
                    </div>
                  ) : (
                    <div className="text-xs font-semibold text-amber-700">Visit code revoked or unissued.</div>
                  )}
                </div>

                {latestWalkIn.visit_code_details && (
                  <div className="flex justify-center rounded-lg border border-slate-200 p-3 bg-white">
                    <QRCodeSVG value={latestWalkIn.visit_code_details.qr_token} size={116} />
                  </div>
                )}
              </div>

              <div className="flex flex-wrap gap-2 pt-2 border-t border-slate-200">
                <button
                  type="button"
                  onClick={() => void handleReissueCode()}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-navy-800 px-3 py-1.5 text-xs font-semibold text-navy-900 hover:bg-slate-50"
                >
                  <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
                  <span>{t.reception.reissueCode}</span>
                </button>
                {latestWalkIn.visit_code_details && (
                  <>
                    <button
                      type="button"
                      onClick={() => void handleRevokeCode()}
                      className="inline-flex items-center gap-1.5 rounded-lg border border-red-300 px-3 py-1.5 text-xs font-semibold text-red-700 hover:bg-red-50"
                    >
                      <XCircle className="h-3.5 w-3.5" aria-hidden="true" />
                      <span>{t.reception.revokeCode}</span>
                    </button>
                    <button
                      type="button"
                      onClick={() =>
                        navigate(`/checkin?code=${encodeURIComponent(latestWalkIn.visit_code_details!.visit_code)}`)
                      }
                      className="inline-flex items-center gap-1.5 rounded-lg bg-teal-700 px-3 py-1.5 text-xs font-semibold text-white hover:bg-teal-800"
                    >
                      {t.reception.openInKiosk}
                    </button>
                  </>
                )}
              </div>
            </div>
          )}
        </section>
      </div>

      {/* Scheduled OPD Appointments */}
      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm space-y-3">
        <div className="flex items-center justify-between gap-2">
          <h2 className="text-base font-bold text-navy-900 flex items-center gap-2">
            <CalendarCheck className="h-4 w-4 text-teal-700" aria-hidden="true" />
            <span>{t.reception.appointmentsTitle}</span>
          </h2>
          <button
            type="button"
            onClick={() => void loadAppointments()}
            className="inline-flex items-center gap-1 rounded-lg border border-slate-300 px-2.5 py-1 text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
            <span>Refresh</span>
          </button>
        </div>
        {appointments.length === 0 ? (
          <p className="text-sm text-slate-500">{t.reception.noAppointments}</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full text-sm">
              <thead className="bg-slate-50 text-left text-xs font-semibold uppercase text-slate-600">
                <tr>
                  <th className="px-3 py-2">Code</th>
                  <th className="px-3 py-2">Patient</th>
                  <th className="px-3 py-2">Department / Doctor</th>
                  <th className="px-3 py-2">Slot</th>
                  <th className="px-3 py-2">Status</th>
                  <th className="px-3 py-2">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200">
                {appointments.map((appt) => (
                  <tr key={appt.id}>
                    <td className="px-3 py-2 font-mono text-xs font-semibold text-navy-900">
                      {appt.appointment_code}
                    </td>
                    <td className="px-3 py-2">
                      {appt.patient_name || "Synthetic Patient"}{" "}
                      <span className="text-xs text-slate-500">({appt.patient_uhid})</span>
                    </td>
                    <td className="px-3 py-2 text-xs">
                      <div className="font-semibold text-slate-800">{appt.department_name}</div>
                      <div className="text-slate-500">{appt.doctor_name || t.reception.anyDoctor}</div>
                    </td>
                    <td className="px-3 py-2 text-xs text-slate-600 whitespace-nowrap">
                      {new Date(appt.start_at).toLocaleString()}
                    </td>
                    <td className="px-3 py-2">
                      <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-semibold text-navy-900">
                        {appt.status}
                      </span>
                    </td>
                    <td className="px-3 py-2">
                      <div className="flex flex-wrap gap-1.5">
                        {appt.status === "scheduled" && (
                          <button
                            type="button"
                            disabled={busy}
                            onClick={() => void handleConfirmAppointment(appt.id)}
                            className="inline-flex items-center gap-1 rounded border border-teal-700 px-2 py-1 text-xs font-semibold text-teal-800 hover:bg-teal-50 disabled:opacity-50"
                          >
                            <CheckCircle2 className="h-3 w-3" aria-hidden="true" />
                            <span>{t.reception.confirmAppointment}</span>
                          </button>
                        )}
                        {(appt.status === "scheduled" || appt.status === "confirmed") && (
                          <>
                            <button
                              type="button"
                              disabled={busy}
                              onClick={() => void handleCheckInAppointment(appt)}
                              className="inline-flex items-center gap-1 rounded bg-teal-700 px-2.5 py-1 text-xs font-semibold text-white hover:bg-teal-800 disabled:opacity-50"
                            >
                              {t.reception.checkInAppointment}
                            </button>
                            <button
                              type="button"
                              disabled={busy}
                              onClick={() => void handleCancelAppointment(appt.id)}
                              className="inline-flex items-center gap-1 rounded border border-red-300 px-2 py-1 text-xs font-semibold text-red-700 hover:bg-red-50 disabled:opacity-50"
                            >
                              {t.reception.cancelAppointment}
                            </button>
                          </>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {/* Recent Encounters Table */}
      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <h2 className="text-base font-bold text-navy-900 mb-3">{t.reception.recentEncountersTitle}</h2>
        <div className="overflow-x-auto">
          <table className="min-w-full text-sm">
            <thead className="bg-slate-50 text-left text-xs font-semibold uppercase text-slate-600">
              <tr>
                <th className="px-3 py-2">Token</th>
                <th className="px-3 py-2">Patient</th>
                <th className="px-3 py-2">Department</th>
                <th className="px-3 py-2">Lang</th>
                <th className="px-3 py-2">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200">
              {encounters.slice(0, 10).map((enc) => (
                <tr key={enc.id}>
                  <td className="px-3 py-2 font-bold text-teal-800">{enc.token_display}</td>
                  <td className="px-3 py-2">
                    {enc.patient_name} <span className="text-xs text-slate-500">({enc.patient_uhid})</span>
                  </td>
                  <td className="px-3 py-2">{language === "hi" ? enc.department_name_hi : enc.department_name}</td>
                  <td className="px-3 py-2 uppercase text-xs font-semibold">{enc.selected_language}</td>
                  <td className="px-3 py-2">
                    <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-semibold text-navy-900">
                      {enc.status}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
