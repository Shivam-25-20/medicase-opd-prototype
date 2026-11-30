"""Hospital departments, doctors, and intake template schemas."""

from datetime import datetime
from typing import Any

from pydantic import Field

from app.schemas.common import ORMBaseSchema


class DoctorSummaryOut(ORMBaseSchema):
    """Public-safe summary of an OPD doctor profile."""

    id: int
    department_id: int
    full_name: str
    qualification: str
    consultation_room: str | None
    slot_duration_minutes: int
    is_available: bool


class DepartmentOut(ORMBaseSchema):
    """General-hospital outpatient department details."""

    id: int
    code: str
    name: str
    name_hi: str
    description: str | None
    room_number: str | None
    is_active: bool


class IntakeTemplateVersionOut(ORMBaseSchema):
    """Published department intake template version."""

    id: int
    version_number: int
    template_schema: dict[str, Any] = Field(
        validation_alias="schema_json",
        serialization_alias="schema_json",
    )
    is_published: bool
    created_at: datetime


class IntakeTemplateOut(ORMBaseSchema):
    """Department intake template with its latest published schema."""

    id: int
    department_id: int
    code: str
    name: str
    name_hi: str
    is_active: bool
    latest_version: IntakeTemplateVersionOut | None = None
