import React, { useEffect, useState } from 'react';
import { CheckCircle2, Edit3, History, Save } from 'lucide-react';
import { ClinicalSummary } from '../../types';
import { api } from '../../services/api';
import { useLanguage } from '../../hooks/useLanguage';
import { useAuth } from '../../hooks/useAuth';

interface SummaryEditorProps {
  summary: ClinicalSummary;
  onSummaryUpdated: (updated: ClinicalSummary) => void;
}

export const SummaryEditor: React.FC<SummaryEditorProps> = ({ summary, onSummaryUpdated }) => {
  const { t } = useLanguage();
  const { user } = useAuth();
  const [clinicianNotes, setClinicianNotes] = useState(summary.clinician_notes || '');
  const [reviewerName, setReviewerName] = useState(
    summary.reviewed_by || user?.full_name || 'Dr. Demo Reviewer'
  );
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [actionSuccess, setActionSuccess] = useState<string | null>(null);

  useEffect(() => {
    setClinicianNotes(summary.clinician_notes || '');
    setReviewerName(summary.reviewed_by || user?.full_name || 'Dr. Demo Reviewer');
  }, [summary.id, summary.updated_at, summary.reviewed_by, summary.clinician_notes, user?.full_name]);

  const handleReview = async () => {
    setIsSubmitting(true);
    setActionSuccess(null);
    try {
      const updated = await api.reviewSummary(summary.encounter_id, {
        action: 'review',
        reviewed_by: reviewerName,
        clinician_notes: clinicianNotes,
        change_summary: 'Confirmed and reviewed by attending physician',
      });
      onSummaryUpdated(updated);
      setActionSuccess('Summary successfully marked as Reviewed.');
    } catch (err: any) {
      alert(err.message || 'Failed to review summary');
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleAmend = async () => {
    setIsSubmitting(true);
    setActionSuccess(null);
    try {
      const updated = await api.reviewSummary(summary.encounter_id, {
        action: 'amend',
        reviewed_by: reviewerName,
        clinician_notes: clinicianNotes,
        change_summary: 'Clinical amendments and observations added',
      });
      onSummaryUpdated(updated);
      setActionSuccess('Clinical amendment recorded with new revision snapshot.');
    } catch (err: any) {
      alert(err.message || 'Failed to amend summary');
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-6">
      <div className="flex items-center justify-between pb-4 border-b border-slate-100">
        <div>
          <h3 className="text-base font-bold text-slate-900 flex items-center gap-2">
            <Edit3 className="w-5 h-5 text-brand-600" />
            Physician Review & Clinical Sign-off
          </h3>
          <p className="text-xs text-slate-500 mt-0.5">
            Educational evaluation workflow: verify findings, record notes, and sign off draft.
          </p>
        </div>
        <span className="text-2xs font-extrabold uppercase px-2.5 py-1 rounded bg-slate-100 text-slate-700">
          Status: {summary.status.toUpperCase()}
        </span>
      </div>

      {actionSuccess && (
        <div className="p-3 bg-emerald-50 border border-emerald-200 rounded-xl text-emerald-800 text-xs flex items-center gap-2 font-medium">
          <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0" />
          <span>{actionSuccess}</span>
        </div>
      )}

      {/* Reviewer Name & Clinician Notes */}
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        <div>
          <label className="block text-xs font-semibold text-slate-700 mb-1">
            Reviewing Clinician Name:
          </label>
          <input
            type="text"
            value={reviewerName}
            onChange={(e) => setReviewerName(e.target.value)}
            className="w-full text-xs sm:text-sm rounded-xl border border-slate-300 p-2.5 text-slate-800 focus:ring-2 focus:ring-brand-500"
          />
        </div>
        <div>
          <label className="block text-xs font-semibold text-slate-700 mb-1">
            Encounter Status & Verification:
          </label>
          <div className="text-xs text-slate-500 bg-slate-50 p-2.5 rounded-xl border border-slate-200">
            {summary.reviewed_at ? (
              <span className="text-emerald-700 font-semibold">
                Signed on {new Date(summary.reviewed_at).toLocaleString()}
              </span>
            ) : (
              <span className="text-amber-700 font-semibold">Awaiting Doctor Verification</span>
            )}
          </div>
        </div>
      </div>

      <div>
        <label className="block text-xs font-semibold text-slate-700 mb-1">
          {t.summary.doctorNotes}:
        </label>
        <textarea
          rows={3}
          value={clinicianNotes}
          onChange={(e) => setClinicianNotes(e.target.value)}
          placeholder="Add clinical observations, medication corrections, or differential considerations..."
          className="w-full text-xs sm:text-sm rounded-xl border border-slate-300 p-3 text-slate-800 focus:ring-2 focus:ring-brand-500"
        />
      </div>

      {/* Review Action Buttons */}
      <div className="flex flex-wrap items-center justify-end gap-3 pt-2">
        <button
          type="button"
          disabled={isSubmitting}
          onClick={handleAmend}
          className="px-4 py-2.5 rounded-xl text-xs font-bold text-slate-700 bg-slate-100 hover:bg-slate-200 border border-slate-300 flex items-center gap-1.5 transition-colors"
        >
          <Save className="w-4 h-4 text-slate-600" />
          <span>Save Amendment</span>
        </button>

        <button
          type="button"
          disabled={isSubmitting}
          onClick={handleReview}
          className="px-5 py-2.5 rounded-xl text-xs sm:text-sm font-bold text-white bg-emerald-600 hover:bg-emerald-700 flex items-center gap-2 shadow-xs transition-all active:scale-95"
        >
          <CheckCircle2 className="w-4 h-4 text-white" />
          <span>{t.summary.markReviewedBtn}</span>
        </button>
      </div>

      {/* Revisions History Timeline */}
      {summary.revisions && summary.revisions.length > 0 && (
        <div className="pt-4 border-t border-slate-100 space-y-3">
          <h4 className="text-xs font-bold uppercase tracking-wider text-slate-500 flex items-center gap-1.5">
            <History className="w-3.5 h-3.5" />
            {t.summary.revisionsHistory} ({summary.revisions.length})
          </h4>
          <div className="space-y-2">
            {summary.revisions.map((rev) => (
              <div
                key={rev.id}
                className="bg-slate-50 p-2.5 rounded-lg border border-slate-200 text-2xs flex items-center justify-between"
              >
                <div>
                  <span className="font-bold text-slate-800">
                    Rev #{rev.revision_number} ({rev.new_status})
                  </span>
                  <span className="text-slate-500 ml-2">{rev.change_summary}</span>
                </div>
                <div className="text-slate-400">
                  {rev.edited_by} • {new Date(rev.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};

