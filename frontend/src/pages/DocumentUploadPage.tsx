import React, { useEffect, useState } from 'react';
import { useParams, useNavigate, Link } from 'react-router-dom';
import { ArrowRight, Clock, Sparkles, AlertTriangle } from 'lucide-react';
import { useLanguage } from '../hooks/useLanguage';
import { api, setKioskToken } from '../services/api';
import { MedicalDocument, EncounterDetail } from '../types';
import { DocumentDropzone } from '../components/patient/DocumentDropzone';

export const DocumentUploadPage: React.FC = () => {
  const { encounterId } = useParams<{ encounterId: string }>();
  const navigate = useNavigate();
  const { t } = useLanguage();

  const [encounter, setEncounter] = useState<EncounterDetail | null>(null);
  const [documents, setDocuments] = useState<MedicalDocument[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [isFinishing, setIsFinishing] = useState(false);

  useEffect(() => {
    if (!encounterId) return;
    setIsLoading(true);
    setLoadError(null);
    Promise.all([
      api.getEncounter(Number(encounterId)),
      api.getEncounterDocuments(Number(encounterId)),
    ])
      .then(([encData, docsData]) => {
        setEncounter(encData);
        setDocuments(docsData);
      })
      .catch((e: any) => {
        console.error('Error fetching documents:', e);
        setLoadError(e.message || 'Unable to load encounter document workspace.');
      })
      .finally(() => setIsLoading(false));
  }, [encounterId]);

  const handleDocumentProcessed = (doc: MedicalDocument) => {
    setDocuments((prev) => [doc, ...prev]);
  };

  const handleProceedToSummary = async () => {
    if (!encounter) return;
    setIsFinishing(true);
    try {
      // Mark encounter complete
      await api.completeEncounter(encounter.id);
      // Generate summary
      await api.generateSummary(encounter.id, false);
      navigate(`/kiosk/summary/${encounter.id}`);
    } catch (err: any) {
      alert(err.message || 'Error generating summary.');
    } finally {
      setIsFinishing(false);
    }
  };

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
        <h3 className="text-base font-bold text-slate-900">Document Upload Unavailable</h3>
        <p className="text-xs text-slate-500">{loadError || 'Encounter session could not be loaded.'}</p>
        <Link
          to="/kiosk"
          onClick={() => setKioskToken(null)}
          className="inline-block px-4 py-2 bg-brand-700 text-white rounded-xl text-xs font-bold"
        >
          Return to Kiosk Home
        </Link>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-2xs space-y-1">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-xl font-bold text-slate-900">{t.documents.title}</h2>
          {encounter.appointment_ref && (
            <span className="text-xs font-bold px-2.5 py-1 rounded-full bg-brand-50 text-brand-800 border border-brand-200">
              {encounter.appointment_ref} • {encounter.doctor_name}
            </span>
          )}
        </div>
        <p className="text-xs sm:text-sm text-slate-500">{t.documents.subtitle}</p>
      </div>

      {/* Dropzone Component */}
      <DocumentDropzone
        encounterId={encounter.id}
        uploadedDocuments={documents}
        onDocumentProcessed={handleDocumentProcessed}
      />

      {/* Action Footer */}
      <div className="flex flex-col sm:flex-row items-center justify-between gap-4 pt-4">
        <button
          type="button"
          onClick={handleProceedToSummary}
          disabled={isFinishing}
          className="text-xs sm:text-sm font-bold text-slate-500 hover:text-slate-800 transition-colors"
        >
          {t.documents.skipBtn}
        </button>

        <button
          type="button"
          onClick={handleProceedToSummary}
          disabled={isFinishing}
          className="w-full sm:w-auto px-8 py-3.5 rounded-xl font-bold text-sm text-white bg-brand-700 hover:bg-brand-800 shadow-sm flex items-center justify-center gap-2 active:scale-98 transition-all"
        >
          <Sparkles className="w-4 h-4 text-brand-300" />
          <span>{isFinishing ? 'Synthesizing Summary...' : t.documents.proceedToSummaryBtn}</span>
          <ArrowRight className="w-4 h-4" />
        </button>
      </div>
    </div>
  );
};

