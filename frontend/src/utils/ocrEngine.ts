import { getDocument, GlobalWorkerOptions } from "pdfjs-dist";
import { createWorker } from "tesseract.js";

if (typeof window !== "undefined" && "Worker" in window) {
  GlobalWorkerOptions.workerSrc = new URL(
    "pdfjs-dist/build/pdf.worker.min.mjs",
    import.meta.url
  ).toString();
}

export interface OcrProgressUpdate {
  stage: "initializing" | "rendering_pdf" | "recognizing" | "completed";
  currentPage: number;
  totalPages: number;
  progressPercent: number;
}

export interface OcrExtractionOutput {
  rawText: string;
  averageConfidence: number | null;
  processedPages: number;
  engine: "tesseract_js";
}

export async function runDocumentOcr({
  blob,
  mimeType,
  ocrLanguage,
  maxPdfPages = 15,
  signal,
  onProgress,
}: {
  blob: Blob;
  mimeType: string;
  ocrLanguage: "eng" | "hin" | "eng+hin";
  maxPdfPages?: number;
  signal?: AbortSignal;
  onProgress?: (update: OcrProgressUpdate) => void;
}): Promise<OcrExtractionOutput> {
  if (signal?.aborted) {
    throw new DOMException("OCR cancelled", "AbortError");
  }

  onProgress?.({
    stage: "initializing",
    currentPage: 0,
    totalPages: 1,
    progressPercent: 5,
  });

  const worker = await createWorker(ocrLanguage, undefined, {
    logger: (msg) => {
      if (msg.status === "recognizing text" && typeof msg.progress === "number") {
        onProgress?.({
          stage: "recognizing",
          currentPage: 1,
          totalPages: 1,
          progressPercent: Math.min(99, Math.round(msg.progress * 100)),
        });
      }
    },
  });

  const abortHandler = () => {
    void worker.terminate();
  };
  signal?.addEventListener("abort", abortHandler, { once: true });

  try {
    if (mimeType === "application/pdf") {
      const arrayBuffer = await blob.arrayBuffer();
      const pdf = await getDocument({ data: arrayBuffer }).promise;
      const totalPages = Math.min(pdf.numPages, maxPdfPages);
      if (pdf.numPages > maxPdfPages) {
        throw new Error(`PDF has ${pdf.numPages} pages, exceeding limit of ${maxPdfPages} pages.`);
      }

      const pageTexts: string[] = [];
      const confidences: number[] = [];

      for (let pageNo = 1; pageNo <= totalPages; pageNo++) {
        if (signal?.aborted) {
          throw new DOMException("OCR cancelled", "AbortError");
        }
        onProgress?.({
          stage: "rendering_pdf",
          currentPage: pageNo,
          totalPages,
          progressPercent: Math.round(((pageNo - 1) / totalPages) * 100),
        });

        const page = await pdf.getPage(pageNo);
        const viewport = page.getViewport({ scale: 2.0 });
        const canvas = document.createElement("canvas");
        canvas.width = Math.ceil(viewport.width);
        canvas.height = Math.ceil(viewport.height);
        const ctx = canvas.getContext("2d");
        if (!ctx) {
          throw new Error("Unable to allocate canvas context for PDF rendering.");
        }
        await page.render({ canvasContext: ctx, canvas, viewport }).promise;

        onProgress?.({
          stage: "recognizing",
          currentPage: pageNo,
          totalPages,
          progressPercent: Math.round(((pageNo - 0.5) / totalPages) * 100),
        });
        const res = await worker.recognize(canvas);
        pageTexts.push(`--- Page ${pageNo} ---\n${res.data.text.trim()}`);
        if (typeof res.data.confidence === "number") {
          confidences.push(res.data.confidence);
        }
      }

      const avgConf =
        confidences.length > 0
          ? Number((confidences.reduce((a, b) => a + b, 0) / confidences.length).toFixed(2))
          : null;

      onProgress?.({
        stage: "completed",
        currentPage: totalPages,
        totalPages,
        progressPercent: 100,
      });

      return {
        rawText: pageTexts.join("\n\n"),
        averageConfidence: avgConf,
        processedPages: totalPages,
        engine: "tesseract_js",
      };
    }

    // Supported image OCR (JPEG / PNG)
    const result = await worker.recognize(blob);
    onProgress?.({
      stage: "completed",
      currentPage: 1,
      totalPages: 1,
      progressPercent: 100,
    });
    return {
      rawText: result.data.text.trim(),
      averageConfidence:
        typeof result.data.confidence === "number" ? Number(result.data.confidence.toFixed(2)) : null,
      processedPages: 1,
      engine: "tesseract_js",
    };
  } finally {
    signal?.removeEventListener("abort", abortHandler);
    await worker.terminate();
  }
}
