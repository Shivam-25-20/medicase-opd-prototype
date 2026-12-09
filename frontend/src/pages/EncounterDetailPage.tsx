import React, { useEffect, useState } from 'react';
import { useParams, useSearchParams, Link } from 'react-router-dom';
import {
  ArrowLeft,
  User,
  Clock,
  FileText,
  AlertTriangle,
} from 'lucide-react';
import { useLanguage } from '../hooks/useLanguage';
import { useAuth } from '../hooks/useAuth';
import { api } from '../services/api';
import { EncounterDetail, ClinicalSummary, InterviewAnswer, MedicalDocument } from '../types';
import { StatusBadge } from '../components/common/StatusBadge';
import { SummaryEditor } from '../components/doctor/SummaryEditor';
import { SummaryPrintView } from '../components/patient/SummaryPrintView';
import { PrescriptionComposer } from '../components/doctor/PrescriptionComposer';
import { VitalsCard } from '../components/doctor/VitalsCard';

export const EncounterDetailPage: React.FC = () => {
  const { encounterId } = useParams<{ encounterId: string }>();
  const [searchParams] = useSearchParams();
  const { language, t } = useLanguage();
  const { user } = useAuth();

  const initialTab = searchParams.get('tab') === 'prescription' ? 'prescription' : 'summary';

  const [encounter, setEncounter] = useState<EncounterDetail | null>(null);
  const [summary, setSummary] = useState<ClinicalSummary | null>(null);
  const [answers, setAnswers] = useState<InterviewAnswer[]>([]);
  const [documents, setDocuments] = useState<MedicalDocument[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<'summary' | 'answers' | 'documents' | 'prescription'>(initialTab);

  useEffect(() => {
    if (!encounterId) return;

    setIsLoading(true);
    setLoadError(null);
    Promise.all([
      api.getEncounter(Number(encounterId)),
      api.generateSummary(Number(encounterId), false).catch(() => null),
      api.getEncounterAnswers(Number(encounterId)).catch(() => []),
      api.getEncounterDocuments(Number(encounterId)).catch(() => []),
    ])
      .then(([encData, summaryData, answersData, docsData]) => {
        setEncounter(encData);
        setSummary(summaryData);
        setAnswers(answersData);
        setDocuments(docsData);
      })
      .catch((err: any) => {
        console.error('Failed to load encounter detail:', err);
        setLoadError(err.message || 'Unable to load encounter details.');
      })
      .finally(() => setIsLoading(false));
  }, [encounterId]);

  if (isLoading) {
    return (
      <div className="text-center py-20">
        <Clock className="w-8 h-8 text-brand-600 animate-spin mx-auto mb-3" />
        <p className="text-sm font-semibold text-slate-600">{t.common.loading}</p>
      </div>
    );
  }

  if (loadError || !encounter) {
    return (
      <div className="max-w-md mx-auto bg-white p-8 rounded-2xl border border-slate-200 text-center space-y-4">
        <AlertTriangle className="w-10 h-10 text-emergency-500 mx-auto" />
        <h3 className="text-base font-bold text-slate-900">Encounter Not Accessible</h3>
        <p className="text-xs text-slate-500">{loadError || 'Encounter record was not found.'}</p>
        <Link
          to="/doctor"
          className="inline-block px-4 py-2 bg-brand-700 text-white rounded-xl text-xs font-bold"
        >
          Back to Doctor Dashboard
        </Link>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Back button & Breadcrumb */}
      <div className="flex items-center gap-3">
        <Link
          to="/doctor"
          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold text-slate-600 hover:text-slate-900 bg-white border border-slate-200 transition-colors shadow-2xs"
        >
          <ArrowLeft className="w-4 h-4" />
          <span>Back to Dashboard</span>
        </Link>
        <span className="text-slate-400 text-xs">/</span>
        <span className="text-xs font-mono font-bold text-slate-700">{encounter.encounter_ref}</span>
      </div>

      {/* Patient Overview Card */}
      <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-2xs space-y-4">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div className="flex items-center gap-3.5">
            <div className="w-12 h-12 rounded-xl bg-brand-50 flex items-center justify-center text-brand-700 shrink-0">
              <User className="w-6 h-6" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h2 className="text-lg sm:text-xl font-bold text-slate-900">
                  {encounter.patient?.full_name || 'Synthetic Patient'}
                </h2>
                <StatusBadge status={encounter.status} />
              </div>
              <p className="text-xs text-slate-400 mt-0.5">
                Patient Ref: <strong className="text-slate-700">{encounter.patient?.patient_ref}</strong> • Age:{' '}
                {encounter.patient?.age} • Gender: {encounter.patient?.gender} • Language:{' '}
                {encounter.language === 'hi' ? 'हिन्दी (Hindi)' : 'English'}
              </p>
              {encounter.appointment_ref && (
                <p className="text-xs text-brand-700 font-semibold mt-1">
                  Linked OPD Visit: {encounter.appointment_ref}
                  {encounter.token_number ? ` (${encounter.token_number})` : ''}
                  {encounter.intake_channel ? ` • Source: ${encounter.intake_channel === 'kiosk_machine' ? 'Hospital Digital Machine' : 'Online Patient Portal'}` : ''}
                </p>
              )}
            </div>
          </div>

          <div className="flex items-center gap-3">
            {encounter.has_red_flags && (
              <span className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl text-xs font-bold bg-emergency-100 text-emergency-800 border border-emergency-300 animate-pulse">
                <AlertTriangle className="w-4 h-4 text-emergency-600" />
                Active Warning Flag
              </span>
            )}
          </div>
        </div>
      </div>

      {/* Tab Navigation */}
      <div className="flex items-center gap-2 border-b border-slate-200 pb-1">
        <button
          type="button"
          onClick={() => setActiveTab('summary')}
          className={`px-4 py-2 rounded-xl text-xs sm:text-sm font-bold transition-all ${
            activeTab === 'summary'
              ? 'bg-brand-700 text-white shadow-xs'
              : 'text-slate-600 hover:text-slate-900 hover:bg-slate-100'
          }`}
        >
          Clinical Summary & Review
        </button>
        <button
          type="button"
          onClick={() => setActiveTab('answers')}
          className={`px-4 py-2 rounded-xl text-xs sm:text-sm font-bold transition-all ${
            activeTab === 'answers'
              ? 'bg-brand-700 text-white shadow-xs'
              : 'text-slate-600 hover:text-slate-900 hover:bg-slate-100'
          }`}
        >
          Patient Intake Responses ({answers.length})
        </button>
        <button
          type="button"
          onClick={() => setActiveTab('documents')}
          className={`px-4 py-2 rounded-xl text-xs sm:text-sm font-bold transition-all ${
            activeTab === 'documents'
              ? 'bg-brand-700 text-white shadow-xs'
              : 'text-slate-600 hover:text-slate-900 hover:bg-slate-100'
          }`}
        >
          Extracted Documents ({documents.length})
        </button>
        {user?.role === 'doctor' && encounter.appointment_id && (
          <button
            type="button"
            onClick={() => setActiveTab('prescription')}
            className={`px-4 py-2 rounded-xl text-xs sm:text-sm font-bold transition-all flex items-center gap-1.5 ${
              activeTab === 'prescription'
                ? 'bg-brand-700 text-white shadow-xs'
                : 'text-slate-600 hover:text-slate-900 hover:bg-slate-100'
            }`}
          >
            <FileText className="w-4 h-4" />
            <span>Digital Prescription</span>
          </button>
        )}
      </div>

      {/* Tab 1: Summary & Doctor Review */}
      {activeTab === 'summary' && (
        <div className="space-y-6">
          {encounter.appointment_id && (
            <VitalsCard
              appointmentId={encounter.appointment_id}
              patientName={encounter.patient?.full_name}
              canEdit={user?.role === 'doctor'}
            />
          )}
          {summary ? (
            <>
              {/* Doctor Review & Sign-off Box */}
              <SummaryEditor summary={summary} onSummaryUpdated={(up) => setSummary(up)} />

              {/* Printable Clinical Sheet Preview */}
              <SummaryPrintView summary={summary} />
            </>
          ) : (
            <div className="bg-white rounded-2xl border border-slate-200 p-8 text-center text-slate-500 text-xs">
              <p>No summary has been generated for this encounter yet.</p>
            </div>
          )}
        </div>
      )}

      {/* Tab 2: Raw Patient Interview Answers */}
      {activeTab === 'answers' && (
        <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-2xs space-y-4">
          <h3 className="text-sm font-bold text-slate-900 uppercase tracking-wide">
            Raw Question Responses (Provenance: Patient-reported)
          </h3>
          <div className="space-y-3">
            {answers.map((ans) => (
              <div
                key={ans.id}
                className="bg-slate-50 p-3.5 rounded-xl border border-slate-200 text-xs flex flex-col sm:flex-row justify-between sm:items-center gap-2"
              >
                <div>
                  <span className="text-3xs uppercase font-extrabold tracking-wider bg-slate-200 text-slate-700 px-1.5 py-0.5 rounded mr-2">
                    {ans.section}
                  </span>
                  <strong className="text-slate-800">{ans.question_text_en}</strong>
                  <div className="text-2xs text-slate-400 mt-0.5">{ans.question_text_hi}</div>
                </div>
                <div className="font-bold text-slate-900 text-sm sm:text-right bg-white p-2 rounded-lg border border-slate-200">
                  {ans.answer_value}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Tab 3: Uploaded Documents */}
      {activeTab === 'documents' && (
        <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-2xs space-y-4">
          <h3 className="text-sm font-bold text-slate-900 uppercase tracking-wide">
            Uploaded Medical Documents & OCR Extractions
          </h3>
          {documents.length === 0 ? (
            <p className="text-xs text-slate-400 italic">No documents uploaded for this encounter.</p>
          ) : (
            <div className="space-y-4">
              {documents.map((doc) => {
                const ext = doc.extractions?.[0];
                return (
                  <div key={doc.id} className="border border-slate-200 rounded-xl p-4 space-y-3 bg-slate-50">
                    <div className="flex justify-between items-center text-xs">
                      <div>
                        <strong className="text-slate-900 text-sm">{doc.original_filename}</strong>
                        <p className="text-2xs text-slate-500">
                          Type: {doc.doc_type.toUpperCase()} • Size: {(doc.file_size_bytes / 1024).toFixed(1)} KB
                        </p>
                      </div>
                      <span className="text-2xs font-extrabold uppercase bg-emerald-100 text-emerald-800 px-2 py-0.5 rounded">
                        OCR Status: {doc.ocr_status}
                      </span>
                    </div>

                    {ext && (
                      <div className="bg-white p-3 rounded-lg border border-slate-200 text-xs space-y-2">
                        <div className="flex justify-between text-2xs text-slate-400">
                          <span>
                            Confidence:{' '}
                            {ext.confidence !== null && ext.confidence !== undefined
                              ? `${ext.confidence}%`
                              : 'Unavailable'}
                          </span>
                          <span>{ext.is_manually_edited ? 'Manually Edited' : 'Raw Extraction'}</span>
                        </div>
                        <p className="font-mono text-2xs text-slate-700 whitespace-pre-wrap">
                          {ext.edited_text || ext.raw_extracted_text}
                        </p>
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          )}
        </div>
      )}

      {/* Tab 4: Digital Prescription Composer */}
      {activeTab === 'prescription' && user?.role === 'doctor' && encounter.appointment_id && (
        <div className="space-y-6">
          <VitalsCard
            appointmentId={encounter.appointment_id}
            patientName={encounter.patient?.full_name}
            canEdit={true}
          />
          <PrescriptionComposer
            appointmentId={encounter.appointment_id}
            appointmentRef={encounter.appointment_ref}
          />
        </div>
      )}
    </div>
  );
};

