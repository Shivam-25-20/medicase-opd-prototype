"""Schemas for patient kiosk consent, bilingual clinical interview, and emergency warnings."""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

from app.schemas.common import ORMBaseSchema


LanguageCode = Literal["en", "hi"]
AnswerState = Literal[
    "reported_present",
    "reported_absent",
    "not_asked",
    "not_provided",
    "unable_to_answer",
]


class LanguageUpdateRequest(BaseModel):
    """Persist patient's selected intake language on the encounter."""

    selected_language: LanguageCode


class ConsentRequest(BaseModel):
    """Patient consent acceptance or decline."""

    accepted: bool
    language: LanguageCode = "en"
    consent_version: str = Field(default="1.0", max_length=32)


class ConsentOut(ORMBaseSchema):
    """Recorded consent metadata."""

    id: int
    encounter_id: int
    consent_type: str
    consent_version: str
    language: str
    accepted: bool
    accepted_at: datetime | None
    withdrawn_at: datetime | None


class InterviewAnswerInput(BaseModel):
    """Single structured interview or Review-of-Systems answer."""

    section: Literal["present_illness", "medical_history", "review_of_systems", "department_specific"]
    question_key: str = Field(..., min_length=1, max_length=128)
    question_label_snapshot: str = Field(..., min_length=1, max_length=255)
    answer_state: AnswerState
    answer_value_json: dict[str, Any] | list[Any] | str | None = None
    original_text: str | None = Field(default=None, max_length=4000)
    language: LanguageCode = "en"


class InterviewBatchSaveRequest(BaseModel):
    """Save or update multiple patient intake responses."""

    template_version_id: int | None = None
    answers: list[InterviewAnswerInput] = Field(..., min_length=1)


class InterviewAnswerOut(ORMBaseSchema):
    """Persisted interview answer preserving original patient wording and explicit state."""

    id: int
    encounter_id: int
    template_version_id: int | None
    section: str
    question_key: str
    question_label_snapshot: str
    answer_state: str
    answer_value_json: dict[str, Any] | list[Any] | str | None
    original_text: str | None
    language: str
    answered_at: datetime


class EmergencyWarningOut(ORMBaseSchema):
    """Active deterministic emergency warning banner (not a clinical diagnosis)."""

    id: int
    rule_id: str
    rule_version: str
    severity: str
    title: str
    title_hi: str | None
    is_demo_rule: bool
    resolution_state: str
    triggered_at: datetime


class EmergencyNoticePayload(BaseModel):
    """Bilingual emergency disclaimer shown whenever a deterministic warning triggers."""

    has_active_warning: bool
    disclaimer_en: str
    disclaimer_hi: str
    warnings: list[EmergencyWarningOut]


class PatientIntakeWorkspaceOut(BaseModel):
    """Complete encounter-scoped intake context for patient kiosk or authorized staff."""

    encounter_id: int
    encounter_code: str
    token_display: str
    status: str
    selected_language: str
    department_code: str
    department_name: str
    department_name_hi: str
    template_version_id: int | None
    template_schema: dict[str, Any] | None
    consent: ConsentOut | None
    answers: list[InterviewAnswerOut]
    emergency_notice: EmergencyNoticePayload
    editable_by_patient: bool
    intake_started_at: datetime | None
    intake_completed_at: datetime | None


class PatientEncounterStatusOut(BaseModel):
    """Minimal safe encounter status summary visible to the checked-in patient."""

    encounter_id: int
    encounter_code: str
    token_display: str
    status: str
    department_name: str
    department_name_hi: str
    room_number: str | None
    selected_language: str
    consent_accepted: bool
    answered_count: int
    intake_completed_at: datetime | None
    has_emergency_warning: bool
    emergency_disclaimer_en: str | None
    emergency_disclaimer_hi: str | None
    last_updated_at: datetime
