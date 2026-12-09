import React, { useEffect, useMemo, useState } from 'react';
import { useParams, useNavigate, Link } from 'react-router-dom';
import {
  Clock,
  ArrowRight,
  ArrowLeft,
  CheckCircle2,
  AlertCircle,
  AlertTriangle,
} from 'lucide-react';
import { useLanguage } from '../hooks/useLanguage';
import { api, setKioskToken } from '../services/api';
import { EncounterDetail, RedFlagAlert } from '../types';
import { QuestionCard, QuestionInputMethod } from '../components/patient/QuestionCard';
import { EmergencyAlertModal } from '../components/common/EmergencyAlertModal';

interface FlattenedQuestion {
  sectionId: string;
  sectionTitleEn: string;
  sectionTitleHi: string;
  questionNumber: number;
  question: any;
}

function buildQuestionPages(sections: any[]): FlattenedQuestion[][] {
  const flat: FlattenedQuestion[] = [];
  let qNum = 1;

  sections.forEach((sec) => {
    (sec.questions || []).forEach((q: any) => {
      flat.push({
        sectionId: sec.id,
        sectionTitleEn: sec.title_en,
        sectionTitleHi: sec.title_hi,
        questionNumber: qNum++,
        question: q,
      });
    });
  });

  const total = flat.length;
  if (total === 0) return [];

  // Target 4-5 questions per page with balanced group sizes
  const numPages = total <= 5 ? 1 : Math.ceil(total / 5);
  const baseSize = Math.floor(total / numPages);
  const remainder = total % numPages;

  const pages: FlattenedQuestion[][] = [];
  let cursor = 0;
  for (let i = 0; i < numPages; i++) {
    const size = baseSize + (i < remainder ? 1 : 0);
    pages.push(flat.slice(cursor, cursor + size));
    cursor += size;
  }
  return pages;
}

