import React from 'react';
import { Printer, AlertTriangle, ShieldCheck, UserCheck, FileCheck2, Sparkles } from 'lucide-react';
import { ClinicalSummary } from '../../types';
import { StatusBadge } from '../common/StatusBadge';

interface SummaryPrintViewProps {
  summary: ClinicalSummary;
}

export const SummaryPrintView: React.FC<SummaryPrintViewProps> = ({ summary }) => {
  const data = summary.structured_data;

  const handlePrint = () => {
    window.print();
  };

  return (
    <div className="space-y-6">
      {/* Action header (Hidden in print) */}
      <div className="no-print flex items-center justify-between bg-white p-4 rounded-xl border border-slate-200 shadow-2xs">
        <div className="flex items-center gap-2">
          <StatusBadge status={summary.status} type="summary_status" />
          <span className="text-xs text-slate-500 font-medium">
            Source: <strong className="text-slate-800">{summary.generation_source}</strong>
          </span>
        </div>
        <button
          type="button"
          onClick={handlePrint}
          className="inline-flex items-center gap-2 px-4 py-2 bg-slate-900 hover:bg-slate-800 text-white rounded-lg text-xs font-semibold shadow-xs transition-all active:scale-95"
        >
          <Printer className="w-4 h-4" />
          <span>Print / Export PDF</span>
        </button>
      </div>

      {/* Printable Clinical Sheet */}
      <div className="bg-white rounded-2xl border border-slate-200 p-6 sm:p-10 shadow-sm text-slate-900 space-y-6 print:border-none print:p-0 print:shadow-none">
        {/* Document Header */}
        <div className="border-b-2 border-slate-900 pb-5 flex justify-between items-start">
          <div>
            <h1 className="text-2xl font-black tracking-tight text-slate-900 uppercase">
              Clinical Intake History Summary
            </h1>
            <p className="text-xs text-slate-500 font-semibold tracking-wide uppercase mt-0.5">
              MediCare AI-Assisted Clinical Case-Taking Prototype
            </p>
          </div>
          <div className="text-right">
            <span className="inline-block px-3 py-1 bg-amber-100 text-amber-900 text-2xs font-extrabold uppercase rounded border border-amber-300">
              {summary.status.toUpperCase()}
            </span>
            <p className="text-2xs text-slate-400 mt-1">Generated: {new Date(summary.created_at).toLocaleString()}</p>
          </div>
        </div>

        {/* Prominent Educational Prototype Disclaimer */}
        <div className="bg-amber-50 border border-amber-300 rounded-xl p-3.5 text-xs text-amber-900 font-medium">
          <p className="font-bold mb-0.5 flex items-center gap-1.5 text-amber-800">
            <AlertTriangle className="w-4 h-4 text-amber-600 shrink-0" />
            EDUCATIONAL DEMONSTRATION NOTICE (NON-CLINICAL USE)
          </p>
          <p className="text-2xs text-amber-800 leading-relaxed">
            {data.educational_disclaimer}
          </p>
        </div>

        {/* Patient & Encounter Metadata Table */}
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 p-4 bg-slate-50 rounded-xl border border-slate-200 text-xs">
          <div>
            <span className="text-slate-400 font-medium block">Synthetic Patient Ref</span>
            <span className="font-bold text-slate-800 text-sm">{summary.patient_ref}</span>
          </div>
          <div>
            <span className="text-slate-400 font-medium block">Encounter Reference</span>
            <span className="font-bold text-slate-800 text-sm">{summary.encounter_ref}</span>
          </div>
          <div>
            <span className="text-slate-400 font-medium block">Generation Mode</span>
            <span className="font-bold text-brand-700">{summary.generation_source}</span>
          </div>
          <div>
            <span className="text-slate-400 font-medium block">Reviewing Physician</span>
            <span className="font-bold text-slate-800">{summary.reviewed_by || 'Pending Review'}</span>
          </div>
        </div>

        {/* Emergency Warning Flags (if any) */}
        {data.emergency_warning_flags && data.emergency_warning_flags.length > 0 && (
          <div className="bg-emergency-50 border-2 border-emergency-500 rounded-xl p-4 text-emergency-900 space-y-2">
            <h3 className="font-black text-xs uppercase tracking-wider text-emergency-800 flex items-center gap-1.5">
              <AlertTriangle className="w-4 h-4 text-emergency-600 shrink-0" />
              Critical Warning Flags Triggered During Intake:
            </h3>
            <ul className="list-disc list-inside text-xs space-y-1 text-emergency-800">
              {data.emergency_warning_flags.map((flag, i) => (
                <li key={i}>
                  <strong>[{flag.rule_id}] {flag.symptom}:</strong> {flag.description}
                </li>
              ))}
            </ul>
          </div>
        )}

        {/* Structured Clinical Sections */}
        <div className="space-y-4 text-xs sm:text-sm">
          {/* Chief Complaint & HPI */}
          <div className="border border-slate-200 rounded-xl p-4 space-y-2">
            <div className="flex justify-between items-center">
              <h4 className="font-bold text-slate-900 text-sm uppercase tracking-wide">
                Chief Complaint & History of Present Illness (HPI)
              </h4>
              <StatusBadge status={data.chief_complaint.provenance} type="provenance" />
            </div>
            <p className="font-semibold text-slate-800">{data.chief_complaint.content}</p>
            <p className="text-slate-700 leading-relaxed">{data.history_of_present_illness.content}</p>
          </div>

          {/* Past Medical & Surgical */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div className="border border-slate-200 rounded-xl p-4 space-y-1">
              <div className="flex justify-between items-center mb-1">
                <h5 className="font-bold text-slate-800 uppercase text-xs">Past Medical History</h5>
                <StatusBadge status={data.past_medical_history.provenance} type="provenance" />
              </div>
              <p className="text-slate-700">{data.past_medical_history.content}</p>
            </div>
            <div className="border border-slate-200 rounded-xl p-4 space-y-1">
              <div className="flex justify-between items-center mb-1">
                <h5 className="font-bold text-slate-800 uppercase text-xs">Past Surgical History</h5>
                <StatusBadge status={data.past_surgical_history.provenance} type="provenance" />
              </div>
              <p className="text-slate-700">{data.past_surgical_history.content}</p>
            </div>
          </div>

          {/* Current Medications & Allergies */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div className="border border-slate-200 rounded-xl p-4 space-y-2">
              <div className="flex justify-between items-center">
                <h5 className="font-bold text-slate-800 uppercase text-xs">Reported Medications</h5>
                <StatusBadge status={data.medications_provenance} type="provenance" />
              </div>
              {data.current_medications.length > 0 ? (
                <ul className="space-y-1 text-slate-700 text-xs">
                  {data.current_medications.map((m, i) => (
                    <li key={i} className="flex items-center gap-2">
                      <span className="w-1.5 h-1.5 rounded-full bg-brand-500"></span>
                      <strong>{m.name}</strong> — {m.dosage}
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="text-slate-400 italic text-xs">No regular medications reported.</p>
              )}
            </div>

            <div className="border border-slate-200 rounded-xl p-4 space-y-2">
              <div className="flex justify-between items-center">
                <h5 className="font-bold text-slate-800 uppercase text-xs">Known Allergies</h5>
                <StatusBadge status={data.allergies_provenance} type="provenance" />
              </div>
              {data.allergies.length > 0 ? (
                <ul className="space-y-1 text-slate-700 text-xs">
                  {data.allergies.map((a, i) => (
                    <li key={i} className="flex items-center gap-2 text-emergency-700 font-semibold">
                      <span className="w-1.5 h-1.5 rounded-full bg-emergency-500"></span>
                      {a.allergen} ({a.reaction || 'Potential allergic risk'})
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="text-slate-400 italic text-xs">No known drug/food allergies reported.</p>
              )}
            </div>
          </div>

          {/* Review of Systems & Lifestyle */}
          <div className="border border-slate-200 rounded-xl p-4 space-y-2">
            <div className="flex justify-between items-center">
              <h5 className="font-bold text-slate-800 uppercase text-xs">
                Systemic Review & Lifestyle Background
              </h5>
              <StatusBadge status={data.review_of_systems.provenance} type="provenance" />
            </div>
            <p className="text-slate-700 text-xs leading-relaxed">{data.review_of_systems.content}</p>
            <p className="text-slate-700 text-xs leading-relaxed pt-1 border-t border-slate-100">
              <strong>Personal & Family Background:</strong> {data.family_history.content} • {data.personal_and_social_history.content}
            </p>
          </div>

          {/* Document Findings */}
          <div className="border border-slate-200 rounded-xl p-4 space-y-2">
            <div className="flex justify-between items-center">
              <h5 className="font-bold text-slate-800 uppercase text-xs">
                Extracted Prior Document Findings
              </h5>
              <StatusBadge status={data.investigations_and_documents.provenance} type="provenance" />
            </div>
            <p className="text-slate-700 font-mono text-xs whitespace-pre-wrap">
              {data.investigations_and_documents.content}
            </p>
          </div>

          {/* Verification Items */}
          {data.items_requiring_clinician_verification && data.items_requiring_clinician_verification.length > 0 && (
            <div className="border border-indigo-200 bg-indigo-50/40 rounded-xl p-4 space-y-1">
              <h5 className="font-bold text-indigo-900 uppercase text-xs">
                Items Requiring Clinician In-Person Verification:
              </h5>
              <ul className="list-disc list-inside text-xs text-indigo-950 space-y-0.5">
                {data.items_requiring_clinician_verification.map((item, i) => (
                  <li key={i}>{item}</li>
                ))}
              </ul>
            </div>
          )}
        </div>

        {/* Doctor Verification Signature Box */}
        <div className="pt-6 border-t-2 border-slate-200 grid grid-cols-2 gap-8 text-xs">
          <div>
            <p className="font-semibold text-slate-500">Clinician Notes:</p>
            <p className="italic text-slate-800 mt-1">
              {summary.clinician_notes || 'No custom clinician notes recorded.'}
            </p>
          </div>
          <div className="text-right flex flex-col justify-end items-end">
            <div className="w-48 border-b border-slate-400 pb-1 mb-1 text-center font-bold text-slate-900">
              {summary.reviewed_by || '_____________________'}
            </div>
            <span className="text-2xs text-slate-400">Attending Medical Practitioner Signature</span>
            {summary.reviewed_at && (
              <span className="text-3xs text-emerald-700 font-semibold mt-0.5">
                Verified on {new Date(summary.reviewed_at).toLocaleDateString()}
              </span>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

