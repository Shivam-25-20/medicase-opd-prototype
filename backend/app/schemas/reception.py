"""Schemas for appointments, walk-in encounters, OPD tokens, and visit check-in codes."""

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field, model_validator

from app.schemas.common import ORMBaseSchema


LanguageCode = Literal["en", "hi"]


class AppointmentCreateRequest(BaseModel):
    """Receptionist request to schedule an OPD appointment."""

    patient_id: int
    department_id: int
    doctor_id: int | None = None
    start_at: datetime
    end_at: datetime
    reason: str | None = Field(default=None, max_length=255)

    @model_validator(mode="after")
    def validate_interval(self) -> "AppointmentCreateRequest":
        if self.end_at <= self.start_at:
            raise ValueError("end_at must be strictly after start_at.")
        return self


class AppointmentOut(ORMBaseSchema):
    """OPD appointment details."""

    id: int
    appointment_code: str
    patient_id: int
    patient_uhid: str | None = None
    patient_name: str | None = None
    department_id: int
    department_name: str | None = None
    doctor_id: int | None
    doctor_name: str | None = None
    start_at: datetime
    end_at: datetime
    status: str
    reason: str | None
    created_at: datetime


class WalkInCreateRequest(BaseModel):
    """Receptionist request to register a walk-in OPD encounter."""

    patient_id: int
    department_id: int
    doctor_id: int | None = None
    selected_language: LanguageCode = "en"
    issue_visit_code: bool = True


class AppointmentCheckInRequest(BaseModel):
    """Optional overrides when converting a confirmed/scheduled appointment to an active encounter."""

    selected_language: LanguageCode = "en"
    issue_visit_code: bool = True


class VisitCodeOut(BaseModel):
    """One-time plain visit code & opaque QR token returned only at issuance."""

    visit_code_id: int
    encounter_id: int
    visit_code: str
    qr_token: str
    expires_at: datetime
    token_display: str
    note: str = "Single-use code; only its cryptographic hash is stored in the database."


class EncounterOut(ORMBaseSchema):
    """OPD encounter summary for reception and clinical workflows."""

    id: int
    encounter_code: str
    patient_id: int
    patient_uhid: str | None = None
    patient_name: str | None = None
    department_id: int
    department_code: str | None = None
    department_name: str | None = None
    department_name_hi: str | None = None
    room_number: str | None = None
    doctor_id: int | None
    doctor_name: str | None = None
    appointment_id: int | None
    encounter_type: str
    service_date: date
    token_number: int
    token_display: str
    status: str
    selected_language: str
    is_escalated: bool
    created_at: datetime


class WalkInOrCheckInOut(BaseModel):
    """Combined response when creating an encounter and optionally issuing a check-in code."""

    encounter: EncounterOut
    visit_code_details: VisitCodeOut | None = None


class TokenSlipOut(BaseModel):
    """Printable token slip metadata (without storing or re-exposing raw secret codes)."""

    hospital_name: str
    academic_disclaimer: str
    encounter_id: int
    encounter_code: str
    token_display: str
    service_date: date
    department_name: str
    department_name_hi: str
    room_number: str | None
    doctor_name: str | None
    patient_uhid: str
    patient_name: str
    has_active_visit_code: bool
    visit_code_expires_at: datetime | None
    instructions_en: str
    instructions_hi: str


class KioskRedeemRequest(BaseModel):
    """Patient kiosk check-in payload accepting either visit_code or opaque qr_token."""

    visit_code: str | None = Field(default=None, min_length=4, max_length=32)
    qr_token: str | None = Field(default=None, min_length=16, max_length=256)

    @model_validator(mode="after")
    def require_code_or_qr(self) -> "KioskRedeemRequest":
        if not self.visit_code and not self.qr_token:
            raise ValueError("Provide either visit_code or qr_token.")
        return self


class KioskRedeemResponse(BaseModel):
    """Minimal safe encounter launch payload after atomic single-use code redemption."""

    patient_token: str
    token_type: Literal["bearer"] = "bearer"
    encounter_id: int
    encounter_code: str
    token_display: str
    department_code: str
    department_name: str
    department_name_hi: str
    selected_language: str
    kiosk_inactivity_timeout_seconds: int
    kiosk_warning_seconds: int


class KioskStaffUnlockRequest(BaseModel):
    """Staff kiosk unlock check requiring both authenticated staff session and Staff Lock PIN."""

    staff_pin: str = Field(..., min_length=4, max_length=12, pattern=r"^\d+$")


class KioskStaffUnlockResponse(BaseModel):
    """Confirmation of authorized staff kiosk mode unlock."""

    unlocked: bool
    staff_username: str
    staff_role: str
    auto_lock_seconds: int
    warning_seconds: int
