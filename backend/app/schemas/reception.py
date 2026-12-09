from datetime import date, datetime
from typing import Optional
from pydantic import BaseModel, EmailStr, Field, field_validator


class WalkInPatientCreateRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=150)
    age: int = Field(..., ge=0, le=125)
    gender: str = Field(...)
    preferred_language: str = Field(default="en")
    contact_phone: Optional[str] = Field(default=None, max_length=30)
    blood_group: Optional[str] = Field(default=None, max_length=10)
    email: Optional[EmailStr] = None
    temporary_password: str = Field(..., min_length=8, max_length=128)

    @field_validator("preferred_language")
    @classmethod
    def check_lang(cls, v: str) -> str:
        return v if v in ("en", "hi") else "en"


class WalkInPatientOut(BaseModel):
    patient_id: int
    user_id: int
    patient_ref: str
    full_name: str
    age: int
    gender: str
    preferred_language: str
    contact_phone: Optional[str] = None
    email: str


class ReceptionAppointmentCreateRequest(BaseModel):
    patient_id: int
    doctor_id: int
    date: date
    start_time: str = Field(..., pattern=r"^\d{2}:\d{2}$")
    reason: Optional[str] = Field(default="", max_length=500)
    issue_kiosk_code: bool = Field(default=True)


class KioskVisitCodeIssueOut(BaseModel):
    code_id: int
    appointment_id: int
    appointment_ref: str
    token_number: Optional[str] = None
    kiosk_code: str
    code_hint: str
    patient_ref: str
    patient_name: str
    doctor_name: str
    room_number: Optional[str] = None
    date: date
    start_time: str
    expires_at: datetime


class ReceptionQueueRow(BaseModel):
    appointment_id: int
    appointment_ref: str
    token_number: Optional[str] = None
    patient_id: int
    patient_ref: str
    patient_name: str
    doctor_id: int
    doctor_name: str
    specialty_name: Optional[str] = None
    room_number: Optional[str] = None
    booking_channel: str
    date: date
    start_time: str
    end_time: str
    status: str
    intake_status: str
    active_kiosk_code_id: Optional[int] = None
    active_kiosk_code_hint: Optional[str] = None
    prescription_id: Optional[int] = None
    prescription_status: Optional[str] = None
    has_red_flags: bool = False
