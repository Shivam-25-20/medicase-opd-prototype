import { ArrowRight, CheckCircle2, ClipboardCheck, ShieldCheck } from "lucide-react";
import { Link } from "react-router-dom";
import { useAppContext } from "../context/AppContext";

export function LandingPage() {
  const { t, staffUser } = useAppContext();

  const icons = [ClipboardCheck, CheckCircle2, ShieldCheck];

  return (
    <div className="mx-auto max-w-6xl px-4 py-10 space-y-10">
      <section className="rounded-2xl border border-slate-200 bg-white p-8 shadow-sm">
        <span className="inline-flex items-center rounded-full bg-teal-50 px-3 py-1 text-xs font-semibold text-teal-800 border border-teal-200">
          {t.landing.badge}
        </span>
        <h1 className="mt-4 text-3xl sm:text-4xl font-bold tracking-tight text-navy-900 max-w-3xl">
          {t.landing.title}
        </h1>
        <p className="mt-4 text-base sm:text-lg text-slate-600 max-w-3xl leading-relaxed">
          {t.landing.description}
        </p>

        <div className="mt-7 flex flex-wrap gap-4">
          <Link
            to="/checkin"
            className="inline-flex items-center gap-2 min-h-[48px] rounded-lg bg-teal-700 px-6 py-3 text-base font-semibold text-white hover:bg-teal-800"
          >
            <span>{t.landing.startCheckIn}</span>
            <ArrowRight className="h-5 w-5" aria-hidden="true" />
          </Link>
          <Link
            to={staffUser ? "/reception" : "/login"}
            className="inline-flex items-center gap-2 min-h-[48px] rounded-lg border border-navy-800 bg-white px-6 py-3 text-base font-semibold text-navy-900 hover:bg-slate-50"
          >
            <span>{staffUser ? t.nav.reception : t.landing.openReception}</span>
          </Link>
        </div>
      </section>

      <section aria-labelledby="highlights-heading" className="space-y-4">
        <h2 id="highlights-heading" className="text-xl font-bold text-navy-900">
          {t.landing.highlightsTitle}
        </h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
          {t.landing.highlights.map((item, idx) => {
            const Icon = icons[idx % icons.length];
            return (
              <div
                key={item.title}
                className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm space-y-2.5"
              >
                <div className="inline-flex h-10 w-10 items-center justify-center rounded-lg bg-slate-100 text-teal-700">
                  <Icon className="h-5 w-5" aria-hidden="true" />
                </div>
                <h3 className="text-base font-semibold text-navy-900">{item.title}</h3>
                <p className="text-sm text-slate-600 leading-relaxed">{item.body}</p>
              </div>
            );
          })}
        </div>
      </section>
    </div>
  );
}
