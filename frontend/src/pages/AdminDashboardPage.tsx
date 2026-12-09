import React, { useEffect, useState } from 'react';
import {
  ShieldCheck,
  Users,
  Stethoscope,
  CalendarCheck2,
  FileCheck2,
  UserPlus,
  CheckCircle2,
  XCircle,
  Ban,
  Trash2,
  Clock,
  RefreshCw,
  AlertCircle,
} from 'lucide-react';
import { api } from '../services/api';
import { AdminOverview } from '../types';
import { MetricCard } from '../components/doctor/MetricCard';

export const AdminDashboardPage: React.FC = () => {
  const [overview, setOverview] = useState<AdminOverview | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  // Create Receptionist Form
  const [recName, setRecName] = useState('');
  const [recEmail, setRecEmail] = useState('');
  const [recPassword, setRecPassword] = useState('');
  const [creatingRec, setCreatingRec] = useState(false);

  const loadOverview = () => {
    setIsLoading(true);
    setError(null);
    api.getAdminOverview()
      .then(setOverview)
      .catch((err) => setError(err.message || 'Failed to load SuperAdmin portal.'))
      .finally(() => setIsLoading(false));
  };

  useEffect(() => {
    loadOverview();
  }, []);

  const handleCreateReceptionist = async (e: React.FormEvent) => {
    e.preventDefault();
    setCreatingRec(true);
    setError(null);
    setNotice(null);
    try {
      await api.createReceptionist({
        full_name: recName,
        email: recEmail,
        password: recPassword,
        must_change_password: true,
      });
      setNotice(`Reception Desk account created for ${recEmail}.`);
      setRecName('');
      setRecEmail('');
      setRecPassword('');
      loadOverview();
    } catch (err: any) {
      setError(err.message || 'Could not create Receptionist account.');
    } finally {
      setCreatingRec(false);
    }
  };

  const handleDoctorDecision = async (docProfileId: number, approve: boolean) => {
    setError(null);
    setNotice(null);
    try {
      if (approve) {
        await api.approveDoctor(docProfileId);
        setNotice('Doctor profile approved for OPD consultations.');
      } else {
        await api.rejectDoctor(docProfileId);
        setNotice('Doctor approval revoked.');
      }
      loadOverview();
    } catch (err: any) {
      setError(err.message || 'Failed to update doctor status.');
    }
  };

  const handleToggleBlock = async (userId: number) => {
    setError(null);
    setNotice(null);
    try {
      const updated = await api.toggleUserActive(userId);
      setNotice(`User ${updated.email} is now ${updated.is_active ? 'active' : 'blocked'}.`);
      loadOverview();
    } catch (err: any) {
      setError(err.message || 'Failed to update user status.');
    }
  };

  const handleDeleteUser = async (userId: number, email: string) => {
    if (!window.confirm(`Permanently delete user ${email}?`)) return;
    setError(null);
    setNotice(null);
    try {
      await api.deleteUser(userId);
      setNotice(`Deleted user ${email}.`);
      loadOverview();
    } catch (err: any) {
      setError(err.message || 'Failed to delete user.');
    }
  };

  if (isLoading && !overview) {
    return (
      <div className="text-center py-20">
        <Clock className="w-8 h-8 text-brand-600 animate-spin mx-auto mb-2" />
        <p className="text-sm font-semibold text-slate-600">Loading SuperAdmin Console...</p>
      </div>
    );
  }

  return (
    <div className="space-y-8">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl sm:text-3xl font-black text-slate-900 tracking-tight flex items-center gap-2.5">
            <ShieldCheck className="w-7 h-7 text-brand-700" />
            SuperAdmin Control Portal
          </h1>
          <p className="text-xs sm:text-sm text-slate-500 mt-1">
            Verify doctors, provision Reception Desk staff, moderate user accounts, and inspect audit trails.
          </p>
        </div>
        <button
          type="button"
          onClick={loadOverview}
          className="inline-flex items-center gap-2 px-3.5 py-2 rounded-xl text-xs font-semibold text-slate-700 bg-white border border-slate-200 hover:bg-slate-50 self-start"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${isLoading ? 'animate-spin' : ''}`} />
          <span>Refresh</span>
        </button>
      </div>

      {error && (
        <div className="p-3.5 bg-emergency-50 border border-emergency-200 rounded-xl text-emergency-800 text-xs flex items-center gap-2">
          <AlertCircle className="w-4 h-4 text-emergency-600 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {notice && (
        <div className="p-3.5 bg-emerald-50 border border-emerald-200 rounded-xl text-emerald-800 text-xs flex items-center gap-2 font-semibold">
          <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0" />
          <span>{notice}</span>
        </div>
      )}

      {overview && (
        <>
          {/* Metrics */}
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <MetricCard
              title="Patients"
              value={overview.metrics.total_patients}
              subtitle="Registered synthetic profiles"
              icon={Users}
              variant="brand"
            />
            <MetricCard
              title="Approved Doctors"
              value={overview.metrics.approved_doctors}
              subtitle={`${overview.metrics.pending_doctors} pending review`}
              icon={Stethoscope}
              variant={overview.metrics.pending_doctors > 0 ? 'warning' : 'success'}
            />
            <MetricCard
              title="Appointments"
              value={overview.metrics.total_appointments}
              subtitle={`${overview.metrics.summaries_ready} summaries delivered`}
              icon={CalendarCheck2}
            />
            <MetricCard
              title="Prescriptions Issued"
              value={overview.metrics.prescriptions_issued}
              subtitle={`${overview.metrics.reception_staff} reception staff`}
              icon={FileCheck2}
              variant="success"
            />
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Pending Doctor Verification Queue */}
            <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-2xs space-y-4">
              <h2 className="text-base font-bold text-slate-900">
                Pending Doctor Verification ({overview.pending_doctors.length})
              </h2>
              {overview.pending_doctors.length === 0 ? (
                <p className="text-xs text-slate-400 italic">No pending doctor registrations.</p>
              ) : (
                <div className="space-y-3">
                  {overview.pending_doctors.map((doc) => (
                    <div key={doc.doctor_profile_id} className="p-4 rounded-xl bg-amber-50/70 border border-amber-200 space-y-2">
                      <div className="flex justify-between items-start gap-2">
                        <div>
                          <p className="font-bold text-slate-900 text-sm">{doc.full_name}</p>
                          <p className="text-xs text-slate-600">
                            {doc.specialty_name || 'General'} • {doc.qualification} • License: {doc.license_number}
                          </p>
                          <p className="text-2xs text-slate-400">{doc.email}</p>
                        </div>
                        <button
                          type="button"
                          onClick={() => handleDoctorDecision(doc.doctor_profile_id, true)}
                          className="px-3 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-bold flex items-center gap-1"
                        >
                          <CheckCircle2 className="w-3.5 h-3.5" />
                          <span>Approve</span>
                        </button>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* Provision Reception Desk Account */}
            <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-2xs space-y-4">
              <h2 className="text-base font-bold text-slate-900 flex items-center gap-2">
                <UserPlus className="w-5 h-5 text-brand-700" />
                Provision Reception Desk Account
              </h2>
              <form onSubmit={handleCreateReceptionist} className="space-y-3">
                <input
                  type="text"
                  required
                  value={recName}
                  onChange={(e) => setRecName(e.target.value)}
                  placeholder="Reception Staff Full Name"
                  className="w-full rounded-xl border border-slate-300 p-2.5 text-xs sm:text-sm"
                />
                <input
                  type="email"
                  required
                  value={recEmail}
                  onChange={(e) => setRecEmail(e.target.value)}
                  placeholder="reception2@medicare.demo"
                  className="w-full rounded-xl border border-slate-300 p-2.5 text-xs sm:text-sm"
                />
                <input
                  type="password"
                  required
                  minLength={8}
                  value={recPassword}
                  onChange={(e) => setRecPassword(e.target.value)}
                  placeholder="Initial Temporary Password (8+ chars)"
                  className="w-full rounded-xl border border-slate-300 p-2.5 text-xs sm:text-sm"
                />
                <button
                  type="submit"
                  disabled={creatingRec}
                  className="w-full py-2.5 rounded-xl bg-brand-700 hover:bg-brand-800 text-white text-xs sm:text-sm font-bold"
                >
                  {creatingRec ? 'Provisioning...' : 'Create Reception Desk Staff'}
                </button>
              </form>
            </div>
          </div>

          {/* All Doctors & Reception Staff Table */}
          <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-2xs space-y-4">
            <h2 className="text-base font-bold text-slate-900">
              Doctors &amp; Reception Staff Directory
            </h2>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-50 border-b border-slate-200 text-slate-500 uppercase">
                  <tr>
                    <th className="py-2.5 px-3">Name</th>
                    <th className="py-2.5 px-3">Role / Specialty</th>
                    <th className="py-2.5 px-3">Status</th>
                    <th className="py-2.5 px-3 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {overview.all_doctors.map((d) => (
                    <tr key={`doc-${d.doctor_profile_id}`}>
                      <td className="py-2.5 px-3">
                        <div className="font-bold text-slate-900">{d.full_name}</div>
                        <div className="text-2xs text-slate-400">{d.email} • {d.license_number}</div>
                      </td>
                      <td className="py-2.5 px-3">Doctor ({d.specialty_name || 'General'})</td>
                      <td className="py-2.5 px-3 space-x-1">
                        <span className={`px-2 py-0.5 rounded-full text-2xs font-bold ${d.is_approved ? 'bg-emerald-100 text-emerald-800' : 'bg-amber-100 text-amber-800'}`}>
                          {d.is_approved ? 'Approved' : 'Pending'}
                        </span>
                        {!d.is_active && (
                          <span className="px-2 py-0.5 rounded-full text-2xs font-bold bg-emergency-100 text-emergency-800">
                            Blocked
                          </span>
                        )}
                      </td>
                      <td className="py-2.5 px-3 text-right space-x-2">
                        {d.is_approved ? (
                          <button
                            type="button"
                            onClick={() => handleDoctorDecision(d.doctor_profile_id, false)}
                            className="text-amber-700 hover:underline font-semibold"
                          >
                            Revoke
                          </button>
                        ) : (
                          <button
                            type="button"
                            onClick={() => handleDoctorDecision(d.doctor_profile_id, true)}
                            className="text-emerald-700 hover:underline font-semibold"
                          >
                            Approve
                          </button>
                        )}
                        <button
                          type="button"
                          onClick={() => handleToggleBlock(d.user_id)}
                          className="text-slate-600 hover:text-slate-900 font-semibold"
                        >
                          {d.is_active ? 'Block' : 'Unblock'}
                        </button>
                        <button
                          type="button"
                          onClick={() => handleDeleteUser(d.user_id, d.email)}
                          className="text-emergency-600 hover:text-emergency-800 font-semibold"
                        >
                          Delete
                        </button>
                      </td>
                    </tr>
                  ))}
                  {overview.receptionists.map((r) => (
                    <tr key={`rec-${r.id}`}>
                      <td className="py-2.5 px-3">
                        <div className="font-bold text-slate-900">{r.full_name}</div>
                        <div className="text-2xs text-slate-400">{r.email}</div>
                      </td>
                      <td className="py-2.5 px-3">Reception Desk</td>
                      <td className="py-2.5 px-3">
                        <span className={`px-2 py-0.5 rounded-full text-2xs font-bold ${r.is_active ? 'bg-emerald-100 text-emerald-800' : 'bg-emergency-100 text-emergency-800'}`}>
                          {r.is_active ? 'Active' : 'Blocked'}
                        </span>
                      </td>
                      <td className="py-2.5 px-3 text-right space-x-2">
                        <button
                          type="button"
                          onClick={() => handleToggleBlock(r.id)}
                          className="text-slate-600 hover:text-slate-900 font-semibold inline-flex items-center gap-1"
                        >
                          <Ban className="w-3 h-3" />
                          {r.is_active ? 'Block' : 'Unblock'}
                        </button>
                        <button
                          type="button"
                          onClick={() => handleDeleteUser(r.id, r.email)}
                          className="text-emergency-600 hover:text-emergency-800 font-semibold inline-flex items-center gap-1"
                        >
                          <Trash2 className="w-3 h-3" />
                          Delete
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {/* Audit Logs */}
          <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-2xs space-y-4">
            <h2 className="text-base font-bold text-slate-900">Recent Sanitized Audit Trail</h2>
            <div className="space-y-2 max-h-72 overflow-y-auto">
              {overview.recent_audit_logs.map((log) => (
                <div key={log.id} className="p-2.5 rounded-xl bg-slate-50 border border-slate-200 text-xs flex justify-between gap-4">
                  <div>
                    <span className="font-mono text-2xs font-bold bg-slate-200 text-slate-700 px-1.5 py-0.5 rounded mr-2">
                      {log.event_type}
                    </span>
                    <span className="text-slate-800">{log.description}</span>
                  </div>
                  <span className="text-2xs text-slate-400 shrink-0">
                    {log.actor} • {new Date(log.timestamp).toLocaleString()}
                  </span>
                </div>
              ))}
            </div>
          </div>
        </>
      )}
    </div>
  );
};
