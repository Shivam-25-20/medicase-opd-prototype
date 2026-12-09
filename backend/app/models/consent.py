from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from backend.app.db.database import Base


class Consent(Base):
    __tablename__ = "consents"

    id = Column(Integer, primary_key=True, index=True)
    patient_id = Column(Integer, ForeignKey("patients.id", ondelete="CASCADE"), nullable=False, index=True)
    encounter_id = Column(Integer, ForeignKey("encounters.id", ondelete="SET NULL"), nullable=True, index=True)
    consent_type = Column(String(50), nullable=False)  # e.g., intake_and_history, document_ocr, ai_summary_generation
    status = Column(String(20), default="granted", nullable=False)  # granted, withdrawn
    language = Column(String(10), default="en", nullable=False)
    consent_text = Column(Text, nullable=False)
    withdrawn_at = Column(DateTime(timezone=True), nullable=True)
    withdrawal_reason = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

    patient = relationship("Patient", back_populates="consents")
    encounter = relationship("Encounter", back_populates="consents")

