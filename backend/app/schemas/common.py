"""Shared API response envelopes and common schema primitives."""

from datetime import datetime
from typing import Generic, TypeVar

from pydantic import BaseModel, ConfigDict


T = TypeVar("T")


class ORMBaseSchema(BaseModel):
    """Base schema configured for SQLAlchemy ORM serialization."""

    model_config = ConfigDict(from_attributes=True)


class MetaInfo(BaseModel):
    """Consistent metadata block returned with API responses."""

    timestamp: datetime
    academic_prototype: bool = True


class ApiResponse(BaseModel, Generic[T]):
    """Consistent success response wrapper."""

    success: bool = True
    message: str = "OK"
    data: T
    meta: MetaInfo


class ErrorDetail(BaseModel):
    """Structured error response body."""

    code: str
    message: str


class ApiErrorResponse(BaseModel):
    """Consistent error envelope avoiding sensitive internal trace leaks."""

    success: bool = False
    error: ErrorDetail
