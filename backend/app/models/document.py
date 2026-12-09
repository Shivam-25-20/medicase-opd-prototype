from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from backend.app.db.database import Base


class MedicalDocument(Base):
    __tablename__ = "medical_documents"

    id = Column(Integer, primary_key=True, index=True)
    encounter_id = Column(Integer, ForeignKey("encounters.id", ondelete="CASCADE"), nullable=False, index=True)
    patient_id = Column(Integer, ForeignKey("patients.id", ondelete="CASCADE"), nullable=False, index=True)
    original_filename = Column(String(255), nullable=False)
    storage_filename = Column(String(255), unique=True, nullable=False)
    file_type = Column(String(100), nullable=False)
    file_size_bytes = Column(Integer, nullable=False)
    doc_type = Column(String(50), default="other", nullable=False)  # prescription, lab_report, discharge_summary, investigation_report, other
    ocr_status = Column(String(30), default="pending", nullable=False)  # pending, processing, completed, failed
    upload_timestamp = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

    encounter = relationship("Encounter", back_populates="documents")
    patient = relationship("Patient", back_populates="documents")
    extractions = relationship("DocumentExtraction", back_populates="document", cascade="all, delete-orphan")


class DocumentExtraction(Base):
    __tablename__ = "document_extractions"

    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey("medical_documents.id", ondelete="CASCADE"), nullable=False, index=True)
    raw_extracted_text = Column(Text, nullable=False)
    edited_text = Column(Text, nullable=False)
    confidence = Column(Float, nullable=True)  # Overall OCR confidence 0.0 - 100.0
    is_manually_edited = Column(Boolean, default=False, nullable=False)
    edited_by = Column(String(50), nullable=True)  # patient, clinician, system
    extracted_entities = Column(Text, nullable=True)  # JSON-encoded findings/entities
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False)

    document = relationship("MedicalDocument", back_populates="extractions")

