import React, { useState } from 'react';
import { UploadCloud, FileText, CheckCircle2, AlertCircle, Save, Loader2 } from 'lucide-react';
import { useLanguage } from '../../hooks/useLanguage';
import { api } from '../../services/api';
import { runBrowserOcr } from '../../services/ocrService';
import { MedicalDocument } from '../../types';

interface DocumentDropzoneProps {
  encounterId: number;
  uploadedDocuments: MedicalDocument[];
  onDocumentProcessed: (doc: MedicalDocument) => void;
}

export const DocumentDropzone: React.FC<DocumentDropzoneProps> = ({
  encounterId,
  uploadedDocuments,
  onDocumentProcessed,
}) => {
  const { language, t } = useLanguage();

  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [docType, setDocType] = useState<string>('prescription');
  const [isUploading, setIsUploading] = useState(false);
  const [ocrProgress, setOcrProgress] = useState<number | null>(null);
  const [editingTexts, setEditingTexts] = useState<Record<number, string>>({});
  const [savingId, setSavingId] = useState<number | null>(null);
  const [savedNoticeId, setSavedNoticeId] = useState<number | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      const file = e.target.files[0];
      if (file.size > 10 * 1024 * 1024) {
        setErrorMessage('File size exceeds maximum allowed 10MB.');
        return;
      }
      setSelectedFile(file);
      setErrorMessage(null);
    }
  };

  const handleUploadAndOcr = async () => {
    if (!selectedFile) return;

    setIsUploading(true);
    setErrorMessage(null);
    setOcrProgress(5);

    try {
      const uploadedDoc = await api.uploadDocument(encounterId, docType, selectedFile);

      setOcrProgress(20);
      const ocrResult = await runBrowserOcr(selectedFile, language, (progress) => {
        setOcrProgress(Math.min(20 + Math.round(progress * 0.7), 90));
      });

      setOcrProgress(95);

      const extraction = await api.saveExtraction(
        uploadedDoc.id,
        ocrResult.text,
        ocrResult.confidence,
        'patient'
      );

      uploadedDoc.extractions = [extraction];
      setEditingTexts((prev) => ({ ...prev, [extraction.id]: extraction.edited_text }));
      setOcrProgress(100);

      onDocumentProcessed(uploadedDoc);
      setSelectedFile(null);
    } catch (err: any) {
      console.error('Error during document upload & OCR:', err);
      setErrorMessage(err.message || 'Failed to process document.');
    } finally {
      setIsUploading(false);
      setTimeout(() => setOcrProgress(null), 1000);
    }
  };

  const handleSaveEditedText = async (extractionId: number, currentText: string) => {
    if (!currentText.trim()) return;
    setSavingId(extractionId);
    setSavedNoticeId(null);
    try {
      await api.updateExtraction(extractionId, currentText, 'patient');
      setSavedNoticeId(extractionId);
    } catch (err: any) {
      setErrorMessage(err.message || 'Failed to save OCR correction.');
    } finally {
      setSavingId(null);
    }
  };

  return (
    <div className="space-y-6">
      <div className="bg-white rounded-2xl border-2 border-dashed border-slate-300 hover:border-brand-500 transition-colors p-6 sm:p-8 text-center space-y-4">
        <div className="w-16 h-16 rounded-2xl bg-brand-50 text-brand-700 mx-auto flex items-center justify-center">
          <UploadCloud className="w-8 h-8" />
        </div>

        <div>
          <h3 className="text-base sm:text-lg font-bold text-slate-800">
            {t.documents.dropzoneTitle}
          </h3>
          <p className="text-xs sm:text-sm text-slate-500 mt-1 max-w-md mx-auto">
            {t.documents.dropzoneHint}
          </p>
        </div>

        <div className="max-w-md mx-auto space-y-3 pt-2">
          <div className="text-left">
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              {t.documents.docTypeLabel}
            </label>
            <select
              value={docType}
              onChange={(e) => setDocType(e.target.value)}
              className="w-full rounded-xl border border-slate-300 p-2.5 text-xs sm:text-sm text-slate-800 focus:ring-2 focus:ring-brand-500 bg-white"
            >
              <option value="prescription">{t.documents.docTypes.prescription}</option>
              <option value="lab_report">{t.documents.docTypes.lab_report}</option>
              <option value="discharge_summary">{t.documents.docTypes.discharge_summary}</option>
              <option value="investigation_report">{t.documents.docTypes.investigation_report}</option>
              <option value="other">{t.documents.docTypes.other}</option>
            </select>
          </div>

          <div className="text-left">
            <input
              type="file"
              accept=".pdf,.png,.jpg,.jpeg"
              onChange={handleFileChange}
              className="block w-full text-xs text-slate-500 file:mr-4 file:py-2.5 file:px-4 file:rounded-xl file:border-0 file:text-xs file:font-semibold file:bg-brand-50 file:text-brand-700 hover:file:bg-brand-100 cursor-pointer"
            />
          </div>

          {selectedFile && (
            <div className="bg-slate-50 p-3 rounded-xl border border-slate-200 text-xs text-left flex items-center justify-between">
              <span className="font-medium text-slate-700 truncate">{selectedFile.name}</span>
              <span className="text-slate-400">
                {(selectedFile.size / 1024).toFixed(1)} KB
              </span>
            </div>
          )}

          {errorMessage && (
            <div className="p-3 bg-emergency-50 border border-emergency-200 rounded-xl text-emergency-800 text-xs flex items-center gap-2 text-left">
              <AlertCircle className="w-4 h-4 shrink-0 text-emergency-600" />
              <span>{errorMessage}</span>
            </div>
          )}

          {ocrProgress !== null && (
            <div className="space-y-1.5 pt-2">
              <div className="flex justify-between text-xs font-semibold text-brand-800">
                <span className="flex items-center gap-1.5">
                  <Loader2 className="w-3.5 h-3.5 animate-spin text-brand-600" />
                  {t.documents.runningOcr}
                </span>
                <span>{ocrProgress}%</span>
              </div>
              <div className="w-full bg-slate-200 rounded-full h-2 overflow-hidden">
                <div
                  className="bg-brand-600 h-2 transition-all duration-300 rounded-full"
                  style={{ width: `${ocrProgress}%` }}
                ></div>
              </div>
            </div>
          )}

          <button
            type="button"
            disabled={!selectedFile || isUploading}
            onClick={handleUploadAndOcr}
            className={`w-full py-3 rounded-xl text-xs sm:text-sm font-bold flex items-center justify-center gap-2 shadow-xs transition-all ${
              selectedFile && !isUploading
                ? 'bg-brand-700 hover:bg-brand-800 text-white'
                : 'bg-slate-200 text-slate-400 cursor-not-allowed'
            }`}
          >
            {isUploading ? (
              <>
                <Loader2 className="w-4 h-4 animate-spin" />
                <span>{t.documents.runningOcr}</span>
              </>
            ) : (
              <>
                <FileText className="w-4 h-4" />
                <span>{t.documents.uploadBtn}</span>
              </>
            )}
          </button>
        </div>
      </div>

      {uploadedDocuments.length > 0 && (
        <div className="space-y-3">
          <h4 className="text-sm font-bold text-slate-800">
            Uploaded Documents ({uploadedDocuments.length})
          </h4>
          <div className="space-y-3">
            {uploadedDocuments.map((doc) => {
              const ext = doc.extractions?.[0];
              const currentText = ext
                ? (editingTexts[ext.id] ?? ext.edited_text ?? ext.raw_extracted_text)
                : '';

              return (
                <div
                  key={doc.id}
                  className="bg-white rounded-xl border border-slate-200 p-4 shadow-2xs space-y-3"
                >
                  <div className="flex items-center justify-between gap-2">
                    <div className="flex items-center gap-2.5">
                      <div className="p-2 bg-slate-100 rounded-lg text-slate-700">
                        <FileText className="w-5 h-5 text-brand-700" />
                      </div>
                      <div>
                        <p className="text-xs sm:text-sm font-bold text-slate-900">
                          {doc.original_filename}
                        </p>
                        <p className="text-2xs text-slate-400">
                          {doc.doc_type.replace('_', ' ').toUpperCase()} •{' '}
                          {(doc.file_size_bytes / 1024).toFixed(1)} KB
                        </p>
                      </div>
                    </div>
                    <span
                      className={`text-2xs font-extrabold uppercase px-2 py-0.5 rounded-full flex items-center gap-1 border ${
                        doc.ocr_status === 'manual_needed' || ext?.confidence === 0
                          ? 'bg-amber-50 text-amber-800 border-amber-200'
                          : 'bg-emerald-50 text-emerald-700 border-emerald-200'
                      }`}
                    >
                      {doc.ocr_status === 'manual_needed' || ext?.confidence === 0 ? (
                        <>
                          <AlertCircle className="w-3 h-3 text-amber-600" />
                          Manual Entry Needed
                        </>
                      ) : (
                        <>
                          <CheckCircle2 className="w-3 h-3 text-emerald-600" />
                          OCR Done
                        </>
                      )}
                    </span>
                  </div>

                  {ext && (
                    <div className="bg-slate-50 rounded-lg p-3 border border-slate-200 text-xs text-slate-700 space-y-2">
                      <div className="flex justify-between items-center text-2xs font-semibold text-slate-500">
                        <span>{t.documents.editOcrTitle}</span>
                        {ext.confidence !== undefined && ext.confidence !== null && (
                          <span className="text-brand-700">
                            Confidence: {ext.confidence}%
                          </span>
                        )}
                      </div>
                      <p className="text-2xs text-slate-500">{t.documents.editOcrHint}</p>
                      <textarea
                        rows={4}
                        value={currentText}
                        onChange={(e) =>
                          setEditingTexts((prev) => ({ ...prev, [ext.id]: e.target.value }))
                        }
                        className="w-full font-mono text-2xs bg-white p-2.5 rounded border border-slate-300 focus:ring-2 focus:ring-brand-500 text-slate-800"
                      />
                      <div className="flex items-center justify-between">
                        <span className="text-2xs text-emerald-700 font-semibold">
                          {savedNoticeId === ext.id ? 'Corrections saved.' : ''}
                        </span>
                        <button
                          type="button"
                          disabled={savingId === ext.id}
                          onClick={() => handleSaveEditedText(ext.id, currentText)}
                          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-bold bg-brand-700 hover:bg-brand-800 text-white transition-colors"
                        >
                          <Save className="w-3.5 h-3.5" />
                          <span>{savingId === ext.id ? t.common.loading : t.documents.saveEditBtn}</span>
                        </button>
                      </div>
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
};
