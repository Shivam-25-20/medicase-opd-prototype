"""Schemas for public waiting-room queue display, analytics dashboard, and template management."""

from datetime import date, datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class PublicQueueEntryOut(BaseModel):
    """Minimal public-safe waiting-room entry (strictly excludes patient PII and internal IDs)."""

    department_code: str
    department_name: str
    department_name_hi: str
    token_display: str
    doctor_name: str | None = None
    room_number: str | None = None
    display_status: Literal["Waiting", "Called"]


class PublicQueueDisplayOut(BaseModel):
    """Public waiting-room board payload with refresh interval and timestamp."""

    refresh_seconds: int
    last_updated_at: datetime
    disclaimer: str = "Academic Prototype Waiting-Room Display — Patient details omitted for privacy."
    entries: list[PublicQueueEntryOut]


class DepartmentCountItem(BaseModel):
    """Encounter count grouped by general-hospital department."""

    department_code: str
    department_name: str
    department_name_hi: str
    count: int


class DailyEncounterCount(BaseModel):
    """Daily encounter volume point."""

    service_date: date
    count: int


class AnalyticsOverviewOut(BaseModel):
    """Actual database-derived administrative analytics (Section 26)."""

    data_notice: str = "Computed from database records (includes clearly labelled synthetic seed data)."
    sample_size_encounters: int
    total_synthetic_patients: int
    total_encounters: int
    appointments_count: int
    walk_in_encounters_count: int
    completed_interviews_count: int
    in_progress_interviews_count: int
    pending_doctor_reviews_count: int
    uploaded_documents_count: int
    ocr_status_breakdown: dict[str, int]
    active_warning_events_count: int
    department_distribution: list[DepartmentCountItem]
    language_usage: dict[str, int]
    average_interview_completion_minutes: float | None
    interview_completion_sample_size: int
    encounters_by_day: list[DailyEncounterCount]
    summary_review_status: dict[str, int]
    summary_generation_mode: dict[str, int]


class IntakeTemplateVersionCreate(BaseModel):
    """Admin request to publish a new version of a department intake template."""

    model_config = ConfigDict(populate_by_name=True)

    template_schema: dict[str, Any] = Field(
        ..., alias="schema_json", description="Structured bilingual template JSON"
    )
    is_published: bool = True
