export const MAX_IMAGE_EDGE_PX = 1600;
export const TARGET_JPEG_QUALITY = 0.8;

export function computeScaledDimensions(
  width: number,
  height: number,
  maxLongestEdge: number = MAX_IMAGE_EDGE_PX
): { width: number; height: number; scaled: boolean } {
  if (width <= 0 || height <= 0) {
    return { width: 1, height: 1, scaled: false };
  }
  const longest = Math.max(width, height);
  if (longest <= maxLongestEdge) {
    return { width, height, scaled: false };
  }
  const ratio = maxLongestEdge / longest;
  return {
    width: Math.max(1, Math.round(width * ratio)),
    height: Math.max(1, Math.round(height * ratio)),
    scaled: true,
  };
}

export async function compressImageIfEligible(
  file: File,
  maxLongestEdge: number = MAX_IMAGE_EDGE_PX,
  quality: number = TARGET_JPEG_QUALITY
): Promise<File> {
  // Never compress PDFs.
  if (file.type === "application/pdf" || file.name.toLowerCase().endsWith(".pdf")) {
    return file;
  }
  if (!["image/jpeg", "image/png"].includes(file.type)) {
    return file;
  }
  if (typeof document === "undefined" || typeof URL.createObjectURL !== "function") {
    return file;
  }

  const objectUrl = URL.createObjectURL(file);
  try {
    const img = await new Promise<HTMLImageElement>((resolve, reject) => {
      const el = new Image();
      el.onload = () => resolve(el);
      el.onerror = () => reject(new Error("Image load failed"));
      el.src = objectUrl;
    });

    const { width, height } = computeScaledDimensions(
      img.naturalWidth || img.width,
      img.naturalHeight || img.height,
      maxLongestEdge
    );

    const canvas = document.createElement("canvas");
    canvas.width = width;
    canvas.height = height;
    const ctx = canvas.getContext("2d");
    if (!ctx) return file;
    ctx.drawImage(img, 0, 0, width, height);

    const blob = await new Promise<Blob | null>((resolve) =>
      canvas.toBlob((result) => resolve(result), "image/jpeg", quality)
    );
    if (!blob) return file;

    const baseName = file.name.replace(/\.[^.]+$/, "");
    return new File([blob], `${baseName}.jpg`, {
      type: "image/jpeg",
      lastModified: Date.now(),
    });
  } catch {
    return file;
  } finally {
    URL.revokeObjectURL(objectUrl);
  }
}
