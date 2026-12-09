/**
 * Client-Side OCR Service using Tesseract.js.
 * 
 * Runs OCR directly inside the user's browser, preserving document privacy
 * and ensuring zero external network transmission of document images.
 */

export interface OcrResult {
  text: string;
  confidence: number;
}

export const runBrowserOcr = async (
  file: File,
  language: string = 'eng',
  onProgress?: (progress: number) => void
): Promise<OcrResult> => {
  const isPdf =
    file.type === 'application/pdf' || file.name.toLowerCase().endsWith('.pdf');
  if (isPdf) {
    return {
      text: '[PDF Document Attached — Browser OCR supports PNG/JPEG images directly. Please paste or type key findings from this PDF below.]',
      confidence: 0,
    };
  }

  try {
    // Dynamic import to keep initial bundle light
    const Tesseract = await import('tesseract.js');

    // Select OCR language model based on user preference
    const ocrLang = language === 'hi' ? 'hin+eng' : 'eng';

    const result = await Tesseract.recognize(file, ocrLang, {
      logger: (m) => {
        if (m.status === 'recognizing text' && onProgress && typeof m.progress === 'number') {
          onProgress(Math.round(m.progress * 100));
        }
      },
    });

    const rawConf = result.data.confidence;
    const confidence = typeof rawConf === 'number' && Number.isFinite(rawConf) ? rawConf : 0;
    const cleanText = result.data.text.trim();

    return {
      text: cleanText || 'No readable text extracted. You can type or paste clinical text manually.',
      confidence: Math.round(confidence * 10) / 10,
    };
  } catch (error: any) {
    console.warn('Browser OCR execution encountered an error:', error);
    return {
      text: `[OCR Note: Automated browser OCR could not parse this file format. Please paste or type key findings manually.]`,
      confidence: 0,
    };
  }
};

