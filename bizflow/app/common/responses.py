"""Standard API response structures.

All API responses should use these structures for consistency.
"""
from typing import Any, Generic, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")


class APIResponse(BaseModel, Generic[T]):
    """Standard API success response wrapper.

    Attributes:
        success: Always True for successful responses.
        data: The response payload.
        message: Optional human-readable message.
    """

    success: bool = True
    data: T
    message: str | None = None


class ErrorDetail(BaseModel):
    """Detailed error information for validation errors."""

    field: str | None = None
    message: str
    code: str | None = None


class ErrorResponse(BaseModel):
    """Standard API error response.

    Attributes:
        success: Always False for error responses.
        error: Error type/class name.
        message: Human-readable error message.
        details: Additional error context or validation details.
    """

    success: bool = False
    error: str
    message: str
    details: list[ErrorDetail] | dict[str, Any] | None = None


class HealthCheckResponse(BaseModel):
    """Health check response structure."""

    status: str = Field(..., description="Overall health status")
    version: str = Field(..., description="Application version")
    timestamp: str = Field(..., description="ISO 8601 timestamp")
    checks: dict[str, Any] = Field(
        default_factory=dict,
        description="Individual health check results",
    )