"""Schemas for medical document uploads, previews, and OCR provenance."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.common import ORMBaseSchema


DocumentCategory = Literal[
    "prescription",
    "lab_report",
    "discharge_summary",
    "investigation_report",
    "imaging_report",
    "other",
]
ExtractionStatus = Literal["pending", "processing", "completed", "failed", "manual_only"]
OcrLanguageOption = Literal["eng", "hin", "eng+hin"]


class DocumentExtractionOut(ORMBaseSchema):
    """OCR extraction record preserving raw OCR output alongside manual edits."""

    id: int
    document_id: int
    raw_ocr_text: str | None
    corrected_text: str | None
    ocr_engine: str
    ocr_language: str
    average_confidence: float | None
    is_manually_corrected: bool
    corrected_by_user_id: int | None
    corrected_at: datetime | None
    updated_at: datetime


class MedicalDocumentOut(ORMBaseSchema):
    """Medical document metadata (internal storage path is never exposed)."""

    id: int
    encounter_id: int
    patient_id: int
    document_category: str
    original_filename: str
    mime_type: str
    file_size_bytes: int
    page_count: int | None
    sha256_checksum: str
    extraction_status: str
    uploaded_via: str
    created_at: datetime
    extraction: DocumentExtractionOut | None = None
    provenance_label: str = "OCR-extracted / unverified — requires clinical verification"


class DocumentOcrUpdateRequest(BaseModel):
    """Persist OCR-extracted text or manual text correction without losing raw OCR text."""

    raw_ocr_text: str | None = Field(default=None, max_length=100000)
    corrected_text: str | None = Field(default=None, max_length=100000)
    extraction_status: ExtractionStatus = "completed"
    ocr_engine: str = Field(default="tesseract_js", max_length=64)
    ocr_language: OcrLanguageOption = "eng+hin"
    average_confidence: float | None = Field(default=None, ge=0.0, le=100.0)
    is_manually_corrected: bool = False


class DocumentLimitsOut(BaseModel):
    """Configured upload and OCR constraints exposed to clients."""

    max_upload_size_mb: int
    max_upload_bytes: int
    max_pdf_pages: int
    allowed_mime_types: list[str]
