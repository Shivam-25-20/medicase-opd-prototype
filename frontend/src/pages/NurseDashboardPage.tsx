import { Activity, AlertTriangle, Check, ClipboardList, ShieldAlert, TrendingUp } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { DocumentManagerPanel } from "../components/DocumentManagerPanel";
import { useAppContext } from "../context/AppContext";
import { apiClient, extractApiErrorMessage } from "../services/api";
import type {
  ApiEnvelope,
  RedFlagEventRecord,
  TriageEncounterDetail,
  TriageQueueItem,
  VitalRecordResult,
} from "../types/api";

export function NurseDashboardPage() {
  const { t, language } = useAppContext();

  const [queue, setQueue] = useState<TriageQueueItem[]>([]);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [detail, setDetail] = useState<TriageEncounterDetail | null>(null);

  // Vital measurements form state
  const [systolicBp, setSystolicBp] = useState("");
  const [diastolicBp, setDiastolicBp] = useState("");
  const [pulseBpm, setPulseBpm] = useState("");
  const [respRate, setRespRate] = useState("");
  const [tempC, setTempC] = useState("");
  const [spo2, setSpo2] = useState("");
  const [heightCm, setHeightCm] = useState("");
  const [weightKg, setWeightKg] = useState("");
  const [observations, setObservations] = useState("");

  const [overrideReasons, setOverrideReasons] = useState<Record<number, string>>({});
  const [busy, setBusy] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [infoMsg, setInfoMsg] = useState<string | null>(null);

  const loadQueue = useCallback(async () => {
    try {
      const res = await apiClient.get<ApiEnvelope<TriageQueueItem[]>>("/triage/queue");
      setQueue(res.data.data);
    } catch (err) {
      setErrorMsg(extractApiErrorMessage(err));
    }
  }, []);

  const loadDetail = useCallback(async (encounterId: number) => {
    try {
      const res = await apiClient.get<ApiEnvelope<TriageEncounterDetail>>(`/triage/encounters/${encounterId}`);
      setDetail(res.data.data);
    } catch (err) {
      setErrorMsg(extractApiErrorMessage(err));
    }
  }, []);

  useEffect(() => {
    void loadQueue();
  }, [loadQueue]);

  useEffect(() => {
    if (selectedId !== null) {
      void loadDetail(selectedId);
    }
  }, [selectedId, loadDetail]);

  const handleRecordVitals = async (e: React.FormEvent) => {
    e.preventDefault();
    if (selectedId === null) return;
    setErrorMsg(null);
    setInfoMsg(null);
    setBusy(true);
    try {
      const payload = {
        systolic_bp: systolicBp ? Number(systolicBp) : null,
        diastolic_bp: diastolicBp ? Number(diastolicBp) : null,
        pulse_bpm: pulseBpm ? Number(pulseBpm) : null,
        respiratory_rate: respRate ? Number(respRate) : null,
        temperature_c: tempC ? Number(tempC) : null,
        spo2_percent: spo2 ? Number(spo2) : null,
        height_cm: heightCm ? Number(heightCm) : null,
        weight_kg: weightKg ? Number(weightKg) : null,
        nurse_observations: observations.trim() || null,
        source: "staff_triage",
        ready_for_doctor: true,
      };
      const res = await apiClient.post<ApiEnvelope<VitalRecordResult>>(
        `/triage/encounters/${selectedId}/vitals`,
        payload
      );
      const result = res.data.data;
      setSystolicBp("");
      setDiastolicBp("");
      setPulseBpm("");
      setRespRate("");
      setTempC("");
      setSpo2("");
      setHeightCm("");
      setWeightKg("");
      setObservations("");
      setInfoMsg(
        result.triggered_warnings.length > 0
          ? `Vitals saved. ${result.triggered_warnings.length} demonstration warning rule(s) triggered.`
          : `Vitals saved. ${result.safety_note}`
      );
      await Promise.all([loadQueue(), loadDetail(selectedId)]);
    } catch (err) {
      setErrorMsg(extractApiErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const handleResolveWarning = async (ev: RedFlagEventRecord, action: "acknowledge" | "escalate" | "override") => {
    if (selectedId === null) return;
    setErrorMsg(null);
    setInfoMsg(null);
    setBusy(true);
    try {
      await apiClient.post(`/triage/red-flags/${ev.id}/resolve`, {
        action,
        override_reason: action === "override" ? (overrideReasons[ev.id] || "").trim() : undefined,
      });
      setInfoMsg(`Warning ${ev.rule_id} marked as ${action}.`);
      await Promise.all([loadQueue(), loadDetail(selectedId)]);
    } catch (err) {
      setErrorMsg(extractApiErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-navy-900">{t.nurse.title}</h1>
        <p className="text-sm text-slate-600">{t.nurse.subtitle}</p>
      </div>

      {errorMsg && (
        <div role="alert" className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800">
          {errorMsg}
        </div>
      )}
      {infoMsg && (
        <div role="status" className="rounded-lg border border-teal-200 bg-teal-50 px-4 py-3 text-sm text-teal-900">
          {infoMsg}
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Queue Column */}
        <section className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-bold text-navy-900">{t.nurse.queueTitle}</h2>
            <button
              type="button"
              onClick={() => void loadQueue()}
              className="rounded border border-slate-300 px-2.5 py-1 text-xs font-semibold text-slate-700 hover:bg-slate-50"
            >
              Refresh
            </button>
          </div>

          <div className="divide-y divide-slate-200 max-h-[600px] overflow-y-auto rounded-lg border border-slate-200">
            {queue.map((item) => {
              const active = selectedId === item.encounter_id;
              return (
                <button
                  key={item.encounter_id}
                  type="button"
                  onClick={() => setSelectedId(item.encounter_id)}
                  className={`w-full text-left p-3.5 transition-colors space-y-1 ${
                    active ? "bg-teal-50 border-l-4 border-l-teal-700" : "hover:bg-slate-50"
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-base font-extrabold text-teal-800">{item.token_display}</span>
                    <div className="flex items-center gap-1.5">
                      {item.is_escalated && (
                        <span className="rounded bg-red-700 px-2 py-0.5 text-[10px] font-bold text-white">
                          {t.nurse.escalatedBadge}
                        </span>
                      )}
                      {item.active_warning_count > 0 && (
                        <span className="rounded bg-amber-100 border border-amber-300 px-2 py-0.5 text-[10px] font-bold text-amber-900">
                          {item.active_warning_count} Alert
                        </span>
                      )}
                    </div>
                  </div>
                  <div className="text-sm font-semibold text-navy-900">{item.patient_name}</div>
                  <div className="text-xs text-slate-500">
                    {item.patient_uhid} • {language === "hi" ? item.department_name_hi : item.department_name}
                  </div>
                  <div className="text-[11px] text-slate-600">
                    Status: <span className="font-semibold">{item.status}</span> • Vitals: {item.vitals_count}
                  </div>
                </button>
              );
            })}
            {queue.length === 0 && (
              <div className="p-6 text-center text-sm text-slate-500">{t.nurse.emptyQueue}</div>
            )}
          </div>
        </section>

        {/* Triage Workspace */}
        <section className="lg:col-span-2 space-y-6">
          {!detail ? (
            <div className="rounded-xl border border-slate-200 bg-white p-10 text-center text-slate-500">
              {t.nurse.selectPrompt}
            </div>
          ) : (
            <>
              <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm flex flex-wrap items-center justify-between gap-3">
                <div>
                  <div className="text-xs font-semibold uppercase text-slate-500">{detail.encounter_code}</div>
                  <h2 className="text-xl font-bold text-navy-900">
                    {detail.token_display} — {detail.patient_name}
                  </h2>
                  <p className="text-xs text-slate-600">
                    {detail.patient_uhid} • {detail.age_years ?? "-"}y • {detail.sex} •{" "}
                    {language === "hi" ? detail.department_name_hi : detail.department_name}
                  </p>
                </div>
                {detail.is_escalated && (
                  <span className="inline-flex items-center gap-1.5 rounded-lg bg-red-700 px-3 py-1.5 text-xs font-bold text-white">
                    <TrendingUp className="h-4 w-4" aria-hidden="true" />
                    <span>{t.nurse.escalatedBadge}</span>
                  </span>
                )}
              </div>

              {/* Risk Indicators / Red Flags */}
              <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm space-y-4">
                <div className="flex items-center gap-2">
                  <AlertTriangle className="h-5 w-5 text-amber-700" aria-hidden="true" />
                  <h3 className="text-base font-bold text-navy-900">{t.nurse.warningsTitle}</h3>
                </div>
                <p className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-xs text-slate-700 flex items-center gap-2">
                  <ShieldAlert className="h-4 w-4 text-teal-700 shrink-0" aria-hidden="true" />
                  <span>{detail.safety_disclaimer}</span>
                </p>

                {detail.red_flag_events.length === 0 ? (
                  <p className="text-sm text-slate-600">{t.nurse.noWarnings}</p>
                ) : (
                  <div className="space-y-3">
                    {detail.red_flag_events.map((ev) => (
                      <div
                        key={ev.id}
                        className={`rounded-lg border p-4 space-y-3 ${
                          ev.resolution_state === "active" || ev.resolution_state === "escalated"
                            ? "border-red-300 bg-red-50"
                            : "border-slate-200 bg-slate-50"
                        }`}
                      >
                        <div className="flex flex-wrap items-start justify-between gap-2">
                          <div>
                            <div className="font-bold text-navy-900 text-sm">
                              {language === "hi" && ev.title_hi ? ev.title_hi : ev.title}
                            </div>
                            <div className="text-xs text-slate-600">
                              Rule: <code>{ev.rule_id}</code> ({ev.rule_version}) • Category: {ev.rule_category} •
                              State: <span className="font-bold uppercase">{ev.resolution_state}</span>
                            </div>
                          </div>
                          <span className="rounded bg-white border border-slate-300 px-2 py-0.5 text-[11px] font-semibold">
                            Demo Rule
                          </span>
                        </div>

                        {ev.acknowledged_at && (
                          <div className="text-xs text-slate-700">
                            Reviewed by <span className="font-semibold">{ev.acknowledged_by_name || "Staff"}</span> at{" "}
                            {new Date(ev.acknowledged_at).toLocaleString()}
                            {ev.override_reason ? ` — Note: ${ev.override_reason}` : ""}
                          </div>
                        )}

                        <div className="flex flex-wrap items-center gap-2">
                          <button
                            type="button"
                            disabled={busy}
                            onClick={() => void handleResolveWarning(ev, "acknowledge")}
                            className="inline-flex items-center gap-1 rounded-lg bg-navy-800 px-3 py-1.5 text-xs font-semibold text-white hover:bg-navy-900"
                          >
                            <Check className="h-3.5 w-3.5" aria-hidden="true" />
                            <span>{t.nurse.acknowledge}</span>
                          </button>
                          <button
                            type="button"
                            disabled={busy}
                            onClick={() => void handleResolveWarning(ev, "escalate")}
                            className="inline-flex items-center gap-1 rounded-lg bg-red-700 px-3 py-1.5 text-xs font-semibold text-white hover:bg-red-800"
                          >
                            <TrendingUp className="h-3.5 w-3.5" aria-hidden="true" />
                            <span>{t.nurse.escalate}</span>
                          </button>
                          <input
                            type="text"
                            value={overrideReasons[ev.id] || ""}
                            onChange={(e) =>
                              setOverrideReasons((prev) => ({ ...prev, [ev.id]: e.target.value }))
                            }
                            placeholder={t.nurse.overridePlaceholder}
                            className="flex-1 min-w-[200px] rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs"
                          />
                          <button
                            type="button"
                            disabled={busy}
                            onClick={() => void handleResolveWarning(ev, "override")}
                            className="rounded-lg border border-slate-400 bg-white px-3 py-1.5 text-xs font-semibold text-slate-800 hover:bg-slate-100"
                          >
                            {t.nurse.override}
                          </button>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              {/* Vital Recording Form */}
              <form
                onSubmit={handleRecordVitals}
                className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm space-y-4"
              >
                <div className="flex items-center gap-2">
                  <Activity className="h-5 w-5 text-teal-700" aria-hidden="true" />
                  <h3 className="text-base font-bold text-navy-900">{t.nurse.vitalsFormTitle}</h3>
                </div>

                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                  <div>
                    <label htmlFor="sbp" className="block text-xs font-semibold text-slate-700">
                      Systolic BP (mmHg)
                    </label>
                    <input
                      id="sbp"
                      type="number"
                      value={systolicBp}
                      onChange={(e) => setSystolicBp(e.target.value)}
                      className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                    />
                  </div>
                  <div>
                    <label htmlFor="dbp" className="block text-xs font-semibold text-slate-700">
                      Diastolic BP (mmHg)
                    </label>
                    <input
                      id="dbp"
                      type="number"
                      value={diastolicBp}
                      onChange={(e) => setDiastolicBp(e.target.value)}
                      className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                    />
                  </div>
                  <div>
                    <label htmlFor="pulse" className="block text-xs font-semibold text-slate-700">
                      Pulse (bpm)
                    </label>
                    <input
                      id="pulse"
                      type="number"
                      value={pulseBpm}
                      onChange={(e) => setPulseBpm(e.target.value)}
                      className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                    />
                  </div>
                  <div>
                    <label htmlFor="spo2" className="block text-xs font-semibold text-slate-700">
                      SpO2 (%)
                    </label>
                    <input
                      id="spo2"
                      type="number"
                      value={spo2}
                      onChange={(e) => setSpo2(e.target.value)}
                      className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                    />
                  </div>
                  <div>
                    <label htmlFor="temp" className="block text-xs font-semibold text-slate-700">
                      Temperature (°C)
                    </label>
                    <input
                      id="temp"
                      type="number"
                      step="0.1"
                      value={tempC}
                      onChange={(e) => setTempC(e.target.value)}
                      className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                    />
                  </div>
                  <div>
                    <label htmlFor="rr" className="block text-xs font-semibold text-slate-700">
                      Resp. Rate (/min)
                    </label>
                    <input
                      id="rr"
                      type="number"
                      value={respRate}
                      onChange={(e) => setRespRate(e.target.value)}
                      className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                    />
                  </div>
                  <div>
                    <label htmlFor="height" className="block text-xs font-semibold text-slate-700">
                      Height (cm)
                    </label>
                    <input
                      id="height"
                      type="number"
                      step="0.1"
                      value={heightCm}
                      onChange={(e) => setHeightCm(e.target.value)}
                      className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                    />
                  </div>
                  <div>
                    <label htmlFor="weight" className="block text-xs font-semibold text-slate-700">
                      Weight (kg)
                    </label>
                    <input
                      id="weight"
                      type="number"
                      step="0.1"
                      value={weightKg}
                      onChange={(e) => setWeightKg(e.target.value)}
                      className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                    />
                  </div>
                </div>

                <div>
                  <label htmlFor="nurse-obs" className="block text-xs font-semibold text-slate-700">
                    Nurse Observations
                  </label>
                  <textarea
                    id="nurse-obs"
                    rows={2}
                    value={observations}
                    onChange={(e) => setObservations(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                  />
                </div>

                <button
                  type="submit"
                  disabled={busy}
                  className="min-h-[44px] rounded-lg bg-teal-700 px-5 py-2.5 text-sm font-semibold text-white hover:bg-teal-800 disabled:opacity-60"
                >
                  {busy ? t.nurse.savingVitals : t.nurse.saveVitals}
                </button>
              </form>

              {/* Submitted Intake Summary & Vitals History */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm space-y-3">
                  <div className="flex items-center gap-2">
                    <ClipboardList className="h-5 w-5 text-navy-800" aria-hidden="true" />
                    <h3 className="text-base font-bold text-navy-900">{t.nurse.intakeSummaryTitle}</h3>
                  </div>
                  {detail.intake_answers.length === 0 ? (
                    <p className="text-sm text-slate-500">No intake answers recorded yet.</p>
                  ) : (
                    <dl className="space-y-2 text-xs max-h-64 overflow-y-auto">
                      {detail.intake_answers.map((ans) => (
                        <div key={ans.question_key} className="border-b border-slate-100 pb-2">
                          <dt className="font-semibold text-slate-700">{ans.question_label_snapshot}</dt>
                          <dd className="text-navy-900 mt-0.5">
                            <span className="rounded bg-slate-100 px-1.5 py-0.5 font-semibold mr-1.5">
                              {ans.answer_state}
                            </span>
                            {ans.original_text ||
                              (ans.answer_value_json?.selected?.join(", ") ??
                                ans.answer_value_json?.choice ??
                                "-")}
                          </dd>
                        </div>
                      ))}
                    </dl>
                  )}
                </div>

                <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm space-y-3">
                  <h3 className="text-base font-bold text-navy-900">{t.nurse.vitalsHistoryTitle}</h3>
                  {detail.vitals.length === 0 ? (
                    <p className="text-sm text-slate-500">No vital measurements recorded yet.</p>
                  ) : (
                    <div className="space-y-2 text-xs max-h-64 overflow-y-auto">
                      {detail.vitals.map((v) => (
                        <div key={v.id} className="rounded-lg border border-slate-200 bg-slate-50 p-3 space-y-1">
                          <div className="font-semibold text-navy-900">
                            {new Date(v.measured_at).toLocaleString()} — {v.recorded_by_name || "Staff"}
                          </div>
                          <div>
                            BP: {v.systolic_bp ?? "-"}/{v.diastolic_bp ?? "-"} mmHg • Pulse: {v.pulse_bpm ?? "-"} bpm •
                            SpO2: {v.spo2_percent ?? "-"}% • Temp: {v.temperature_c ?? "-"}°C
                          </div>
                          {v.nurse_observations && (
                            <div className="text-slate-700 italic">Note: {v.nurse_observations}</div>
                          )}
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </div>

              <DocumentManagerPanel encounterId={detail.encounter_id} allowUpload allowOcrEdit />
            </>
          )}
        </section>
      </div>
    </div>
  );
}
