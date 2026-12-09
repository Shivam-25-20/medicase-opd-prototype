from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


class ClinicalSection(BaseModel):
    title: str
    content: str
    provenance: str = Field(
        default="Patient-reported",
        description="Source of this section: Patient-reported, OCR-extracted, or AI-organized"
    )
    is_missing: bool = False
    details: Optional[Dict[str, Any]] = None


class MedicationItem(BaseModel):
    name: str
    dosage: Optional[str] = "As reported by patient"
    frequency: Optional[str] = None
    provenance: str = "Patient-reported"


class AllergyItem(BaseModel):
    allergen: str
    reaction: Optional[str] = None
    severity: Optional[str] = None
    provenance: str = "Patient-reported"


class WarningFlagItem(BaseModel):
    rule_id: str
    symptom: str
    severity: str
    source: str
    description: str


class ClinicalSummarySchema(BaseModel):
    patient_ref: str
    encounter_ref: str
    generation_timestamp: str
    summary_status: str = Field(default="Draft", description="Draft, Reviewed, or Amended")
    generation_source: str = Field(
        default="deterministic_demo_fallback",
        description="gemini_ai or deterministic_demo_fallback"
    )
    educational_disclaimer: str = (
        "EDUCATIONAL ACADEMIC DEMONSTRATION ONLY — NOT A CLINICAL MEDICAL DEVICE. "
        "Do not use for real clinical diagnosis, triage, or prescription. "
        "All data and summaries are synthetic and must be reviewed by a licensed physician."
    )

    chief_complaint: ClinicalSection
    history_of_present_illness: ClinicalSection
    past_medical_history: ClinicalSection
    past_surgical_history: ClinicalSection
    current_medications: List[MedicationItem] = []
    medications_provenance: str = "Patient-reported"
    allergies: List[AllergyItem] = []
    allergies_provenance: str = "Patient-reported"
    family_history: ClinicalSection
    personal_and_social_history: ClinicalSection
    review_of_systems: ClinicalSection
    investigations_and_documents: ClinicalSection
    unanswered_or_conflicting_fields: List[str] = []
    items_requiring_clinician_verification: List[str] = []
    emergency_warning_flags: List[WarningFlagItem] = []


class SummaryReviewRequest(BaseModel):
    action: str = Field(..., description="'review' to mark reviewed, or 'amend' to update content")
    clinician_notes: Optional[str] = None
    reviewed_by: str = Field(default="Dr. Demo Reviewer", min_length=2)
    amended_summary: Optional[ClinicalSummarySchema] = None
    change_summary: Optional[str] = "Clinical review and verification by attending physician"


class SummaryRevisionResponse(BaseModel):
    id: int
    revision_number: int
    previous_status: str
    new_status: str
    change_summary: str
    edited_by: str
    created_at: datetime

    class Config:
        from_attributes = True


class ClinicalSummaryResponse(BaseModel):
    id: int
    encounter_id: int
    patient_ref: str
    encounter_ref: str
    status: str
    generation_source: str
    structured_data: ClinicalSummarySchema
    clinician_notes: Optional[str]
    reviewed_by: Optional[str]
    reviewed_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime
    revisions: List[SummaryRevisionResponse] = []

    class Config:
        from_attributes = True
