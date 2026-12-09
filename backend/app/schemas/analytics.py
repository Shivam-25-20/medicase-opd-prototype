from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field


class TimeSeriesPoint(BaseModel):
    date: str
    count: int


class CategoryCount(BaseModel):
    name: str
    count: int
    percentage: float = 0.0


class DashboardMetrics(BaseModel):
    total_patients: int
    total_encounters: int
    completed_interviews: int
    in_progress_interviews: int
    completion_rate_percentage: float
    average_completion_time_minutes: float
    total_documents_uploaded: int
    encounters_with_warning_flags: int
    summaries_awaiting_review: int
    summaries_reviewed: int
    total_appointments: int = 0
    total_prescriptions_issued: int = 0
    total_prescriptions_draft: int = 0


class AnalyticsResponse(BaseModel):
    metrics: DashboardMetrics
    encounters_by_day: List[TimeSeriesPoint]
    language_distribution: List[CategoryCount]
    document_types_distribution: List[CategoryCount]
    summary_status_distribution: List[CategoryCount]
    red_flag_symptoms_distribution: List[CategoryCount]
    booking_channel_distribution: List[CategoryCount] = Field(default_factory=list)
    intake_channel_distribution: List[CategoryCount] = Field(default_factory=list)
    prescription_status_distribution: List[CategoryCount] = Field(default_factory=list)
    educational_disclaimer: str = (
        "Educational demonstration only. Synthetic data counts. "
        "Does not represent real clinical workload or hospital throughput."
    )

