import {
  AlertTriangle,
  ArrowRightLeft,
  CheckCircle2,
  FileCheck2,
  FileDown,
  GitCompare,
  Pill,
  Plus,
  Printer,
  Sparkles,
  UserX,
  Volume2,
} from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { DocumentManagerPanel } from "../components/DocumentManagerPanel";
import { useAppContext } from "../context/AppContext";
import { apiClient, extractApiErrorMessage } from "../services/api";
import type {
  AllergyCheckResult,
  ApiEnvelope,
  ClinicalNote,
  Department,
  DoctorEncounterDetail,
  DoctorQueueItem,
  EncounterAIDraft,
  MedicationItem,
} from "../types/api";

type DoctorTab = "summary" | "intake" | "documents" | "followup" | "notes" | "prescription";

export function DoctorDashboardPage() {
  const { t, language } = useAppContext();

  const [queue, setQueue] = useState<DoctorQueueItem[]>([]);
  const [departments, setDepartments] = useState<Department[]>([]);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [detail, setDetail] = useState<DoctorEncounterDetail | null>(null);
  const [activeTab, setActiveTab] = useState<DoctorTab>("summary");

  // Transfer state
  const [transferDeptId, setTransferDeptId] = useState<number | "">("");
  const [transferReason, setTransferReason] = useState("");

  // AI Draft editing state
  const [draftHpi, setDraftHpi] = useState("");
  const [draftMedHist, setDraftMedHist] = useState("");

  // Clinical note state
  const [activeNoteId, setActiveNoteId] = useState<number | null>(null);
  const [noteChiefComplaint, setNoteChiefComplaint] = useState("");
  const [noteHpi, setNoteHpi] = useState("");
  const [noteExam, setNoteExam] = useState("");
  const [noteImpression, setNoteImpression] = useState("");
  const [notePlan, setNotePlan] = useState("");
  const [noteFollowUpDate, setNoteFollowUpDate] = useState("");
  const [amendReason, setAmendReason] = useState("");

  // Prescription & allergy check state
  const [medications, setMedications] = useState<MedicationItem[]>([
    { medicine_name: "Paracetamol 500mg", dosage: "1 tablet", frequency: "SOS", duration: "3 days", instructions: "After meals" },
  ]);
  const [rxImpression, setRxImpression] = useState("");
  const [rxAdvice, setRxAdvice] = useState("");
  const [rxFollowUpDate, setRxFollowUpDate] = useState("");
  const [allergyCheck, setAllergyCheck] = useState<AllergyCheckResult | null>(null);
  const [allergyOverrideReason, setAllergyOverrideReason] = useState("");
  const [ackUnmapped, setAckUnmapped] = useState(false);

  const [busy, setBusy] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [infoMsg, setInfoMsg] = useState<string | null>(null);

  const loadQueue = useCallback(async () => {
    try {
      const [qRes, dRes] = await Promise.all([
        apiClient.get<ApiEnvelope<DoctorQueueItem[]>>("/doctor/queue"),
        apiClient.get<ApiEnvelope<Department[]>>("/departments"),
      ]);
      setQueue(qRes.data.data);
      setDepartments(dRes.data.data);
    } catch (err) {
      setErrorMsg(extractApiErrorMessage(err));
    }
  }, []);

  const loadEncounterDetail = useCallback(async (encounterId: number) => {
    try {
      const res = await apiClient.get<ApiEnvelope<DoctorEncounterDetail>>(
        `/doctor/encounters/${encounterId}`
      );
      const d = res.data.data;
      setDetail(d);

      const latestDraft = d.ai_drafts[0];
      if (latestDraft) {
        setDraftHpi(latestDraft.draft_content_json.history_of_present_illness?.text || "");
        setDraftMedHist(latestDraft.draft_content_json.relevant_medical_history?.text || "");
      } else {
        setDraftHpi("");
        setDraftMedHist("");
      }

      const latestNote = d.clinical_notes[0];
      if (latestNote) {
        setActiveNoteId(latestNote.id);
        setNoteChiefComplaint(latestNote.chief_complaint || "");
        setNoteHpi(latestNote.history_of_present_illness || "");
        setNoteExam(latestNote.examination_notes || "");
        setNoteImpression(latestNote.clinical_impression || "");
        setNotePlan(latestNote.advice_and_plan || "");
        setNoteFollowUpDate(latestNote.follow_up_date || "");
      } else {
        setActiveNoteId(null);
        setNoteChiefComplaint(latestDraft?.draft_content_json.chief_complaint?.text || "");
        setNoteHpi(latestDraft?.draft_content_json.history_of_present_illness?.text || "");
        setNoteExam("");
        setNoteImpression("");
        setNotePlan("");
        setNoteFollowUpDate("");
      }
    } catch (err) {
      setErrorMsg(extractApiErrorMessage(err));
    }
  }, []);

  useEffect(() => {
    void loadQueue();
  }, [loadQueue]);

  useEffect(() => {
    if (selectedId !== null) {
      void loadEncounterDetail(selectedId);
      setAllergyCheck(null);
      setAllergyOverrideReason("");
      setAckUnmapped(false);
    }
  }, [selectedId, loadEncounterDetail]);

  const handleCallNext = async () => {
    setErrorMsg(null);
    setInfoMsg(null);
    setBusy(true);
    try {
      const res = await apiClient.post<ApiEnvelope<{ id: number; token_display: string }>>("/doctor/queue/call-next");
      const called = res.data.data;
      setSelectedId(called.id);
      setInfoMsg(`Called token ${called.token_display}`);
      await loadQueue();
    } catch (err) {
      setErrorMsg(extractApiErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const handleQueueAction = async (action: "call" | "recall" | "no-show") => {
    if (!detail) return;
    setErrorMsg(null);
    setBusy(true);
    try {
      await apiClient.post(`/doctor/encounters/${detail.encounter_id}/${action}`);
      setInfoMsg(`Action '${action}' recorded for ${detail.token_display}.`);
      await Promise.all([loadQueue(), loadEncounterDetail(detail.encounter_id)]);
    } catch (err) {
      setErrorMsg(extractApiErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const handleTransfer = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!detail || !transferDeptId || !transferReason.trim()) return;
    setErrorMsg(null);
    setBusy(true);
    try {
      await apiClient.post(`/doctor/encounters/${detail.encounter_id}/transfer`, {
        target_department_id: Number(transferDeptId),
        reason: transferReason.trim(),
      });
      setTransferReason("");
      setTransferDeptId("");
      setInfoMsg("Encounter transferred while preserving full history.");
      await Promise.all([loadQueue(), loadEncounterDetail(detail.encounter_id)]);
    } catch (err) {
      setErrorMsg(extractApiErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const handleGenerateDraft = async (forceDeterministicDemo: boolean) => {
    if (!detail) return;
    setErrorMsg(null);
    setBusy(true);
    try {
      const res = await apiClient.post<ApiEnvelope<EncounterAIDraft>>(
        `/doctor/encounters/${detail.encounter_id}/ai-draft`,
        { force_deterministic_demo: forceDeterministicDemo }
      );
      setInfoMsg(res.data.data.draft_content_json.generation_label);
      await loadEncounterDetail(detail.encounter_id);
    } catch (err) {
      setErrorMsg(extractApiErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const handleSaveDraftEdits = async (draft: EncounterAIDraft) => {
    setErrorMsg(null);
    setBusy(true);
    try {
      await apiClient.patch(`/doctor/ai-drafts/${draft.id}`, {
        history_of_present_illness: draftHpi,
        relevant_medical_history: draftMedHist,
        review_status: "pending_review",
      });
      setInfoMsg("Summary draft edits saved (source intake records remain unchanged).");
      if (detail) await loadEncounterDetail(detail.encounter_id);
    } catch (err) {
      setErrorMsg(extractApiErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const handleSaveNote = async () => {
    if (!detail) return;
    setErrorMsg(null);
    setBusy(true);
    try {
      const payload = {
        source_ai_draft_id: detail.ai_drafts[0]?.id ?? null,
        chief_complaint: noteChiefComplaint || null,
        history_of_present_illness: noteHpi || null,
        examination_notes: noteExam || null,
        clinical_impression: noteImpression || null,
        advice_and_plan: notePlan || null,
        follow_up_date: noteFollowUpDate || null,
        status: "pending_review",
      };
      if (activeNoteId && !detail.clinical_notes.find((n) => n.id === activeNoteId)?.is_signed) {
        await apiClient.put(`/doctor/encounters/${detail.encounter_id}/notes/${activeNoteId}`, payload);
      } else {
        await apiClient.post(`/doctor/encounters/${detail.encounter_id}/notes`, payload);
      }
      setInfoMsg("Clinical note draft saved.");
      await loadEncounterDetail(detail.encounter_id);
    } catch (err) {
      setErrorMsg(extractApiErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const handleSignNote = async (note: ClinicalNote) => {
    if (!detail) return;
    setErrorMsg(null);
    setBusy(true);
    try {
      await apiClient.post(`/doctor/encounters/${detail.encounter_id}/notes/${note.id}/sign`);
      setInfoMsg("Clinical note signed and finalized.");
      await Promise.all([loadQueue(), loadEncounterDetail(detail.encounter_id)]);
    } catch (err) {
      setErrorMsg(extractApiErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const handleAmendNote = async (note: ClinicalNote) => {
    if (!detail) return;
    setErrorMsg(null);
    setBusy(true);
    try {
      await apiClient.post(`/doctor/encounters/${detail.encounter_id}/notes/${note.id}/amend`, {
        chief_complaint: noteChiefComplaint || null,
        history_of_present_illness: noteHpi || null,
        examination_notes: noteExam || null,
        clinical_impression: noteImpression || null,
        advice_and_plan: notePlan || null,
        follow_up_date: noteFollowUpDate || null,
        amendment_reason: amendReason,
      });
      setAmendReason("");
      setInfoMsg("Traceable clinical note amendment recorded.");
      await loadEncounterDetail(detail.encounter_id);
    } catch (err) {
      setErrorMsg(extractApiErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const handleAllergyCheck = async () => {
    if (!detail) return;
    setErrorMsg(null);
    setBusy(true);
    try {
      const res = await apiClient.post<ApiEnvelope<AllergyCheckResult>>(
        `/doctor/encounters/${detail.encounter_id}/prescriptions/allergy-check`,
        { medications }
      );
      setAllergyCheck(res.data.data);
    } catch (err) {
      setErrorMsg(extractApiErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const handleCreateAndSignPrescription = async (signNow: boolean) => {
    if (!detail) return;
    setErrorMsg(null);
    setBusy(true);
    try {
      const createRes = await apiClient.post<ApiEnvelope<{ id: number }>>(
        `/doctor/encounters/${detail.encounter_id}/prescriptions`,
        {
          clinical_impression: rxImpression || noteImpression || null,
          follow_up_date: rxFollowUpDate || noteFollowUpDate || null,
          general_advice: rxAdvice || notePlan || null,
          medications,
        }
      );
      const rxId = createRes.data.data.id;
      if (signNow) {
        await apiClient.post(`/doctor/prescriptions/${rxId}/sign`, {
          allergy_override_reason: allergyOverrideReason.trim() || null,
          acknowledge_unmapped_review: ackUnmapped,
        });
        setInfoMsg("Prescription signed.");
      } else {
        setInfoMsg("Prescription draft saved.");
      }
      await Promise.all([loadQueue(), loadEncounterDetail(detail.encounter_id)]);
    } catch (err) {
      setErrorMsg(extractApiErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const handleExportPdf = async () => {
    if (!detail) return;
    setErrorMsg(null);
    setBusy(true);
    try {
      const res = await apiClient.get<Blob>(`/doctor/encounters/${detail.encounter_id}/export-pdf`, {
        responseType: "blob",
      });
      const blobUrl = URL.createObjectURL(res.data);
      const anchor = document.createElement("a");
      anchor.href = blobUrl;
      anchor.download = `medicase_${detail.encounter_code}.pdf`;
      document.body.appendChild(anchor);
      anchor.click();
      anchor.remove();
      URL.revokeObjectURL(blobUrl);
      setInfoMsg("Encounter summary PDF downloaded.");
    } catch (err) {
      setErrorMsg(extractApiErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const latestDraft = detail?.ai_drafts[0] ?? null;
  const latestNote = detail?.clinical_notes[0] ?? null;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-navy-900">{t.doctor.title}</h1>
          <p className="text-sm text-slate-600">{t.doctor.subtitle}</p>
        </div>
        <button
          type="button"
          disabled={busy}
          onClick={() => void handleCallNext()}
          className="inline-flex items-center gap-2 min-h-[44px] rounded-lg bg-teal-700 px-4 py-2 text-sm font-semibold text-white hover:bg-teal-800 disabled:opacity-50"
        >
          <Volume2 className="h-4 w-4" aria-hidden="true" />
          <span>{t.doctor.callNext}</span>
        </button>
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

      <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
        {/* Queue Column */}
        <section className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-bold text-navy-900">{t.doctor.queueTitle}</h2>
            <button
              type="button"
              onClick={() => void loadQueue()}
              className="rounded border border-slate-300 px-2.5 py-1 text-xs font-semibold text-slate-700"
            >
              Refresh
            </button>
          </div>
          <div className="divide-y divide-slate-200 max-h-[650px] overflow-y-auto rounded-lg border border-slate-200">
            {queue.map((item) => {
              const active = selectedId === item.encounter_id;
              return (
                <button
                  key={item.encounter_id}
                  type="button"
                  onClick={() => setSelectedId(item.encounter_id)}
                  className={`w-full text-left p-3 space-y-1 transition-colors ${
                    active ? "bg-teal-50 border-l-4 border-l-teal-700" : "hover:bg-slate-50"
                  }`}
                >
                  <div className="flex items-center justify-between gap-1">
                    <span className="font-extrabold text-teal-800">{item.token_display}</span>
                    {item.is_escalated && (
                      <span className="rounded bg-red-700 px-1.5 py-0.5 text-[10px] font-bold text-white">
                        ESCALATED
                      </span>
                    )}
                  </div>
                  <div className="text-sm font-semibold text-navy-900">{item.patient_name}</div>
                  <div className="text-xs text-slate-500">
                    {language === "hi" ? item.department_name_hi : item.department_name}
                  </div>
                  <div className="text-[11px] font-semibold text-slate-600">{item.status}</div>
                </button>
              );
            })}
            {queue.length === 0 && (
              <div className="p-6 text-center text-sm text-slate-500">No waiting patients in queue.</div>
            )}
          </div>
        </section>

        {/* Main Consultation Area */}
        <section className="lg:col-span-3 space-y-5">
          {!detail ? (
            <div className="rounded-xl border border-slate-200 bg-white p-10 text-center text-slate-500">
              Select an encounter from the queue or click &ldquo;{t.doctor.callNext}&rdquo; to begin review.
            </div>
          ) : (
            <>
              {/* Patient Header + Queue Actions */}
              <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm space-y-4">
                <div className="flex flex-wrap items-start justify-between gap-4">
                  <div>
                    <div className="text-xs font-semibold text-slate-500">
                      {detail.encounter_code} • {detail.patient.uhid} • Synthetic Record
                    </div>
                    <h2 className="text-xl font-bold text-navy-900">
                      {detail.token_display} — {detail.patient.full_name}
                    </h2>
                    <div className="text-xs text-slate-600 mt-0.5">
                      {detail.patient.age_years ?? "-"}y • {detail.patient.sex} • {detail.department_name} • Status:{" "}
                      <span className="font-bold text-navy-900">{detail.status}</span>
                    </div>
                    <div className="mt-2 flex flex-wrap gap-1.5">
                      {detail.allergies.length === 0 ? (
                        <span className="rounded bg-slate-100 px-2 py-0.5 text-xs text-slate-700">
                          No recorded allergies
                        </span>
                      ) : (
                        detail.allergies.map((al) => (
                          <span
                            key={al.id}
                            className="rounded border border-red-300 bg-red-50 px-2 py-0.5 text-xs font-bold text-red-900"
                          >
                            Allergy: {al.allergen_name} ({al.source})
                          </span>
                        ))
                      )}
                    </div>
                  </div>

                  <div className="flex flex-wrap gap-2">
                    <button
                      type="button"
                      disabled={busy}
                      onClick={() => void handleExportPdf()}
                      className="inline-flex items-center gap-1 rounded-lg bg-teal-700 px-3 py-1.5 text-xs font-semibold text-white hover:bg-teal-800"
                    >
                      <FileDown className="h-3.5 w-3.5" aria-hidden="true" />
                      <span>Export PDF</span>
                    </button>
                    <button
                      type="button"
                      onClick={() => window.print()}
                      className="inline-flex items-center gap-1 rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                    >
                      <Printer className="h-3.5 w-3.5" aria-hidden="true" />
                      <span>Print</span>
                    </button>
                    <button
                      type="button"
                      disabled={busy}
                      onClick={() => void handleQueueAction("recall")}
                      className="rounded-lg border border-navy-800 px-3 py-1.5 text-xs font-semibold text-navy-900 hover:bg-slate-50"
                    >
                      {t.doctor.recall}
                    </button>
                    <button
                      type="button"
                      disabled={busy}
                      onClick={() => void handleQueueAction("no-show")}
                      className="inline-flex items-center gap-1 rounded-lg border border-red-300 px-3 py-1.5 text-xs font-semibold text-red-700 hover:bg-red-50"
                    >
                      <UserX className="h-3.5 w-3.5" aria-hidden="true" />
                      <span>{t.doctor.noShow}</span>
                    </button>
                  </div>
                </div>

                <form onSubmit={handleTransfer} className="flex flex-wrap items-center gap-2 pt-3 border-t border-slate-100 text-xs">
                  <ArrowRightLeft className="h-4 w-4 text-teal-700" aria-hidden="true" />
                  <select
                    value={transferDeptId}
                    onChange={(e) => setTransferDeptId(e.target.value ? Number(e.target.value) : "")}
                    className="rounded border border-slate-300 px-2.5 py-1.5"
                    aria-label="Target transfer department"
                  >
                    <option value="">Select department for transfer...</option>
                    {departments
                      .filter((d) => d.id !== detail.department_id)
                      .map((d) => (
                        <option key={d.id} value={d.id}>
                          {d.name}
                        </option>
                      ))}
                  </select>
                  <input
                    type="text"
                    value={transferReason}
                    onChange={(e) => setTransferReason(e.target.value)}
                    placeholder="Transfer reason..."
                    className="flex-1 min-w-[180px] rounded border border-slate-300 px-2.5 py-1.5"
                  />
                  <button
                    type="submit"
                    disabled={busy || !transferDeptId || !transferReason.trim()}
                    className="rounded bg-navy-800 px-3 py-1.5 font-semibold text-white disabled:opacity-50"
                  >
                    {t.doctor.transfer}
                  </button>
                </form>
              </div>

              {/* Tab Navigation */}
              <div className="flex flex-wrap gap-2 border-b border-slate-200 pb-2" role="tablist">
                {[
                  { id: "summary", label: "AI / Demo Draft" },
                  { id: "intake", label: "Intake & Vitals" },
                  { id: "documents", label: `Documents (${detail.documents.length})` },
                  { id: "followup", label: "Follow-Up Comparison" },
                  { id: "notes", label: "Clinical Note & Sign-Off" },
                  { id: "prescription", label: "Prescription & Allergies" },
                ].map((tab) => (
                  <button
                    key={tab.id}
                    type="button"
                    role="tab"
                    aria-selected={activeTab === tab.id}
                    onClick={() => setActiveTab(tab.id as DoctorTab)}
                    className={`rounded-lg px-3.5 py-2 text-xs font-semibold transition-colors ${
                      activeTab === tab.id
                        ? "bg-navy-800 text-white"
                        : "bg-white border border-slate-200 text-slate-700 hover:bg-slate-50"
                    }`}
                  >
                    {tab.label}
                  </button>
                ))}
              </div>

              {/* Tab 1: AI / Deterministic Demo Summary Draft */}
              {activeTab === "summary" && (
                <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm space-y-4">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <Sparkles className="h-5 w-5 text-teal-700" aria-hidden="true" />
                      <h3 className="text-base font-bold text-navy-900">Structured Clinical History Draft</h3>
                    </div>
                    <div className="flex flex-wrap gap-2">
                      <button
                        type="button"
                        disabled={busy}
                        onClick={() => void handleGenerateDraft(false)}
                        className="rounded-lg bg-teal-700 px-3.5 py-2 text-xs font-semibold text-white hover:bg-teal-800"
                      >
                        {t.doctor.generateDraft}
                      </button>
                      <button
                        type="button"
                        disabled={busy}
                        onClick={() => void handleGenerateDraft(true)}
                        className="rounded-lg border border-slate-300 px-3.5 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                      >
                        {t.doctor.generateDemoDraft}
                      </button>
                    </div>
                  </div>

                  {!latestDraft ? (
                    <p className="text-sm text-slate-500">
                      No summary draft generated yet. Click &ldquo;{t.doctor.generateDraft}&rdquo; to organize patient history and OCR findings.
                    </p>
                  ) : (
                    <div className="space-y-4">
                      <div
                        className={`rounded-lg border px-4 py-2.5 text-xs font-bold flex flex-wrap items-center justify-between gap-2 ${
                          latestDraft.generation_mode === "gemini_ai"
                            ? "border-teal-300 bg-teal-50 text-teal-900"
                            : "border-amber-300 bg-amber-50 text-amber-950"
                        }`}
                      >
                        <span>{latestDraft.draft_content_json.generation_label}</span>
                        <span>
                          Model: {latestDraft.model_id} • v{latestDraft.version} • Status: {latestDraft.review_status}
                        </span>
                      </div>

                      {latestDraft.draft_content_json.conflicting_information.length > 0 && (
                        <div className="rounded-lg border border-red-200 bg-red-50 p-3 text-xs text-red-900 space-y-1">
                          <div className="font-bold">Conflicting Information Detected:</div>
                          <ul className="list-disc pl-4">
                            {latestDraft.draft_content_json.conflicting_information.map((c) => (
                              <li key={c}>{c}</li>
                            ))}
                          </ul>
                        </div>
                      )}

                      <div className="space-y-3 text-sm">
                        <div>
                          <label className="block text-xs font-semibold text-slate-700">
                            History of Present Illness ({latestDraft.draft_content_json.history_of_present_illness.provenance})
                          </label>
                          <textarea
                            rows={3}
                            value={draftHpi}
                            onChange={(e) => setDraftHpi(e.target.value)}
                            className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                          />
                        </div>
                        <div>
                          <label className="block text-xs font-semibold text-slate-700">
                            Relevant Medical History ({latestDraft.draft_content_json.relevant_medical_history.provenance})
                          </label>
                          <textarea
                            rows={2}
                            value={draftMedHist}
                            onChange={(e) => setDraftMedHist(e.target.value)}
                            className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                          />
                        </div>
                        <button
                          type="button"
                          disabled={busy}
                          onClick={() => void handleSaveDraftEdits(latestDraft)}
                          className="rounded-lg border border-navy-800 px-4 py-2 text-xs font-semibold text-navy-900 hover:bg-slate-50"
                        >
                          Save Draft Edits (Preserves Source Answers)
                        </button>
                      </div>

                      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
                        <div className="rounded-lg bg-slate-50 border border-slate-200 p-3">
                          <div className="font-bold text-navy-900 mb-1">Items Requiring Doctor Verification</div>
                          <ul className="list-disc pl-4 space-y-1 text-slate-700">
                            {latestDraft.draft_content_json.items_requiring_doctor_verification.map((item) => (
                              <li key={item}>{item}</li>
                            ))}
                          </ul>
                        </div>
                        <div className="rounded-lg bg-slate-50 border border-slate-200 p-3">
                          <div className="font-bold text-navy-900 mb-1">Unanswered Fields</div>
                          <div className="text-slate-700">
                            {latestDraft.draft_content_json.unanswered_fields.length > 0
                              ? latestDraft.draft_content_json.unanswered_fields.join(", ")
                              : "None"}
                          </div>
                        </div>
                      </div>
                    </div>
                  )}
                </div>
              )}

              {/* Tab 2: Intake, Vitals & Warnings */}
              {activeTab === "intake" && (
                <div className="space-y-4">
                  <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm space-y-3">
                    <h3 className="text-base font-bold text-navy-900">Patient-Reported History & Review of Systems</h3>
                    <dl className="space-y-2 text-xs">
                      {detail.intake_answers.map((a) => (
                        <div key={a.question_key} className="border-b border-slate-100 pb-2">
                          <dt className="font-semibold text-slate-700">{a.question_label_snapshot}</dt>
                          <dd className="text-navy-900 mt-0.5">
                            <span className="rounded bg-slate-100 px-1.5 py-0.5 font-semibold mr-2">
                              {a.answer_state}
                            </span>
                            {a.original_text || a.answer_value_json?.selected?.join(", ") || a.answer_value_json?.choice || "-"}
                          </dd>
                        </div>
                      ))}
                    </dl>
                  </div>

                  <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm space-y-3">
                    <h3 className="text-base font-bold text-navy-900">Nurse-Recorded Vitals & Warnings</h3>
                    {detail.vitals.map((v) => (
                      <div key={v.id} className="rounded border border-slate-200 bg-slate-50 p-3 text-xs">
                        BP {v.systolic_bp ?? "-"}/{v.diastolic_bp ?? "-"} mmHg • Pulse {v.pulse_bpm ?? "-"} bpm •
                        SpO2 {v.spo2_percent ?? "-"}% • Temp {v.temperature_c ?? "-"}°C ({v.source})
                      </div>
                    ))}
                    {detail.red_flag_events.map((ev) => (
                      <div key={ev.id} className="rounded border border-amber-300 bg-amber-50 p-3 text-xs">
                        <strong>{ev.title}</strong> — State: {ev.resolution_state}
                        {ev.override_reason ? ` (${ev.override_reason})` : ""}
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Tab 3: Documents & OCR */}
              {activeTab === "documents" && (
                <DocumentManagerPanel encounterId={detail.encounter_id} allowUpload={false} allowOcrEdit />
              )}

              {/* Tab 4: Follow-Up Comparison */}
              {activeTab === "followup" && (
                <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm space-y-4">
                  <div className="flex items-center gap-2">
                    <GitCompare className="h-5 w-5 text-teal-700" aria-hidden="true" />
                    <h3 className="text-base font-bold text-navy-900">Follow-Up Vital Sign Comparison</h3>
                  </div>
                  <p className="text-xs text-slate-600">{detail.follow_up_comparison.doctor_interpretation_note}</p>

                  {!detail.follow_up_comparison.has_previous_encounter ? (
                    <p className="text-sm text-slate-500">No prior encounter with recorded vitals found for comparison.</p>
                  ) : (
                    <div className="overflow-x-auto">
                      <table className="min-w-full text-sm">
                        <thead className="bg-slate-50 text-left text-xs font-semibold uppercase text-slate-600">
                          <tr>
                            <th className="px-3 py-2">Measurement</th>
                            <th className="px-3 py-2">
                              Previous ({detail.follow_up_comparison.previous_encounter_date})
                            </th>
                            <th className="px-3 py-2">
                              Current ({detail.follow_up_comparison.current_encounter_date})
                            </th>
                            <th className="px-3 py-2">Numerical Diff</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-slate-200">
                          {detail.follow_up_comparison.comparisons.map((row) => (
                            <tr key={row.metric}>
                              <td className="px-3 py-2 font-semibold text-navy-900">
                                {row.label} ({row.unit})
                              </td>
                              <td className="px-3 py-2">{row.previous_value ?? "-"}</td>
                              <td className="px-3 py-2 font-semibold">{row.current_value ?? "-"}</td>
                              <td className="px-3 py-2">
                                {row.numeric_difference !== null
                                  ? `${row.numeric_difference > 0 ? "+" : ""}${row.numeric_difference}`
                                  : "-"}
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  )}
                </div>
              )}

              {/* Tab 5: Clinical Note & Sign-Off */}
              {activeTab === "notes" && (
                <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm space-y-4">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      <FileCheck2 className="h-5 w-5 text-navy-800" aria-hidden="true" />
                      <h3 className="text-base font-bold text-navy-900">Doctor Clinical Note</h3>
                    </div>
                    {latestNote && (
                      <span className="rounded bg-slate-100 px-2.5 py-1 text-xs font-bold uppercase text-navy-900">
                        v{latestNote.version_number} • {latestNote.status}
                        {latestNote.is_signed ? " (SIGNED)" : ""}
                      </span>
                    )}
                  </div>

                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-sm">
                    <div className="sm:col-span-2">
                      <label className="block text-xs font-semibold text-slate-700">Chief Complaint</label>
                      <input
                        type="text"
                        value={noteChiefComplaint}
                        onChange={(e) => setNoteChiefComplaint(e.target.value)}
                        className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2"
                      />
                    </div>
                    <div className="sm:col-span-2">
                      <label className="block text-xs font-semibold text-slate-700">History of Present Illness</label>
                      <textarea
                        rows={2}
                        value={noteHpi}
                        onChange={(e) => setNoteHpi(e.target.value)}
                        className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2"
                      />
                    </div>
                    <div>
                      <label className="block text-xs font-semibold text-slate-700">Examination Notes</label>
                      <textarea
                        rows={2}
                        value={noteExam}
                        onChange={(e) => setNoteExam(e.target.value)}
                        className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2"
                      />
                    </div>
                    <div>
                      <label className="block text-xs font-semibold text-slate-700">Clinical Impression</label>
                      <textarea
                        rows={2}
                        value={noteImpression}
                        onChange={(e) => setNoteImpression(e.target.value)}
                        className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2"
                      />
                    </div>
                    <div>
                      <label className="block text-xs font-semibold text-slate-700">Advice & Plan</label>
                      <textarea
                        rows={2}
                        value={notePlan}
                        onChange={(e) => setNotePlan(e.target.value)}
                        className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2"
                      />
                    </div>
                    <div>
                      <label className="block text-xs font-semibold text-slate-700">Follow-Up Date</label>
                      <input
                        type="date"
                        value={noteFollowUpDate}
                        onChange={(e) => setNoteFollowUpDate(e.target.value)}
                        className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2"
                      />
                    </div>
                  </div>

                  {!latestNote?.is_signed ? (
                    <div className="flex flex-wrap gap-3">
                      <button
                        type="button"
                        disabled={busy}
                        onClick={() => void handleSaveNote()}
                        className="rounded-lg border border-navy-800 px-4 py-2 text-xs font-semibold text-navy-900 hover:bg-slate-50"
                      >
                        {t.doctor.saveNote}
                      </button>
                      {latestNote && (
                        <button
                          type="button"
                          disabled={busy}
                          onClick={() => void handleSignNote(latestNote)}
                          className="inline-flex items-center gap-1.5 rounded-lg bg-teal-700 px-4 py-2 text-xs font-semibold text-white hover:bg-teal-800"
                        >
                          <CheckCircle2 className="h-4 w-4" aria-hidden="true" />
                          <span>{t.doctor.signNote}</span>
                        </button>
                      )}
                    </div>
                  ) : (
                    <div className="rounded-lg border border-amber-300 bg-amber-50 p-4 space-y-3 text-xs">
                      <div className="font-bold text-amber-950">
                        Signed records cannot be overwritten. Enter an amendment reason to record a traceable amendment:
                      </div>
                      <div className="flex flex-wrap gap-2">
                        <input
                          type="text"
                          value={amendReason}
                          onChange={(e) => setAmendReason(e.target.value)}
                          placeholder="Reason for amendment..."
                          className="flex-1 min-w-[220px] rounded border border-slate-300 bg-white px-3 py-2"
                        />
                        <button
                          type="button"
                          disabled={busy || amendReason.trim().length < 3}
                          onClick={() => void handleAmendNote(latestNote)}
                          className="rounded bg-navy-800 px-4 py-2 font-semibold text-white disabled:opacity-50"
                        >
                          {t.doctor.amendNote}
                        </button>
                      </div>
                    </div>
                  )}
                </div>
              )}

              {/* Tab 6: Prescription & Deterministic Allergy Cross-Check */}
              {activeTab === "prescription" && (
                <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm space-y-4">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      <Pill className="h-5 w-5 text-teal-700" aria-hidden="true" />
                      <h3 className="text-base font-bold text-navy-900">Prescription & Allergy Cross-Check</h3>
                    </div>
                    <button
                      type="button"
                      onClick={() =>
                        setMedications((prev) => [
                          ...prev,
                          { medicine_name: "", dosage: "", frequency: "", duration: "", instructions: "" },
                        ])
                      }
                      className="inline-flex items-center gap-1 rounded border border-slate-300 px-2.5 py-1 text-xs font-semibold text-navy-900"
                    >
                      <Plus className="h-3.5 w-3.5" aria-hidden="true" />
                      <span>Add Medicine</span>
                    </button>
                  </div>

                  <div className="space-y-2.5">
                    {medications.map((med, idx) => (
                      <div key={idx} className="grid grid-cols-1 sm:grid-cols-4 gap-2 text-xs">
                        <input
                          type="text"
                          placeholder="Medicine name"
                          value={med.medicine_name}
                          onChange={(e) => {
                            const val = e.target.value;
                            setMedications((prev) =>
                              prev.map((m, i) => (i === idx ? { ...m, medicine_name: val } : m))
                            );
                          }}
                          className="rounded border border-slate-300 px-2.5 py-2"
                        />
                        <input
                          type="text"
                          placeholder="Dosage"
                          value={med.dosage}
                          onChange={(e) => {
                            const val = e.target.value;
                            setMedications((prev) => prev.map((m, i) => (i === idx ? { ...m, dosage: val } : m)));
                          }}
                          className="rounded border border-slate-300 px-2.5 py-2"
                        />
                        <input
                          type="text"
                          placeholder="Frequency"
                          value={med.frequency}
                          onChange={(e) => {
                            const val = e.target.value;
                            setMedications((prev) => prev.map((m, i) => (i === idx ? { ...m, frequency: val } : m)));
                          }}
                          className="rounded border border-slate-300 px-2.5 py-2"
                        />
                        <input
                          type="text"
                          placeholder="Duration"
                          value={med.duration}
                          onChange={(e) => {
                            const val = e.target.value;
                            setMedications((prev) => prev.map((m, i) => (i === idx ? { ...m, duration: val } : m)));
                          }}
                          className="rounded border border-slate-300 px-2.5 py-2"
                        />
                      </div>
                    ))}
                  </div>

                  <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs">
                    <input
                      type="text"
                      value={rxImpression}
                      onChange={(e) => setRxImpression(e.target.value)}
                      placeholder="Clinical impression..."
                      className="rounded border border-slate-300 px-3 py-2"
                    />
                    <input
                      type="text"
                      value={rxAdvice}
                      onChange={(e) => setRxAdvice(e.target.value)}
                      placeholder="General advice..."
                      className="rounded border border-slate-300 px-3 py-2"
                    />
                    <input
                      type="date"
                      value={rxFollowUpDate}
                      onChange={(e) => setRxFollowUpDate(e.target.value)}
                      className="rounded border border-slate-300 px-3 py-2"
                    />
                  </div>

                  {allergyCheck && (
                    <div
                      role="alert"
                      className={`rounded-lg border p-4 text-xs space-y-2 ${
                        allergyCheck.allergy_check_status === "potential_conflict_detected"
                          ? "border-red-400 bg-red-50 text-red-950"
                          : allergyCheck.allergy_check_status === "mapping_unavailable"
                            ? "border-amber-400 bg-amber-50 text-amber-950"
                            : "border-teal-300 bg-teal-50 text-teal-950"
                      }`}
                    >
                      <div className="font-bold flex items-center gap-1.5">
                        <AlertTriangle className="h-4 w-4" aria-hidden="true" />
                        <span>Allergy Check Status: {allergyCheck.allergy_check_status}</span>
                      </div>
                      <p>{allergyCheck.disclaimer}</p>
                      {allergyCheck.warnings.map((w, i) => (
                        <div key={i} className="rounded bg-white/80 p-2 border border-current/20">
                          {w.message}
                        </div>
                      ))}

                      {allergyCheck.allergy_check_status === "potential_conflict_detected" && (
                        <input
                          type="text"
                          value={allergyOverrideReason}
                          onChange={(e) => setAllergyOverrideReason(e.target.value)}
                          placeholder="Required override reason to acknowledge allergy conflict..."
                          className="w-full rounded border border-red-300 bg-white px-3 py-2"
                        />
                      )}
                      {allergyCheck.allergy_check_status === "mapping_unavailable" && (
                        <label className="flex items-center gap-2 font-semibold">
                          <input
                            type="checkbox"
                            checked={ackUnmapped}
                            onChange={(e) => setAckUnmapped(e.target.checked)}
                          />
                          <span>I have manually reviewed unmapped medication(s) against recorded allergies.</span>
                        </label>
                      )}
                    </div>
                  )}

                  <div className="flex flex-wrap gap-3">
                    <button
                      type="button"
                      disabled={busy}
                      onClick={() => void handleAllergyCheck()}
                      className="rounded-lg border border-navy-800 px-4 py-2 text-xs font-semibold text-navy-900 hover:bg-slate-50"
                    >
                      {t.doctor.runAllergyCheck}
                    </button>
                    <button
                      type="button"
                      disabled={busy}
                      onClick={() => void handleCreateAndSignPrescription(false)}
                      className="rounded-lg border border-slate-300 px-4 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                    >
                      {t.doctor.savePrescription}
                    </button>
                    <button
                      type="button"
                      disabled={busy}
                      onClick={() => void handleCreateAndSignPrescription(true)}
                      className="rounded-lg bg-teal-700 px-4 py-2 text-xs font-semibold text-white hover:bg-teal-800"
                    >
                      {t.doctor.signPrescription}
                    </button>
                  </div>

                  {detail.prescriptions.length > 0 && (
                    <div className="pt-3 border-t border-slate-200 space-y-2 text-xs">
                      <div className="font-bold text-navy-900">Issued / Draft Prescriptions</div>
                      {detail.prescriptions.map((rx) => (
                        <div key={rx.id} className="rounded border border-slate-200 bg-slate-50 p-3">
                          <span className="font-bold">{rx.prescription_number}</span> • Status:{" "}
                          <span className="uppercase font-semibold">{rx.status}</span> • Allergy Check:{" "}
                          {rx.allergy_check_status}
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )}
            </>
          )}
        </section>
      </div>
    </div>
  );
}
