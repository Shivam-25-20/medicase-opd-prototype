"""Schemas for AI/demo clinical drafts, doctor review, allergy cross-checks, prescriptions, and follow-up comparisons."""

from datetime import date, datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

from app.schemas.common import ORMBaseSchema
from app.schemas.document import MedicalDocumentOut
from app.schemas.intake import InterviewAnswerOut
from app.schemas.triage import RedFlagEventOut, VitalSignOut


ReviewStatus = Literal["draft", "pending_review", "reviewed", "amended"]
GenerationMode = Literal["gemini_ai", "deterministic_demo"]


class ProvenancedText(BaseModel):
    """Text block paired with explicit provenance label."""

    text: str | None = None
    provenance: str


class StructuredSummarySchema(BaseModel):
    """Canonical structured clinical history draft schema (Section 18)."""

    patient_reference: str
    encounter_reference: str
    chief_complaint: ProvenancedText
    history_of_present_illness: ProvenancedText
    relevant_medical_history: ProvenancedText
    surgical_history: ProvenancedText
    current_medications_reported: dict[str, Any]
    allergies_reported: dict[str, Any]
    family_and_personal_history: ProvenancedText
    review_of_systems: list[dict[str, Any]]
    vitals: dict[str, Any]
    investigations_and_document_findings: list[dict[str, Any]]
    unanswered_fields: list[str]
    conflicting_information: list[str]
    items_requiring_doctor_verification: list[str]
    emergency_warning_flags: list[dict[str, Any]]
    generation_timestamp: datetime
    summary_status: ReviewStatus
    generation_mode: GenerationMode
    generation_label: str
    source_provenance: dict[str, str]


class EncounterAIDraftOut(ORMBaseSchema):
    """Persisted AI or deterministic demo draft record."""

    id: int
    encounter_id: int
    version: int
    draft_content_json: dict[str, Any]
    generation_mode: str
    model_id: str
    prompt_version: str
    schema_version: str
    processing_status: str
    error_message: str | None
    processing_timestamp: datetime
    review_status: str
    reviewer_user_id: int | None
    review_timestamp: datetime | None


class GenerateDraftRequest(BaseModel):
    """Optional parameters for triggering draft generation."""

    force_deterministic_demo: bool = False


class DraftEditRequest(BaseModel):
    """Doctor edit to an AI/demo draft without altering original patient source answers."""

    chief_complaint: str | None = None
    history_of_present_illness: str | None = None
    relevant_medical_history: str | None = None
    surgical_history: str | None = None
    family_and_personal_history: str | None = None
    review_status: ReviewStatus = "pending_review"


class ClinicalNoteUpsertRequest(BaseModel):
    """Create or edit an unsigned doctor clinical note."""

    source_ai_draft_id: int | None = None
    chief_complaint: str | None = None
    history_of_present_illness: str | None = None
    past_medical_history: str | None = None
    examination_notes: str | None = None
    clinical_impression: str | None = None
    advice_and_plan: str | None = None
    follow_up_date: date | None = None
    status: Literal["draft", "pending_review", "reviewed"] = "draft"


class ClinicalNoteAmendRequest(BaseModel):
    """Create a traceable amendment to a previously signed clinical note."""

    chief_complaint: str | None = None
    history_of_present_illness: str | None = None
    past_medical_history: str | None = None
    examination_notes: str | None = None
    clinical_impression: str | None = None
    advice_and_plan: str | None = None
    follow_up_date: date | None = None
    amendment_reason: str = Field(..., min_length=3, max_length=500)


class ClinicalNoteOut(ORMBaseSchema):
    """Doctor clinical documentation record."""

    id: int
    encounter_id: int
    author_user_id: int
    source_ai_draft_id: int | None
    version_number: int
    chief_complaint: str | None
    history_of_present_illness: str | None
    past_medical_history: str | None
    examination_notes: str | None
    clinical_impression: str | None
    advice_and_plan: str | None
    follow_up_date: date | None
    status: str
    is_signed: bool
    signed_at: datetime | None
    signed_by_user_id: int | None
    amendment_reason: str | None
    parent_note_id: int | None
    created_at: datetime
    updated_at: datetime


class MedicationItem(BaseModel):
    """Single outpatient medication entry."""

    medicine_name: str = Field(..., min_length=1, max_length=150)
    dosage: str = Field(..., min_length=1, max_length=100)
    frequency: str = Field(..., min_length=1, max_length=100)
    duration: str = Field(..., min_length=1, max_length=100)
    instructions: str | None = Field(default=None, max_length=255)


