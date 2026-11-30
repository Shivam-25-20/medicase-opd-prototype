import { HeartPulse, ShieldAlert } from "lucide-react";
import { Link, Outlet } from "react-router-dom";
import { LanguageToggle } from "../components/LanguageToggle";
import { useAppContext } from "../context/AppContext";

export function PublicLayout() {
  const { t, staffUser, logoutStaff } = useAppContext();

  return (
    <div className="min-h-screen flex flex-col bg-slate-50">
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:fixed focus:top-2 focus:left-2 focus:z-50 rounded-lg bg-teal-700 px-3 py-2 text-xs font-semibold text-white"
      >
        Skip to main content
      </a>
      <div className="bg-navy-900 text-slate-100 text-xs px-4 py-2 border-b border-navy-700 print:hidden">
        <div className="mx-auto max-w-6xl flex items-center gap-2">
          <ShieldAlert className="h-4 w-4 shrink-0 text-teal-400" aria-hidden="true" />
          <span>{t.prototypeBanner}</span>
        </div>
      </div>

      <header className="bg-white border-b border-slate-200 sticky top-0 z-30 print:hidden">
        <div className="mx-auto max-w-6xl px-4 py-3 flex flex-wrap items-center justify-between gap-3">
          <Link to="/" className="flex items-center gap-2.5 text-navy-900">
            <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-teal-700 text-white">
              <HeartPulse className="h-6 w-6" aria-hidden="true" />
            </div>
            <div>
              <div className="text-lg font-bold leading-tight">{t.appName}</div>
              <div className="text-xs text-slate-500">{t.appSubtitle}</div>
            </div>
          </Link>

          <nav className="flex flex-wrap items-center gap-2 sm:gap-3" aria-label="Primary navigation">
            <Link
              to="/"
              className="rounded-lg px-3 py-2 text-sm font-medium text-slate-700 hover:bg-slate-100"
            >
              {t.nav.home}
            </Link>
            <Link
              to="/checkin"
              className="rounded-lg bg-teal-700 px-3.5 py-2 text-sm font-semibold text-white hover:bg-teal-800"
            >
              {t.nav.kioskCheckIn}
            </Link>
            <Link
              to="/queue-display"
              className="rounded-lg px-3 py-2 text-sm font-medium text-slate-700 hover:bg-slate-100"
            >
              {t.nav.queueDisplay}
            </Link>
            {staffUser ? (
              <>
                <Link
                  to="/reception"
                  className="rounded-lg border border-navy-800 px-3.5 py-2 text-sm font-semibold text-navy-900 hover:bg-slate-100"
                >
                  {t.nav.reception}
                </Link>
                <button
                  type="button"
                  onClick={() => void logoutStaff()}
                  className="rounded-lg px-3 py-2 text-sm font-medium text-slate-600 hover:bg-slate-100"
                >
                  {t.nav.signOut}
                </button>
              </>
            ) : (
              <Link
                to="/login"
                className="rounded-lg border border-slate-300 px-3.5 py-2 text-sm font-semibold text-navy-900 hover:bg-slate-100"
              >
                {t.nav.staffLogin}
              </Link>
            )}
            <LanguageToggle />
          </nav>
        </div>
      </header>

      <main id="main-content" className="flex-1">
        <Outlet />
      </main>
    </div>
  );
}
