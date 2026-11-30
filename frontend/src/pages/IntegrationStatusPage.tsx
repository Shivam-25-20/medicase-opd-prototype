import { PlugZap } from "lucide-react";
import { useEffect, useState } from "react";
import { apiClient, extractApiErrorMessage } from "../services/api";
import type { ApiEnvelope, IntegrationStatusData } from "../types/api";

export function IntegrationStatusPage() {
  const [report, setReport] = useState<IntegrationStatusData | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  useEffect(() => {
    async function load() {
      try {
        const res = await apiClient.get<ApiEnvelope<IntegrationStatusData>>("/integrations/status");
        setReport(res.data.data);
      } catch (err) {
        setErrorMsg(extractApiErrorMessage(err));
      }
    }
    void load();
  }, []);

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-2.5">
        <PlugZap className="h-6 w-6 text-teal-700" aria-hidden="true" />
        <div>
          <h1 className="text-2xl font-bold text-navy-900">External Integration Status</h1>
          <p className="text-sm text-slate-600">
            {report?.disclaimer || "Not Connected — Demonstration Only."}
          </p>
        </div>
      </div>

      {errorMsg && (
        <div role="alert" className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800">
          {errorMsg}
        </div>
      )}

      {report && (
        <div className="rounded-xl border border-slate-200 bg-white shadow-sm overflow-hidden">
          <table className="min-w-full text-sm">
            <thead className="bg-slate-50 text-left text-xs font-semibold uppercase text-slate-600">
              <tr>
                <th className="px-4 py-3">Integration</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Notes</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200">
              {report.items.map((item) => (
                <tr key={item.key}>
                  <td className="px-4 py-3 font-semibold text-navy-900">{item.name}</td>
                  <td className="px-4 py-3">
                    <span className="rounded-full border border-amber-300 bg-amber-50 px-3 py-0.5 text-xs font-bold text-amber-900">
                      {item.status} — Demonstration Only
                    </span>
                  </td>
                  <td className="px-4 py-3 text-xs text-slate-600">{item.notes}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
