import {
  Activity,
  BarChart3,
  ClipboardList,
  HeartPulse,
  LogOut,
  MonitorCheck,
  PlugZap,
  Shield,
  ShieldAlert,
  Stethoscope,
  Tv,
  UserCheck,
} from "lucide-react";
import { Link, Outlet, useLocation } from "react-router-dom";
import { LanguageToggle } from "../components/LanguageToggle";
import { useAppContext } from "../context/AppContext";

export function StaffLayout() {
  const { t, staffUser, logoutStaff } = useAppContext();
  const location = useLocation();

  const navItems = [
    ...(staffUser && ["receptionist", "admin"].includes(staffUser.role)
      ? [{ to: "/reception", label: t.nav.reception, icon: ClipboardList }]
      : []),
    ...(staffUser && ["triage_nurse", "doctor", "admin"].includes(staffUser.role)
      ? [{ to: "/nurse", label: t.nav.nurseTriage, icon: Activity }]
      : []),
    ...(staffUser && ["doctor", "admin"].includes(staffUser.role)
      ? [
          { to: "/doctor", label: t.nav.doctorDesk, icon: Stethoscope },
          { to: "/analytics", label: t.nav.analytics, icon: BarChart3 },
        ]
      : []),
    ...(staffUser && staffUser.role === "admin"
      ? [{ to: "/admin", label: t.nav.adminConsole, icon: Shield }]
      : []),
    { to: "/integrations", label: t.nav.integrations, icon: PlugZap },
    { to: "/queue-display", label: t.nav.queueDisplay, icon: Tv },
    { to: "/checkin", label: t.nav.kioskCheckIn, icon: MonitorCheck },
  ];

  const activeNav = navItems.find((item) => location.pathname.startsWith(item.to));

  return (
    <div className="min-h-screen flex flex-col bg-slate-50">
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:fixed focus:top-2 focus:left-2 focus:z-50 rounded-lg bg-teal-700 px-3 py-2 text-xs font-semibold text-white"
      >
        Skip to main content
      </a>
      <div className="bg-navy-900 text-slate-100 text-xs px-4 py-1.5 flex items-center gap-2 print:hidden">
        <ShieldAlert className="h-3.5 w-3.5 shrink-0 text-teal-400" aria-hidden="true" />
        <span>{t.prototypeBanner}</span>
      </div>

      <div className="flex-1 flex flex-col md:flex-row">
        <aside className="w-full md:w-64 bg-navy-900 text-slate-100 flex flex-col print:hidden">
          <div className="p-4 border-b border-navy-700 flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-teal-600 text-white">
              <HeartPulse className="h-5 w-5" aria-hidden="true" />
            </div>
            <div>
              <div className="font-bold text-white">{t.appName}</div>
              <div className="text-[11px] text-slate-300">OPD Staff Workspace</div>
            </div>
          </div>

          <nav className="flex-1 p-3 flex flex-wrap md:flex-col gap-1" aria-label="Staff navigation">
            {navItems.map((item) => {
              const Icon = item.icon;
              const active = location.pathname.startsWith(item.to);
              return (
                <Link
                  key={item.to}
                  to={item.to}
                  className={`flex items-center gap-2.5 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors ${
                    active
                      ? "bg-teal-700 text-white"
                      : "text-slate-200 hover:bg-navy-800 hover:text-white"
                  }`}
                >
                  <Icon className="h-4 w-4" aria-hidden="true" />
                  <span>{item.label}</span>
                </Link>
              );
            })}
          </nav>

          {staffUser && (
            <div className="p-4 border-t border-navy-700 text-xs space-y-2">
              <div className="flex items-center gap-2 text-slate-200">
                <UserCheck className="h-4 w-4 text-teal-400" aria-hidden="true" />
                <div>
                  <div className="font-semibold text-white">{staffUser.full_name}</div>
                  <div className="uppercase tracking-wide text-[10px] text-teal-300">{staffUser.role}</div>
                </div>
              </div>
              <button
                type="button"
                onClick={() => void logoutStaff()}
                className="w-full flex items-center justify-center gap-2 rounded-lg border border-navy-700 bg-navy-800 px-3 py-2 text-xs font-semibold text-slate-100 hover:bg-navy-700"
              >
                <LogOut className="h-3.5 w-3.5" aria-hidden="true" />
                <span>{t.nav.signOut}</span>
              </button>
            </div>
          )}
        </aside>

        <div className="flex-1 flex flex-col">
          <header className="bg-white border-b border-slate-200 px-4 sm:px-6 py-3 flex items-center justify-between print:hidden">
            <div className="text-sm text-slate-500">
              <span>{t.appName}</span>
              <span className="mx-2">/</span>
              <span className="font-medium text-navy-900">{activeNav?.label || t.nav.reception}</span>
            </div>
            <LanguageToggle />
          </header>

          <main id="main-content" className="flex-1 p-4 sm:p-6">
            <Outlet />
          </main>
        </div>
      </div>
    </div>
  );
}
