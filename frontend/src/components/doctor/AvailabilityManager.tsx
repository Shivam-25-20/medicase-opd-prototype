import React, { useEffect, useState } from 'react';
import { CalendarClock, Plus, Trash2, Power, AlertCircle, CheckCircle2 } from 'lucide-react';
import { api } from '../../services/api';
import { AvailabilityRule } from '../../types';

const DAY_LABELS = [
  'Monday',
  'Tuesday',
  'Wednesday',
  'Thursday',
  'Friday',
  'Saturday',
  'Sunday',
];

export const AvailabilityManager: React.FC = () => {
  const [rules, setRules] = useState<AvailabilityRule[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<string | null>(null);

  const [dayOfWeek, setDayOfWeek] = useState<number>(0);
  const [startTime, setStartTime] = useState<string>('09:00');
  const [endTime, setEndTime] = useState<string>('13:00');
  const [slotDurationMins, setSlotDurationMins] = useState<number>(15);
  const [submitting, setSubmitting] = useState(false);

  const loadRules = async () => {
    setIsLoading(true);
    setError(null);
    try {
      const data = await api.getMyAvailability();
      setRules(data);
    } catch (err: any) {
      setError(err.message || 'Could not load OPD availability rules.');
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    loadRules();
  }, []);

  const handleAddRule = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setFeedback(null);
    setSubmitting(true);
    try {
      const normalizedStart = startTime.length === 5 ? `${startTime}:00` : startTime;
      const normalizedEnd = endTime.length === 5 ? `${endTime}:00` : endTime;
      const created = await api.addMyAvailability({
        day_of_week: dayOfWeek,
        start_time: normalizedStart,
        end_time: normalizedEnd,
        slot_duration_mins: slotDurationMins,
      });
      setRules((prev) =>
        [...prev, created].sort((a, b) =>
          a.day_of_week !== b.day_of_week
            ? a.day_of_week - b.day_of_week
            : a.start_time.localeCompare(b.start_time)
        )
      );
      setFeedback(`Added ${DAY_LABELS[created.day_of_week]} window (${created.start_time.slice(0, 5)}–${created.end_time.slice(0, 5)}).`);
    } catch (err: any) {
      setError(err.message || 'Failed to add availability rule.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleToggle = async (ruleId: number) => {
    setError(null);
    setFeedback(null);
    try {
      const updated = await api.toggleMyAvailability(ruleId);
      setRules((prev) => prev.map((r) => (r.id === ruleId ? updated : r)));
      setFeedback(`Schedule window is now ${updated.is_active ? 'active' : 'paused'}.`);
    } catch (err: any) {
      setError(err.message || 'Failed to toggle rule.');
    }
  };

  const handleDelete = async (ruleId: number) => {
    setError(null);
    setFeedback(null);
    try {
      await api.deleteMyAvailability(ruleId);
      setRules((prev) => prev.filter((r) => r.id !== ruleId));
      setFeedback('Availability rule removed.');
    } catch (err: any) {
      setError(err.message || 'Failed to delete rule.');
    }
  };

  return (
    <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-2xs space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b border-slate-100 pb-4">
        <div className="flex items-center gap-2.5">
          <CalendarClock className="w-5 h-5 text-brand-700" />
          <div>
            <h2 className="text-lg font-extrabold text-slate-900">Weekly OPD Availability Schedule</h2>
            <p className="text-xs text-slate-500">
              Define recurring consultation windows. Online patients and Reception Desk book open slots directly from these rules.
            </p>
          </div>
        </div>
      </div>

      {error && (
        <div role="alert" className="rounded-xl bg-emergency-50 border border-emergency-200 p-3 text-xs text-emergency-800 flex items-center gap-2">
          <AlertCircle className="w-4 h-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {feedback && (
        <div className="rounded-xl bg-emerald-50 border border-emerald-200 p-3 text-xs text-emerald-800 flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4 shrink-0" />
          <span>{feedback}</span>
        </div>
      )}

      <form onSubmit={handleAddRule} className="grid grid-cols-1 sm:grid-cols-5 gap-3 bg-slate-50 p-4 rounded-xl border border-slate-200 items-end">
        <div>
          <label className="block text-[11px] font-bold uppercase tracking-wide text-slate-600 mb-1">
            Day of Week
          </label>
          <select
            value={dayOfWeek}
            onChange={(e) => setDayOfWeek(Number(e.target.value))}
            className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs font-medium text-slate-800"
          >
            {DAY_LABELS.map((label, idx) => (
              <option key={idx} value={idx}>
                {label}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="block text-[11px] font-bold uppercase tracking-wide text-slate-600 mb-1">
            Start Time
          </label>
          <input
            type="time"
            required
            value={startTime}
            onChange={(e) => setStartTime(e.target.value)}
            className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs font-medium text-slate-800"
          />
        </div>

        <div>
          <label className="block text-[11px] font-bold uppercase tracking-wide text-slate-600 mb-1">
            End Time
          </label>
          <input
            type="time"
            required
            value={endTime}
            onChange={(e) => setEndTime(e.target.value)}
            className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs font-medium text-slate-800"
          />
        </div>

        <div>
          <label className="block text-[11px] font-bold uppercase tracking-wide text-slate-600 mb-1">
            Slot Size
          </label>
          <select
            value={slotDurationMins}
            onChange={(e) => setSlotDurationMins(Number(e.target.value))}
            className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs font-medium text-slate-800"
          >
            {[15, 20, 30, 45, 60].map((m) => (
              <option key={m} value={m}>
                {m} mins
              </option>
            ))}
          </select>
        </div>

        <button
          type="submit"
          disabled={submitting}
          className="inline-flex items-center justify-center gap-1.5 rounded-xl bg-brand-700 hover:bg-brand-800 disabled:opacity-60 text-white font-bold text-xs px-4 py-2.5 transition-colors"
        >
          <Plus className="w-4 h-4" />
          <span>{submitting ? 'Saving...' : 'Add Window'}</span>
        </button>
      </form>

      {isLoading ? (
        <p className="text-xs text-slate-500 py-4">Loading schedule rules...</p>
      ) : rules.length === 0 ? (
        <p className="text-xs text-slate-500 py-4">
          No consultation windows configured yet. Add your first availability window above so patients can book slots.
        </p>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse text-xs">
            <thead>
              <tr className="border-b border-slate-200 text-slate-500 font-bold uppercase tracking-wider text-[11px]">
                <th className="py-2.5 px-3">Day</th>
                <th className="py-2.5 px-3">Window</th>
                <th className="py-2.5 px-3">Slot Duration</th>
                <th className="py-2.5 px-3">Status</th>
                <th className="py-2.5 px-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {rules.map((r) => (
                <tr key={r.id} className="hover:bg-slate-50/70">
                  <td className="py-2.5 px-3 font-bold text-slate-900">{DAY_LABELS[r.day_of_week] || `Day ${r.day_of_week}`}</td>
                  <td className="py-2.5 px-3 text-slate-700 font-mono">
                    {r.start_time.slice(0, 5)} – {r.end_time.slice(0, 5)}
                  </td>
                  <td className="py-2.5 px-3 text-slate-600">{r.slot_duration_mins} min</td>
                  <td className="py-2.5 px-3">
                    <span
                      className={`inline-flex items-center px-2 py-0.5 rounded-full text-[11px] font-bold ${
                        r.is_active
                          ? 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                          : 'bg-slate-100 text-slate-600 border border-slate-200'
                      }`}
                    >
                      {r.is_active ? 'Active' : 'Paused'}
                    </span>
                  </td>
                  <td className="py-2.5 px-3 text-right space-x-2">
                    <button
                      type="button"
                      onClick={() => handleToggle(r.id)}
                      className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg border border-slate-200 bg-white hover:bg-slate-50 text-slate-700 font-semibold"
                    >
                      <Power className="w-3.5 h-3.5" />
                      <span>{r.is_active ? 'Pause' : 'Enable'}</span>
                    </button>
                    <button
                      type="button"
                      onClick={() => handleDelete(r.id)}
                      className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg border border-emergency-200 bg-emergency-50/40 hover:bg-emergency-50 text-emergency-700 font-semibold"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                      <span>Delete</span>
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
};
