import datetime
from typing import Optional
from pydantic import BaseModel, Field, field_validator


class KioskRedeemRequest(BaseModel):
    code: str = Field(..., min_length=6, max_length=32)
    language: str = Field(default="en")

    @field_validator("language")
    @classmethod
    def normalize_lang(cls, v: str) -> str:
        return v if v in ("en", "hi") else "en"


class IntakeSessionOut(BaseModel):
    session_mode: str  # kiosk_code | online_patient | kiosk_standalone
    kiosk_token: Optional[str] = None
    appointment_id: Optional[int] = None
    appointment_ref: Optional[str] = None
    token_number: Optional[str] = None
    encounter_id: int
    encounter_ref: str
    intake_channel: str
    intake_status: str
    patient_id: int
    patient_ref: str
    patient_name: str
    doctor_name: Optional[str] = None
    specialty_name: Optional[str] = None
    room_number: Optional[str] = None
    date: Optional[datetime.date] = None
    start_time: Optional[str] = None
    language: str
    has_active_consent: bool
    summary_ready: bool
