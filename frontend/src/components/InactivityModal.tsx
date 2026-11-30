import { Clock } from "lucide-react";
import { useAppContext } from "../context/AppContext";

interface InactivityModalProps {
  open: boolean;
  secondsRemaining: number;
  onContinue: () => void;
  onClearNow: () => void;
}

export function InactivityModal({
  open,
  secondsRemaining,
  onContinue,
  onClearNow,
}: InactivityModalProps) {
  const { t } = useAppContext();

  if (!open) return null;

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/60 p-4"
      role="dialog"
      aria-modal="true"
      aria-labelledby="inactivity-modal-title"
    >
      <div className="max-w-md w-full rounded-2xl border border-slate-200 bg-white p-6 shadow-xl">
        <div className="flex items-center gap-3 text-amber-700">
          <Clock className="h-7 w-7 shrink-0" aria-hidden="true" />
          <h2 id="inactivity-modal-title" className="text-xl font-bold text-navy-900">
            {t.inactivity.title}
          </h2>
        </div>
        <p className="mt-3 text-base text-slate-700">
          {t.inactivity.message}{" "}
          <span className="font-bold text-red-700">{secondsRemaining}</span>{" "}
          {t.inactivity.secondsSuffix}
        </p>
        <div className="mt-6 flex flex-col sm:flex-row gap-3">
          <button
            type="button"
            onClick={onContinue}
            className="flex-1 min-h-[48px] rounded-lg bg-teal-700 px-4 py-3 text-base font-semibold text-white hover:bg-teal-800"
          >
            {t.inactivity.stayActive}
          </button>
          <button
            type="button"
            onClick={onClearNow}
            className="min-h-[48px] rounded-lg border border-slate-300 bg-white px-4 py-3 text-base font-semibold text-slate-700 hover:bg-slate-50"
          >
            {t.inactivity.clearNow}
          </button>
        </div>
      </div>
    </div>
  );
}
