"""Health check, integration status, and system metadata schemas."""

from typing import Literal

from pydantic import BaseModel


class HealthStatusData(BaseModel):
    """Service health and operational mode status."""

    status: Literal["healthy", "degraded"]
    app_name: str
    environment: str
    database_connected: bool
    ai_mode: Literal["gemini_configured", "deterministic_demo_fallback"]
    academic_disclaimer: str


class IntegrationItem(BaseModel):
    """Explicit connection status for an external healthcare system."""

    key: str
    name: str
    status: Literal["Not Connected", "Not Implemented", "Not Completed"]
    label: str
    notes: str


class IntegrationStatusResponse(BaseModel):
    """Summary of external hospital/ABDM integration placeholders."""

    disclaimer: str
    items: list[IntegrationItem]
