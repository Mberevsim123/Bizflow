"""Billing module enumerations."""
from enum import Enum


class SubscriptionStatus(str, Enum):
    """Subscription lifecycle states."""

    ACTIVE = "active"
    TRIALING = "trialing"
    PAST_DUE = "past_due"
    CANCELLED = "cancelled"
    UNPAID = "unpaid"
    PAUSED = "paused"
    EXPIRED = "expired"
    PENDING = "pending"


class BillingPeriod(str, Enum):
    """Billing period types."""

    MONTHLY = "monthly"
    QUARTERLY = "quarterly"
    ANNUAL = "annual"
    CUSTOM = "custom"


class InvoiceStatus(str, Enum):
    """Invoice lifecycle states."""

    DRAFT = "draft"
    SENT = "sent"
    PAID = "paid"
    PARTIALLY_PAID = "partially_paid"
    OVERDUE = "overdue"
    CANCELLED = "cancelled"
    REFUNDED = "refunded"


class PaymentStatus(str, Enum):
    """Payment transaction states."""

    PENDING = "pending"
    COMPLETED = "completed"
    FAILED = "failed"
    REFUNDED = "refunded"
    CANCELLED = "cancelled"


class PaymentMethod(str, Enum):
    """Payment method types."""

    CREDIT_CARD = "credit_card"
    DEBIT_CARD = "debit_card"
    BANK_TRANSFER = "bank_transfer"
    PAYPAL = "paypal"
    STRIPE = "stripe"
    CRYPTO = "crypto"
    OTHER = "other"


class UsageUnit(str, Enum):
    """Usage measurement units."""

    REQUESTS = "requests"
    API_CALLS = "api_calls"
    STORAGE_MB = "storage_mb"
    USERS = "users"
    TRANSACTIONS = "transactions"
    MINUTES = "minutes"
    HOURS = "hours"
    GB = "gb"
    ITEMS = "items"
    CUSTOM = "custom"