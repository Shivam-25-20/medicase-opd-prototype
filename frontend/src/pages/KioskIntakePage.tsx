import {
  ArrowLeft,
  ArrowRight,
  Check,
  CheckCircle2,
  Mic,
  MicOff,
  ShieldAlert,
  Volume2,
  VolumeX,
  X,
} from "lucide-react";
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

type InterviewStage = "questions" | "documents" | "review";

const ALL_ANSWER_STATES: AnswerState[] = [
  "reported_present",
  "reported_absent",
  "not_asked",
  "not_provided",
  "unable_to_answer",
];

const QUESTION_BADGES: Record<string, string> = {
  chief_complaint: "CC_MAIN",
  onset: "CC_ONSET",
  duration: "CC_DURATION",
  severity: "CC_SEVERITY",
  location_and_character: "CC_CHARACTER",
  pain_location: "CC_LOCATION",
  progression: "CC_PROGRESSION",
  timing_pattern: "CC_TIMING",
  aggravating_factors: "CC_AGGRAVATING",
  relieving_factors: "CC_RELIEVING",
  associated_symptoms: "CC_ASSOCIATED",
  past_conditions: "HX_CONDITIONS",
  past_hospitalizations: "HX_SURGERY",
  current_medications: "HX_MEDICINES",
  medication_adherence: "HX_ADHERENCE",
  known_allergies: "HX_ALLERGIES",
  family_and_personal_history: "HX_FAMILY",
  lifestyle_habits: "HX_LIFESTYLE",
};

const TEXT_PLACEHOLDERS: Record<string, { en: string; hi: string }> = {
  chief_complaint: {
    en: "e.g., Describe in your own words if needed, or select an option above...",
    hi: "उदा. ऊपर विकल्प चुनें या अपने शब्दों में मुख्य समस्या लिखें...",
  },
  aggravating_factors: {
    en: "e.g., Worse on walking or exertion, deep breathing, or after meals...",
    hi: "उदा. चलने, सीढ़ी चढ़ने, गहरी सांस लेने या खाने के बाद बढ़ता है...",
  },
  relieving_factors: {
    en: "e.g., Relieved by resting, warm water, or sitting upright...",
    hi: "उदा. आराम करने, गुनगुना पानी पीने या सीधे बैठने से राहत मिलती है...",
  },
  current_medications: {
    en: "e.g., Medicine name and dose if known (e.g. Paracetamol 500mg)...",
    hi: "उदा. दवा का नाम और खुराक यदि पता हो (जैसे पैरासिटामोल 500mg)...",
  },
  known_allergies: {
    en: "e.g., Specify medicine/food name and reaction (rash, swelling, breathing issue)...",
    hi: "उदा. दवा या भोजन का नाम व प्रतिक्रिया लिखें (खुजली, सूजन आदि)...",
  },
};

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

function isQuestionAnswered(q: TemplateQuestion, draft?: DraftAnswerState): boolean {
  if (!draft) return false;
  if (q.section === "review_of_systems") {
    return draft.answer_state !== "not_asked";
  }
  return Boolean(draft.choice) || draft.selected.length > 0 || Boolean(draft.original_text.trim());
}

