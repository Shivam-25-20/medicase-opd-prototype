from datetime import date, datetime
from typing import List, Optional
from pydantic import BaseModel, Field, field_validator

from backend.app.schemas.vitals import VitalsOut


class PrescriptionItemIn(BaseModel):
    medicine_name: str = Field(..., min_length=2, max_length=150)
    dosage: str = Field(..., min_length=1, max_length=80)
    frequency: str = Field(..., min_length=1, max_length=100)
    duration: str = Field(..., min_length=1, max_length=80)
    instructions: Optional[str] = Field(default="", max_length=255)


class PrescriptionItemOut(BaseModel):
    id: int
    medicine_name: str
    dosage: str
    frequency: str
    duration: str
    instructions: Optional[str] = None

    class Config:
        from_attributes = True


class PrescriptionSaveRequest(BaseModel):
    diagnosis: str = Field(default="", max_length=2000)
    notes: Optional[str] = Field(default="", max_length=2000)
    follow_up_date: Optional[date] = None
    items: List[PrescriptionItemIn] = Field(default_factory=list)
    action: str = Field(default="draft", description="'draft' or 'issue'")

    @field_validator("action")
    @classmethod
    def check_action(cls, v: str) -> str:
        if v not in ("draft", "issue"):
            raise ValueError("action must be 'draft' or 'issue'")
        return v


class PrescriptionOut(BaseModel):
    id: int
    prescription_number: str
    status: str
    appointment_id: int
    appointment_ref: str
    token_number: Optional[str] = None
    appointment_date: date
    encounter_id: Optional[int] = None
    doctor_id: int
    doctor_name: str
    doctor_qualification: str
    doctor_license_number: str
    specialty_name: Optional[str] = None
    room_number: Optional[str] = None
    patient_id: int
    patient_ref: str
    patient_name: str
    patient_age: int
    patient_gender: str
    blood_group: Optional[str] = None
    diagnosis: str
    notes: Optional[str] = None
    follow_up_date: Optional[date] = None
    issued_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    vitals: Optional[VitalsOut] = None
    items: List[PrescriptionItemOut] = Field(default_factory=list)