export const GuidedInterviewPage: React.FC = () => {
  const { encounterId } = useParams<{ encounterId: string }>();
  const navigate = useNavigate();
  const { language, t } = useLanguage();

  const [encounter, setEncounter] = useState<EncounterDetail | null>(null);
  const [sections, setSections] = useState<any[]>([]);
  const [currentPageIndex, setCurrentPageIndex] = useState(0);
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [inputMethods, setInputMethods] = useState<Record<string, QuestionInputMethod>>({});
  const [isLoading, setIsLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [isReviewMode, setIsReviewMode] = useState(false);
  const [validationError, setValidationError] = useState<string | null>(null);

  const [redFlagAlerts, setRedFlagAlerts] = useState<RedFlagAlert[]>([]);
  const [showRedFlagModal, setShowRedFlagModal] = useState(false);

  useEffect(() => {
    if (!encounterId) return;

    setIsLoading(true);
    setLoadError(null);
    Promise.all([
      api.getEncounter(Number(encounterId)),
      api.getEncounterAnswers(Number(encounterId)),
    ])
      .then(([encData, existingAnswers]) => {
        setEncounter(encData);

        if (existingAnswers && existingAnswers.length > 0) {
          const map: Record<string, string> = {};
          const methodMap: Record<string, QuestionInputMethod> = {};
          existingAnswers.forEach((a) => {
            map[a.question_id] = a.answer_value;
            methodMap[a.question_id] = a.input_method;
          });
          setAnswers(map);
          setInputMethods(methodMap);
        }

        return api.getInterviewFlow(encData.language);
      })
      .then((flowData) => {
        setSections(flowData);
      })
      .catch((err: any) => {
        console.error('Failed to load interview state:', err);
        setLoadError(err.message || 'Could not load interview session.');
      })
      .finally(() => setIsLoading(false));
  }, [encounterId]);

  const pages = useMemo(() => buildQuestionPages(sections), [sections]);
  const totalPages = pages.length;
  const activePageQuestions = pages[currentPageIndex] || [];

  const totalQuestions = useMemo(
    () => sections.reduce((acc, sec) => acc + (sec.questions ? sec.questions.length : 0), 0),
    [sections]
  );

  const answeredCount = Object.values(answers).filter((v) => v && v.trim().length > 0).length;
  const progressPercent =
    totalQuestions > 0 ? Math.min(Math.round((answeredCount / totalQuestions) * 100), 100) : 0;

  const scrollToTop = () => {
    if (typeof window !== 'undefined' && typeof window.scrollTo === 'function') {
      window.scrollTo({ top: 0, behavior: 'smooth' });
    }
  };

  const handleAnswerChange = (
    questionId: string,
    val: string,
    method: QuestionInputMethod = 'touch_choice'
  ) => {
    setValidationError(null);
    setAnswers((prev) => {
      const next = { ...prev };
      if (!val || !val.trim()) {
        delete next[questionId];
      } else {
        next[questionId] = val;
      }
      return next;
    });
    setInputMethods((prev) => ({
      ...prev,
      [questionId]: method,
    }));
  };

  const handleNextPage = () => {
    const missingRequired = activePageQuestions.filter(
      (item) => item.question.required && !(answers[item.question.id] || '').trim()
    );

    if (missingRequired.length > 0) {
      const labels = missingRequired
        .map((m) => `Q${m.questionNumber}`)
        .join(', ');
      setValidationError(
        language === 'hi'
          ? `कृपया आगे बढ़ने से पहले आवश्यक प्रश्न (${labels}) भरें।`
          : `Please answer the required questions (${labels}) before continuing.`
      );
      return;
    }

    setValidationError(null);
    if (currentPageIndex < totalPages - 1) {
      setCurrentPageIndex((prev) => prev + 1);
    } else {
      setIsReviewMode(true);
    }
    scrollToTop();
  };

  const handlePrevPage = () => {
    setValidationError(null);
    if (isReviewMode) {
      setIsReviewMode(false);
      scrollToTop();
      return;
    }
    if (currentPageIndex > 0) {
      setCurrentPageIndex((prev) => prev - 1);
      scrollToTop();
    }
  };

  const jumpToPage = (pageIdx: number) => {
    setValidationError(null);
    setIsReviewMode(false);
    setCurrentPageIndex(pageIdx);
    scrollToTop();
  };

  const handleSubmitAllAnswers = async () => {
    if (!encounter) return;

    const missingPageIdx = pages.findIndex((pg) =>
      pg.some((item) => item.question.required && !(answers[item.question.id] || '').trim())
    );
    if (missingPageIdx !== -1) {
      const missingLabels = pages[missingPageIdx]
        .filter((item) => item.question.required && !(answers[item.question.id] || '').trim())
        .map((m) => `Q${m.questionNumber}`)
        .join(', ');
      setIsReviewMode(false);
      setCurrentPageIndex(missingPageIdx);
      setValidationError(
        language === 'hi'
          ? `जमा करने से पहले कृपया आवश्यक प्रश्न (${missingLabels}) भरें।`
          : `Please complete the required questions (${missingLabels}) before submitting.`
      );
      scrollToTop();
      return;
    }

    setIsSubmitting(true);
    try {
      const batchList: any[] = [];
      const clearedQuestionIds: string[] = [];
      sections.forEach((sec) => {
        if (sec.questions) {
          sec.questions.forEach((q: any) => {
            const val = (answers[q.id] || '').trim();
            if (val) {
              batchList.push({
                section: sec.id,
                question_id: q.id,
                question_text_en: q.text_en,
                question_text_hi: q.text_hi,
                answer_value: val,
                input_method: inputMethods[q.id] || 'touch_choice',
              });
            } else {
              clearedQuestionIds.push(q.id);
            }
          });
        }
      });

      const response = await api.submitInterviewAnswers(
        encounter.id,
        batchList,
        clearedQuestionIds
      );

      if (
        response.red_flag_evaluation &&
        response.red_flag_evaluation.has_red_flags &&
        response.red_flag_evaluation.alerts.length > 0
      ) {
        setRedFlagAlerts(response.red_flag_evaluation.alerts);
        setShowRedFlagModal(true);
      } else {
        navigate(`/kiosk/documents/${encounter.id}`);
      }
    } catch (err: any) {
      alert(err.message || 'Failed to submit answers.');
    } finally {
      setIsSubmitting(false);
    }
  };

  if (isLoading) {
    return (
      <div className="text-center py-20">
        <Clock className="w-8 h-8 text-brand-600 animate-spin mx-auto mb-3" />
        <p className="text-sm font-semibold text-slate-600">{t.common.loading}</p>
      </div>
    );
  }

  if (loadError || !encounter) {
    return (
      <div className="max-w-md mx-auto bg-white p-8 rounded-2xl border border-slate-200 text-center space-y-4">
        <AlertTriangle className="w-10 h-10 text-emergency-500 mx-auto" />
        <h3 className="text-base font-bold text-slate-900">Unable to Open Interview</h3>
        <p className="text-xs text-slate-500">{loadError || 'Interview session is unavailable or expired.'}</p>
        <Link
          to="/kiosk"
          onClick={() => setKioskToken(null)}
          className="inline-block px-4 py-2 bg-brand-700 text-white rounded-xl text-xs font-bold"
        >
          Return to Kiosk Check-In
        </Link>
      </div>
    );
  }

  const firstQ = activePageQuestions[0]?.questionNumber || 1;
  const lastQ = activePageQuestions[activePageQuestions.length - 1]?.questionNumber || totalQuestions;

  return (
    <div className="space-y-6">
      <EmergencyAlertModal
        isOpen={showRedFlagModal}
        alerts={redFlagAlerts}
        onDismiss={() => {
          setShowRedFlagModal(false);
          navigate(`/kiosk/documents/${encounter.id}`);
        }}
      />

      {/* Top Step Navigation & Progress Bar */}
      <div className="bg-white rounded-2xl border border-slate-200 p-4 sm:p-5 shadow-2xs space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2 text-xs font-bold text-slate-700">
          <span className="flex items-center gap-2">
            <span className="w-2.5 h-2.5 rounded-full bg-brand-500"></span>
            {isReviewMode
              ? t.interview.reviewAnswersTitle
              : `${t.interview.page} ${currentPageIndex + 1} ${t.interview.of} ${totalPages} • ${t.interview.questions} ${firstQ}–${lastQ} ${t.interview.of} ${totalQuestions}`}
          </span>
          <span className="text-slate-500">
            {answeredCount} {t.interview.of} {totalQuestions} answered ({progressPercent}%)
          </span>
        </div>

        <div className="w-full bg-slate-100 rounded-full h-2 overflow-hidden">
          <div
            className="bg-brand-600 h-2 rounded-full transition-all duration-300"
            style={{ width: `${progressPercent}%` }}
          ></div>
        </div>

        {/* Grouped Page Pills */}
        <div className="flex flex-wrap items-center gap-2 pt-1">
          {pages.map((pg, idx) => {
            const isActive = !isReviewMode && idx === currentPageIndex;
            const pgAnswered = pg.filter((item) => (answers[item.question.id] || '').trim()).length;
            return (
              <button
                key={idx}
                type="button"
                onClick={() => jumpToPage(idx)}
                className={`px-3 py-1.5 rounded-lg text-xs font-semibold border transition-all ${
                  isActive
                    ? 'bg-brand-700 text-white border-brand-700 shadow-2xs'
                    : pgAnswered === pg.length
                    ? 'bg-emerald-50 text-emerald-800 border-emerald-200 hover:bg-emerald-100'
                    : 'bg-slate-50 text-slate-600 border-slate-200 hover:bg-slate-100'
                }`}
              >
                {t.interview.page} {idx + 1} ({pgAnswered}/{pg.length})
              </button>
            );
          })}
          <button
            type="button"
            onClick={() => {
              setIsReviewMode(true);
              scrollToTop();
            }}
            className={`px-3 py-1.5 rounded-lg text-xs font-semibold border transition-all ${
              isReviewMode
                ? 'bg-brand-700 text-white border-brand-700 shadow-2xs'
                : 'bg-slate-50 text-slate-600 border-slate-200 hover:bg-slate-100'
            }`}
          >
            {language === 'hi' ? 'समीक्षा' : 'Review'}
          </button>
        </div>
      </div>

      {validationError && (
        <div
          role="alert"
          className="bg-amber-50 border border-amber-300 text-amber-900 px-4 py-3 rounded-xl text-xs sm:text-sm font-semibold flex items-center gap-2"
        >
          <AlertCircle className="w-4 h-4 text-amber-700 shrink-0" />
          <span>{validationError}</span>
        </div>
      )}

      {/* Multi-Question Page (4-5 questions together) OR Final Review Screen */}
      {!isReviewMode ? (
        <div className="space-y-5">
          {activePageQuestions.map((item) => (
            <QuestionCard
              key={item.question.id}
              question={item.question}
              questionNumber={item.questionNumber}
              sectionLabel={language === 'hi' ? item.sectionTitleHi : item.sectionTitleEn}
              value={answers[item.question.id] || ''}
              onChange={(val, method) => handleAnswerChange(item.question.id, val, method)}
            />
          ))}
        </div>
      ) : (
        <div className="bg-white rounded-2xl border border-slate-200 p-6 sm:p-8 space-y-6 shadow-sm">
          <div className="border-b border-slate-100 pb-4">
            <h3 className="text-lg sm:text-xl font-black text-slate-900">
              {t.interview.reviewAnswersTitle}
            </h3>
            <p className="text-xs sm:text-sm text-slate-500 mt-1">
              {language === 'hi'
                ? 'कृपया नीचे दिए गए उत्तरों की जांच करें। आप किसी भी समूह पर वापस जाकर उत्तर बदल सकते हैं।'
                : 'Please verify your answers below before uploading medical documents or generating your summary.'}
            </p>
          </div>

          <div className="space-y-4 max-h-[32rem] overflow-y-auto pr-2">
            {pages.map((pg, pageIdx) => {
              const hasAny = pg.some((item) => answers[item.question.id]);
              return (
                <div
                  key={pageIdx}
                  className="bg-slate-50 rounded-xl p-4 border border-slate-200 text-xs sm:text-sm space-y-2.5"
                >
                  <div className="flex items-center justify-between border-b border-slate-200/80 pb-2">
                    <h4 className="font-bold text-slate-900">
                      {t.interview.page} {pageIdx + 1} ({t.interview.questions} {pg[0]?.questionNumber}–{pg[pg.length - 1]?.questionNumber})
                    </h4>
                    <button
                      type="button"
                      onClick={() => jumpToPage(pageIdx)}
                      className="text-xs font-bold text-brand-700 hover:text-brand-900 underline"
                    >
                      {t.interview.editAnswer}
                    </button>
                  </div>

                  {!hasAny ? (
                    <p className="text-xs text-slate-400 italic">
                      {language === 'hi' ? 'कोई उत्तर दर्ज नहीं' : 'No answers recorded in this group'}
                    </p>
                  ) : (
                    pg.map((item) => {
                      const ans = answers[item.question.id];
                      if (!ans) return null;
                      return (
                        <div key={item.question.id} className="flex flex-col sm:flex-row sm:justify-between sm:items-start gap-1 sm:gap-4 py-1">
                          <span className="text-slate-600 font-medium sm:max-w-sm">
                            Q{item.questionNumber}. {language === 'hi' ? item.question.text_hi : item.question.text_en}
                          </span>
                          <span className="font-bold text-slate-900 sm:text-right">
                            {ans}
                          </span>
                        </div>
                      );
                    })
                  )}
                </div>
              );
            })}
          </div>

          <button
            type="button"
            disabled={isSubmitting}
            onClick={handleSubmitAllAnswers}
            className="w-full py-4 rounded-xl font-bold text-sm sm:text-base text-white bg-brand-700 hover:bg-brand-800 shadow-sm flex items-center justify-center gap-2 active:scale-98 transition-all"
          >
            <CheckCircle2 className="w-5 h-5" />
            <span>{isSubmitting ? t.common.loading : t.interview.confirmSubmitBtn}</span>
          </button>
        </div>
      )}

      {/* Bottom Pagination Controls */}
      <div className="flex items-center justify-between pt-2">
        <button
          type="button"
          onClick={handlePrevPage}
          disabled={currentPageIndex === 0 && !isReviewMode}
          className="px-5 py-3 rounded-xl text-xs sm:text-sm font-bold text-slate-700 bg-white hover:bg-slate-100 border border-slate-200 disabled:opacity-40 disabled:cursor-not-allowed flex items-center gap-1.5 transition-colors shadow-2xs"
        >
          <ArrowLeft className="w-4 h-4" />
          <span>{t.interview.prevBtn}</span>
        </button>

        {!isReviewMode && (
          <button
            type="button"
            onClick={handleNextPage}
            className="px-6 py-3 rounded-xl text-xs sm:text-sm font-bold text-white bg-brand-700 hover:bg-brand-800 shadow-xs flex items-center gap-2 transition-all active:scale-95"
          >
            <span>
              {currentPageIndex < totalPages - 1
                ? t.interview.nextGroupBtn
                : t.interview.reviewBtn}
            </span>
            <ArrowRight className="w-4 h-4" />
          </button>
        )}
      </div>
    </div>
  );
};
