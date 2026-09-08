"""Application-wide exception hierarchy.

All custom exceptions map to appropriate HTTP status codes.
Never expose raw SQLAlchemy/PostgreSQL exceptions to clients.
"""
from typing import Any

from fastapi import HTTPException, status


class BizFlowError(Exception):
    """Base exception for all BizFlow application errors.

    Attributes:
        message: Human-readable error message.
        details: Additional error context.
    """

    def __init__(
        self,
        message: str = "An unexpected error occurred",
        details: dict[str, Any] | None = None,
    ) -> None:
        self.message = message
        self.details = details or {}
        super().__init__(self.message)


class ResourceNotFoundError(BizFlowError):
    """Raised when a requested resource does not exist."""

    def __init__(
        self,
        resource_type: str = "Resource",
        resource_id: str | None = None,
        details: dict[str, Any] | None = None,
    ) -> None:
        msg = f"{resource_type} not found"
        if resource_id:
            msg = f"{resource_type} with id '{resource_id}' not found"
        super().__init__(message=msg, details=details)


class UnauthorizedError(BizFlowError):
    """Raised when authentication is required but missing or invalid."""

    def __init__(
        self,
        message: str = "Authentication required",
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message=message, details=details)


class ForbiddenError(BizFlowError):
    """Raised when the authenticated user lacks permission."""

    def __init__(
        self,
        message: str = "Insufficient permissions",
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message=message, details=details)


class ConflictError(BizFlowError):
    """Raised when a resource conflict occurs (e.g., duplicate unique key)."""

    def __init__(
        self,
        message: str = "Resource conflict",
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message=message, details=details)


class ValidationError(BizFlowError):
    """Raised when business validation fails."""

    def __init__(
        self,
        message: str = "Validation failed",
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message=message, details=details)


class InsufficientInventoryError(BizFlowError):
    """Raised when inventory is insufficient for an operation."""

    def __init__(
        self,
        message: str = "Insufficient inventory",
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message=message, details=details)


class PaymentProcessingError(BizFlowError):
    """Raised when a payment operation fails."""

    def __init__(
        self,
        message: str = "Payment processing failed",
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message=message, details=details)


class RateLimitError(BizFlowError):
    """Raised when rate limit is exceeded."""

    def __init__(
        self,
        message: str = "Rate limit exceeded",
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message=message, details=details)


class TenantIsolationError(BizFlowError):
    """Raised when a tenant boundary is violated."""

    def __init__(
        self,
        message: str = "Tenant isolation violation",
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message=message, details=details)


class IdempotencyError(BizFlowError):
    """Raised when an idempotency check fails."""

    def __init__(
        self,
        message: str = "Idempotency check failed",
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message=message, details=details)


class ExternalServiceError(BizFlowError):
    """Raised when an external service call fails."""

    def __init__(
        self,
        message: str = "External service error",
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message=message, details=details)


# Starlette/FastAPI versions differ on the symbolic name for HTTP 422.
HTTP_422_UNPROCESSABLE = 422


# Mapping of application exceptions to HTTP status codes
ERROR_STATUS_MAP: dict[type[BizFlowError], int] = {
    ResourceNotFoundError: status.HTTP_404_NOT_FOUND,
    UnauthorizedError: status.HTTP_401_UNAUTHORIZED,
    ForbiddenError: status.HTTP_403_FORBIDDEN,
    ConflictError: status.HTTP_409_CONFLICT,
    ValidationError: HTTP_422_UNPROCESSABLE,
    InsufficientInventoryError: HTTP_422_UNPROCESSABLE,
    PaymentProcessingError: HTTP_422_UNPROCESSABLE,
    RateLimitError: status.HTTP_429_TOO_MANY_REQUESTS,
    TenantIsolationError: status.HTTP_403_FORBIDDEN,
    IdempotencyError: status.HTTP_409_CONFLICT,
    ExternalServiceError: status.HTTP_502_BAD_GATEWAY,
}


def bizflow_error_to_http(error: BizFlowError) -> HTTPException:
    """Convert a BizFlowError to an HTTPException.

    Args:
        error: The application error to convert.

    Returns:
        An HTTPException with the appropriate status code.
    """
    status_code = ERROR_STATUS_MAP.get(type(error), status.HTTP_500_INTERNAL_SERVER_ERROR)
    return HTTPException(
        status_code=status_code,
        detail={
            "error": error.__class__.__name__,
            "message": error.message,
            "details": error.details,
        },
    )
