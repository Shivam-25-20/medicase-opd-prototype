import { CheckCircle2, Edit3 } from "lucide-react";
import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { InactivityModal } from "../components/InactivityModal";
import { LanguageToggle } from "../components/LanguageToggle";
import { useAppContext } from "../context/AppContext";
import { useInactivityTimer } from "../hooks/useInactivityTimer";
import { apiClient, extractApiErrorMessage } from "../services/api";
import type { ApiEnvelope, PatientEncounterStatus } from "../types/api";

export function KioskStatusPage() {
  const { encounterId } = useParams<{ encounterId: string }>();
  const navigate = useNavigate();
  const { t, language, clearKioskSession, kioskSession } = useAppContext();

  const [statusData, setStatusData] = useState<PatientEncounterStatus | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const finishAndClear = () => {
    clearKioskSession();
    navigate("/checkin", { replace: true });
  };

  const { showWarning, secondsRemaining, resetActivity } = useInactivityTimer({
    enabled: statusData !== null,
    timeoutSeconds: kioskSession?.kiosk_inactivity_timeout_seconds ?? 90,
    warningSeconds: kioskSession?.kiosk_warning_seconds ?? 15,
    onTimeout: finishAndClear,
  });

  useEffect(() => {
    async function fetchStatus() {
      if (!encounterId) return;
      try {
        const res = await apiClient.get<ApiEnvelope<PatientEncounterStatus>>(
          `/intake/encounters/${encounterId}/status`
        );
        setStatusData(res.data.data);
      } catch (err) {
        setErrorMsg(extractApiErrorMessage(err));
      }
    }
    void fetchStatus();
  }, [encounterId]);

  if (errorMsg) {
    return (
      <div className="mx-auto max-w-xl px-4 py-12 space-y-4">
        <div role="alert" className="rounded-xl border border-red-200 bg-red-50 p-4 text-red-900">
          {errorMsg}
        </div>
        <button
          type="button"
          onClick={finishAndClear}
          className="min-h-[48px] rounded-xl bg-teal-700 px-5 py-2.5 font-semibold text-white"
        >
          {t.statusPage.finishKiosk}
        </button>
      </div>
    );
  }

  if (!statusData) {
    return <div className="mx-auto max-w-xl px-4 py-12 text-center text-slate-600">Loading status...</div>;
  }

  return (
    <div className="mx-auto max-w-2xl px-4 py-8 space-y-6">
      <div className="flex justify-end">
        <LanguageToggle size="lg" />
      </div>

      {statusData.has_emergency_warning && (
        <div role="alert" className="rounded-xl border-2 border-red-600 bg-red-50 p-5 text-red-950 space-y-2">
          <div className="font-bold text-red-900">{t.warnings.emergencyTitle}</div>
          <p className="text-base">
            {language === "hi" ? statusData.emergency_disclaimer_hi : statusData.emergency_disclaimer_en}
          </p>
        </div>
      )}

      <section className="rounded-2xl border border-slate-200 bg-white p-6 sm:p-8 shadow-sm space-y-6">
        <div className="flex items-start gap-3">
          <CheckCircle2 className="h-9 w-9 text-teal-700 shrink-0" aria-hidden="true" />
          <div>
            <h1 className="text-2xl font-bold text-navy-900">{t.statusPage.title}</h1>
            <p className="mt-1 text-base text-slate-600">{t.statusPage.subtitle}</p>
          </div>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 rounded-xl bg-slate-50 border border-slate-200 p-5">
          <div>
            <div className="text-xs font-semibold uppercase text-slate-500">{t.statusPage.tokenNumber}</div>
            <div className="text-3xl font-extrabold text-teal-800">{statusData.token_display}</div>
          </div>
          <div>
            <div className="text-xs font-semibold uppercase text-slate-500">{t.statusPage.department}</div>
            <div className="text-lg font-bold text-navy-900">
              {language === "hi" ? statusData.department_name_hi : statusData.department_name}
            </div>
            <div className="text-sm text-slate-600">
              {t.statusPage.room}: {statusData.room_number || "OPD"}
            </div>
          </div>
          <div>
            <div className="text-xs font-semibold uppercase text-slate-500">{t.statusPage.intakeStatus}</div>
            <div className="text-base font-semibold text-navy-900">{statusData.status}</div>
          </div>
          <div>
            <div className="text-xs font-semibold uppercase text-slate-500">{t.statusPage.answeredCount}</div>
            <div className="text-base font-semibold text-navy-900">{statusData.answered_count}</div>
          </div>
        </div>

        <p className="text-sm text-teal-900 bg-teal-50 border border-teal-200 rounded-xl px-4 py-3">
          {t.statusPage.submittedNotice}
        </p>

        <div className="flex flex-col sm:flex-row gap-3">
          {["registered", "kiosk_in_progress", "intake_completed"].includes(statusData.status) && (
            <button
              type="button"
              onClick={() => navigate(`/kiosk/intake/${statusData.encounter_id}`)}
              className="inline-flex items-center justify-center gap-2 min-h-[52px] rounded-xl border border-navy-800 px-5 py-3 text-base font-semibold text-navy-900 hover:bg-slate-50"
            >
              <Edit3 className="h-4 w-4" aria-hidden="true" />
              <span>{t.statusPage.editAnswers}</span>
            </button>
          )}
          <button
            type="button"
            onClick={finishAndClear}
            className="flex-1 min-h-[52px] rounded-xl bg-teal-700 px-6 py-3 text-base font-bold text-white hover:bg-teal-800"
          >
            {t.statusPage.finishKiosk}
          </button>
        </div>
      </section>

      <InactivityModal
        open={showWarning}
        secondsRemaining={secondsRemaining}
        onContinue={resetActivity}
        onClearNow={finishAndClear}
      />
    </div>
  );
}
