from datetime import date, datetime
from typing import Optional
from pydantic import BaseModel

from backend.app.schemas.vitals import VitalsOut


class DoctorQueueRow(BaseModel):
    appointment_id: int
    appointment_ref: str
    token_number: Optional[str] = None
    date: date
    start_time: str
    end_time: str
    status: str
    intake_status: str
    booking_channel: str
    reason: Optional[str] = None
    patient_id: int
    patient_ref: str
    patient_name: str
    patient_age: int
    patient_gender: str
    preferred_language: str
    encounter_id: Optional[int] = None
    encounter_ref: Optional[str] = None
    intake_channel: Optional[str] = None
    encounter_status: Optional[str] = None
    has_red_flags: bool = False
    summary_id: Optional[int] = None
    summary_status: Optional[str] = None
    generation_source: Optional[str] = None
    chief_complaint_preview: Optional[str] = None
    summary_delivered_at: Optional[datetime] = None
    prescription_id: Optional[int] = None
    prescription_status: Optional[str] = None
    vitals: Optional[VitalsOut] = None
