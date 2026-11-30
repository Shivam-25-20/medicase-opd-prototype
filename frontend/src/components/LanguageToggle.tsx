import { Languages } from "lucide-react";
import { useAppContext } from "../context/AppContext";
import type { LanguageCode } from "../types/api";

interface LanguageToggleProps {
  onChangeLanguage?: (lang: LanguageCode) => void;
  size?: "sm" | "lg";
}

export function LanguageToggle({ onChangeLanguage, size = "sm" }: LanguageToggleProps) {
  const { language, setLanguage, t } = useAppContext();

  const handleSelect = (next: LanguageCode) => {
    setLanguage(next);
    if (onChangeLanguage) {
      onChangeLanguage(next);
    }
  };

  const btnBase =
    size === "lg"
      ? "px-4 py-2.5 text-base font-semibold min-h-[48px]"
      : "px-3 py-1.5 text-xs font-semibold";

  return (
    <div
      className="inline-flex items-center gap-1 rounded-lg border border-slate-300 bg-white p-1"
      role="group"
      aria-label={t.nav.languageLabel}
    >
      <Languages className="ml-1.5 h-4 w-4 text-teal-700" aria-hidden="true" />
      <button
        type="button"
        aria-pressed={language === "en"}
        onClick={() => handleSelect("en")}
        className={`${btnBase} rounded-md transition-colors ${
          language === "en" ? "bg-navy-800 text-white" : "text-slate-700 hover:bg-slate-100"
        }`}
      >
        {t.nav.english}
      </button>
      <button
        type="button"
        aria-pressed={language === "hi"}
        onClick={() => handleSelect("hi")}
        className={`${btnBase} rounded-md transition-colors ${
          language === "hi" ? "bg-teal-700 text-white" : "text-slate-700 hover:bg-slate-100"
        }`}
      >
        {t.nav.hindi}
      </button>
    </div>
  );
}
