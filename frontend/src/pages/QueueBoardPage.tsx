import React, { useEffect, useState } from 'react';
import { Tv, RefreshCw, ShieldCheck, CheckCircle2, Clock, Sparkles } from 'lucide-react';
import { useLanguage } from '../hooks/useLanguage';
import { api } from '../services/api';
import { QueueBoardItem } from '../types';

function todayIso(): string {
  const now = new Date();
  const y = now.getFullYear();
  const m = String(now.getMonth() + 1).padStart(2, '0');
  const d = String(now.getDate()).padStart(2, '0');
  return `${y}-${m}-${d}`;
}

export const QueueBoardPage: React.FC = () => {
  const { t } = useLanguage();
  const qb = t.queueBoard;

  const [selectedDate, setSelectedDate] = useState<string>(todayIso());
  const [items, setItems] = useState<QueueBoardItem[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [autoRefresh, setAutoRefresh] = useState(true);
  const [lastUpdated, setLastUpdated] = useState<string>('');

  const loadBoard = async () => {
    setIsLoading(true);
    try {
      const rows = await api.getQueueBoard(selectedDate || undefined);
      setItems(rows);
      setError(null);
      setLastUpdated(new Date().toLocaleTimeString());
    } catch (err: any) {
      setError(err.message || 'Unable to sync waiting-room queue board.');
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    loadBoard();
  }, [selectedDate]);

  useEffect(() => {
    if (!autoRefresh) return;
    const timer = setInterval(loadBoard, 15000);
    return () => clearInterval(timer);
  }, [autoRefresh, selectedDate]);

  const nowServing = items.filter((i) => i.status === 'in_consultation');
  const waiting = items.filter((i) => i.status === 'confirmed');
  const completed = items.filter((i) => i.status === 'completed');

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="bg-slate-900 text-white rounded-3xl p-6 sm:p-8 shadow-md flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div className="space-y-1.5">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-brand-500/20 border border-brand-400/30 text-brand-300 text-xs font-bold">
            <Tv className="w-4 h-4" />
            <span>OPD Lobby Display</span>
          </div>
          <h1 className="text-2xl sm:text-3xl font-black tracking-tight">{qb.title}</h1>
          <p className="text-xs sm:text-sm text-slate-300">{qb.subtitle}</p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <input
            type="date"
            value={selectedDate}
            onChange={(e) => setSelectedDate(e.target.value)}
            className="rounded-xl bg-slate-800 border border-slate-700 text-white px-3 py-2 text-xs font-semibold"
          />
          <label className="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-300 cursor-pointer">
            <input
              type="checkbox"
              checked={autoRefresh}
              onChange={(e) => setAutoRefresh(e.target.checked)}
              className="rounded border-slate-600 text-brand-500"
            />
            <span>{qb.autoRefreshLabel}</span>
          </label>
          <button
            type="button"
            onClick={loadBoard}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-brand-600 hover:bg-brand-500 text-white text-xs font-bold"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${isLoading ? 'animate-spin' : ''}`} />
            <span>{qb.refreshBtn}</span>
          </button>
        </div>
      </div>

      {/* Privacy Notice */}
      <div className="rounded-2xl bg-emerald-50 border border-emerald-200 px-4 py-3 text-xs text-emerald-900 flex flex-wrap items-center justify-between gap-2">
        <span className="inline-flex items-center gap-2 font-bold">
          <ShieldCheck className="w-4 h-4 text-emerald-700 shrink-0" />
          <span>{qb.privacyBanner}</span>
        </span>
        {lastUpdated && <span className="text-[11px] text-emerald-700 font-mono">Synced: {lastUpdated}</span>}
      </div>

      {error && (
        <div role="alert" className="rounded-2xl bg-emergency-50 border border-emergency-200 px-4 py-3 text-xs text-emergency-800 font-semibold">
          {error}
        </div>
      )}

      {items.length === 0 && !isLoading ? (
        <div className="bg-white rounded-2xl border border-slate-200 p-12 text-center text-sm font-semibold text-slate-500">
          {qb.noTokens}
        </div>
      ) : (
        <>
          {/* Now Serving Section */}
          <section className="space-y-3">
            <h2 className="text-sm font-black uppercase tracking-wider text-brand-800 flex items-center gap-2">
              <span className="w-2.5 h-2.5 rounded-full bg-emerald-500 animate-ping" />
              <span>{qb.nowServingTitle} ({nowServing.length})</span>
            </h2>
            {nowServing.length === 0 ? (
              <div className="bg-white rounded-2xl border border-slate-200 p-6 text-xs text-slate-500">
                No consultations currently in progress for {selectedDate}.
              </div>
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                {nowServing.map((item, i) => (
                  <div
                    key={`${item.token_number}-${i}`}
                    className="rounded-2xl bg-gradient-to-br from-brand-700 to-brand-900 text-white p-6 shadow-md space-y-2 border border-brand-600"
                  >
                    <div className="flex items-center justify-between">
                      <span className="text-3xl font-mono font-black tracking-tight">{item.token_number}</span>
                      <span className="px-2.5 py-1 rounded-full bg-white/15 text-xs font-bold">
                        {qb.roomLabel}: {item.room_number || 'OPD'}
                      </span>
                    </div>
                    <p className="text-sm font-bold text-brand-100">{item.doctor_name}</p>
                    <p className="text-xs text-brand-200">
                      {item.specialty_name || 'General OPD'} • {item.slot_time}
                    </p>
                  </div>
                ))}
              </div>
            )}
          </section>

          {/* Upcoming & Completed Columns */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
            <section className="lg:col-span-8 bg-white rounded-2xl border border-slate-200 p-5 shadow-2xs space-y-3">
              <h2 className="text-sm font-black uppercase tracking-wider text-slate-800 flex items-center gap-2">
                <Clock className="w-4 h-4 text-brand-600" />
                <span>{qb.waitingQueueTitle} ({waiting.length})</span>
              </h2>
              {waiting.length === 0 ? (
                <p className="text-xs text-slate-500 py-4">{qb.noTokens}</p>
              ) : (
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  {waiting.map((item, idx) => (
                    <div
                      key={`${item.token_number}-${idx}`}
                      className="rounded-xl border border-slate-200 p-4 flex items-center justify-between gap-3 bg-slate-50/70"
                    >
                      <div>
                        <p className="font-mono text-lg font-black text-slate-900">{item.token_number}</p>
                        <p className="text-xs font-bold text-slate-700">{item.doctor_name}</p>
                        <p className="text-[11px] text-slate-500">
                          {item.room_number || 'OPD'} • {item.slot_time}
                        </p>
                      </div>
                      {item.intake_ready && (
                        <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-bold bg-emerald-50 text-emerald-700 border border-emerald-200">
                          <Sparkles className="w-3 h-3" /> {qb.intakeReadyBadge}
                        </span>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </section>

            <section className="lg:col-span-4 bg-white rounded-2xl border border-slate-200 p-5 shadow-2xs space-y-3">
              <h2 className="text-sm font-black uppercase tracking-wider text-slate-600 flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4 text-emerald-600" />
                <span>{qb.completedTodayTitle} ({completed.length})</span>
              </h2>
              {completed.length === 0 ? (
                <p className="text-xs text-slate-400 py-4">—</p>
              ) : (
                <div className="space-y-2 max-h-72 overflow-y-auto">
                  {completed.map((item, idx) => (
                    <div
                      key={`${item.token_number}-${idx}`}
                      className="rounded-xl border border-slate-100 bg-slate-50 px-3 py-2 flex items-center justify-between text-xs"
                    >
                      <span className="font-mono font-bold text-slate-700">{item.token_number}</span>
                      <span className="text-slate-500">
                        {item.room_number || 'OPD'} • {item.slot_time}
                      </span>
                    </div>
                  ))}
                </div>
              )}
            </section>
          </div>
        </>
      )}
    </div>
  );
};
