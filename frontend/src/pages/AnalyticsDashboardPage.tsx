import { BarChart3 } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { apiClient, extractApiErrorMessage } from "../services/api";
import type { AnalyticsOverview, ApiEnvelope, Department } from "../types/api";

const CHART_COLORS = ["#0f766e", "#1e3a5f", "#0d9488", "#334155", "#0284c7"];

export function AnalyticsDashboardPage() {
  const [overview, setOverview] = useState<AnalyticsOverview | null>(null);
  const [departments, setDepartments] = useState<Department[]>([]);
  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");
  const [deptId, setDeptId] = useState("");
  const [loading, setLoading] = useState(true);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const loadAnalytics = useCallback(async () => {
    setLoading(true);
    setErrorMsg(null);
    try {
      const params: Record<string, string> = {};
      if (startDate) params.start_date = startDate;
      if (endDate) params.end_date = endDate;
      if (deptId) params.department_id = deptId;

      const [ovRes, deptRes] = await Promise.all([
        apiClient.get<ApiEnvelope<AnalyticsOverview>>("/analytics/overview", { params }),
        apiClient.get<ApiEnvelope<Department[]>>("/departments"),
      ]);
      setOverview(ovRes.data.data);
      setDepartments(deptRes.data.data);
    } catch (err) {
      setErrorMsg(extractApiErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [startDate, endDate, deptId]);

  useEffect(() => {
    void loadAnalytics();
  }, [loadAnalytics]);

  const langChartData = overview
    ? [
        { name: "English", value: overview.language_usage.en },
        { name: "Hindi (हिन्दी)", value: overview.language_usage.hi },
      ]
    : [];

  const ocrChartData = overview
    ? Object.entries(overview.ocr_status_breakdown).map(([name, count]) => ({ name, count }))
    : [];

  const reviewChartData = overview
    ? Object.entries(overview.summary_review_status).map(([name, value]) => ({ name, value }))
    : [];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2.5">
          <BarChart3 className="h-6 w-6 text-teal-700" aria-hidden="true" />
          <div>
            <h1 className="text-2xl font-bold text-navy-900">OPD Analytics Dashboard</h1>
            <p className="text-xs text-slate-600">
              {overview?.data_notice || "Real database metrics computed from synthetic demonstration records."}
            </p>
          </div>
        </div>
      </div>

      {/* Filters */}
      <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm flex flex-wrap items-end gap-4 text-xs">
        <div>
          <label className="block font-semibold text-slate-700">Start Date</label>
          <input
            type="date"
            value={startDate}
            onChange={(e) => setStartDate(e.target.value)}
            className="mt-1 rounded border border-slate-300 px-3 py-1.5"
          />
        </div>
        <div>
          <label className="block font-semibold text-slate-700">End Date</label>
          <input
            type="date"
            value={endDate}
            onChange={(e) => setEndDate(e.target.value)}
            className="mt-1 rounded border border-slate-300 px-3 py-1.5"
          />
        </div>
        <div>
          <label className="block font-semibold text-slate-700">Department</label>
          <select
            value={deptId}
            onChange={(e) => setDeptId(e.target.value)}
            className="mt-1 rounded border border-slate-300 px-3 py-1.5"
          >
            <option value="">All Departments</option>
            {departments.map((d) => (
              <option key={d.id} value={String(d.id)}>
                {d.name}
              </option>
            ))}
          </select>
        </div>
        <button
          type="button"
          onClick={() => {
            setStartDate("");
            setEndDate("");
            setDeptId("");
          }}
          className="rounded border border-slate-300 px-3 py-1.5 font-semibold text-slate-700 hover:bg-slate-50"
        >
          Reset Filters
        </button>
      </div>

      {errorMsg && (
        <div role="alert" className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800">
          {errorMsg}
        </div>
      )}

      {loading ? (
        <div className="rounded-xl border border-slate-200 bg-white p-10 text-center text-sm text-slate-600">
          Loading database analytics...
        </div>
      ) : !overview ? null : (
        <>
          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-4">
            {[
              { label: "Synthetic Patients", value: overview.total_synthetic_patients, unit: "records" },
              { label: "Total Encounters", value: overview.total_encounters, unit: `n=${overview.sample_size_encounters}` },
              { label: "Appointments / Walk-Ins", value: `${overview.appointments_count} / ${overview.walk_in_encounters_count}`, unit: "visits" },
              { label: "Completed / In-Progress Intake", value: `${overview.completed_interviews_count} / ${overview.in_progress_interviews_count}`, unit: "interviews" },
              { label: "Pending Doctor Reviews", value: overview.pending_doctor_reviews_count, unit: "encounters" },
              {
                label: "Avg Intake Time",
                value: overview.average_interview_completion_minutes !== null ? `${overview.average_interview_completion_minutes} min` : "N/A",
                unit: `n=${overview.interview_completion_sample_size}`,
              },
              { label: "Uploaded Documents", value: overview.uploaded_documents_count, unit: "files" },
              { label: "Active Warning Events", value: overview.active_warning_events_count, unit: "demo flags" },
            ].map((card) => (
              <div key={card.label} className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
                <div className="text-[11px] font-semibold uppercase text-slate-500">{card.label}</div>
                <div className="mt-1 text-2xl font-extrabold text-navy-900">{card.value}</div>
                <div className="text-[11px] text-teal-700 font-medium">{card.unit}</div>
              </div>
            ))}
          </div>

          {overview.sample_size_encounters === 0 ? (
            <div className="rounded-xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-500">
              No encounters match the selected date/department filters.
            </div>
          ) : (
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
                <h2 className="text-sm font-bold text-navy-900 mb-3">
                  Department Distribution (Encounters, n={overview.sample_size_encounters})
                </h2>
                <div className="h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={overview.department_distribution}>
                      <CartesianGrid strokeDasharray="3 3" />
                      <XAxis dataKey="department_code" tick={{ fontSize: 11 }} />
                      <YAxis allowDecimals={false} />
                      <Tooltip />
                      <Bar dataKey="count" fill="#0f766e" name="Encounters" />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>

              <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
                <h2 className="text-sm font-bold text-navy-900 mb-3">
                  English vs Hindi Usage (Encounters, n={overview.sample_size_encounters})
                </h2>
                <div className="h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <PieChart>
                      <Pie data={langChartData} dataKey="value" nameKey="name" outerRadius={85} label>
                        {langChartData.map((_, i) => (
                          <Cell key={i} fill={CHART_COLORS[i % CHART_COLORS.length]} />
                        ))}
                      </Pie>
                      <Tooltip />
                    </PieChart>
                  </ResponsiveContainer>
                </div>
              </div>

              <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
                <h2 className="text-sm font-bold text-navy-900 mb-3">
                  Encounters by Service Date (n={overview.sample_size_encounters})
                </h2>
                <div className="h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={overview.encounters_by_day}>
                      <CartesianGrid strokeDasharray="3 3" />
                      <XAxis dataKey="service_date" tick={{ fontSize: 11 }} />
                      <YAxis allowDecimals={false} />
                      <Tooltip />
                      <Bar dataKey="count" fill="#1e3a5f" name="Encounters" />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>

              <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
                <h2 className="text-sm font-bold text-navy-900 mb-3">
                  OCR Status & Summary Review Breakdown
                </h2>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs">
                  <div>
                    <div className="font-semibold text-slate-700 mb-2">OCR Processing ({overview.uploaded_documents_count} docs)</div>
                    <ul className="space-y-1">
                      {ocrChartData.map((d) => (
                        <li key={d.name} className="flex justify-between rounded bg-slate-50 px-2.5 py-1.5">
                          <span>{d.name}</span>
                          <span className="font-bold">{d.count}</span>
                        </li>
                      ))}
                    </ul>
                  </div>
                  <div>
                    <div className="font-semibold text-slate-700 mb-2">Summary Draft Status</div>
                    <ul className="space-y-1">
                      {reviewChartData.map((d) => (
                        <li key={d.name} className="flex justify-between rounded bg-slate-50 px-2.5 py-1.5">
                          <span>{d.name}</span>
                          <span className="font-bold">{d.value}</span>
                        </li>
                      ))}
                    </ul>
                  </div>
                </div>
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
}
