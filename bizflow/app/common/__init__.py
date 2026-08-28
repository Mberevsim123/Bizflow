"""Common utilities and shared types.

Contains enumerations, pagination, response structures, types, and utilities
used across multiple modules.
"""
from app.common.enums import (
    AccountStatus,
    AuditAction,
    InventoryMovementType,
    OrderStatus,
    OrganizationStatus,
    PaymentStatus,
    ProductStatus,
    PurchaseOrderStatus,
    SortDirection,
    SubscriptionPlan,
    SubscriptionStatus,
)
from app.common.pagination import (
    DEFAULT_PAGE_SIZE,
    MAX_PAGE_SIZE,
    PaginatedResponse,
    PaginationParams,
)
from app.common.responses import APIResponse, ErrorDetail, ErrorResponse, HealthCheckResponse
from app.common.types import Email, JSONValue, Money, PhoneNumber, PrimaryKey, Slug
from app.common.utils import (
    deep_update,
    generate_uuid,
    mask_sensitive,
    money_to_decimal,
    normalize_email,
    sanitize_string,
    to_camel_case,
    to_snake_case,
    utc_now,
)

__all__ = [
    "AccountStatus",
    "APIResponse",
    "AuditAction",
    "DEFAULT_PAGE_SIZE",
    "Email",
    "ErrorDetail",
    "ErrorResponse",
    "HealthCheckResponse",
    "InventoryMovementType",
    "JSONValue",
    "MAX_PAGE_SIZE",
    "Money",
    "OrderStatus",
    "OrganizationStatus",
    "PaginatedResponse",
    "PaginationParams",
    "PaymentStatus",
    "PhoneNumber",
    "PrimaryKey",
    "ProductStatus",
    "PurchaseOrderStatus",
    "Slug",
    "SortDirection",
    "SubscriptionPlan",
    "SubscriptionStatus",
    "deep_update",
    "generate_uuid",
    "mask_sensitive",
    "money_to_decimal",
    "normalize_email",
    "sanitize_string",
    "to_camel_case",
    "to_snake_case",
    "utc_now",
]