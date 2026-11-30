"""Clinical observations, risk indicators, allergies, AI drafts, notes, and prescriptions."""

from datetime import date, datetime
from typing import Any

from sqlalchemy import JSON, Boolean, Date, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, utc_now


class EncounterVital(Base, TimestampMixin):
    """Staff-recorded clinical vital signs for an encounter."""

    __tablename__ = "encounter_vitals"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    encounter_id: Mapped[int] = mapped_column(
        ForeignKey("encounters.id", ondelete="CASCADE"), nullable=False, index=True
    )
    systolic_bp: Mapped[int | None] = mapped_column(Integer, nullable=True)
    diastolic_bp: Mapped[int | None] = mapped_column(Integer, nullable=True)
    pulse_bpm: Mapped[int | None] = mapped_column(Integer, nullable=True)
    respiratory_rate: Mapped[int | None] = mapped_column(Integer, nullable=True)
    temperature_c: Mapped[float | None] = mapped_column(Float, nullable=True)
    spo2_percent: Mapped[int | None] = mapped_column(Integer, nullable=True)
    height_cm: Mapped[float | None] = mapped_column(Float, nullable=True)
    weight_kg: Mapped[float | None] = mapped_column(Float, nullable=True)
    additional_measurements_json: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    nurse_observations: Mapped[str | None] = mapped_column(Text, nullable=True)
    source: Mapped[str] = mapped_column(String(32), default="staff_triage", nullable=False)
    measured_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    recorded_by_user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )


class RedFlagEvent(Base, TimestampMixin):
    """Deterministic demonstration warning indicator triggered by symptoms or vitals."""

    __tablename__ = "red_flag_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    encounter_id: Mapped[int] = mapped_column(
        ForeignKey("encounters.id", ondelete="CASCADE"), nullable=False, index=True
    )
    rule_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    rule_version: Mapped[str] = mapped_column(String(32), nullable=False)
    rule_category: Mapped[str] = mapped_column(String(32), nullable=False)
    severity: Mapped[str] = mapped_column(String(24), default="high", nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    title_hi: Mapped[str | None] = mapped_column(String(200), nullable=True)
    matched_input_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    is_demo_rule: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    resolution_state: Mapped[str] = mapped_column(String(32), default="active", nullable=False, index=True)
    acknowledged_by_user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    acknowledged_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    override_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    triggered_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)


class AllergenCatalog(Base):
    """Structured allergen reference table for prototype cross-checking."""

    __tablename__ = "allergen_catalog"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(150), unique=True, nullable=False)
    allergen_group: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)


class MedicineIngredientMapping(Base):
    """Prototype mapping from medicine names to generic ingredients and allergen groups."""

    __tablename__ = "medicine_ingredient_mappings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    medicine_name: Mapped[str] = mapped_column(String(150), nullable=False, index=True)
    normalized_medicine_name: Mapped[str] = mapped_column(String(150), nullable=False, index=True)
    generic_ingredient: Mapped[str] = mapped_column(String(150), nullable=False)
    allergen_catalog_id: Mapped[int | None] = mapped_column(
        ForeignKey("allergen_catalog.id", ondelete="SET NULL"), nullable=True
    )
    allergen_group: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)


class Allergy(Base, TimestampMixin):
    """Recorded patient allergy with provenance."""

    __tablename__ = "allergies"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id", ondelete="CASCADE"), nullable=False, index=True)
    encounter_id: Mapped[int | None] = mapped_column(
        ForeignKey("encounters.id", ondelete="SET NULL"), nullable=True, index=True
    )
    allergen_catalog_id: Mapped[int | None] = mapped_column(
        ForeignKey("allergen_catalog.id", ondelete="SET NULL"), nullable=True
    )
    allergen_name: Mapped[str] = mapped_column(String(150), nullable=False)
    reaction: Mapped[str | None] = mapped_column(String(255), nullable=True)
    severity: Mapped[str] = mapped_column(String(32), default="unknown", nullable=False)
    source: Mapped[str] = mapped_column(String(32), default="patient_reported", nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    recorded_by_user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )

    patient: Mapped["Patient"] = relationship(back_populates="allergies")


class EncounterAIDraft(Base, TimestampMixin):
    """AI-assisted or deterministic demo structured clinical history draft."""

    __tablename__ = "encounter_ai_drafts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    encounter_id: Mapped[int] = mapped_column(
        ForeignKey("encounters.id", ondelete="CASCADE"), nullable=False, index=True
    )
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    draft_content_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    generation_mode: Mapped[str] = mapped_column(String(32), nullable=False)
    model_id: Mapped[str] = mapped_column(String(100), nullable=False)
    prompt_version: Mapped[str] = mapped_column(String(32), nullable=False)
    schema_version: Mapped[str] = mapped_column(String(32), nullable=False)
    processing_status: Mapped[str] = mapped_column(String(32), nullable=False)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    processing_timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    review_status: Mapped[str] = mapped_column(String(32), default="draft", nullable=False, index=True)
    reviewer_user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    review_timestamp: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class ClinicalNote(Base, TimestampMixin):
    """Doctor-authored and doctor-signed clinical documentation with traceable amendments."""

    __tablename__ = "clinical_notes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    encounter_id: Mapped[int] = mapped_column(
        ForeignKey("encounters.id", ondelete="CASCADE"), nullable=False, index=True
    )
    author_user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    source_ai_draft_id: Mapped[int | None] = mapped_column(
        ForeignKey("encounter_ai_drafts.id", ondelete="SET NULL"), nullable=True
    )
    version_number: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    chief_complaint: Mapped[str | None] = mapped_column(Text, nullable=True)
    history_of_present_illness: Mapped[str | None] = mapped_column(Text, nullable=True)
    past_medical_history: Mapped[str | None] = mapped_column(Text, nullable=True)
    examination_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    clinical_impression: Mapped[str | None] = mapped_column(Text, nullable=True)
    advice_and_plan: Mapped[str | None] = mapped_column(Text, nullable=True)
    follow_up_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="draft", nullable=False, index=True)
    is_signed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    signed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    signed_by_user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    amendment_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    parent_note_id: Mapped[int | None] = mapped_column(
        ForeignKey("clinical_notes.id", ondelete="SET NULL"), nullable=True
    )


class Prescription(Base, TimestampMixin):
    """Doctor-issued outpatient prescription with allergy cross-check metadata."""

    __tablename__ = "prescriptions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    prescription_number: Mapped[str] = mapped_column(String(48), unique=True, nullable=False, index=True)
    encounter_id: Mapped[int] = mapped_column(
        ForeignKey("encounters.id", ondelete="CASCADE"), nullable=False, index=True
    )
    doctor_id: Mapped[int] = mapped_column(
        ForeignKey("doctor_profiles.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    clinical_impression: Mapped[str | None] = mapped_column(Text, nullable=True)
    follow_up_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    general_advice: Mapped[str | None] = mapped_column(Text, nullable=True)
    medications_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list, nullable=False)
    allergy_check_status: Mapped[str] = mapped_column(String(40), default="not_checked", nullable=False)
    allergy_warnings_json: Mapped[list[dict[str, Any]] | None] = mapped_column(JSON, nullable=True)
    allergy_override_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="draft", nullable=False, index=True)
    signed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