class AllergyCheckRequest(BaseModel):
    """Medication list checked deterministically against recorded patient allergies."""

    medications: list[MedicationItem] = Field(..., min_length=1)


class AllergyWarningItem(BaseModel):
    """Detailed allergy conflict or unmapped medication warning."""

    medicine_name: str
    mapped_ingredient: str | None
    allergen_group: str | None
    matched_allergy_id: int | None
    matched_allergen_name: str | None
    matched_reaction: str | None
    warning_type: Literal["conflict_detected", "mapping_unavailable"]
    message: str


class AllergyCheckResultOut(BaseModel):
    """Deterministic prototype allergy cross-check result."""

    allergy_check_status: Literal[
        "no_known_conflict_in_catalog",
        "potential_conflict_detected",
        "mapping_unavailable",
    ]
    requires_doctor_review: bool
    warnings: list[AllergyWarningItem]
    disclaimer: str


class PrescriptionCreateRequest(BaseModel):
    """Create or update a draft outpatient prescription."""

    clinical_impression: str | None = None
    follow_up_date: date | None = None
    general_advice: str | None = None
    medications: list[MedicationItem] = Field(default_factory=list)


class PrescriptionSignRequest(BaseModel):
    """Doctor sign-off request for a prescription (override reason required if allergy conflict exists)."""

    allergy_override_reason: str | None = Field(default=None, max_length=500)
    acknowledge_unmapped_review: bool = False


class PrescriptionOut(ORMBaseSchema):
    """Outpatient prescription metadata."""

    id: int
    prescription_number: str
    encounter_id: int
    doctor_id: int
    clinical_impression: str | None
    follow_up_date: date | None
    general_advice: str | None
    medications_json: list[dict[str, Any]]
    allergy_check_status: str
    allergy_warnings_json: list[dict[str, Any]] | None
    allergy_override_reason: str | None
    status: str
    signed_at: datetime | None
    created_at: datetime


class VitalComparisonMetric(BaseModel):
    """Numerical comparison of a single comparable vital measurement across two encounters."""

    metric: str
    label: str
    unit: str
    previous_value: str | None
    current_value: str | None
    numeric_difference: float | None
    previous_measured_at: datetime | None
    current_measured_at: datetime | None
    previous_source: str | None
    current_source: str | None


class FollowUpComparisonOut(BaseModel):
    """Objective follow-up vital signs comparison without auto-judging improvement/deterioration."""

    has_previous_encounter: bool
    previous_encounter_code: str | None
    previous_encounter_date: date | None
    current_encounter_code: str
    current_encounter_date: date
    comparisons: list[VitalComparisonMetric]
    doctor_interpretation_note: str = (
        "Objective value comparison only. The clinician must interpret clinical significance."
    )


class PatientAllergyOut(ORMBaseSchema):
    """Recorded patient allergy summary."""

    id: int
    allergen_name: str
    reaction: str | None
    severity: str
    source: str
    is_active: bool


class DoctorQueueItemOut(BaseModel):
    """Encounter entry in the doctor's consultation queue."""

    encounter_id: int
    encounter_code: str
    token_display: str
    patient_id: int
    patient_uhid: str
    patient_name: str
    department_id: int
    department_name: str
    department_name_hi: str
    doctor_id: int | None
    status: str
    is_escalated: bool
    active_warning_count: int
    selected_language: str
    created_at: datetime


class EncounterTransferRequest(BaseModel):
    """Transfer an encounter to another department while preserving original history."""

    target_department_id: int
    target_doctor_id: int | None = None
    reason: str = Field(..., min_length=3, max_length=500)


class DoctorEncounterDetailOut(BaseModel):
    """Complete encounter workspace for authorized physician review."""

    encounter_id: int
    encounter_code: str
    token_display: str
    service_date: date
    status: str
    is_escalated: bool
    department_id: int
    department_name: str
    department_name_hi: str
    selected_language: str
    patient: dict[str, Any]
    allergies: list[PatientAllergyOut]
    intake_answers: list[InterviewAnswerOut]
    vitals: list[VitalSignOut]
    red_flag_events: list[RedFlagEventOut]
    documents: list[MedicalDocumentOut]
    ai_drafts: list[EncounterAIDraftOut]
    clinical_notes: list[ClinicalNoteOut]
    prescriptions: list[PrescriptionOut]
    previous_encounters: list[dict[str, Any]]
    follow_up_comparison: FollowUpComparisonOut
