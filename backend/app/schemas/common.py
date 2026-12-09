from typing import Generic, TypeVar, Optional, List, Any
from pydantic import BaseModel, Field

T = TypeVar("T")


class APIResponse(BaseModel, Generic[T]):
    success: bool = True
    message: str = "Operation completed successfully"
    data: Optional[T] = None
    errors: Optional[List[str]] = None


class PaginatedResponse(BaseModel, Generic[T]):
    items: List[T]
    total: int
    page: int
    page_size: int
    total_pages: int


class HealthStatus(BaseModel):
    status: str = "healthy"
    version: str = "2.0.0"
    environment: str
    database: str
    database_engine: str = "SQLite (FK Enforced)"
    gemini_service_configured: bool
    gemini_model: str
    timestamp: str

