from datetime import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr, Field, field_validator


class SpecialtyOut(BaseModel):
    id: int
    name: str
    slug: str
    description: Optional[str] = None

    class Config:
        from_attributes = True


class DoctorProfileBrief(BaseModel):
    id: int
    specialty_id: Optional[int] = None
    specialty_name: Optional[str] = None
    qualification: str
    license_number: str
    experience_years: int
    fees: float
    room_number: Optional[str] = None
    is_approved: bool

    class Config:
        from_attributes = True


class PatientProfileBrief(BaseModel):
    id: int
    patient_ref: str
    age: int
    gender: str
    preferred_language: str
    blood_group: Optional[str] = None
    contact_phone: Optional[str] = None

    class Config:
        from_attributes = True


class UserOut(BaseModel):
    id: int
    email: str
    full_name: str
    role: str
    is_active: bool
    must_change_password: bool
    created_at: datetime
    patient_profile: Optional[PatientProfileBrief] = None
    doctor_profile: Optional[DoctorProfileBrief] = None

    class Config:
        from_attributes = True


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1, max_length=128)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class PatientRegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    full_name: str = Field(..., min_length=2, max_length=150)
    age: int = Field(..., ge=0, le=125)
    gender: str = Field(...)
    preferred_language: str = Field(default="en")
    contact_phone: Optional[str] = Field(default=None, max_length=30)
    blood_group: Optional[str] = Field(default=None, max_length=10)
    address: Optional[str] = Field(default=None, max_length=500)
    emergency_contact_name: Optional[str] = Field(default=None, max_length=150)
    emergency_contact_phone: Optional[str] = Field(default=None, max_length=30)

    @field_validator("preferred_language")
    @classmethod
    def check_lang(cls, v: str) -> str:
        return v if v in ("en", "hi") else "en"


class DoctorRegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    full_name: str = Field(..., min_length=2, max_length=150)
    specialty_id: int
    qualification: str = Field(..., min_length=2, max_length=150)
    license_number: str = Field(..., min_length=3, max_length=60)
    experience_years: int = Field(default=0, ge=0, le=70)
    fees: float = Field(default=500.0, ge=0.0, le=50000.0)
    room_number: Optional[str] = Field(default=None, max_length=30)
    bio: Optional[str] = Field(default=None, max_length=1000)


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(..., min_length=1)
    new_password: str = Field(..., min_length=8, max_length=128)
