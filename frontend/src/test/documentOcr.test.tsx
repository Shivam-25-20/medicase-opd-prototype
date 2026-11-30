import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { DocumentManagerPanel } from "../components/DocumentManagerPanel";
import { AppProvider } from "../context/AppContext";
import { apiClient } from "../services/api";
import type { MedicalDocument } from "../types/api";
import { compressImageIfEligible, computeScaledDimensions } from "../utils/imageCompression";
import * as ocrEngine from "../utils/ocrEngine";

function renderPanel() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <AppProvider>
        <DocumentManagerPanel encounterId={77} allowUpload allowOcrEdit />
      </AppProvider>
    </QueryClientProvider>
  );
}

describe("Phase 6 Document Management, Compression & OCR Provenance", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it("scales large images to <= 1600px preserving aspect ratio and never compresses PDFs", async () => {
    expect(computeScaledDimensions(3200, 2400)).toEqual({ width: 1600, height: 1200, scaled: true });
    expect(computeScaledDimensions(1200, 2400)).toEqual({ width: 800, height: 1600, scaled: true });
    expect(computeScaledDimensions(1024, 768)).toEqual({ width: 1024, height: 768, scaled: false });

    const pdfFile = new File(["%PDF-1.4 sample"], "report.pdf", { type: "application/pdf" });
    const afterCompression = await compressImageIfEligible(pdfFile);
    expect(afterCompression).toBe(pdfFile);
  });

  it("rejects unsupported file types and runs OCR + manual correction preserving provenance", async () => {
    let savedDocs: MedicalDocument[] = [
      {
        id: 501,
        encounter_id: 77,
        patient_id: 1,
        document_category: "lab_report",
        original_filename: "cbc.png",
        mime_type: "image/png",
        file_size_bytes: 2048,
        page_count: null,
        sha256_checksum: "abc",
        extraction_status: "pending",
        uploaded_via: "patient_kiosk",
        created_at: "2026-11-30T10:00:00Z",
        extraction: null,
        provenance_label: "OCR-extracted / unverified — requires clinical verification",
      },
    ];

    vi.spyOn(apiClient, "get").mockImplementation(async (url: string) => {
      if (url === "/auth/me") throw new Error("unauthenticated");
      if (url === "/encounters/77/documents") {
        return { data: { success: true, message: "OK", data: savedDocs } };
      }
      if (url === "/documents/501/content") {
        return { data: new Blob(["png-bytes"], { type: "image/png" }) };
      }
      throw new Error(`Unexpected GET ${url}`);
    });

    vi.spyOn(ocrEngine, "runDocumentOcr").mockResolvedValue({
      rawText: "Hemoglobin 12.1 g/dL",
      averageConfidence: 91.5,
      processedPages: 1,
      engine: "tesseract_js",
    });

    const putSpy = vi.spyOn(apiClient, "put").mockImplementation(async (_url: string, body: unknown) => {
      const payload = body as { raw_ocr_text?: string; corrected_text?: string; is_manually_corrected: boolean };
      savedDocs = [
        {
          ...savedDocs[0],
          extraction_status: "completed",
          extraction: {
            id: 1,
            document_id: 501,
            raw_ocr_text: payload.raw_ocr_text ?? savedDocs[0].extraction?.raw_ocr_text ?? null,
            corrected_text: payload.corrected_text ?? null,
            ocr_engine: "tesseract_js",
            ocr_language: "eng+hin",
            average_confidence: 91.5,
            is_manually_corrected: payload.is_manually_corrected,
            corrected_by_user_id: null,
            corrected_at: null,
            updated_at: "2026-11-30T10:01:00Z",
          },
        },
      ];
      return { data: { success: true, message: "OK", data: savedDocs[0] } };
    });

    renderPanel();

    expect(await screen.findByText("cbc.png")).toBeInTheDocument();
    expect(screen.getByText("OCR-Extracted / Unverified — Requires Doctor Review")).toBeInTheDocument();

    // Unsupported HTML file rejected client-side immediately
    const fileInput = screen.getByLabelText(/Select PDF \/ JPEG \/ PNG/i);
    const badFile = new File(["<html></html>"], "evil.html", { type: "text/html" });
    fireEvent.change(fileInput, { target: { files: [badFile] } });
    expect(await screen.findByRole("alert")).toHaveTextContent(/Unsupported file type/i);

    // Run OCR on uploaded PNG
    fireEvent.click(screen.getByRole("button", { name: "Extract Text (OCR)" }));
    expect(await screen.findByText("Hemoglobin 12.1 g/dL")).toBeInTheDocument();

    // Save manual correction without erasing raw OCR text
    const editor = screen.getByLabelText(/Reviewed \/ Corrected Text/i);
    fireEvent.change(editor, { target: { value: "Hemoglobin 12.4 g/dL (corrected)" } });
    fireEvent.click(screen.getByRole("button", { name: "Save Text / Manual Entry" }));

    await waitFor(() => {
      expect(putSpy).toHaveBeenCalledWith(
        "/documents/501/ocr",
        expect.objectContaining({
          corrected_text: "Hemoglobin 12.4 g/dL (corrected)",
          is_manually_corrected: true,
        })
      );
    });
  });
});
