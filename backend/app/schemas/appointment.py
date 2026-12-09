from datetime import date, datetime, time
from typing import List, Optional
from pydantic import BaseModel, Field

from backend.app.schemas.reception import KioskVisitCodeIssueOut


class AvailabilityRuleCreate(BaseModel):
    day_of_week: int = Field(..., ge=0, le=6, description="0=Monday .. 6=Sunday")
    start_time: time
    end_time: time
    slot_duration_mins: int = Field(default=15, description="15, 20, 30, 45, or 60 minutes")


class AvailabilityRuleOut(BaseModel):
    id: int
    doctor_id: int
    day_of_week: int
    start_time: time
    end_time: time
    slot_duration_mins: int
    is_active: bool

    class Config:
        from_attributes = True


class DoctorPublicOut(BaseModel):
    id: int
    user_id: int
    full_name: str
    specialty_id: Optional[int] = None
    specialty_name: Optional[str] = None
    qualification: str
    experience_years: int
    fees: float
    room_number: Optional[str] = None
    bio: Optional[str] = None


class SlotItem(BaseModel):
    start_time: str  # HH:MM
    end_time: str  # HH:MM
    display: str  # e.g. 09:00 AM - 09:30 AM
    is_booked: bool
    is_past: bool
    is_available: bool


class AppointmentBookRequest(BaseModel):
    doctor_id: int
    date: date
    start_time: str = Field(..., pattern=r"^\d{2}:\d{2}$")
    reason: Optional[str] = Field(default="", max_length=500)
    issue_kiosk_code: bool = Field(default=False)


class AppointmentOut(BaseModel):
    id: int
    appointment_ref: str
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
    token_number: Optional[str] = None
    reason: Optional[str] = None
    encounter_id: Optional[int] = None
    prescription_id: Optional[int] = None
    prescription_status: Optional[str] = None
    has_red_flags: bool = False
    active_kiosk_code_hint: Optional[str] = None
    issued_kiosk_slip: Optional[KioskVisitCodeIssueOut] = None
    created_at: datetime


class QueueBoardItem(BaseModel):
    token_number: str
    date: date
    slot_time: str
    doctor_name: str
    specialty_name: Optional[str] = None
    room_number: Optional[str] = None
    status: str
    intake_ready: bool = False
