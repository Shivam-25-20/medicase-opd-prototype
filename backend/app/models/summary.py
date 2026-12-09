from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from backend.app.db.database import Base


class ClinicalSummary(Base):
    __tablename__ = "clinical_summaries"

    id = Column(Integer, primary_key=True, index=True)
    encounter_id = Column(Integer, ForeignKey("encounters.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    patient_ref = Column(String(50), nullable=False)
    encounter_ref = Column(String(50), nullable=False)
    status = Column(String(30), default="draft", nullable=False)  # draft, reviewed, amended
    generation_source = Column(String(50), default="deterministic_demo_fallback", nullable=False)  # gemini_ai, deterministic_demo_fallback
    structured_data = Column(Text, nullable=False)  # JSON-encoded structured summary
    clinician_notes = Column(Text, nullable=True)
    reviewed_by = Column(String(100), nullable=True)
    reviewed_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False)

    encounter = relationship("Encounter", back_populates="summary")
    revisions = relationship("SummaryRevision", back_populates="summary", cascade="all, delete-orphan", order_by="SummaryRevision.revision_number")


class SummaryRevision(Base):
    __tablename__ = "summary_revisions"

    id = Column(Integer, primary_key=True, index=True)
    summary_id = Column(Integer, ForeignKey("clinical_summaries.id", ondelete="CASCADE"), nullable=False, index=True)
    revision_number = Column(Integer, default=1, nullable=False)
    previous_status = Column(String(30), nullable=False)
    new_status = Column(String(30), nullable=False)
    modified_fields = Column(Text, nullable=True)  # JSON array of field names
    snapshot_data = Column(Text, nullable=False)  # JSON snapshot of full summary at this revision
    change_summary = Column(Text, nullable=False)
    edited_by = Column(String(100), nullable=False)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

    summary = relationship("ClinicalSummary", back_populates="revisions")
