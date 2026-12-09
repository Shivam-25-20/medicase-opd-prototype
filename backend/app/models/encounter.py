from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from backend.app.db.database import Base


class Encounter(Base):
    __tablename__ = "encounters"

    id = Column(Integer, primary_key=True, index=True)
    encounter_ref = Column(String(50), unique=True, index=True, nullable=False)
    patient_id = Column(Integer, ForeignKey("patients.id", ondelete="CASCADE"), nullable=False, index=True)
    appointment_id = Column(Integer, ForeignKey("appointments.id", ondelete="SET NULL"), unique=True, nullable=True, index=True)
    intake_channel = Column(String(20), default="kiosk_machine", nullable=False)  # online, kiosk_machine
    language = Column(String(10), default="en", nullable=False)
    status = Column(String(30), default="in_progress", nullable=False)  # in_progress, completed, cancelled
    has_red_flags = Column(Boolean, default=False, nullable=False)
    red_flag_details = Column(Text, nullable=True)  # JSON-encoded array of triggered red flag rules
    started_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    duration_seconds = Column(Integer, nullable=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False)

    patient = relationship("Patient", back_populates="encounters")
    appointment = relationship("Appointment", back_populates="encounter")
    consents = relationship("Consent", back_populates="encounter", cascade="all, delete-orphan")
    answers = relationship("InterviewAnswer", back_populates="encounter", cascade="all, delete-orphan")
    documents = relationship("MedicalDocument", back_populates="encounter", cascade="all, delete-orphan")
    summary = relationship("ClinicalSummary", back_populates="encounter", uselist=False, cascade="all, delete-orphan")
    audit_events = relationship("AuditEvent", back_populates="encounter")
