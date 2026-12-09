import React, { useEffect, useState } from 'react';
import { BarChart3, Clock, AlertTriangle, Users, CalendarCheck2, FileText, RefreshCw } from 'lucide-react';
import { api } from '../services/api';
import { AnalyticsResponse } from '../types';
import { MetricCard } from '../components/doctor/MetricCard';
import { AnalyticsCharts } from '../components/analytics/AnalyticsCharts';

export const AnalyticsDashboardPage: React.FC = () => {
  const [analytics, setAnalytics] = useState<AnalyticsResponse | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchAnalytics = () => {
    setIsLoading(true);
    setError(null);
    api.getDashboardAnalytics()
      .then(setAnalytics)
      .catch((err: any) => {
        console.error('Error fetching analytics:', err);
        setError(err.message || 'Unable to load analytics metrics.');
      })
      .finally(() => setIsLoading(false));
  };

  useEffect(() => {
    fetchAnalytics();
  }, []);

  if (isLoading) {
    return (
      <div className="text-center py-20">
        <Clock className="w-8 h-8 text-brand-600 animate-spin mx-auto mb-3" />
        <p className="text-sm font-semibold text-slate-600">Computing analytics from database...</p>
      </div>
    );
  }

  if (error || !analytics) {
    return (
      <div className="max-w-md mx-auto bg-white p-8 rounded-2xl border border-slate-200 text-center space-y-4">
        <AlertTriangle className="w-10 h-10 text-emergency-500 mx-auto" />
        <h3 className="text-base font-bold text-slate-900">Analytics Unavailable</h3>
        <p className="text-xs text-slate-500">{error || 'Could not retrieve dashboard metrics.'}</p>
        <button
          type="button"
          onClick={fetchAnalytics}
          className="px-4 py-2 bg-brand-700 text-white rounded-xl text-xs font-bold"
        >
          Retry
        </button>
      </div>
    );
  }

  const { metrics } = analytics;

  return (
    <div className="space-y-8">
      {/* Top Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl sm:text-3xl font-black text-slate-900 tracking-tight flex items-center gap-2.5">
            <BarChart3 className="w-7 h-7 text-brand-700" />
            Intake Analytics & Operational Metrics
          </h1>
          <p className="text-xs sm:text-sm text-slate-500 mt-1">
            Real-time aggregate performance indicators computed directly from normalized database records.
          </p>
        </div>

        <button
          type="button"
          onClick={fetchAnalytics}
          className="inline-flex items-center gap-2 px-3.5 py-2 rounded-xl text-xs font-semibold text-slate-700 bg-white hover:bg-slate-50 border border-slate-200 shadow-2xs transition-colors self-start sm:self-auto"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${isLoading ? 'animate-spin' : ''}`} />
          <span>Refresh Data</span>
        </button>
      </div>

      {/* Summary Metrics */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <MetricCard
          title="Total Synthetic Cohort"
          value={metrics.total_patients}
          subtitle="Patients evaluated"
          icon={Users}
          variant="brand"
        />
        <MetricCard
          title="Completion Rate"
          value={`${metrics.completion_rate_percentage}%`}
          subtitle={`${metrics.completed_interviews} of ${metrics.total_encounters} completed`}
          icon={CalendarCheck2}
          variant="success"
        />
        <MetricCard
          title="Average Duration"
          value={`${metrics.average_completion_time_minutes} min`}
          subtitle="Calculated from intake timestamps"
          icon={Clock}
        />
        <MetricCard
          title="Warning Symptoms"
          value={metrics.encounters_with_warning_flags}
          subtitle="Triggered red flag rules"
          icon={AlertTriangle}
          variant={metrics.encounters_with_warning_flags > 0 ? 'warning' : 'default'}
        />
      </div>

      {/* Integrated OPD & Rx Counts Row */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <MetricCard
          title="OPD Appointments"
          value={metrics.total_appointments ?? 0}
          subtitle="Confirmed & completed bookings"
          icon={CalendarCheck2}
          variant="brand"
        />
        <MetricCard
          title="Issued Digital Rx"
          value={metrics.total_prescriptions_issued ?? 0}
          subtitle="Permanently locked & printable"
          icon={FileText}
          variant="success"
        />
        <MetricCard
          title="Summaries Reviewed"
          value={metrics.summaries_reviewed}
          subtitle={`${metrics.summaries_awaiting_review} awaiting physician review`}
          icon={FileText}
        />
      </div>

      {/* Charts */}
      <AnalyticsCharts analytics={analytics} />

      {/* Non-clinical Claims Disclaimer */}
      <div className="bg-slate-100 rounded-2xl p-4 border border-slate-200 text-xs text-slate-600 leading-relaxed text-center">
        <strong className="text-slate-800">Academic Disclaimer:</strong> {analytics.educational_disclaimer}
      </div>
    </div>
  );
};

