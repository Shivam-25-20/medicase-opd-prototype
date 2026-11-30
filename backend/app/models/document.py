"""Uploaded medical documents and OCR text extraction models."""

from datetime import datetime

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin


class MedicalDocument(Base, TimestampMixin):
    """Metadata for securely stored medical documents (PDF, JPEG, PNG)."""

    __tablename__ = "medical_documents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    encounter_id: Mapped[int] = mapped_column(
        ForeignKey("encounters.id", ondelete="CASCADE"), nullable=False, index=True
    )
    patient_id: Mapped[int] = mapped_column(
        ForeignKey("patients.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    document_category: Mapped[str] = mapped_column(String(64), default="other", nullable=False)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    stored_filename: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    storage_path: Mapped[str] = mapped_column(String(500), nullable=False)
    mime_type: Mapped[str] = mapped_column(String(64), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    page_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    sha256_checksum: Mapped[str] = mapped_column(String(64), nullable=False)
    extraction_status: Mapped[str] = mapped_column(String(32), default="pending", nullable=False, index=True)
    uploaded_by_user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    uploaded_via: Mapped[str] = mapped_column(String(32), default="staff", nullable=False)

    extraction: Mapped["DocumentExtraction | None"] = relationship(
        back_populates="document", uselist=False
    )


class DocumentExtraction(Base, TimestampMixin):
    """OCR-extracted text and manual corrections preserving raw OCR provenance."""

    __tablename__ = "document_extractions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    document_id: Mapped[int] = mapped_column(
        ForeignKey("medical_documents.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    raw_ocr_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    corrected_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    ocr_engine: Mapped[str] = mapped_column(String(64), default="tesseract_js", nullable=False)
    ocr_language: Mapped[str] = mapped_column(String(32), default="eng+hin", nullable=False)
    average_confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    is_manually_corrected: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    corrected_by_user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    corrected_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    document: Mapped["MedicalDocument"] = relationship(back_populates="extraction")
