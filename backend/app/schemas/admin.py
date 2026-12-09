from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, EmailStr, Field


class ReceptionistCreateRequest(BaseModel):
    email: EmailStr
    full_name: str = Field(..., min_length=2, max_length=150)
    password: str = Field(..., min_length=8, max_length=128)
    must_change_password: bool = Field(default=True)


class AdminMetricsOut(BaseModel):
    total_patients: int
    approved_doctors: int
    pending_doctors: int
    reception_staff: int
    total_appointments: int
    summaries_ready: int
    prescriptions_issued: int


class AdminDoctorRow(BaseModel):
    doctor_profile_id: int
    user_id: int
    email: str
    full_name: str
    specialty_name: Optional[str] = None
    qualification: str
    license_number: str
    experience_years: int
    fees: float
    room_number: Optional[str] = None
    is_approved: bool
    is_active: bool
    approved_at: Optional[datetime] = None
    created_at: datetime


class AdminUserRow(BaseModel):
    id: int
    email: str
    full_name: str
    role: str
    is_active: bool
    must_change_password: bool
    created_at: datetime


class AuditLogRow(BaseModel):
    id: int
    user_id: Optional[int] = None
    actor: str
    event_type: str
    description: str
    ip_address: Optional[str] = None
    timestamp: datetime

    class Config:
        from_attributes = True


class AdminOverviewResponse(BaseModel):
    metrics: AdminMetricsOut
    pending_doctors: List[AdminDoctorRow]
    all_doctors: List[AdminDoctorRow]
    receptionists: List[AdminUserRow]
    patients: List[AdminUserRow]
    recent_audit_logs: List[AuditLogRow]
