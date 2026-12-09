from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, field_validator


class PatientBase(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=150, description="Synthetic patient full name")
    age: int = Field(..., ge=0, le=125, description="Patient age in years")
    gender: str = Field(..., description="Gender (Male, Female, Other, Prefer not to say)")
    preferred_language: str = Field(default="en", description="Preferred language code ('en' or 'hi')")
    contact_phone: Optional[str] = Field(default=None, max_length=30)
    blood_group: Optional[str] = Field(default=None, max_length=10)
    address: Optional[str] = Field(default=None, max_length=500)
    emergency_contact_name: Optional[str] = Field(default=None, max_length=150)
    emergency_contact_phone: Optional[str] = Field(default=None, max_length=30)
    is_synthetic: bool = Field(default=True, description="Safety flag indicating synthetic patient record")

    @field_validator("preferred_language")
    @classmethod
    def validate_language(cls, v: str) -> str:
        if v not in ("en", "hi"):
            return "en"
        return v

    @field_validator("gender")
    @classmethod
    def validate_gender(cls, v: str) -> str:
        valid_genders = ["Male", "Female", "Other", "Prefer not to say"]
        matched = [g for g in valid_genders if g.lower() == v.lower()]
        return matched[0] if matched else "Other"


class PatientCreate(PatientBase):
    patient_ref: Optional[str] = Field(
        default=None,
        description="Optional custom synthetic ID (e.g., SYN-P-1001). Generated automatically if omitted."
    )


class PatientUpdate(BaseModel):
    full_name: Optional[str] = None
    age: Optional[int] = Field(default=None, ge=0, le=125)
    gender: Optional[str] = None
    preferred_language: Optional[str] = None
    contact_phone: Optional[str] = None
    blood_group: Optional[str] = None
    address: Optional[str] = None
    emergency_contact_name: Optional[str] = None
    emergency_contact_phone: Optional[str] = None


class PatientResponse(PatientBase):
    id: int
    user_id: Optional[int] = None
    patient_ref: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