function formatReadableAnswer(
  q: TemplateQuestion,
  draft: DraftAnswerState | undefined,
  language: LanguageCode
): string {
  if (!draft) return "";
  const parts: string[] = [];

  if (draft.choice) {
    const opt = q.options?.find((o) => o.value === draft.choice);
    parts.push(opt ? (language === "hi" ? opt.hi : opt.en) : draft.choice);
  }
  if (draft.selected.length > 0) {
    const chipsText = draft.selected.map((val) => {
      const chip = q.chips?.find((c) => c.value === val);
      return chip ? (language === "hi" ? chip.hi : chip.en) : val;
    });
    parts.push(chipsText.join(", "));
  }
  if (draft.original_text.trim()) {
    parts.push(draft.original_text.trim());
  }
  return parts.join(" — ");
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
  const [stage, setStage] = useState<InterviewStage>("questions");
  const [questionIndex, setQuestionIndex] = useState<number>(0);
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
    const hasContent = next.length > 0 || Boolean(drafts[q.key]?.original_text.trim()) || Boolean(drafts[q.key]?.choice);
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

  const visibleQuestions = useMemo(
    () => [
      ...presentIllnessQuestions,
      ...departmentQuestions,
      ...medicalHistoryQuestions,
      ...rosQuestions,
    ],
    [presentIllnessQuestions, departmentQuestions, medicalHistoryQuestions, rosQuestions]
  );

  const safeQuestionIndex = visibleQuestions.length > 0 ? Math.min(questionIndex, visibleQuestions.length - 1) : 0;
  const currentQuestion = visibleQuestions[safeQuestionIndex] ?? null;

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

  const saveQuestions = async (questions: TemplateQuestion[]): Promise<boolean> => {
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

  const handleNext = async () => {
    stopSpeaking();
    stopDictation();
    if (stage === "questions") {
      if (currentQuestion) {
        const ok = await saveQuestions([currentQuestion]);
        if (!ok) return;
      }
      if (safeQuestionIndex + 1 < visibleQuestions.length) {
        setQuestionIndex(safeQuestionIndex + 1);
      } else {
        setStage("documents");
      }
    } else if (stage === "documents") {
      setStage("review");
    }
  };

  const handlePrevious = () => {
    stopSpeaking();
    stopDictation();
    if (stage === "review") {
      setStage("documents");
    } else if (stage === "documents") {
      setStage("questions");
      setQuestionIndex(Math.max(0, visibleQuestions.length - 1));
    } else if (safeQuestionIndex > 0) {
      setQuestionIndex(safeQuestionIndex - 1);
    }
  };

  const handleJumpToSection = async (sectionKey: "present_illness" | "department_specific" | "medical_history" | "review_of_systems" | "documents" | "review") => {
    stopSpeaking();
    stopDictation();
    if (stage === "questions" && currentQuestion) {
      await saveQuestions([currentQuestion]);
    }
    if (sectionKey === "documents") {
      setStage("documents");
      return;
    }
    if (sectionKey === "review") {
      setStage("review");
      return;
    }
    const idx = visibleQuestions.findIndex((q) => q.section === sectionKey);
    if (idx >= 0) {
      setStage("questions");
      setQuestionIndex(idx);
    }
  };

  const handleFinalSubmit = async () => {
    if (!encounterId) return;
    setErrorMsg(null);
    setSaving(true);
    try {
      const saveOk = await saveQuestions(visibleQuestions);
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

  const sectionTitleByKey: Record<string, string> = {
    present_illness: t.intake.steps.presentIllness,
    department_specific: t.intake.steps.departmentQuestions,
    medical_history: t.intake.steps.medicalHistory,
    review_of_systems: t.intake.steps.reviewOfSystems,
  };

  const activeSectionTitle =
    stage === "documents"
      ? t.intake.steps.documentsOcr
      : stage === "review"
        ? t.intake.steps.reviewSubmit
        : currentQuestion
          ? sectionTitleByKey[currentQuestion.section] || t.intake.steps.presentIllness
          : t.intake.steps.presentIllness;

  const totalQuestionsCount = visibleQuestions.length;
  const answeredQuestionsCount = visibleQuestions.filter((q) => isQuestionAnswered(q, drafts[q.key])).length;
  const progressPercent =
    stage === "review"
      ? 100
      : totalQuestionsCount > 0
        ? Math.round((answeredQuestionsCount / totalQuestionsCount) * 100)
        : 0;

  const sectionNavigationItems: Array<{
    key: "present_illness" | "department_specific" | "medical_history" | "review_of_systems" | "documents" | "review";
    label: string;
    active: boolean;
  }> = [
    {
      key: "present_illness",
      label: t.intake.sectionPills.symptoms,
      active: stage === "questions" && currentQuestion?.section === "present_illness",
    },
    ...(departmentQuestions.length > 0
      ? [
          {
            key: "department_specific" as const,
            label: t.intake.sectionPills.department,
            active: stage === "questions" && currentQuestion?.section === "department_specific",
          },
        ]
      : []),
    ...(medicalHistoryQuestions.length > 0
      ? [
          {
            key: "medical_history" as const,
            label: t.intake.sectionPills.history,
            active: stage === "questions" && currentQuestion?.section === "medical_history",
          },
        ]
      : []),
    ...(rosQuestions.length > 0
      ? [
          {
            key: "review_of_systems" as const,
            label: t.intake.sectionPills.systems,
            active: stage === "questions" && currentQuestion?.section === "review_of_systems",
          },
        ]
      : []),
    {
      key: "documents",
      label: t.intake.sectionPills.documents,
      active: stage === "documents",
    },
    {
      key: "review",
      label: t.intake.sectionPills.review,
      active: stage === "review",
    },
  ];

  const groupedReviewSections = [
    { title: t.intake.steps.presentIllness, questions: presentIllnessQuestions },
    { title: t.intake.steps.departmentQuestions, questions: departmentQuestions },
    { title: t.intake.steps.medicalHistory, questions: medicalHistoryQuestions },
    { title: t.intake.steps.reviewOfSystems, questions: rosQuestions },
  ].filter((sec) => sec.questions.length > 0);

  const renderSingleQuestionCard = (q: TemplateQuestion) => {
    const label = language === "hi" ? q.label_hi : q.label_en;
    const draft = drafts[q.key] || {
      answer_state: q.section === "review_of_systems" ? "not_asked" : "not_provided",
      selected: [],
      choice: "",
      original_text: "",
    };
    const badgeCode = QUESTION_BADGES[q.key] || q.key.toUpperCase();
    const isMulti = Boolean(q.chips && q.chips.length > 0);
    const placeholderObj = TEXT_PLACEHOLDERS[q.key];
    const textareaPlaceholder = placeholderObj
      ? language === "hi"
        ? placeholderObj.hi
        : placeholderObj.en
      : t.intake.freeTextPlaceholder;

    return (
      <section className="rounded-2xl border border-slate-200 bg-white p-6 sm:p-8 shadow-sm space-y-6">
        {/* Card Header: Code Badge + Required + Listen to Question */}
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="space-y-2.5 flex-1 min-w-[240px]">
            <div className="flex flex-wrap items-center gap-2">
              <span className="inline-flex items-center rounded-md border border-teal-200 bg-teal-50 px-2.5 py-1 text-xs font-bold tracking-wider text-teal-800 uppercase">
                {badgeCode}
              </span>
              {q.required && (
                <span className="inline-flex items-center rounded-md bg-amber-50 border border-amber-200 px-2 py-0.5 text-[11px] font-semibold text-amber-900">
                  {t.intake.requiredBadge}
                </span>
              )}
              <span className="text-xs font-medium text-slate-400">
                Q{safeQuestionIndex + 1}/{totalQuestionsCount}
              </span>
            </div>
            <h2 className="text-xl sm:text-2xl font-bold text-navy-900 leading-snug">
              {label}
              {q.required && <span className="ml-1 text-red-700">*</span>}
            </h2>
          </div>

          {ttsSupported && (
            <button
              type="button"
              onClick={() => (speaking ? stopSpeaking() : speak(label))}
              className="inline-flex items-center gap-2 min-h-[44px] rounded-xl border border-teal-300 bg-teal-50/70 px-4 py-2 text-xs sm:text-sm font-semibold text-teal-900 hover:bg-teal-100/70 transition-colors"
            >
              {speaking ? (
                <VolumeX className="h-4 w-4 text-red-600 shrink-0" aria-hidden="true" />
              ) : (
                <Volume2 className="h-4 w-4 text-teal-700 shrink-0" aria-hidden="true" />
              )}
              <span>{speaking ? t.intake.stopAudio : t.intake.readAloud}</span>
            </button>
          )}
        </div>

        <hr className="border-slate-100" />

        {/* Clickable Options Area */}
        {q.section === "review_of_systems" ? (
          <div className="space-y-3">
            <p className="text-xs font-medium text-slate-500">{t.intake.rosHint}</p>
            <p className="text-xs font-semibold text-slate-600">{t.intake.selectOnePrompt}</p>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3" role="group" aria-label={label}>
              {ALL_ANSWER_STATES.map((st) => {
                const selected = draft.answer_state === st;
                const isPresentHighlight = selected && st === "reported_present";
                return (
                  <button
                    key={st}
                    type="button"
                    aria-pressed={selected}
                    onClick={() => updateDraft(q.key, { answer_state: st })}
                    className={`min-h-[58px] rounded-xl border px-4 py-3.5 flex items-center justify-between gap-3 text-left transition-all ${
                      isPresentHighlight
                        ? "border-2 border-amber-600 bg-amber-50/70 text-amber-950 font-semibold shadow-sm"
                        : selected
                          ? "border-2 border-teal-700 bg-teal-50/50 text-teal-950 font-semibold shadow-sm"
                          : "border-slate-200 bg-white text-slate-800 hover:border-teal-400 hover:bg-slate-50"
                    }`}
                  >
                    <span className="text-base">{t.intake.states[st]}</span>
                    {selected ? (
                      <span
                        className={`inline-flex h-5 w-5 shrink-0 items-center justify-center rounded-full text-white ${
                          isPresentHighlight ? "bg-amber-600" : "bg-teal-700"
                        }`}
                        aria-hidden="true"
                      >
                        <Check className="h-3.5 w-3.5" />
                      </span>
                    ) : (
                      <span
                        className="h-5 w-5 shrink-0 rounded-full border border-slate-300 bg-slate-50"
                        aria-hidden="true"
                      />
                    )}
                  </button>
                );
              })}
            </div>
          </div>
        ) : (
          <>
            {q.options && q.options.length > 0 && (
              <div className="space-y-3">
                <p className="text-xs font-semibold text-slate-600">{t.intake.selectOnePrompt}</p>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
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
                            answer_state:
                              active && !draft.original_text.trim() && draft.selected.length === 0
                                ? "not_provided"
                                : "reported_present",
                          })
                        }
                        className={`min-h-[58px] rounded-xl border px-4 py-3.5 flex items-center justify-between gap-3 text-left transition-all ${
                          active
                            ? "border-2 border-teal-700 bg-teal-50/50 text-teal-950 font-semibold shadow-sm"
                            : "border-slate-200 bg-white text-slate-800 hover:border-teal-400 hover:bg-slate-50"
                        }`}
                      >
                        <span className="text-base">{language === "hi" ? opt.hi : opt.en}</span>
                        {active ? (
                          <span
                            className="inline-flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-teal-700 text-white"
                            aria-hidden="true"
                          >
                            <Check className="h-3.5 w-3.5" />
                          </span>
                        ) : (
                          <span
                            className="h-5 w-5 shrink-0 rounded-full border border-slate-300 bg-slate-50"
                            aria-hidden="true"
                          />
                        )}
                      </button>
                    );
                  })}
                </div>
              </div>
            )}

            {q.chips && q.chips.length > 0 && (
              <div className="space-y-3">
                <p className="text-xs font-semibold text-slate-600">{t.intake.selectMultiPrompt}</p>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  {q.chips.map((chip) => {
                    const active = draft.selected.includes(chip.value);
                    return (
                      <button
                        key={chip.value}
                        type="button"
                        aria-pressed={active}
                        onClick={() => toggleChip(q, chip.value)}
                        className={`min-h-[58px] rounded-xl border px-4 py-3.5 flex items-center justify-between gap-3 text-left transition-all ${
                          active
                            ? "border-2 border-teal-700 bg-teal-50/50 text-teal-950 font-semibold shadow-sm"
                            : "border-slate-200 bg-white text-slate-800 hover:border-teal-400 hover:bg-slate-50"
                        }`}
                      >
                        <span className="text-base">{language === "hi" ? chip.hi : chip.en}</span>
                        {active ? (
                          <span
                            className="inline-flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-teal-700 text-white"
                            aria-hidden="true"
                          >
                            <Check className="h-3.5 w-3.5" />
                          </span>
                        ) : (
                          <span
                            className="h-5 w-5 shrink-0 rounded-full border border-slate-300 bg-slate-50"
                            aria-hidden="true"
                          />
                        )}
                      </button>
                    );
                  })}
                </div>
              </div>
            )}

            {(q.type === "text" || q.type === "text_with_chips" || q.type === "multi_choice_with_text" || isMulti) && (
              <div className="space-y-2.5 pt-1">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <label htmlFor={`input-${q.key}`} className="text-xs font-semibold text-slate-700">
                    {t.intake.yourWordsLabel}
                  </label>
                  <div className="flex items-center gap-2">
                    {draft.original_text && (
                      <button
                        type="button"
                        onClick={() => {
                          const hasOther = draft.selected.length > 0 || Boolean(draft.choice);
                          updateDraft(q.key, {
                            original_text: "",
                            answer_state: hasOther ? "reported_present" : "not_provided",
                          });
                        }}
                        className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-2.5 py-1 text-xs font-medium text-slate-600 hover:bg-slate-100"
                      >
                        <X className="h-3.5 w-3.5" aria-hidden="true" />
                        <span>{t.intake.clearText}</span>
                      </button>
                    )}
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
                        className={`inline-flex items-center gap-1.5 rounded-xl border px-3.5 py-1.5 text-xs font-semibold transition-colors ${
                          listening
                            ? "border-red-600 bg-red-50 text-red-700"
                            : "border-teal-300 bg-teal-50/70 text-teal-900 hover:bg-teal-100/70"
                        }`}
                      >
                        {listening ? <MicOff className="h-3.5 w-3.5" /> : <Mic className="h-3.5 w-3.5" />}
                        <span>{listening ? t.intake.listening : t.intake.dictate}</span>
                      </button>
                    ) : (
                      <span className="text-[11px] text-slate-400">{t.intake.speechUnsupported}</span>
                    )}
                  </div>
                </div>
                <textarea
                  id={`input-${q.key}`}
                  rows={3}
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
                  placeholder={textareaPlaceholder}
                  className="w-full rounded-xl border border-slate-200 bg-white px-4 py-3 text-base text-slate-900 placeholder:text-slate-400 focus:border-teal-700"
                />
              </div>
            )}
          </>
        )}
      </section>
    );
  };

  return (
    <div className="mx-auto max-w-4xl px-4 py-6 space-y-5">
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
            className="min-h-[48px] rounded-xl border border-slate-300 px-4 py-2 text-sm font-semibold text-slate-700 hover:bg-slate-100"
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
        /* Guided 1-Question-Per-Screen Clickable Interview */
        <div className="space-y-5">
          {/* Top Progress Bar Card */}
          <div className="rounded-2xl border border-slate-200 bg-white px-5 py-4 shadow-sm space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2 text-xs sm:text-sm font-semibold">
              <div className="flex items-center gap-2 text-navy-900">
                <span className="h-2.5 w-2.5 rounded-full bg-teal-600" aria-hidden="true" />
                <span>{activeSectionTitle}</span>
              </div>
              <span className="text-slate-500">
                {answeredQuestionsCount} {t.intake.ofWord} {totalQuestionsCount} {t.intake.answeredWord} (
                {progressPercent}%)
              </span>
            </div>
            <div className="h-2 w-full rounded-full bg-slate-100 overflow-hidden">
              <div
                className="h-full rounded-full bg-teal-600 transition-all duration-300"
                style={{ width: `${progressPercent}%` }}
              />
            </div>

            {/* Compact Section Quick-Jump Pills */}
            <nav aria-label="Interview sections" className="flex flex-wrap gap-1.5 pt-1">
              {sectionNavigationItems.map((sec) => (
                <button
                  key={sec.key}
                  type="button"
                  onClick={() => void handleJumpToSection(sec.key)}
                  className={`rounded-lg px-2.5 py-1 text-xs font-semibold transition-colors ${
                    sec.active
                      ? "bg-teal-700 text-white"
                      : "bg-slate-100 text-slate-700 hover:bg-slate-200"
                  }`}
                >
                  {sec.label}
                </button>
              ))}
            </nav>
          </div>

          {/* Main Active Stage */}
          {stage === "questions" && currentQuestion ? (
            renderSingleQuestionCard(currentQuestion)
          ) : stage === "documents" ? (
            <DocumentManagerPanel encounterId={workspace.encounter_id} allowUpload allowOcrEdit />
          ) : (
            /* Final Review & Submit Screen */
            <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm space-y-5">
              <div className="flex items-start gap-3">
                <CheckCircle2 className="h-7 w-7 text-teal-700 shrink-0 mt-0.5" aria-hidden="true" />
                <div>
                  <h2 className="text-xl font-bold text-navy-900">{t.intake.steps.reviewSubmit}</h2>
                  <p className="text-sm text-slate-600">{t.intake.reviewSubtitle}</p>
                </div>
              </div>

              {groupedReviewSections.map((group) => (
                <div key={group.title} className="rounded-xl border border-slate-200 p-4 space-y-3">
                  <div className="flex items-center justify-between border-b border-slate-100 pb-2">
                    <h3 className="text-base font-bold text-navy-900">{group.title}</h3>
                    <button
                      type="button"
                      onClick={() => {
                        const firstIdx = visibleQuestions.findIndex((vq) => vq.key === group.questions[0]?.key);
                        if (firstIdx >= 0) {
                          setStage("questions");
                          setQuestionIndex(firstIdx);
                        }
                      }}
                      className="rounded-lg border border-teal-700 px-3 py-1 text-xs font-semibold text-teal-800 hover:bg-teal-50"
                    >
                      {t.intake.editSection}
                    </button>
                  </div>
                  <dl className="space-y-2 text-sm">
                    {group.questions.map((q) => {
                      const d = drafts[q.key];
                      const qLabel = language === "hi" ? q.label_hi : q.label_en;
                      const readable = formatReadableAnswer(q, d, language);
                      const stateLabel = d ? t.intake.states[d.answer_state] : t.intake.states.not_provided;
                      const answered = isQuestionAnswered(q, d);
                      const qIdx = visibleQuestions.findIndex((vq) => vq.key === q.key);

                      return (
                        <div
                          key={q.key}
                          className="grid grid-cols-1 sm:grid-cols-12 gap-2 items-center rounded-lg bg-slate-50/70 p-2.5"
                        >
                          <dt className="sm:col-span-5 font-medium text-slate-700">
                            {qLabel}
                            {q.required && !answered && (
                              <span className="ml-1.5 text-xs font-semibold text-red-700">
                                ({t.intake.requiredBadge})
                              </span>
                            )}
                          </dt>
                          <dd className="sm:col-span-6 text-navy-900">
                            <span
                              className={`inline-block rounded-full px-2.5 py-0.5 text-xs font-semibold mr-2 ${
                                answered ? "bg-teal-100 text-teal-900" : "bg-slate-200 text-slate-700"
                              }`}
                            >
                              {stateLabel}
                            </span>
                            <span className={readable ? "font-medium" : "text-slate-500 italic"}>
                              {readable || t.intake.reviewEmpty}
                            </span>
                          </dd>
                          <div className="sm:col-span-1 text-right">
                            {qIdx >= 0 && (
                              <button
                                type="button"
                                onClick={() => {
                                  setStage("questions");
                                  setQuestionIndex(qIdx);
                                }}
                                className="text-xs font-semibold text-teal-700 hover:underline"
                              >
                                {t.intake.editQuestion}
                              </button>
                            )}
                          </div>
                        </div>
                      );
                    })}
                  </dl>
                </div>
              ))}
            </div>
          )}

          {/* Bottom Previous / Next Navigation Bar */}
          <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
            <div className="flex items-center gap-3">
              <button
                type="button"
                disabled={stage === "questions" && safeQuestionIndex === 0}
                onClick={handlePrevious}
                className="inline-flex items-center gap-2 min-h-[48px] rounded-xl border border-slate-200 bg-white px-5 py-2.5 text-sm sm:text-base font-semibold text-navy-900 shadow-sm hover:bg-slate-50 disabled:opacity-45 disabled:cursor-not-allowed"
              >
                <ArrowLeft className="h-4 w-4" aria-hidden="true" />
                <span>{t.intake.previousQuestion}</span>
              </button>
              <button
                type="button"
                onClick={() => void handleWithdrawConsent()}
                className="min-h-[44px] rounded-xl px-3 py-2 text-xs font-semibold text-slate-500 hover:text-red-700"
              >
                {t.intake.withdrawConsent}
              </button>
            </div>

            {stage === "questions" ? (
              <button
                type="button"
                disabled={saving}
                onClick={() => void handleNext()}
                className="inline-flex items-center gap-2 min-h-[48px] rounded-xl bg-teal-700 px-6 py-2.5 text-sm sm:text-base font-bold text-white shadow-sm hover:bg-teal-800 disabled:opacity-60"
              >
                <span>
                  {saving
                    ? t.intake.saving
                    : safeQuestionIndex + 1 < visibleQuestions.length
                      ? t.intake.nextQuestion
                      : t.intake.nextDocuments}
                </span>
                <ArrowRight className="h-4 w-4" aria-hidden="true" />
              </button>
            ) : stage === "documents" ? (
              <button
                type="button"
                disabled={saving}
                onClick={() => void handleNext()}
                className="inline-flex items-center gap-2 min-h-[48px] rounded-xl bg-teal-700 px-6 py-2.5 text-sm sm:text-base font-bold text-white shadow-sm hover:bg-teal-800 disabled:opacity-60"
              >
                <span>{t.intake.nextReview}</span>
                <ArrowRight className="h-4 w-4" aria-hidden="true" />
              </button>
            ) : (
              <button
                type="button"
                disabled={saving}
                onClick={() => void handleFinalSubmit()}
                className="inline-flex items-center gap-2 min-h-[52px] rounded-xl bg-navy-800 px-7 py-3 text-base sm:text-lg font-bold text-white shadow-sm hover:bg-navy-900 disabled:opacity-60"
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
