"""Payments module domain exceptions."""
from __future__ import annotations

from app.core.exceptions import BizFlowError


class PaymentInitializationError(BizFlowError):
    def __init__(self, message: str = "Payment initialization failed", details: dict | None = None) -> None:
        super().__init__(message=message, details=details)


class PaymentVerificationError(BizFlowError):
    def __init__(self, message: str = "Payment verification failed", details: dict | None = None) -> None:
        super().__init__(message=message, details=details)


class PaymentProviderUnavailable(BizFlowError):
    def __init__(self, message: str = "Payment provider unavailable", details: dict | None = None) -> None:
        super().__init__(message=message, details=details)


class PaymentMethodUnavailable(BizFlowError):
    def __init__(self, message: str = "Payment method unavailable", details: dict | None = None) -> None:
        super().__init__(message=message, details=details)


class InvalidWebhookSignature(BizFlowError):
    def __init__(self, message: str = "Invalid webhook signature", details: dict | None = None) -> None:
        super().__init__(message=message, details=details)


class PaymentAmountMismatch(BizFlowError):
    def __init__(self, message: str = "Payment amount mismatch", details: dict | None = None) -> None:
        super().__init__(message=message, details=details)


class PaymentAlreadyProcessed(BizFlowError):
    def __init__(self, message: str = "Payment already processed", details: dict | None = None) -> None:
        super().__init__(message=message, details=details)

