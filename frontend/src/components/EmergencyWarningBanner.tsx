import { AlertTriangle } from "lucide-react";
import { useAppContext } from "../context/AppContext";
import type { EmergencyNotice } from "../types/api";

export function EmergencyWarningBanner({ notice }: { notice: EmergencyNotice | null | undefined }) {
  const { language, t } = useAppContext();

  if (!notice || !notice.has_active_warning) {
    return null;
  }

  const disclaimer = language === "hi" ? notice.disclaimer_hi : notice.disclaimer_en;

  return (
    <div
      role="alert"
      aria-live="assertive"
      className="rounded-xl border-2 border-red-600 bg-red-50 p-5 text-red-950 shadow-sm"
    >
      <div className="flex items-start gap-3">
        <AlertTriangle className="h-7 w-7 shrink-0 text-red-700 mt-0.5" aria-hidden="true" />
        <div className="space-y-2">
          <h2 className="text-lg font-bold text-red-900">{t.warnings.emergencyTitle}</h2>
          <p className="text-base font-medium leading-relaxed">{disclaimer}</p>
          <ul className="list-disc pl-5 text-sm font-semibold text-red-900 space-y-1">
            {notice.warnings.map((w) => (
              <li key={w.id}>{language === "hi" && w.title_hi ? w.title_hi : w.title}</li>
            ))}
          </ul>
          <p className="inline-block rounded-md bg-red-700 px-3 py-1.5 text-sm font-semibold text-white">
            {t.warnings.emergencyAction}
          </p>
        </div>
      </div>
    </div>
  );
}
