import React, { useEffect, useState } from 'react';
import {
  Users,
  CalendarCheck2,
  Clock,
  AlertTriangle,
  RefreshCw,
  CalendarClock,
  ClipboardList,
  Stethoscope,
} from 'lucide-react';
import { useLanguage } from '../hooks/useLanguage';
import { useAuth } from '../hooks/useAuth';
import { api } from '../services/api';
import { Encounter, DashboardMetrics } from '../types';
import { MetricCard } from '../components/doctor/MetricCard';
import { EncounterFilter } from '../components/doctor/EncounterFilter';
import { EncounterTable } from '../components/doctor/EncounterTable';
import { AvailabilityManager } from '../components/doctor/AvailabilityManager';
import { ConsultationQueuePanel } from '../components/doctor/ConsultationQueuePanel';

export const DoctorDashboardPage: React.FC = () => {
  const { t } = useLanguage();
  const { user } = useAuth();
  const isApprovedDoctor =
    user?.role === 'doctor' && Boolean(user?.doctor_profile?.is_approved);
  const isUnapprovedDoctor =
    user?.role === 'doctor' && user?.doctor_profile && !user.doctor_profile.is_approved;
  const [activeTab, setActiveTab] = useState<'queue' | 'encounters' | 'schedule'>(
    user?.role === 'doctor' ? 'queue' : 'encounters'
  );

  const [metrics, setMetrics] = useState<DashboardMetrics | null>(null);
  const [encounters, setEncounters] = useState<Encounter[]>([]);
  const [isLoading, setIsLoading] = useState(true);

  // Filters
  const [searchQuery, setSearchQuery] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [languageFilter, setLanguageFilter] = useState('');
  const [hasRedFlags, setHasRedFlags] = useState<boolean | null>(null);

  const fetchDashboardData = () => {
    setIsLoading(true);
    Promise.all([
      api.getDashboardAnalytics().then((res) => setMetrics(res.metrics)),
      api.listEncounters({
        page: 1,
        pageSize: 50,
        search: searchQuery || undefined,
        status: statusFilter || undefined,
        language: languageFilter || undefined,
        hasRedFlags: hasRedFlags ?? undefined,
      }).then((res) => setEncounters(res.items)),
    ])
      .catch((err) => console.error('Dashboard load error:', err))
      .finally(() => setIsLoading(false));
  };

  useEffect(() => {
    fetchDashboardData();
  }, [searchQuery, statusFilter, languageFilter, hasRedFlags]);

  return (
    <div className="space-y-8">
      {isUnapprovedDoctor && (
        <div className="bg-amber-50 border border-amber-300 rounded-2xl p-5 text-amber-950 flex items-start gap-3">
          <AlertTriangle className="w-5 h-5 text-amber-600 shrink-0 mt-0.5" />
          <div className="text-xs sm:text-sm">
            <p className="font-bold">Doctor Profile Pending SuperAdmin Verification</p>
            <p className="text-amber-800 mt-0.5">
              Patients cannot book consultations with you until a SuperAdmin approves your profile ({user?.doctor_profile?.license_number}).
            </p>
          </div>
        </div>
      )}
      {/* Top Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl sm:text-3xl font-black text-slate-900 tracking-tight">
            {t.doctor.title}
          </h1>
          <p className="text-xs sm:text-sm text-slate-500 mt-1">
            {t.doctor.subtitle}
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2 self-start sm:self-auto">
          {isApprovedDoctor && (
            <div className="inline-flex flex-wrap rounded-xl bg-slate-100 p-1 border border-slate-200">
              <button
                type="button"
                onClick={() => setActiveTab('queue')}
                className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-bold transition-colors ${
                  activeTab === 'queue'
                    ? 'bg-white text-slate-900 shadow-2xs'
                    : 'text-slate-600 hover:text-slate-900'
                }`}
              >
                <Stethoscope className="w-3.5 h-3.5" />
                <span>Consultation Queue</span>
              </button>
              <button
                type="button"
                onClick={() => setActiveTab('encounters')}
                className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-bold transition-colors ${
                  activeTab === 'encounters'
                    ? 'bg-white text-slate-900 shadow-2xs'
                    : 'text-slate-600 hover:text-slate-900'
                }`}
              >
                <ClipboardList className="w-3.5 h-3.5" />
                <span>Clinical Summaries</span>
              </button>
              <button
                type="button"
                onClick={() => setActiveTab('schedule')}
                className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-bold transition-colors ${
                  activeTab === 'schedule'
                    ? 'bg-white text-slate-900 shadow-2xs'
                    : 'text-slate-600 hover:text-slate-900'
                }`}
              >
                <CalendarClock className="w-3.5 h-3.5" />
                <span>OPD Schedule</span>
              </button>
            </div>
          )}
          <button
            type="button"
            onClick={fetchDashboardData}
            className="inline-flex items-center gap-2 px-3.5 py-2 rounded-xl text-xs font-semibold text-slate-700 bg-white hover:bg-slate-50 border border-slate-200 shadow-2xs transition-colors"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${isLoading ? 'animate-spin' : ''}`} />
            <span>Refresh Records</span>
          </button>
        </div>
      </div>

      {activeTab === 'schedule' && isApprovedDoctor ? (
        <AvailabilityManager />
      ) : activeTab === 'queue' && isApprovedDoctor ? (
        <ConsultationQueuePanel />
      ) : (
        <>

      {/* Metrics Row */}
      {metrics && (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <MetricCard
            title="Total Patients"
            value={metrics.total_patients}
            subtitle="Synthetic intake cohort"
            icon={Users}
            variant="brand"
          />
          <MetricCard
            title="Completed"
            value={metrics.completed_interviews}
            subtitle={`${metrics.completion_rate_percentage}% completion rate`}
            icon={CalendarCheck2}
            variant="success"
          />
          <MetricCard
            title="Avg Intake Time"
            value={`${metrics.average_completion_time_minutes}m`}
            subtitle="From check-in to submit"
            icon={Clock}
          />
          <MetricCard
            title="Emergency Flags"
            value={metrics.encounters_with_warning_flags}
            subtitle="Immediate triage review"
            icon={AlertTriangle}
            variant={metrics.encounters_with_warning_flags > 0 ? 'warning' : 'default'}
          />
        </div>
      )}

      {/* Encounter Filtering & Table Section */}
      <div className="space-y-4">
        <EncounterFilter
          searchQuery={searchQuery}
          onSearchChange={setSearchQuery}
          statusFilter={statusFilter}
          onStatusChange={setStatusFilter}
          hasRedFlags={hasRedFlags}
          onRedFlagsToggle={setHasRedFlags}
          languageFilter={languageFilter}
          onLanguageChange={setLanguageFilter}
        />

        <EncounterTable encounters={encounters} isLoading={isLoading} />
      </div>
        </>
      )}
    </div>
  );
};

