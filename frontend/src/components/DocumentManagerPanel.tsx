import { Eye, FileText, Loader2, Save, ScanText, Upload, X, XCircle } from "lucide-react";
import { getDocument } from "pdfjs-dist";
import { useCallback, useEffect, useRef, useState } from "react";
import { useAppContext } from "../context/AppContext";
import { apiClient, extractApiErrorMessage } from "../services/api";
import type { ApiEnvelope, DocumentCategory, MedicalDocument } from "../types/api";
import { compressImageIfEligible } from "../utils/imageCompression";
import { type OcrProgressUpdate, runDocumentOcr } from "../utils/ocrEngine";

interface DocumentManagerPanelProps {
  encounterId: number;
  allowUpload?: boolean;
  allowOcrEdit?: boolean;
}

const ALLOWED_TYPES = ["application/pdf", "image/jpeg", "image/png"];

export function DocumentManagerPanel({
  encounterId,
  allowUpload = true,
  allowOcrEdit = true,
}: DocumentManagerPanelProps) {
  const { t } = useAppContext();

  const [documents, setDocuments] = useState<MedicalDocument[]>([]);
  const [category, setCategory] = useState<DocumentCategory>("prescription");
  const [ocrLanguage, setOcrLanguage] = useState<"eng" | "hin" | "eng+hin">("eng+hin");
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [uploadProgress, setUploadProgress] = useState<number | null>(null);
  const [ocrProgress, setOcrProgress] = useState<OcrProgressUpdate | null>(null);
  const [activeOcrDocId, setActiveOcrDocId] = useState<number | null>(null);
  const ocrAbortRef = useRef<AbortController | null>(null);

  const [editedTexts, setEditedTexts] = useState<Record<number, string>>({});
  const [previewDoc, setPreviewDoc] = useState<MedicalDocument | null>(null);
  const [previewImageUrl, setPreviewImageUrl] = useState<string | null>(null);
  const [previewPdfBytes, setPreviewPdfBytes] = useState<ArrayBuffer | null>(null);
  const [pdfPage, setPdfPage] = useState(1);
  const [pdfTotalPages, setPdfTotalPages] = useState(1);
  const previewCanvasRef = useRef<HTMLCanvasElement | null>(null);

  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [infoMsg, setInfoMsg] = useState<string | null>(null);

  const loadDocuments = useCallback(async () => {
    try {
      const res = await apiClient.get<ApiEnvelope<MedicalDocument[]>>(
        `/encounters/${encounterId}/documents`
      );
      const list = res.data.data;
      setDocuments(list);
      setEditedTexts((prev) => {
        const next = { ...prev };
        for (const doc of list) {
          if (next[doc.id] === undefined) {
            next[doc.id] = doc.extraction?.corrected_text ?? doc.extraction?.raw_ocr_text ?? "";
          }
        }
        return next;
      });
    } catch (err) {
      setErrorMsg(extractApiErrorMessage(err));
    }
  }, [encounterId]);

  useEffect(() => {
    void loadDocuments();
  }, [loadDocuments]);

  useEffect(() => {
    return () => {
      if (previewImageUrl) {
        URL.revokeObjectURL(previewImageUrl);
      }
      ocrAbortRef.current?.abort();
    };
  }, [previewImageUrl]);

  useEffect(() => {
    let cancelled = false;
    async function renderPdfPreviewPage() {
      if (!previewPdfBytes || !previewCanvasRef.current) return;
      try {
        const pdf = await getDocument({ data: previewPdfBytes.slice(0) }).promise;
        if (cancelled) return;
        setPdfTotalPages(pdf.numPages);
        const safePage = Math.min(Math.max(1, pdfPage), pdf.numPages);
        const page = await pdf.getPage(safePage);
        if (cancelled) return;
        const viewport = page.getViewport({ scale: 1.25 });
        const canvas = previewCanvasRef.current;
        canvas.width = Math.ceil(viewport.width);
        canvas.height = Math.ceil(viewport.height);
        const ctx = canvas.getContext("2d");
        if (!ctx) return;
        await page.render({ canvasContext: ctx, canvas, viewport }).promise;
      } catch (err) {
        if (!cancelled) {
          setErrorMsg(extractApiErrorMessage(err, "Unable to render PDF preview."));
        }
      }
    }
    void renderPdfPreviewPage();
    return () => {
      cancelled = true;
    };
  }, [previewPdfBytes, pdfPage]);

  const handleFilePick = (file: File | null) => {
    setErrorMsg(null);
    setInfoMsg(null);
    if (!file) {
      setSelectedFile(null);
      return;
    }
    if (!ALLOWED_TYPES.includes(file.type)) {
      setErrorMsg("Unsupported file type. Select only PDF, JPEG, or PNG.");
      setSelectedFile(null);
      return;
    }
    if (file.size > 10 * 1024 * 1024) {
      setErrorMsg("File exceeds 10 MB maximum upload limit.");
      setSelectedFile(null);
      return;
    }
    setSelectedFile(file);
  };

  const handleUpload = async () => {
    if (!selectedFile) return;
    setErrorMsg(null);
    setInfoMsg(null);
    setUploadProgress(0);

    try {
      const processedFile = await compressImageIfEligible(selectedFile);
      const formData = new FormData();
      formData.append("file", processedFile);
      formData.append("document_category", category);

      const res = await apiClient.post<ApiEnvelope<MedicalDocument>>(
        `/encounters/${encounterId}/documents`,
        formData,
        {
          headers: { "Content-Type": "multipart/form-data" },
          onUploadProgress: (evt) => {
            if (evt.total) {
              setUploadProgress(Math.round((evt.loaded / evt.total) * 100));
            }
          },
        }
      );
      setSelectedFile(null);
      setUploadProgress(null);
      setInfoMsg(`Uploaded ${res.data.data.original_filename}.`);
      await loadDocuments();
    } catch (err) {
      setUploadProgress(null);
      setErrorMsg(extractApiErrorMessage(err));
    }
  };

  const handleRunOcr = async (doc: MedicalDocument) => {
    setErrorMsg(null);
    setInfoMsg(null);
    const controller = new AbortController();
    ocrAbortRef.current = controller;
    setActiveOcrDocId(doc.id);
    setOcrProgress({ stage: "initializing", currentPage: 0, totalPages: doc.page_count || 1, progressPercent: 0 });

    try {
      const blobRes = await apiClient.get<Blob>(`/documents/${doc.id}/content`, {
        responseType: "blob",
        signal: controller.signal,
      });
      const result = await runDocumentOcr({
        blob: blobRes.data,
        mimeType: doc.mime_type,
        ocrLanguage,
        maxPdfPages: 15,
        signal: controller.signal,
        onProgress: setOcrProgress,
      });

      await apiClient.put(`/documents/${doc.id}/ocr`, {
        raw_ocr_text: result.rawText,
        extraction_status: "completed",
        ocr_engine: result.engine,
        ocr_language: ocrLanguage,
        average_confidence: result.averageConfidence,
        is_manually_corrected: false,
      });

      setEditedTexts((prev) => ({ ...prev, [doc.id]: result.rawText }));
      setInfoMsg(`OCR extracted from ${doc.original_filename}. Review and correct any inaccuracies below.`);
      await loadDocuments();
    } catch (err) {
      const isCancelled = err instanceof DOMException && err.name === "AbortError";
      setErrorMsg(
        isCancelled
          ? "OCR extraction cancelled. You can enter text manually below."
          : extractApiErrorMessage(err, "OCR failed. Use manual text entry fallback below.")
      );
      if (!isCancelled) {
        try {
          await apiClient.put(`/documents/${doc.id}/ocr`, {
            extraction_status: "failed",
            ocr_engine: "tesseract_js",
            ocr_language: ocrLanguage,
            is_manually_corrected: false,
          });
          await loadDocuments();
        } catch {
          // Ignore secondary status update errors.
        }
      }
    } finally {
      setActiveOcrDocId(null);
      setOcrProgress(null);
      ocrAbortRef.current = null;
    }
  };

  const handleSaveManualText = async (doc: MedicalDocument) => {
    setErrorMsg(null);
    setInfoMsg(null);
    const textValue = (editedTexts[doc.id] || "").trim();
    const hasPriorOcr = Boolean(doc.extraction?.raw_ocr_text);
    try {
      await apiClient.put(`/documents/${doc.id}/ocr`, {
        raw_ocr_text: hasPriorOcr ? undefined : textValue,
        corrected_text: textValue,
        extraction_status: hasPriorOcr ? "completed" : "manual_only",
        ocr_engine: hasPriorOcr ? doc.extraction?.ocr_engine || "tesseract_js" : "manual_entry",
        ocr_language: ocrLanguage,
        is_manually_corrected: true,
      });
      setInfoMsg("Saved document text correction (original OCR provenance preserved).");
      await loadDocuments();
    } catch (err) {
      setErrorMsg(extractApiErrorMessage(err));
    }
  };

  const openPreview = async (doc: MedicalDocument) => {
    setErrorMsg(null);
    if (previewImageUrl) {
      URL.revokeObjectURL(previewImageUrl);
      setPreviewImageUrl(null);
    }
    setPreviewPdfBytes(null);
    setPdfPage(1);
    setPreviewDoc(doc);
    try {
      const res = await apiClient.get<Blob>(`/documents/${doc.id}/content`, { responseType: "blob" });
      if (doc.mime_type === "application/pdf") {
        setPreviewPdfBytes(await res.data.arrayBuffer());
      } else {
        setPreviewImageUrl(URL.createObjectURL(res.data));
      }
    } catch (err) {
      setErrorMsg(extractApiErrorMessage(err));
      setPreviewDoc(null);
    }
  };

  return (
    <div className="space-y-5">
      <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm space-y-4">
        <div>
          <h3 className="text-base font-bold text-navy-900">{t.documents.title}</h3>
          <p className="text-xs text-slate-600 mt-0.5">{t.documents.subtitle}</p>
        </div>

        {errorMsg && (
          <div role="alert" className="rounded-lg border border-red-200 bg-red-50 px-3.5 py-2.5 text-sm text-red-800">
            {errorMsg}
          </div>
        )}
        {infoMsg && (
          <div role="status" className="rounded-lg border border-teal-200 bg-teal-50 px-3.5 py-2.5 text-sm text-teal-900">
            {infoMsg}
          </div>
        )}

        {allowUpload && (
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 items-end rounded-lg border border-slate-200 bg-slate-50 p-4">
            <div>
              <label htmlFor="doc-category" className="block text-xs font-semibold text-slate-700">
                {t.documents.categoryLabel}
              </label>
              <select
                id="doc-category"
                value={category}
                onChange={(e) => setCategory(e.target.value as DocumentCategory)}
                className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
              >
                <option value="prescription">{t.documents.categories.prescription}</option>
                <option value="lab_report">{t.documents.categories.lab_report}</option>
                <option value="discharge_summary">{t.documents.categories.discharge_summary}</option>
                <option value="investigation_report">{t.documents.categories.investigation_report}</option>
                <option value="imaging_report">{t.documents.categories.imaging_report}</option>
                <option value="other">{t.documents.categories.other}</option>
              </select>
            </div>

            <div>
              <label htmlFor="ocr-lang" className="block text-xs font-semibold text-slate-700">
                {t.documents.ocrLanguageLabel}
              </label>
              <select
                id="ocr-lang"
                value={ocrLanguage}
                onChange={(e) => setOcrLanguage(e.target.value as typeof ocrLanguage)}
                className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
              >
                <option value="eng+hin">English + Hindi (eng+hin)</option>
                <option value="eng">English (eng)</option>
                <option value="hin">Hindi (hin)</option>
              </select>
            </div>

            <div>
              <label htmlFor="doc-file-input" className="block text-xs font-semibold text-slate-700">
                {t.documents.chooseFile}
              </label>
              <input
                id="doc-file-input"
                type="file"
                accept=".pdf,.jpg,.jpeg,.png,application/pdf,image/jpeg,image/png"
                onChange={(e) => handleFilePick(e.target.files?.[0] ?? null)}
                className="mt-1 block w-full text-xs text-slate-700 file:mr-2 file:rounded-md file:border-0 file:bg-navy-800 file:px-3 file:py-1.5 file:text-xs file:font-semibold file:text-white"
              />
            </div>

            <div className="sm:col-span-3 flex flex-wrap items-center gap-3">
              <button
                type="button"
                disabled={!selectedFile || uploadProgress !== null}
                onClick={() => void handleUpload()}
                className="inline-flex items-center gap-2 min-h-[44px] rounded-lg bg-teal-700 px-4 py-2 text-sm font-semibold text-white hover:bg-teal-800 disabled:opacity-50"
              >
                <Upload className="h-4 w-4" aria-hidden="true" />
                <span>{uploadProgress !== null ? `${t.documents.uploading} ${uploadProgress}%` : t.documents.uploadAndRunOcr}</span>
              </button>
              {selectedFile && (
                <span className="text-xs text-slate-600">
                  Selected: {selectedFile.name} ({Math.max(1, Math.round(selectedFile.size / 1024))} KB)
                </span>
              )}
            </div>
          </div>
        )}

        {/* Documents List */}
        {documents.length === 0 ? (
          <p className="text-sm text-slate-500">{t.documents.emptyList}</p>
        ) : (
          <div className="space-y-4">
            {documents.map((doc) => {
              const isOcrRunning = activeOcrDocId === doc.id;
              return (
                <div key={doc.id} className="rounded-lg border border-slate-200 p-4 space-y-3 bg-white">
                  <div className="flex flex-wrap items-start justify-between gap-2">
                    <div className="flex items-start gap-2.5">
                      <FileText className="h-5 w-5 text-teal-700 mt-0.5 shrink-0" aria-hidden="true" />
                      <div>
                        <div className="text-sm font-bold text-navy-900">{doc.original_filename}</div>
                        <div className="text-xs text-slate-600">
                          {doc.document_category} • {doc.mime_type} • {Math.max(1, Math.round(doc.file_size_bytes / 1024))} KB
                          {doc.page_count ? ` • ${doc.page_count} page(s)` : ""} •{" "}
                          {new Date(doc.created_at).toLocaleString()}
                        </div>
                        <div className="mt-1 flex flex-wrap gap-1.5">
                          <span className="rounded bg-slate-100 px-2 py-0.5 text-[11px] font-semibold uppercase text-navy-900">
                            Status: {doc.extraction_status}
                          </span>
                          <span className="rounded bg-amber-50 border border-amber-200 px-2 py-0.5 text-[11px] font-semibold text-amber-900">
                            {t.documents.unverifiedBadge}
                          </span>
                          {doc.extraction?.average_confidence != null && (
                            <span className="rounded bg-teal-50 border border-teal-200 px-2 py-0.5 text-[11px] font-semibold text-teal-900">
                              Confidence: {doc.extraction.average_confidence}%
                            </span>
                          )}
                        </div>
                      </div>
                    </div>

                    <div className="flex flex-wrap gap-2">
                      <button
                        type="button"
                        onClick={() => void openPreview(doc)}
                        className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-semibold text-navy-900 hover:bg-slate-50"
                      >
                        <Eye className="h-3.5 w-3.5" aria-hidden="true" />
                        <span>{t.documents.previewButton}</span>
                      </button>

                      {allowOcrEdit && !isOcrRunning && (
                        <button
                          type="button"
                          onClick={() => void handleRunOcr(doc)}
                          className="inline-flex items-center gap-1.5 rounded-lg bg-navy-800 px-3 py-1.5 text-xs font-semibold text-white hover:bg-navy-900"
                        >
                          <ScanText className="h-3.5 w-3.5" aria-hidden="true" />
                          <span>{t.documents.runOcr}</span>
                        </button>
                      )}

                      {isOcrRunning && (
                        <button
                          type="button"
                          onClick={() => ocrAbortRef.current?.abort()}
                          className="inline-flex items-center gap-1.5 rounded-lg bg-red-700 px-3 py-1.5 text-xs font-semibold text-white hover:bg-red-800"
                        >
                          <XCircle className="h-3.5 w-3.5" aria-hidden="true" />
                          <span>{t.documents.cancelOcr}</span>
                        </button>
                      )}
                    </div>
                  </div>

                  {isOcrRunning && ocrProgress && (
                    <div className="rounded bg-slate-50 border border-slate-200 p-3 space-y-1.5">
                      <div className="flex items-center gap-2 text-xs font-semibold text-navy-900">
                        <Loader2 className="h-3.5 w-3.5 animate-spin text-teal-700" aria-hidden="true" />
                        <span>
                          OCR ({ocrProgress.stage}) — Page {ocrProgress.currentPage}/{ocrProgress.totalPages} (
                          {ocrProgress.progressPercent}%)
                        </span>
                      </div>
                      <div className="h-2 w-full rounded-full bg-slate-200 overflow-hidden">
                        <div
                          className="h-full bg-teal-700 transition-all"
                          style={{ width: `${ocrProgress.progressPercent}%` }}
                        />
                      </div>
                    </div>
                  )}

                  {doc.extraction?.raw_ocr_text && (
                    <div className="rounded bg-slate-50 border border-slate-200 p-3 space-y-1">
                      <div className="text-[11px] font-bold uppercase text-slate-600">
                        {t.documents.rawOcrTitle} ({doc.extraction.ocr_engine}, {doc.extraction.ocr_language})
                      </div>
                      <pre className="whitespace-pre-wrap font-sans text-xs text-slate-700 max-h-32 overflow-y-auto">
                        {doc.extraction.raw_ocr_text}
                      </pre>
                    </div>
                  )}

                  {allowOcrEdit && (
                    <div className="space-y-2">
                      <label htmlFor={`ocr-edit-${doc.id}`} className="block text-xs font-semibold text-slate-700">
                        {t.documents.correctedOcrTitle}
                      </label>
                      <p className="text-[11px] text-slate-500">{t.documents.manualFallbackHint}</p>
                      <textarea
                        id={`ocr-edit-${doc.id}`}
                        rows={3}
                        value={editedTexts[doc.id] ?? ""}
                        onChange={(e) =>
                          setEditedTexts((prev) => ({ ...prev, [doc.id]: e.target.value }))
                        }
                        className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-900"
                      />
                      <button
                        type="button"
                        onClick={() => void handleSaveManualText(doc)}
                        className="inline-flex items-center gap-1.5 rounded-lg border border-teal-700 px-3 py-1.5 text-xs font-semibold text-teal-800 hover:bg-teal-50"
                      >
                        <Save className="h-3.5 w-3.5" aria-hidden="true" />
                        <span>{t.documents.saveCorrection}</span>
                      </button>
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        )}
      </div>

      {/* Secure Authenticated Document Preview Modal */}
      {previewDoc && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/70 p-4"
          role="dialog"
          aria-modal="true"
          aria-label={previewDoc.original_filename}
        >
          <div className="max-w-3xl w-full rounded-2xl bg-white shadow-xl overflow-hidden flex flex-col max-h-[90vh]">
            <div className="px-5 py-3 border-b border-slate-200 flex items-center justify-between">
              <div className="font-bold text-navy-900 text-sm truncate">{previewDoc.original_filename}</div>
              <button
                type="button"
                onClick={() => {
                  setPreviewDoc(null);
                  if (previewImageUrl) {
                    URL.revokeObjectURL(previewImageUrl);
                    setPreviewImageUrl(null);
                  }
                  setPreviewPdfBytes(null);
                }}
                className="inline-flex items-center gap-1 rounded-lg border border-slate-300 px-2.5 py-1 text-xs font-semibold text-slate-700 hover:bg-slate-50"
              >
                <X className="h-4 w-4" aria-hidden="true" />
                <span>{t.documents.closePreview}</span>
              </button>
            </div>

            <div className="p-4 overflow-auto flex-1 flex flex-col items-center justify-center bg-slate-100">
              {previewImageUrl && (
                <img
                  src={previewImageUrl}
                  alt={previewDoc.original_filename}
                  className="max-h-[70vh] object-contain rounded border border-slate-300 bg-white"
                />
              )}
              {previewPdfBytes && (
                <div className="space-y-3 flex flex-col items-center">
                  <div className="flex items-center gap-3 text-xs font-semibold text-navy-900">
                    <button
                      type="button"
                      disabled={pdfPage <= 1}
                      onClick={() => setPdfPage((p) => Math.max(1, p - 1))}
                      className="rounded border border-slate-300 bg-white px-2.5 py-1 disabled:opacity-40"
                    >
                      Prev
                    </button>
                    <span>
                      Page {pdfPage} / {pdfTotalPages}
                    </span>
                    <button
                      type="button"
                      disabled={pdfPage >= pdfTotalPages}
                      onClick={() => setPdfPage((p) => Math.min(pdfTotalPages, p + 1))}
                      className="rounded border border-slate-300 bg-white px-2.5 py-1 disabled:opacity-40"
                    >
                      Next
                    </button>
                  </div>
                  <canvas ref={previewCanvasRef} className="border border-slate-300 bg-white shadow-sm max-w-full" />
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
