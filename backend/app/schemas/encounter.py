from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field
from backend.app.schemas.patient import PatientResponse


class EncounterBase(BaseModel):
    patient_id: int
    appointment_id: Optional[int] = None
    intake_channel: str = Field(default="kiosk_machine", description="'online' or 'kiosk_machine'")
    language: str = Field(default="en", description="Language of interaction: 'en' or 'hi'")


class EncounterCreate(EncounterBase):
    encounter_ref: Optional[str] = Field(
        default=None,
        description="Optional encounter reference (e.g. ENC-2026-0001). Generated automatically if omitted."
    )


class EncounterUpdate(BaseModel):
    status: Optional[str] = None  # in_progress, completed, cancelled
    has_red_flags: Optional[bool] = None
    red_flag_details: Optional[str] = None
    completed_at: Optional[datetime] = None
    duration_seconds: Optional[int] = None


class EncounterResponse(EncounterBase):
    id: int
    encounter_ref: str
    status: str
    has_red_flags: bool
    red_flag_details: Optional[str]
    started_at: datetime
    completed_at: Optional[datetime]
    duration_seconds: Optional[int]
    created_at: datetime
    updated_at: datetime
    patient: Optional[PatientResponse] = None

    class Config:
        from_attributes = True


class EncounterDetailResponse(EncounterResponse):
    answers_count: int = 0
    documents_count: int = 0
    summary_status: Optional[str] = None
    has_active_consent: bool = False
    appointment_ref: Optional[str] = None
    token_number: Optional[str] = None
    doctor_name: Optional[str] = None
    specialty_name: Optional[str] = None
    room_number: Optional[str] = None
    intake_status: Optional[str] = None
