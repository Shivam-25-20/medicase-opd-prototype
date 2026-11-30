import { Pause, Play, RefreshCw, Tv } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { useAppContext } from "../context/AppContext";
import { apiClient, extractApiErrorMessage } from "../services/api";
import type { ApiEnvelope, PublicQueueDisplay } from "../types/api";

export function PublicQueueDisplayPage() {
  const { language } = useAppContext();
  const [queueData, setQueueData] = useState<PublicQueueDisplay | null>(null);
  const [autoRefresh, setAutoRefresh] = useState(true);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const loadQueue = useCallback(async () => {
    try {
      const res = await apiClient.get<ApiEnvelope<PublicQueueDisplay>>("/public/queue-display");
      setQueueData(res.data.data);
      setErrorMsg(null);
    } catch (err) {
      setErrorMsg(extractApiErrorMessage(err));
    }
  }, []);

  useEffect(() => {
    void loadQueue();
  }, [loadQueue]);

  useEffect(() => {
    if (!autoRefresh) return;
    const ms = Math.max(5000, (queueData?.refresh_seconds ?? 15) * 1000);
    const timer = window.setInterval(() => {
      void loadQueue();
    }, ms);
    return () => window.clearInterval(timer);
  }, [autoRefresh, queueData?.refresh_seconds, loadQueue]);

  const calledTokens = (queueData?.entries ?? []).filter((e) => e.display_status === "Called");
  const waitingTokens = (queueData?.entries ?? []).filter((e) => e.display_status === "Waiting");

  return (
    <div className="mx-auto max-w-6xl px-4 py-8 space-y-6">
      <div className="rounded-2xl bg-navy-900 text-white p-6 flex flex-wrap items-center justify-between gap-4 shadow-sm">
        <div className="flex items-center gap-3">
          <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-teal-600">
            <Tv className="h-6 w-6 text-white" aria-hidden="true" />
          </div>
          <div>
            <h1 className="text-2xl font-bold">
              {language === "hi" ? "ओपीडी प्रतीक्षा कक्ष कतार डिस्प्ले" : "OPD Waiting-Room Queue Display"}
            </h1>
            <p className="text-xs text-slate-300">
              {queueData?.disclaimer || "Patient names, UHID, and clinical details are hidden for privacy."}
            </p>
          </div>
        </div>

        <div className="flex items-center gap-3 text-xs">
          {queueData && (
            <span className="text-slate-300">
              Last Updated: {new Date(queueData.last_updated_at).toLocaleTimeString()} (Every{" "}
              {queueData.refresh_seconds}s)
            </span>
          )}
          <button
            type="button"
            onClick={() => setAutoRefresh((p) => !p)}
            className="inline-flex items-center gap-1 rounded-lg border border-navy-700 bg-navy-800 px-3 py-1.5 font-semibold hover:bg-navy-700"
          >
            {autoRefresh ? <Pause className="h-3.5 w-3.5" /> : <Play className="h-3.5 w-3.5" />}
            <span>{autoRefresh ? "Pause" : "Resume"}</span>
          </button>
          <button
            type="button"
            onClick={() => void loadQueue()}
            className="inline-flex items-center gap-1 rounded-lg bg-teal-700 px-3 py-1.5 font-semibold hover:bg-teal-800"
          >
            <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
            <span>Refresh</span>
          </button>
        </div>
      </div>

      {errorMsg && (
        <div role="alert" className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800">
          {errorMsg}
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Called Now */}
        <section className="rounded-2xl border-2 border-teal-700 bg-white p-6 shadow-sm space-y-4">
          <h2 className="text-lg font-bold text-teal-900">
            {language === "hi" ? "वर्तमान में बुलाए गए टोकन (Called)" : "Now Called for Consultation"}
          </h2>
          {calledTokens.length === 0 ? (
            <p className="text-sm text-slate-500">No tokens currently called.</p>
          ) : (
            <div className="space-y-3">
              {calledTokens.map((entry) => (
                <div
                  key={`${entry.department_code}-${entry.token_display}`}
                  className="flex items-center justify-between rounded-xl border border-teal-200 bg-teal-50 p-4"
                >
                  <div>
                    <div className="text-3xl font-extrabold text-teal-800">{entry.token_display}</div>
                    <div className="text-sm font-semibold text-navy-900">
                      {language === "hi" ? entry.department_name_hi : entry.department_name}
                    </div>
                  </div>
                  <div className="text-right text-sm">
                    <div className="font-bold text-navy-900">{entry.room_number || "OPD"}</div>
                    {entry.doctor_name && <div className="text-xs text-slate-600">{entry.doctor_name}</div>}
                    <span className="mt-1 inline-block rounded-full bg-teal-700 px-3 py-0.5 text-xs font-bold text-white">
                      {entry.display_status}
                    </span>
                  </div>
                </div>
              ))}
            </div>
          )}
        </section>

        {/* Waiting List */}
        <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm space-y-4">
          <h2 className="text-lg font-bold text-navy-900">
            {language === "hi" ? "प्रतीक्षा सूची (Waiting)" : "Waiting Queue"}
          </h2>
          {waitingTokens.length === 0 ? (
            <p className="text-sm text-slate-500">No tokens currently waiting.</p>
          ) : (
            <div className="overflow-x-auto">
              <table className="min-w-full text-sm">
                <thead className="bg-slate-50 text-left text-xs font-semibold uppercase text-slate-600">
                  <tr>
                    <th className="px-3 py-2">Token</th>
                    <th className="px-3 py-2">Department</th>
                    <th className="px-3 py-2">Room / Doctor</th>
                    <th className="px-3 py-2">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-200">
                  {waitingTokens.map((entry) => (
                    <tr key={`${entry.department_code}-${entry.token_display}`}>
                      <td className="px-3 py-2.5 text-lg font-extrabold text-navy-900">{entry.token_display}</td>
                      <td className="px-3 py-2.5">
                        {language === "hi" ? entry.department_name_hi : entry.department_name}
                      </td>
                      <td className="px-3 py-2.5 text-xs text-slate-600">
                        {entry.room_number || "OPD"} {entry.doctor_name ? `• ${entry.doctor_name}` : ""}
                      </td>
                      <td className="px-3 py-2.5">
                        <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-semibold text-slate-700">
                          {entry.display_status}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
