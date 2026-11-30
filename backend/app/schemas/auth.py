"""Schemas for authentication, RBAC staff management, kiosk devices, and audit logs."""

from datetime import datetime, time
from typing import Any, Literal

from pydantic import BaseModel, EmailStr, Field, field_validator

from app.schemas.common import ORMBaseSchema


StaffRoleName = Literal["receptionist", "triage_nurse", "doctor", "admin"]


class LoginRequest(BaseModel):
    """Staff login credentials."""

    identifier: str = Field(..., min_length=2, max_length=255, description="Username or email")
    password: str = Field(..., min_length=6, max_length=128)


class DoctorProfileSummary(ORMBaseSchema):
    """Doctor profile summary embedded for doctor users."""

    id: int
    department_id: int
    registration_number: str | None
    qualification: str
    consultation_room: str | None
    slot_duration_minutes: int
    is_available: bool


class AuthUserOut(ORMBaseSchema):
    """Authenticated user profile returned without password or PIN hashes."""

    id: int
    username: str
    email: str
    full_name: str
    role: str
    is_active: bool
    last_login_at: datetime | None
    doctor_profile: DoctorProfileSummary | None = None


class LoginResponseData(BaseModel):
    """Response payload after successful login or session refresh."""

    access_token: str
    token_type: Literal["bearer"] = "bearer"
    csrf_token: str
    expires_in_seconds: int
    user: AuthUserOut


class AdminUserCreate(BaseModel):
    """Admin request to provision a new hospital staff account."""

    username: str = Field(..., min_length=3, max_length=64, pattern=r"^[a-zA-Z0-9._-]+$")
    email: EmailStr
    full_name: str = Field(..., min_length=2, max_length=150)
    password: str = Field(..., min_length=8, max_length=128)
    staff_pin: str | None = Field(default=None, min_length=4, max_length=12, pattern=r"^\d+$")
    role: StaffRoleName


class AdminUserUpdate(BaseModel):
    """Admin request to update staff status, role, or PIN."""

    full_name: str | None = Field(default=None, min_length=2, max_length=150)
    role: StaffRoleName | None = None
    is_active: bool | None = None
    staff_pin: str | None = Field(default=None, min_length=4, max_length=12, pattern=r"^\d+$")


class AdminDoctorCreate(BaseModel):
    """Admin request to attach or create a doctor profile."""

    user_id: int
    department_id: int
    registration_number: str | None = Field(default=None, max_length=64)
    qualification: str = Field(..., min_length=2, max_length=150)
    consultation_room: str | None = Field(default=None, max_length=32)
    slot_duration_minutes: int = Field(default=15, ge=5, le=60)
    is_available: bool = True


class ScheduleSlotIn(BaseModel):
    """Weekly consultation window for a doctor."""

    day_of_week: int = Field(..., ge=0, le=6)
    start_time: time
    end_time: time
    is_active: bool = True

    @field_validator("end_time")
    @classmethod
    def check_end_after_start(cls, value: time, info: Any) -> time:
        start = info.data.get("start_time")
        if start is not None and value <= start:
            raise ValueError("end_time must be after start_time")
        return value


class ScheduleSlotOut(ORMBaseSchema):
    """Persisted weekly consultation slot."""

    id: int
    doctor_id: int
    day_of_week: int
    start_time: time
    end_time: time
    is_active: bool


class DepartmentCreate(BaseModel):
    """Admin request to create a general-hospital OPD department."""

    code: str = Field(..., min_length=2, max_length=32, pattern=r"^[A-Z0-9_]+$")
    name: str = Field(..., min_length=2, max_length=120)
    name_hi: str = Field(..., min_length=2, max_length=120)
    description: str | None = None
    room_number: str | None = Field(default=None, max_length=32)


class DepartmentUpdate(BaseModel):
    """Admin request to update department metadata."""

    name: str | None = Field(default=None, min_length=2, max_length=120)
    name_hi: str | None = Field(default=None, min_length=2, max_length=120)
    description: str | None = None
    room_number: str | None = Field(default=None, max_length=32)
    is_active: bool | None = None


class KioskDeviceCreate(BaseModel):
    """Admin request to register a new OPD kiosk terminal."""

    device_code: str = Field(..., min_length=3, max_length=64, pattern=r"^[A-Z0-9_-]+$")
    name: str = Field(..., min_length=2, max_length=120)
    location: str = Field(..., min_length=2, max_length=120)
    department_id: int | None = None


class KioskDeviceOut(ORMBaseSchema):
    """Registered kiosk terminal metadata (token hash never exposed)."""

    id: int
    device_code: str
    name: str
    location: str
    department_id: int | None
    is_active: bool
    revoked_at: datetime | None
    last_seen_at: datetime | None
    created_at: datetime


class KioskDeviceSecretOut(BaseModel):
    """One-time response containing newly issued or rotated kiosk device token."""

    device: KioskDeviceOut
    device_token: str
    warning: str = "Store this kiosk device token securely now; it cannot be retrieved again."


class AuditEventOut(ORMBaseSchema):
    """Read-only audit log entry for administrative review."""

    id: int
    event_type: str
    actor_user_id: int | None
    actor_role: str | None
    target_type: str | None
    target_id: str | None
    encounter_id: int | None
    ip_address: str | None
    outcome: str
    details_json: dict[str, Any] | None
    created_at: datetime
