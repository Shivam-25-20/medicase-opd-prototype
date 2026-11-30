import { CheckCircle2, ChevronLeft, ChevronRight, Mic, MicOff, ShieldAlert, Volume2, VolumeX } from "lucide-react";
import { useCallback, useEffect, useMemo, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { DocumentManagerPanel } from "../components/DocumentManagerPanel";
import { EmergencyWarningBanner } from "../components/EmergencyWarningBanner";
import { InactivityModal } from "../components/InactivityModal";
import { LanguageToggle } from "../components/LanguageToggle";
import { useAppContext } from "../context/AppContext";
import { useInactivityTimer } from "../hooks/useInactivityTimer";
import { useSpeech } from "../hooks/useSpeech";
import { apiClient, extractApiErrorMessage } from "../services/api";
import type {
  AnswerState,
  ApiEnvelope,
  EmergencyNotice,
  InterviewAnswerRecord,
  LanguageCode,
  PatientIntakeWorkspace,
  TemplateQuestion,
} from "../types/api";

interface DraftAnswerState {
  answer_state: AnswerState;
  selected: string[];
  choice: string;
  original_text: string;
}

const ALL_ANSWER_STATES: AnswerState[] = [
  "reported_present",
  "reported_absent",
  "not_asked",
  "not_provided",
  "unable_to_answer",
];

function isQuestionVisible(q: TemplateQuestion, drafts: Record<string, DraftAnswerState>): boolean {
  if (!q.conditional_on) return true;
  const parent = drafts[q.conditional_on.question_key];
  if (!parent || parent.answer_state !== "reported_present") return false;
  const selectedSet = new Set(parent.selected);
  if (parent.choice) selectedSet.add(parent.choice);
  if (q.conditional_on.includes) {
    return selectedSet.has(q.conditional_on.includes);
  }
  if (q.conditional_on.includes_any) {
    return q.conditional_on.includes_any.some((item) => selectedSet.has(item));
  }
  return true;
}

export function KioskIntakePage() {
  const { encounterId } = useParams<{ encounterId: string }>();
  const navigate = useNavigate();
  const { t, language, setLanguage, kioskSession, clearKioskSession } = useAppContext();
  const { ttsSupported, sttSupported, speaking, listening, speak, stopSpeaking, startDictation, stopDictation } =
    useSpeech(language);

  const [workspace, setWorkspace] = useState<PatientIntakeWorkspace | null>(null);
  const [drafts, setDrafts] = useState<Record<string, DraftAnswerState>>({});
  const [emergencyNotice, setEmergencyNotice] = useState<EmergencyNotice | null>(null);
  const [stepIndex, setStepIndex] = useState<number>(0); // 0..4
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [declinedBanner, setDeclinedBanner] = useState(false);

  const exitAndClearKiosk = useCallback(() => {
    stopSpeaking();
    clearKioskSession();
    setWorkspace(null);
    setDrafts({});
    navigate("/checkin", { replace: true });
  }, [clearKioskSession, navigate, stopSpeaking]);

  const { showWarning, secondsRemaining, resetActivity } = useInactivityTimer({
    enabled: !loading && workspace !== null,
    timeoutSeconds: kioskSession?.kiosk_inactivity_timeout_seconds ?? 90,
    warningSeconds: kioskSession?.kiosk_warning_seconds ?? 15,
    onTimeout: exitAndClearKiosk,
  });

  const hydrateDraftsFromAnswers = useCallback((answers: InterviewAnswerRecord[]) => {
    const map: Record<string, DraftAnswerState> = {};
    for (const ans of answers) {
      map[ans.question_key] = {
        answer_state: ans.answer_state,
        selected: ans.answer_value_json?.selected ?? [],
        choice: ans.answer_value_json?.choice ?? "",
        original_text: ans.original_text ?? ans.answer_value_json?.text ?? "",
      };
    }
    setDrafts(map);
  }, []);

  const loadWorkspace = useCallback(async () => {
    if (!encounterId) return;
    setLoading(true);
    setErrorMsg(null);
    try {
      const res = await apiClient.get<ApiEnvelope<PatientIntakeWorkspace>>(`/intake/encounters/${encounterId}`);
      const ws = res.data.data;
      setWorkspace(ws);
      setEmergencyNotice(ws.emergency_notice);
      if (ws.selected_language === "en" || ws.selected_language === "hi") {
        setLanguage(ws.selected_language);
      }
      hydrateDraftsFromAnswers(ws.answers);
    } catch (err) {
      setErrorMsg(extractApiErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [encounterId, hydrateDraftsFromAnswers, setLanguage]);

  useEffect(() => {
    void loadWorkspace();
  }, [loadWorkspace]);

  const handleLanguageChange = async (nextLang: LanguageCode) => {
    if (!encounterId) return;
    try {
      await apiClient.patch(`/intake/encounters/${encounterId}/language`, {
        selected_language: nextLang,
      });
    } catch {
      // Keep UI responsive even if language sync fails silently.
    }
  };

  const handleConsent = async (accepted: boolean) => {
    if (!encounterId) return;
    setSaving(true);
    setErrorMsg(null);
    try {
      await apiClient.post(`/intake/encounters/${encounterId}/consent`, {
        accepted,
        language,
        consent_version: "1.0",
      });
      if (!accepted) {
        setDeclinedBanner(true);
        setTimeout(exitAndClearKiosk, 1500);
        return;
      }
      await loadWorkspace();
    } catch (err) {
      setErrorMsg(extractApiErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  const handleWithdrawConsent = async () => {
    if (!encounterId) return;
    setSaving(true);
    try {
      await apiClient.post(`/intake/encounters/${encounterId}/consent/withdraw`);
      exitAndClearKiosk();
    } catch (err) {
      setErrorMsg(extractApiErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  const updateDraft = (key: string, patch: Partial<DraftAnswerState>) => {
    setDrafts((prev) => {
      const existing: DraftAnswerState = prev[key] || {
        answer_state: "not_provided",
        selected: [],
        choice: "",
        original_text: "",
      };
      return { ...prev, [key]: { ...existing, ...patch } };
    });
  };

  const toggleChip = (q: TemplateQuestion, chipValue: string) => {
    const cur = drafts[q.key]?.selected ?? [];
    const exists = cur.includes(chipValue);
    const next = exists ? cur.filter((v) => v !== chipValue) : [...cur, chipValue];
    const hasContent = next.length > 0 || Boolean(drafts[q.key]?.original_text.trim());
    updateDraft(q.key, {
      selected: next,
      answer_state: hasContent ? "reported_present" : "not_provided",
    });
  };

  const presentIllnessQuestions = useMemo(
    () => (workspace?.template_schema?.common_questions ?? []).filter((q) => q.section === "present_illness"),
    [workspace]
  );
  const departmentQuestions = useMemo(
    () => (workspace?.template_schema?.department_questions ?? []).filter((q) => isQuestionVisible(q, drafts)),
    [workspace, drafts]
  );
  const medicalHistoryQuestions = useMemo(
    () => (workspace?.template_schema?.common_questions ?? []).filter((q) => q.section === "medical_history"),
    [workspace]
  );
  const rosQuestions = useMemo(
    () => workspace?.template_schema?.review_of_systems ?? [],
    [workspace]
  );

  const buildAnswerPayloads = (questions: TemplateQuestion[]): InterviewAnswerRecord[] => {
    return questions.map((q) => {
      const d = drafts[q.key];
      const label = language === "hi" ? q.label_hi : q.label_en;
      if (!d) {
        return {
          section: q.section,
          question_key: q.key,
          question_label_snapshot: label,
          answer_state: q.section === "review_of_systems" ? "not_asked" : "not_provided",
          answer_value_json: null,
          original_text: null,
          language,
        };
      }
      const hasData = d.selected.length > 0 || Boolean(d.choice) || Boolean(d.original_text.trim());
      const resolvedState: AnswerState =
        q.section === "review_of_systems"
          ? d.answer_state
          : hasData && d.answer_state === "not_provided"
            ? "reported_present"
            : d.answer_state;

      return {
        section: q.section,
        question_key: q.key,
        question_label_snapshot: label,
        answer_state: resolvedState,
        answer_value_json:
          d.selected.length > 0 || d.choice || d.original_text.trim()
            ? {
                ...(d.selected.length > 0 ? { selected: d.selected } : {}),
                ...(d.choice ? { choice: d.choice } : {}),
                ...(d.original_text.trim() ? { text: d.original_text.trim() } : {}),
              }
            : null,
        original_text: d.original_text.trim() || null,
        language,
      };
    });
  };

  const saveStepQuestions = async (questions: TemplateQuestion[]): Promise<boolean> => {
    if (!encounterId || !workspace || questions.length === 0) return true;
    setSaving(true);
    setErrorMsg(null);
    try {
      const res = await apiClient.put<
        ApiEnvelope<{ answers: InterviewAnswerRecord[]; emergency_notice: EmergencyNotice }>
      >(`/intake/encounters/${encounterId}/answers`, {
        template_version_id: workspace.template_version_id,
        answers: buildAnswerPayloads(questions),
      });
      setEmergencyNotice(res.data.data.emergency_notice);
      return true;
    } catch (err) {
      setErrorMsg(extractApiErrorMessage(err));
      return false;
    } finally {
      setSaving(false);
    }
  };

  const stepQuestionsMap: TemplateQuestion[][] = [
    presentIllnessQuestions,
    departmentQuestions,
    medicalHistoryQuestions,
    rosQuestions,
  ];

  const handleNextStep = async () => {
    stopSpeaking();
    if (stepIndex < 4) {
      const ok = await saveStepQuestions(stepQuestionsMap[stepIndex]);
      if (ok) {
        setStepIndex((prev) => prev + 1);
      }
    } else if (stepIndex === 4) {
      setStepIndex(5);
    }
  };

  const handleFinalSubmit = async () => {
    if (!encounterId) return;
    setErrorMsg(null);
    setSaving(true);
    try {
      const allQs = [...presentIllnessQuestions, ...departmentQuestions, ...medicalHistoryQuestions, ...rosQuestions];
      const saveOk = await saveStepQuestions(allQs);
      if (!saveOk) return;
      await apiClient.post(`/intake/encounters/${encounterId}/submit`);
      navigate(`/kiosk/status/${encounterId}`);
    } catch (err) {
      setErrorMsg(extractApiErrorMessage(err, t.intake.requiredError));
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return (
      <div className="mx-auto max-w-3xl px-4 py-12 text-center text-base font-medium text-slate-600">
        Loading patient intake...
      </div>
    );
  }

  if (!workspace) {
    return (
      <div className="mx-auto max-w-xl px-4 py-12 space-y-4">
        <div role="alert" className="rounded-xl border border-red-200 bg-red-50 p-4 text-red-900">
          {errorMsg || "Unable to load encounter session."}
        </div>
        <button
          type="button"
          onClick={exitAndClearKiosk}
          className="min-h-[48px] rounded-lg bg-teal-700 px-5 py-2.5 font-semibold text-white"
        >
          Return to Kiosk Check-In
        </button>
      </div>
    );
  }

  const consentAccepted = Boolean(workspace.consent?.accepted && !workspace.consent?.withdrawn_at);

  const stepTitles = [
    t.intake.steps.presentIllness,
    t.intake.steps.departmentQuestions,
    t.intake.steps.medicalHistory,
    t.intake.steps.reviewOfSystems,
    t.intake.steps.documentsOcr,
    t.intake.steps.reviewSubmit,
  ];

  const renderQuestionCard = (q: TemplateQuestion) => {
    const label = language === "hi" ? q.label_hi : q.label_en;
    const draft = drafts[q.key] || {
      answer_state: q.section === "review_of_systems" ? "not_asked" : "not_provided",
      selected: [],
      choice: "",
      original_text: "",
    };

    return (
      <div key={q.key} className="rounded-2xl border border-slate-200 bg-white p-5 sm:p-6 shadow-sm space-y-4">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <h3 className="text-lg font-semibold text-navy-900 leading-snug">
            {label}
            {q.required && <span className="ml-1 text-red-700">*</span>}
          </h3>

          <div className="flex items-center gap-2">
            {ttsSupported && (
              <button
                type="button"
                onClick={() => (speaking ? stopSpeaking() : speak(label))}
                className="inline-flex items-center gap-1.5 min-h-[44px] rounded-lg border border-slate-300 px-3 py-2 text-xs font-semibold text-navy-900 hover:bg-slate-50"
              >
                {speaking ? <VolumeX className="h-4 w-4 text-red-600" /> : <Volume2 className="h-4 w-4 text-teal-700" />}
                <span>{speaking ? t.intake.stopAudio : t.intake.readAloud}</span>
              </button>
            )}
          </div>
        </div>

        {q.section === "review_of_systems" ? (
          <div className="grid grid-cols-1 sm:grid-cols-3 lg:grid-cols-5 gap-2" role="group" aria-label={label}>
            {ALL_ANSWER_STATES.map((st) => {
              const selected = draft.answer_state === st;
              return (
                <button
                  key={st}
                  type="button"
                  aria-pressed={selected}
                  onClick={() => updateDraft(q.key, { answer_state: st })}
                  className={`min-h-[48px] rounded-xl border px-3 py-2 text-sm font-semibold transition-colors ${
                    selected
                      ? st === "reported_present"
                        ? "border-amber-700 bg-amber-700 text-white"
                        : "border-teal-700 bg-teal-700 text-white"
                      : "border-slate-300 bg-white text-slate-700 hover:bg-slate-50"
                  }`}
                >
                  {t.intake.states[st]}
                </button>
              );
            })}
          </div>
        ) : (
          <>
            {q.options && (
              <div className="flex flex-wrap gap-2.5">
                {q.options.map((opt) => {
                  const active = draft.choice === opt.value;
                  return (
                    <button
                      key={opt.value}
                      type="button"
                      aria-pressed={active}
                      onClick={() =>
                        updateDraft(q.key, {
                          choice: active ? "" : opt.value,
                          answer_state: active && !draft.original_text.trim() ? "not_provided" : "reported_present",
                        })
                      }
                      className={`min-h-[48px] rounded-xl border px-4 py-2.5 text-base font-semibold transition-colors ${
                        active
                          ? "border-teal-700 bg-teal-700 text-white"
                          : "border-slate-300 bg-slate-50 text-navy-900 hover:bg-slate-100"
                      }`}
                    >
                      {language === "hi" ? opt.hi : opt.en}
                    </button>
                  );
                })}
              </div>
            )}

            {q.chips && (
              <div className="flex flex-wrap gap-2.5">
                {q.chips.map((chip) => {
                  const active = draft.selected.includes(chip.value);
                  return (
                    <button
                      key={chip.value}
                      type="button"
                      aria-pressed={active}
                      onClick={() => toggleChip(q, chip.value)}
                      className={`min-h-[48px] rounded-xl border px-4 py-2.5 text-base font-semibold transition-colors ${
                        active
                          ? "border-navy-800 bg-navy-800 text-white"
                          : "border-slate-300 bg-slate-50 text-navy-900 hover:bg-slate-100"
                      }`}
                    >
                      {language === "hi" ? chip.hi : chip.en}
                    </button>
                  );
                })}
              </div>
            )}

            {(q.type === "text" || q.type === "text_with_chips" || q.type === "multi_choice_with_text") && (
              <div className="space-y-2">
                <div className="flex items-center justify-between gap-2">
                  <label htmlFor={`input-${q.key}`} className="text-xs font-semibold text-slate-600">
                    {t.intake.yourWordsLabel}
                  </label>
                  {sttSupported ? (
                    <button
                      type="button"
                      onClick={() =>
                        listening
                          ? stopDictation()
                          : startDictation((spoken) =>
                              updateDraft(q.key, {
                                original_text: draft.original_text ? `${draft.original_text} ${spoken}` : spoken,
                                answer_state: "reported_present",
                              })
                            )
                      }
                      className="inline-flex items-center gap-1.5 rounded-lg border border-teal-700 px-3 py-1.5 text-xs font-semibold text-teal-800 hover:bg-teal-50"
                    >
                      {listening ? <MicOff className="h-3.5 w-3.5" /> : <Mic className="h-3.5 w-3.5" />}
                      <span>{listening ? t.intake.listening : t.intake.dictate}</span>
                    </button>
                  ) : (
                    <span className="text-[11px] text-slate-400">{t.intake.speechUnsupported}</span>
                  )}
                </div>
                <textarea
                  id={`input-${q.key}`}
                  rows={2}
                  aria-label={`${label} - ${t.intake.yourWordsLabel}`}
                  value={draft.original_text}
                  onChange={(e) => {
                    const txt = e.target.value;
                    const hasContent = Boolean(txt.trim()) || draft.selected.length > 0 || Boolean(draft.choice);
                    updateDraft(q.key, {
                      original_text: txt,
                      answer_state: hasContent ? "reported_present" : "not_provided",
                    });
                  }}
                  placeholder={t.intake.freeTextPlaceholder}
                  className="w-full rounded-xl border border-slate-300 px-4 py-3 text-base text-slate-900 focus:border-teal-700"
                />
              </div>
            )}
          </>
        )}
      </div>
    );
  };

  return (
    <div className="mx-auto max-w-4xl px-4 py-6 space-y-6">
      {/* Kiosk Top Bar */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-slate-200 bg-white px-5 py-4 shadow-sm">
        <div className="flex flex-wrap items-center gap-4">
          <div className="rounded-xl bg-teal-700 px-4 py-2 text-white">
            <div className="text-[11px] uppercase tracking-wide opacity-90">{t.intake.tokenLabel}</div>
            <div className="text-xl font-extrabold">{workspace.token_display}</div>
          </div>
          <div>
            <div className="text-xs font-semibold text-slate-500">{t.intake.departmentLabel}</div>
            <div className="text-lg font-bold text-navy-900">
              {language === "hi" ? workspace.department_name_hi : workspace.department_name}
            </div>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <LanguageToggle size="lg" onChangeLanguage={(l) => void handleLanguageChange(l)} />
          <button
            type="button"
            onClick={exitAndClearKiosk}
            className="min-h-[48px] rounded-lg border border-slate-300 px-4 py-2 text-sm font-semibold text-slate-700 hover:bg-slate-100"
          >
            {t.intake.clearAndExit}
          </button>
        </div>
      </div>

      <EmergencyWarningBanner notice={emergencyNotice} />

      {errorMsg && (
        <div role="alert" className="rounded-xl border border-red-300 bg-red-50 px-4 py-3 text-base text-red-900">
          {errorMsg}
        </div>
      )}

      {!consentAccepted ? (
        /* Consent Screen */
        <section className="rounded-2xl border border-slate-200 bg-white p-6 sm:p-8 shadow-sm space-y-5">
          <div className="flex items-start gap-3">
            <ShieldAlert className="h-8 w-8 text-teal-700 shrink-0 mt-0.5" aria-hidden="true" />
            <div>
              <h1 className="text-2xl font-bold text-navy-900">{t.consent.title}</h1>
              <p className="mt-1 text-base text-slate-600">{t.consent.subtitle}</p>
            </div>
          </div>

          <div className="rounded-xl bg-slate-50 border border-slate-200 p-5 space-y-3">
            <h2 className="text-base font-bold text-navy-900">{t.consent.summaryTitle}</h2>
            <ul className="list-disc pl-5 space-y-2 text-base text-slate-700">
              {t.consent.points.map((pt) => (
                <li key={pt}>{pt}</li>
              ))}
            </ul>
          </div>

          {declinedBanner && (
            <div role="status" className="rounded-xl border border-amber-300 bg-amber-50 p-4 text-base text-amber-900">
              {t.consent.declinedNotice}
            </div>
          )}

          <div className="flex flex-col sm:flex-row gap-3 pt-2">
            <button
              type="button"
              disabled={saving}
              onClick={() => void handleConsent(true)}
              className="flex-1 min-h-[56px] rounded-xl bg-teal-700 px-6 py-3.5 text-lg font-bold text-white hover:bg-teal-800 disabled:opacity-60"
            >
              {t.consent.acceptButton}
            </button>
            <button
              type="button"
              disabled={saving}
              onClick={() => void handleConsent(false)}
              className="min-h-[56px] rounded-xl border border-slate-300 bg-white px-6 py-3.5 text-base font-semibold text-slate-700 hover:bg-slate-50"
            >
              {t.consent.declineButton}
            </button>
          </div>
        </section>
      ) : (
        /* Guided Multi-Step Interview */
        <div className="space-y-6">
          {/* Progress Bar */}
          <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm space-y-2.5">
            <div className="flex items-center justify-between text-sm font-semibold text-navy-900">
              <span>{stepTitles[stepIndex]}</span>
              <span>
                {t.intake.stepProgress} {stepIndex + 1} {t.intake.of} {stepTitles.length}
              </span>
            </div>
            <div className="h-2.5 w-full rounded-full bg-slate-200 overflow-hidden">
              <div
                className="h-full bg-teal-700 transition-all"
                style={{ width: `${((stepIndex + 1) / stepTitles.length) * 100}%` }}
              />
            </div>
          </div>

          {stepIndex < 4 ? (
            <div className="space-y-4">
              {stepIndex === 3 && (
                <div className="rounded-xl border border-teal-200 bg-teal-50 px-4 py-3 text-sm font-medium text-teal-900">
                  {t.intake.rosHint}
                </div>
              )}
              {stepQuestionsMap[stepIndex].map(renderQuestionCard)}
            </div>
          ) : stepIndex === 4 ? (
            <DocumentManagerPanel encounterId={workspace.encounter_id} allowUpload allowOcrEdit />
          ) : (
            /* Step 6: Patient Answer Review & Submission */
            <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm space-y-5">
              <div className="flex items-center gap-2.5">
                <CheckCircle2 className="h-6 w-6 text-teal-700" aria-hidden="true" />
                <h2 className="text-xl font-bold text-navy-900">{t.intake.steps.reviewSubmit}</h2>
              </div>

              {stepQuestionsMap.map((groupQs, idx) => (
                <div key={stepTitles[idx]} className="rounded-xl border border-slate-200 p-4 space-y-3">
                  <div className="flex items-center justify-between border-b border-slate-100 pb-2">
                    <h3 className="text-base font-bold text-navy-900">{stepTitles[idx]}</h3>
                    <button
                      type="button"
                      onClick={() => setStepIndex(idx)}
                      className="text-sm font-semibold text-teal-700 hover:underline"
                    >
                      {t.intake.editSection}
                    </button>
                  </div>
                  <dl className="space-y-2 text-sm">
                    {groupQs.map((q) => {
                      const d = drafts[q.key];
                      const label = language === "hi" ? q.label_hi : q.label_en;
                      const summaryParts: string[] = [];
                      if (d?.choice) summaryParts.push(d.choice);
                      if (d?.selected?.length) summaryParts.push(d.selected.join(", "));
                      if (d?.original_text?.trim()) summaryParts.push(d.original_text.trim());
                      const stateLabel = d ? t.intake.states[d.answer_state] : t.intake.states.not_provided;

                      return (
                        <div key={q.key} className="grid grid-cols-1 sm:grid-cols-3 gap-1">
                          <dt className="font-medium text-slate-700">{label}</dt>
                          <dd className="sm:col-span-2 text-navy-900">
                            <span className="inline-block rounded bg-slate-100 px-2 py-0.5 text-xs font-semibold mr-2">
                              {stateLabel}
                            </span>
                            {summaryParts.length > 0 ? summaryParts.join(" — ") : t.intake.reviewEmpty}
                          </dd>
                        </div>
                      );
                    })}
                  </dl>
                </div>
              ))}
            </div>
          )}

          {/* Navigation Controls */}
          <div className="flex flex-wrap items-center justify-between gap-3 pt-2">
            <div className="flex items-center gap-3">
              {stepIndex > 0 && (
                <button
                  type="button"
                  onClick={() => setStepIndex((prev) => prev - 1)}
                  className="inline-flex items-center gap-1.5 min-h-[52px] rounded-xl border border-slate-300 bg-white px-5 py-3 text-base font-semibold text-navy-900 hover:bg-slate-50"
                >
                  <ChevronLeft className="h-5 w-5" aria-hidden="true" />
                  <span>{t.intake.back}</span>
                </button>
              )}
              <button
                type="button"
                onClick={() => void handleWithdrawConsent()}
                className="min-h-[48px] rounded-xl px-4 py-2 text-xs font-semibold text-slate-500 hover:text-red-700"
              >
                {t.intake.withdrawConsent}
              </button>
            </div>

            {stepIndex < 5 ? (
              <button
                type="button"
                disabled={saving}
                onClick={() => void handleNextStep()}
                className="inline-flex items-center gap-2 min-h-[52px] rounded-xl bg-teal-700 px-6 py-3 text-base font-bold text-white hover:bg-teal-800 disabled:opacity-60"
              >
                <span>{saving ? t.intake.saving : t.intake.saveNext}</span>
                <ChevronRight className="h-5 w-5" aria-hidden="true" />
              </button>
            ) : (
              <button
                type="button"
                disabled={saving}
                onClick={() => void handleFinalSubmit()}
                className="inline-flex items-center gap-2 min-h-[56px] rounded-xl bg-navy-800 px-7 py-3.5 text-lg font-bold text-white hover:bg-navy-900 disabled:opacity-60"
              >
                <CheckCircle2 className="h-5 w-5" aria-hidden="true" />
                <span>{saving ? t.intake.submitting : t.intake.submitFinal}</span>
              </button>
            )}
          </div>
        </div>
      )}

      <InactivityModal
        open={showWarning}
        secondsRemaining={secondsRemaining}
        onContinue={resetActivity}
        onClearNow={exitAndClearKiosk}
      />
    </div>
  );
}
