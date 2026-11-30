import { KeyRound, QrCode, ShieldCheck } from "lucide-react";
import { useEffect, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { InactivityModal } from "../components/InactivityModal";
import { LanguageToggle } from "../components/LanguageToggle";
import { useAppContext } from "../context/AppContext";
import { useInactivityTimer } from "../hooks/useInactivityTimer";
import { apiClient, extractApiErrorMessage } from "../services/api";
import type { ApiEnvelope, KioskRedeemResponse } from "../types/api";

export function KioskCheckInPage() {
  const { t, startKioskSession, clearKioskSession, staffUser } = useAppContext();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();

  const [visitCode, setVisitCode] = useState(searchParams.get("code") || "");
  const [qrToken, setQrToken] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  // Staff-unlocked kiosk modal state
  const [showStaffUnlock, setShowStaffUnlock] = useState(false);
  const [staffPin, setStaffPin] = useState("");
  const [staffUnlocked, setStaffUnlocked] = useState<{ auto_lock_seconds: number; warning_seconds: number } | null>(
    null
  );
  const [unlockError, setUnlockError] = useState<string | null>(null);

  useEffect(() => {
    clearKioskSession();
  }, [clearKioskSession]);

  const { showWarning, secondsRemaining, resetActivity } = useInactivityTimer({
    enabled: staffUnlocked !== null,
    timeoutSeconds: staffUnlocked?.auto_lock_seconds ?? 90,
    warningSeconds: staffUnlocked?.warning_seconds ?? 15,
    onTimeout: () => {
      setStaffUnlocked(null);
      setShowStaffUnlock(false);
      setStaffPin("");
    },
  });

  const handleRedeem = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMsg(null);
    if (!visitCode.trim() && !qrToken.trim()) {
      setErrorMsg(t.checkin.validationMissing);
      return;
    }
    setSubmitting(true);
    try {
      const res = await apiClient.post<ApiEnvelope<KioskRedeemResponse>>("/kiosk/redeem", {
        visit_code: visitCode.trim() || null,
        qr_token: qrToken.trim() || null,
      });
      const session = res.data.data;
      startKioskSession(session);
      navigate(`/kiosk/intake/${session.encounter_id}`);
    } catch (err) {
      setErrorMsg(extractApiErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  };

  const handleStaffUnlock = async (e: React.FormEvent) => {
    e.preventDefault();
    setUnlockError(null);
    try {
      const res = await apiClient.post<
        ApiEnvelope<{ unlocked: boolean; auto_lock_seconds: number; warning_seconds: number }>
      >("/kiosk/staff-unlock", { staff_pin: staffPin.trim() });
      setStaffUnlocked({
        auto_lock_seconds: res.data.data.auto_lock_seconds,
        warning_seconds: res.data.data.warning_seconds,
      });
      setStaffPin("");
    } catch (err) {
      setUnlockError(extractApiErrorMessage(err));
    }
  };

  return (
    <div className="mx-auto max-w-2xl px-4 py-8 space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <LanguageToggle size="lg" />
        <button
          type="button"
          onClick={() => {
            setShowStaffUnlock((prev) => !prev);
            setUnlockError(null);
          }}
          className="inline-flex items-center gap-2 min-h-[48px] rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-semibold text-navy-900 hover:bg-slate-100"
        >
          <ShieldCheck className="h-4 w-4 text-teal-700" aria-hidden="true" />
          <span>{t.checkin.staffUnlockButton}</span>
        </button>
      </div>

      {staffUnlocked && (
        <div className="rounded-xl border-2 border-navy-800 bg-navy-900 p-5 text-white space-y-3">
          <div className="flex items-center justify-between">
            <span className="font-bold text-teal-300">{t.checkin.unlockedSuccess}</span>
            <button
              type="button"
              onClick={() => setStaffUnlocked(null)}
              className="rounded-lg bg-white px-3 py-1.5 text-xs font-semibold text-navy-900"
            >
              Return to Patient Kiosk Mode
            </button>
          </div>
          <div className="flex gap-3">
            <button
              type="button"
              onClick={() => navigate("/reception")}
              className="rounded-lg bg-teal-700 px-4 py-2 text-sm font-semibold text-white hover:bg-teal-800"
            >
              {t.nav.reception}
            </button>
          </div>
        </div>
      )}

      {showStaffUnlock && !staffUnlocked && (
        <form
          onSubmit={handleStaffUnlock}
          className="rounded-xl border border-slate-300 bg-white p-5 shadow-sm space-y-3"
        >
          <h2 className="text-base font-bold text-navy-900">{t.checkin.staffUnlockTitle}</h2>
          <p className="text-xs text-slate-600">{t.checkin.staffUnlockNote}</p>
          {!staffUser && (
            <p className="text-xs font-semibold text-amber-800">
              Sign in as staff first on the Staff Sign In page before unlocking kiosk staff controls.
            </p>
          )}
          {unlockError && (
            <div role="alert" className="rounded bg-red-50 px-3 py-2 text-xs text-red-800 border border-red-200">
              {unlockError}
            </div>
          )}
          <div className="flex flex-wrap gap-3 items-end">
            <div className="flex-1 min-w-[180px]">
              <label htmlFor="staff-pin" className="block text-xs font-semibold text-slate-700">
                {t.checkin.staffPinLabel}
              </label>
              <input
                id="staff-pin"
                type="password"
                inputMode="numeric"
                value={staffPin}
                onChange={(e) => setStaffPin(e.target.value)}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-base"
              />
            </div>
            <button
              type="submit"
              className="min-h-[44px] rounded-lg bg-navy-800 px-4 py-2 text-sm font-semibold text-white hover:bg-navy-900"
            >
              {t.checkin.unlockAction}
            </button>
          </div>
        </form>
      )}

      <section className="rounded-2xl border border-slate-200 bg-white p-6 sm:p-8 shadow-sm space-y-6">
        <div className="flex items-start gap-3">
          <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-xl bg-teal-700 text-white">
            <KeyRound className="h-6 w-6" aria-hidden="true" />
          </div>
          <div>
            <h1 className="text-2xl sm:text-3xl font-bold text-navy-900">{t.checkin.title}</h1>
            <p className="mt-1.5 text-base text-slate-600">{t.checkin.subtitle}</p>
          </div>
        </div>

        {errorMsg && (
          <div
            role="alert"
            id="checkin-error"
            className="rounded-xl border border-red-300 bg-red-50 px-4 py-3 text-base font-medium text-red-900"
          >
            {errorMsg}
          </div>
        )}

        <form onSubmit={handleRedeem} className="space-y-5" noValidate>
          <div>
            <label htmlFor="visit-code-input" className="block text-base font-semibold text-navy-900">
              {t.checkin.codeLabel}
            </label>
            <input
              id="visit-code-input"
              type="text"
              value={visitCode}
              onChange={(e) => setVisitCode(e.target.value.toUpperCase())}
              placeholder={t.checkin.codePlaceholder}
              aria-describedby={errorMsg ? "checkin-error" : undefined}
              className="mt-2 block w-full min-h-[56px] rounded-xl border-2 border-slate-300 px-4 py-3 text-2xl font-mono font-bold tracking-widest text-navy-900 focus:border-teal-700"
            />
          </div>

          <div>
            <label htmlFor="qr-token-input" className="flex items-center gap-2 text-sm font-semibold text-slate-700">
              <QrCode className="h-4 w-4 text-teal-700" aria-hidden="true" />
              <span>{t.checkin.qrLabel}</span>
            </label>
            <input
              id="qr-token-input"
              type="text"
              value={qrToken}
              onChange={(e) => setQrToken(e.target.value)}
              placeholder={t.checkin.qrPlaceholder}
              className="mt-1.5 block w-full min-h-[48px] rounded-xl border border-slate-300 px-4 py-2.5 text-sm font-mono text-slate-800"
            />
          </div>

          <button
            type="submit"
            disabled={submitting}
            className="w-full min-h-[56px] rounded-xl bg-teal-700 px-6 py-3.5 text-lg font-bold text-white hover:bg-teal-800 disabled:opacity-60"
          >
            {submitting ? t.checkin.submitting : t.checkin.submitButton}
          </button>
        </form>

        <p className="text-sm text-slate-500 text-center pt-2 border-t border-slate-100">{t.checkin.needHelp}</p>
      </section>

      <InactivityModal
        open={showWarning}
        secondsRemaining={secondsRemaining}
        onContinue={resetActivity}
        onClearNow={() => {
          setStaffUnlocked(null);
          setShowStaffUnlock(false);
        }}
      />
    </div>
  );
}
