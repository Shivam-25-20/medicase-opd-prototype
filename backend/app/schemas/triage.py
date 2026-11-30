"""Schemas for nurse triage, vital sign recording, and risk-event resolution."""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field, model_validator

from app.schemas.common import ORMBaseSchema
from app.schemas.intake import InterviewAnswerOut


VitalSource = Literal["staff_triage", "doctor_exam"]
RedFlagAction = Literal["acknowledge", "escalate", "override"]


class VitalSignCreateRequest(BaseModel):
    """Nurse or clinician measurement entry; unmeasured fields remain null."""

    systolic_bp: int | None = Field(default=None, ge=40, le=300)
    diastolic_bp: int | None = Field(default=None, ge=20, le=200)
    pulse_bpm: int | None = Field(default=None, ge=20, le=260)
    respiratory_rate: int | None = Field(default=None, ge=4, le=80)
    temperature_c: float | None = Field(default=None, ge=30.0, le=45.0)
    spo2_percent: int | None = Field(default=None, ge=40, le=100)
    height_cm: float | None = Field(default=None, ge=25.0, le=260.0)
    weight_kg: float | None = Field(default=None, ge=0.5, le=350.0)
    additional_measurements_json: dict[str, Any] | None = None
    nurse_observations: str | None = Field(default=None, max_length=2000)
    source: VitalSource = "staff_triage"
    measured_at: datetime | None = None
    ready_for_doctor: bool = True

    @model_validator(mode="after")
    def validate_measurements(self) -> "VitalSignCreateRequest":
        has_any = any(
            v is not None
            for v in (
                self.systolic_bp,
                self.diastolic_bp,
                self.pulse_bpm,
                self.respiratory_rate,
                self.temperature_c,
                self.spo2_percent,
                self.height_cm,
                self.weight_kg,
            )
        ) or bool(self.additional_measurements_json) or bool(self.nurse_observations and self.nurse_observations.strip())
        if not has_any:
            raise ValueError("Provide at least one vital measurement or nurse observation.")
        if self.systolic_bp is not None and self.diastolic_bp is not None:
            if self.diastolic_bp >= self.systolic_bp:
                raise ValueError("diastolic_bp must be lower than systolic_bp.")
        return self


class VitalSignOut(ORMBaseSchema):
    """Recorded vital sign measurement with provenance."""

    id: int
    encounter_id: int
    systolic_bp: int | None
    diastolic_bp: int | None
    pulse_bpm: int | None
    respiratory_rate: int | None
    temperature_c: float | None
    spo2_percent: int | None
    height_cm: float | None
    weight_kg: float | None
    additional_measurements_json: dict[str, Any] | None
    nurse_observations: str | None
    source: str
    measured_at: datetime
    recorded_by_user_id: int
    recorded_by_name: str | None = None
    created_at: datetime


class RedFlagEventOut(ORMBaseSchema):
    """Persisted deterministic warning indicator with human-review resolution state."""

    id: int
    encounter_id: int
    rule_id: str
    rule_version: str
    rule_category: str
    severity: str
    title: str
    title_hi: str | None
    matched_input_json: dict[str, Any]
    is_demo_rule: bool
    resolution_state: str
    acknowledged_by_user_id: int | None
    acknowledged_by_name: str | None = None
    acknowledged_at: datetime | None
    override_reason: str | None
    triggered_at: datetime


class RedFlagResolutionRequest(BaseModel):
    """Clinical staff review action on a triggered warning indicator."""

    action: RedFlagAction
    notes: str | None = Field(default=None, max_length=500)
    override_reason: str | None = Field(default=None, max_length=500)

    @model_validator(mode="after")
    def require_override_reason(self) -> "RedFlagResolutionRequest":
        if self.action == "override" and (not self.override_reason or len(self.override_reason.strip()) < 3):
            raise ValueError("An override_reason is required when overriding a warning indicator.")
        return self


class VitalRecordResultOut(BaseModel):
    """Response after recording vital signs, including any triggered demonstration rules."""

    vital: VitalSignOut
    triggered_warnings: list[RedFlagEventOut]
    encounter_status: str
    safety_note: str = (
        "Demonstration warning rules only; not validated triage criteria. "
        "Absence of an alert does not mean the patient is safe."
    )


class TriageQueueItemOut(BaseModel):
    """Encounter summary shown in the Nurse Triage Dashboard."""

    encounter_id: int
    encounter_code: str
    token_display: str
    patient_id: int
    patient_uhid: str
    patient_name: str
    department_id: int
    department_name: str
    department_name_hi: str
    status: str
    is_escalated: bool
    active_warning_count: int
    vitals_count: int
    selected_language: str
    created_at: datetime


class TriageEncounterDetailOut(BaseModel):
    """Full nurse triage view combining patient info, intake answers, vitals, and warnings."""

    encounter_id: int
    encounter_code: str
    token_display: str
    status: str
    is_escalated: bool
    escalated_at: datetime | None
    patient_id: int
    patient_uhid: str
    patient_name: str
    age_years: int | None
    sex: str
    department_name: str
    department_name_hi: str
    selected_language: str
    intake_answers: list[InterviewAnswerOut]
    vitals: list[VitalSignOut]
    red_flag_events: list[RedFlagEventOut]
    vital_warning_rules: dict[str, Any]
    safety_disclaimer: str


class VitalRuleItemIn(BaseModel):
    """Single configurable demonstration vital threshold rule."""

    rule_id: str = Field(..., min_length=3, max_length=64)
    metric: Literal["spo2_percent", "systolic_bp", "diastolic_bp", "pulse_bpm", "respiratory_rate", "temperature_c"]
    operator: Literal["<", "<=", ">", ">="]
    threshold: float
    unit: str = Field(..., min_length=1, max_length=20)
    severity: Literal["high", "moderate"] = "high"
    title: str = Field(..., min_length=3, max_length=200)
    title_hi: str | None = Field(default=None, max_length=200)


class VitalWarningConfigUpdate(BaseModel):
    """Admin update payload for demonstration vital warning rules."""

    rule_version: str = Field(..., min_length=2, max_length=32)
    rules: list[VitalRuleItemIn] = Field(..., min_length=1)
