import { FileCode2, KeyRound, RefreshCw, Shield, Users } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { apiClient, extractApiErrorMessage } from "../services/api";
import type {
  ApiEnvelope,
  AuditEventRecord,
  AuthUser,
  Department,
  IntakeTemplateRecord,
  KioskDeviceRecord,
} from "../types/api";

type AdminTab = "kiosks" | "departments" | "staff" | "templates" | "audit";

export function AdminConsolePage() {
  const [tab, setTab] = useState<AdminTab>("kiosks");
  const [departments, setDepartments] = useState<Department[]>([]);
  const [users, setUsers] = useState<AuthUser[]>([]);
  const [kiosks, setKiosks] = useState<KioskDeviceRecord[]>([]);
  const [templates, setTemplates] = useState<IntakeTemplateRecord[]>([]);
  const [selectedTemplateId, setSelectedTemplateId] = useState<number | "">("");
  const [templateJsonDraft, setTemplateJsonDraft] = useState("");
  const [auditEvents, setAuditEvents] = useState<AuditEventRecord[]>([]);
  const [newKioskCode, setNewKioskCode] = useState("");
  const [newKioskName, setNewKioskName] = useState("");
  const [newKioskLocation, setNewKioskLocation] = useState("");
  const [issuedKioskToken, setIssuedKioskToken] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [infoMsg, setInfoMsg] = useState<string | null>(null);

  const loadAll = useCallback(async () => {
    setErrorMsg(null);
    try {
      const [dRes, uRes, kRes, aRes, tRes] = await Promise.all([
        apiClient.get<ApiEnvelope<Department[]>>("/departments"),
        apiClient.get<ApiEnvelope<AuthUser[]>>("/admin/users"),
        apiClient.get<ApiEnvelope<KioskDeviceRecord[]>>("/admin/kiosks"),
        apiClient.get<ApiEnvelope<AuditEventRecord[]>>("/admin/audit-events", { params: { limit: 100 } }),
        apiClient.get<ApiEnvelope<IntakeTemplateRecord[]>>("/admin/templates").catch(() => null),
      ]);
      setDepartments(dRes.data.data);
      setUsers(uRes.data.data);
      setKiosks(kRes.data.data);
      setAuditEvents(aRes.data.data);
      if (tRes) {
        setTemplates(tRes.data.data);
        if (tRes.data.data.length > 0 && !selectedTemplateId) {
          const first = tRes.data.data[0];
          setSelectedTemplateId(first.id);
          setTemplateJsonDraft(JSON.stringify(first.latest_version?.schema_json ?? {}, null, 2));
        }
      }
    } catch (err) {
      setErrorMsg(extractApiErrorMessage(err));
    }
  }, [selectedTemplateId]);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  const handleRegisterKiosk = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMsg(null);
    setIssuedKioskToken(null);
    try {
      const res = await apiClient.post<ApiEnvelope<{ device: KioskDeviceRecord; device_token: string }>>(
        "/admin/kiosks",
        {
          device_code: newKioskCode.trim().toUpperCase(),
          name: newKioskName.trim(),
          location: newKioskLocation.trim(),
        }
      );
      setIssuedKioskToken(res.data.data.device_token);
      setNewKioskCode("");
      setNewKioskName("");
      setNewKioskLocation("");
      setInfoMsg(`Registered kiosk ${res.data.data.device.device_code}`);
      await loadAll();
    } catch (err) {
      setErrorMsg(extractApiErrorMessage(err));
    }
  };

  const handleRevokeKiosk = async (id: number) => {
    setErrorMsg(null);
    try {
      await apiClient.post(`/admin/kiosks/${id}/revoke`);
      setInfoMsg("Kiosk device revoked.");
      await loadAll();
    } catch (err) {
      setErrorMsg(extractApiErrorMessage(err));
    }
  };

  const handlePublishTemplateVersion = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedTemplateId) return;
    setErrorMsg(null);
    setInfoMsg(null);
    try {
      const parsed = JSON.parse(templateJsonDraft) as Record<string, unknown>;
      await apiClient.post(`/admin/templates/${selectedTemplateId}/versions`, {
        schema_json: parsed,
        is_published: true,
      });
      setInfoMsg("Published new bilingual intake template version.");
      await loadAll();
    } catch (err) {
      setErrorMsg(err instanceof SyntaxError ? "Invalid JSON syntax in template schema." : extractApiErrorMessage(err));
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2.5">
          <Shield className="h-6 w-6 text-teal-700" aria-hidden="true" />
          <div>
            <h1 className="text-2xl font-bold text-navy-900">Hospital Administration Console</h1>
            <p className="text-sm text-slate-600">
              Manage departments, staff accounts, revocable kiosk devices, and security audit logs.
            </p>
          </div>
        </div>
        <button
          type="button"
          onClick={() => void loadAll()}
          className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-semibold text-navy-900"
        >
          <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
          <span>Refresh</span>
        </button>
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

      <div className="flex flex-wrap gap-2 border-b border-slate-200 pb-2">
        {[
          { id: "kiosks", label: `Kiosk Devices (${kiosks.length})` },
          { id: "departments", label: `Departments (${departments.length})` },
          { id: "staff", label: `Staff Accounts (${users.length})` },
          { id: "templates", label: `Intake Templates (${templates.length})` },
          { id: "audit", label: `Audit Log (${auditEvents.length})` },
        ].map((item) => (
          <button
            key={item.id}
            type="button"
            onClick={() => setTab(item.id as AdminTab)}
            className={`rounded-lg px-3.5 py-2 text-xs font-semibold ${
              tab === item.id ? "bg-navy-800 text-white" : "bg-white border border-slate-200 text-slate-700"
            }`}
          >
            {item.label}
          </button>
        ))}
      </div>

      {tab === "kiosks" && (
        <div className="space-y-4">
          <form onSubmit={handleRegisterKiosk} className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm grid grid-cols-1 sm:grid-cols-4 gap-3 items-end text-xs">
            <div>
              <label className="block font-semibold text-slate-700">Device Code</label>
              <input
                required
                placeholder="KIOSK-OPD-03"
                value={newKioskCode}
                onChange={(e) => setNewKioskCode(e.target.value)}
                className="mt-1 w-full rounded border border-slate-300 px-3 py-2"
              />
            </div>
            <div>
              <label className="block font-semibold text-slate-700">Display Name</label>
              <input
                required
                placeholder="OPD Wing Kiosk"
                value={newKioskName}
                onChange={(e) => setNewKioskName(e.target.value)}
                className="mt-1 w-full rounded border border-slate-300 px-3 py-2"
              />
            </div>
            <div>
              <label className="block font-semibold text-slate-700">Location</label>
              <input
                required
                placeholder="Ground Floor"
                value={newKioskLocation}
                onChange={(e) => setNewKioskLocation(e.target.value)}
                className="mt-1 w-full rounded border border-slate-300 px-3 py-2"
              />
            </div>
            <button type="submit" className="rounded-lg bg-teal-700 px-4 py-2 font-semibold text-white">
              Register Kiosk
            </button>
          </form>

          {issuedKioskToken && (
            <div className="rounded-lg border border-amber-300 bg-amber-50 p-4 text-xs text-amber-950 flex items-center gap-2">
              <KeyRound className="h-4 w-4 shrink-0" aria-hidden="true" />
              <span>
                One-time device token (copy now): <code className="font-mono font-bold">{issuedKioskToken}</code>
              </span>
            </div>
          )}

          <div className="rounded-xl border border-slate-200 bg-white shadow-sm overflow-x-auto">
            <table className="min-w-full text-sm">
              <thead className="bg-slate-50 text-left text-xs font-semibold uppercase text-slate-600">
                <tr>
                  <th className="px-4 py-2.5">Code</th>
                  <th className="px-4 py-2.5">Name</th>
                  <th className="px-4 py-2.5">Location</th>
                  <th className="px-4 py-2.5">Status</th>
                  <th className="px-4 py-2.5">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200">
                {kiosks.map((k) => (
                  <tr key={k.id}>
                    <td className="px-4 py-2.5 font-mono font-semibold">{k.device_code}</td>
                    <td className="px-4 py-2.5">{k.name}</td>
                    <td className="px-4 py-2.5 text-xs text-slate-600">{k.location}</td>
                    <td className="px-4 py-2.5 text-xs font-bold">{k.is_active ? "Active" : "Revoked"}</td>
                    <td className="px-4 py-2.5">
                      {k.is_active && (
                        <button
                          type="button"
                          onClick={() => void handleRevokeKiosk(k.id)}
                          className="rounded border border-red-300 px-2.5 py-1 text-xs font-semibold text-red-700 hover:bg-red-50"
                        >
                          Revoke
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {tab === "departments" && (
        <div className="rounded-xl border border-slate-200 bg-white shadow-sm overflow-x-auto">
          <table className="min-w-full text-sm">
            <thead className="bg-slate-50 text-left text-xs font-semibold uppercase text-slate-600">
              <tr>
                <th className="px-4 py-2.5">Code</th>
                <th className="px-4 py-2.5">Department (EN)</th>
                <th className="px-4 py-2.5">Department (HI)</th>
                <th className="px-4 py-2.5">Room</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200">
              {departments.map((d) => (
                <tr key={d.id}>
                  <td className="px-4 py-2.5 font-mono font-semibold">{d.code}</td>
                  <td className="px-4 py-2.5">{d.name}</td>
                  <td className="px-4 py-2.5">{d.name_hi}</td>
                  <td className="px-4 py-2.5">{d.room_number || "-"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {tab === "staff" && (
        <div className="rounded-xl border border-slate-200 bg-white shadow-sm overflow-x-auto">
          <table className="min-w-full text-sm">
            <thead className="bg-slate-50 text-left text-xs font-semibold uppercase text-slate-600">
              <tr>
                <th className="px-4 py-2.5">Username</th>
                <th className="px-4 py-2.5">Name</th>
                <th className="px-4 py-2.5">Role</th>
                <th className="px-4 py-2.5">Active</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200">
              {users.map((u) => (
                <tr key={u.id}>
                  <td className="px-4 py-2.5 font-mono text-xs">{u.username}</td>
                  <td className="px-4 py-2.5 flex items-center gap-2">
                    <Users className="h-3.5 w-3.5 text-slate-400" aria-hidden="true" />
                    <span>{u.full_name}</span>
                  </td>
                  <td className="px-4 py-2.5 uppercase text-xs font-semibold text-teal-800">{u.role}</td>
                  <td className="px-4 py-2.5 text-xs">{u.is_active ? "Yes" : "Disabled"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {tab === "templates" && (
        <div className="space-y-4">
          <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <h2 className="text-sm font-bold text-navy-900 flex items-center gap-2">
                <FileCode2 className="h-4 w-4 text-teal-700" aria-hidden="true" />
                <span>Department Bilingual Intake Templates</span>
              </h2>
              <select
                value={selectedTemplateId}
                onChange={(e) => {
                  const id = Number(e.target.value);
                  setSelectedTemplateId(id);
                  const found = templates.find((t) => t.id === id);
                  setTemplateJsonDraft(JSON.stringify(found?.latest_version?.schema_json ?? {}, null, 2));
                }}
                className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-semibold"
              >
                {templates.map((t) => (
                  <option key={t.id} value={t.id}>
                    {t.code} — {t.name} (v{t.latest_version?.version_number ?? 0})
                  </option>
                ))}
              </select>
            </div>
            <form onSubmit={handlePublishTemplateVersion} className="space-y-3">
              <textarea
                rows={12}
                value={templateJsonDraft}
                onChange={(e) => setTemplateJsonDraft(e.target.value)}
                className="w-full rounded-lg border border-slate-300 bg-slate-50 p-3 font-mono text-xs text-slate-900"
                aria-label="Template schema JSON"
              />
              <button
                type="submit"
                disabled={!selectedTemplateId}
                className="rounded-lg bg-teal-700 px-4 py-2 text-xs font-semibold text-white hover:bg-teal-800 disabled:opacity-50"
              >
                Publish New Template Version
              </button>
            </form>
          </div>
        </div>
      )}

      {tab === "audit" && (
        <div className="rounded-xl border border-slate-200 bg-white shadow-sm overflow-x-auto">
          <table className="min-w-full text-xs">
            <thead className="bg-slate-50 text-left font-semibold uppercase text-slate-600">
              <tr>
                <th className="px-3 py-2">Timestamp</th>
                <th className="px-3 py-2">Event</th>
                <th className="px-3 py-2">Role</th>
                <th className="px-3 py-2">Outcome</th>
                <th className="px-3 py-2">Target</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200">
              {auditEvents.map((ev) => (
                <tr key={ev.id}>
                  <td className="px-3 py-2 text-slate-500">{new Date(ev.created_at).toLocaleString()}</td>
                  <td className="px-3 py-2 font-mono font-semibold text-navy-900">{ev.event_type}</td>
                  <td className="px-3 py-2">{ev.actor_role || "-"}</td>
                  <td className="px-3 py-2">{ev.outcome}</td>
                  <td className="px-3 py-2 text-slate-600">
                    {ev.target_type ? `${ev.target_type}#${ev.target_id}` : "-"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
