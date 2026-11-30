"""Schemas for receptionist-controlled patient registration and duplicate detection."""

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field, model_validator

from app.schemas.common import ORMBaseSchema


SexType = Literal["male", "female", "other", "unspecified"]
LanguageCode = Literal["en", "hi"]


class DuplicateCheckRequest(BaseModel):
    """Demographic fields evaluated prior to creating a new synthetic patient."""

    uhid: str | None = Field(default=None, max_length=32)
    full_name: str = Field(..., min_length=2, max_length=150)
    date_of_birth: date | None = None
    age_years: int | None = Field(default=None, ge=0, le=125)
    sex: SexType = "unspecified"
    phone: str | None = Field(default=None, max_length=20)
    emergency_contact_phone: str | None = Field(default=None, max_length=20)


class PatientOut(ORMBaseSchema):
    """Patient demographics returned to authorized hospital staff."""

    id: int
    uhid: str
    full_name: str
    date_of_birth: date | None
    age_years: int | None
    sex: str
    phone: str | None
    address: str | None
    preferred_language: str
    emergency_contact_name: str | None
    emergency_contact_phone: str | None
    is_synthetic: bool
    created_at: datetime


class DuplicateCandidateOut(BaseModel):
    """Potential duplicate patient match with explicit match classification."""

    patient: PatientOut
    match_level: Literal["exact_uhid", "strong_match", "possible_match"]
    matched_fields: list[str]
    requires_manual_review: bool = True


class DuplicateCheckResult(BaseModel):
    """Summary of potential duplicates before registration (records are never auto-merged)."""

    has_exact_uhid: bool
    has_strong_matches: bool
    has_possible_matches: bool
    candidates: list[DuplicateCandidateOut]
    guidance: str


class PatientCreateRequest(BaseModel):
    """Receptionist request to register a new synthetic OPD patient."""

    uhid: str | None = Field(default=None, max_length=32)
    full_name: str = Field(..., min_length=2, max_length=150)
    date_of_birth: date | None = None
    age_years: int | None = Field(default=None, ge=0, le=125)
    sex: SexType = "unspecified"
    phone: str | None = Field(default=None, max_length=20)
    address: str | None = Field(default=None, max_length=500)
    preferred_language: LanguageCode = "en"
    emergency_contact_name: str | None = Field(default=None, max_length=150)
    emergency_contact_phone: str | None = Field(default=None, max_length=20)
    confirm_new_after_duplicate_review: bool = False
    duplicate_review_notes: str | None = Field(default=None, max_length=300)

    @model_validator(mode="after")
    def require_dob_or_age(self) -> "PatientCreateRequest":
        if self.date_of_birth is None and self.age_years is None:
            raise ValueError("Provide either date_of_birth or age_years.")
        return self


class PatientUpdateRequest(BaseModel):
    """Receptionist request to update editable demographic fields."""

    full_name: str | None = Field(default=None, min_length=2, max_length=150)
    date_of_birth: date | None = None
    age_years: int | None = Field(default=None, ge=0, le=125)
    sex: SexType | None = None
    phone: str | None = Field(default=None, max_length=20)
    address: str | None = Field(default=None, max_length=500)
    preferred_language: LanguageCode | None = None
    emergency_contact_name: str | None = Field(default=None, max_length=150)
    emergency_contact_phone: str | None = Field(default=None, max_length=20)
