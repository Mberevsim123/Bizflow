"""Analytics module Pydantic schemas for request/response validation."""
from __future__ import annotations

from datetime import datetime
from typing import Any, Optional
from uuid import UUID

from pydantic import AliasChoices, BaseModel, Field, field_validator, model_validator

from app.modules.analytics.enums import (
    ReportFormat,
    ReportFrequency,
    WidgetType,
    ReportStatus,
    AnalyticsPeriod,
)

_METADATA_FIELD = Field(
    default=None,
    alias="metadata",
    validation_alias=AliasChoices("metadata", "metadata_"),
    serialization_alias="metadata",
    description="Additional metadata",
)
_REPORT_TYPES = {"sales", "inventory", "customer", "financial"}


def _strip_required(value: str) -> str:
    value = value.strip()
    if not value:
        raise ValueError("Value cannot be blank")
    return value


def _strip_optional(value: Optional[str]) -> Optional[str]:
    if value is None:
        return None
    value = value.strip()
    return value or None


def _require_tz_aware(value: Optional[datetime]) -> Optional[datetime]:
    if value is not None and value.tzinfo is None:
        raise ValueError("Datetime must include timezone information")
    return value


def _validate_position(value: Optional[dict[str, int]]) -> Optional[dict[str, int]]:
    if value is None:
        return None
    for key in ("x", "y"):
        if key not in value:
            raise ValueError(f"Position requires '{key}'")
        if value[key] < 0:
            raise ValueError("Position values must be non-negative")
    return {"x": value["x"], "y": value["y"]}


def _validate_size(value: Optional[dict[str, int]]) -> Optional[dict[str, int]]:
    if value is None:
        return None
    for key in ("width", "height"):
        if key not in value:
            raise ValueError(f"Size requires '{key}'")
        if value[key] <= 0:
            raise ValueError("Size values must be positive")
    return {"width": value["width"], "height": value["height"]}


def _validate_recipients(value: list[str]) -> list[str]:
    normalized: list[str] = []
    seen: set[str] = set()
    for item in value:
        email = item.strip().lower()
        if "@" not in email or email.startswith("@") or email.endswith("@"):
            raise ValueError("Recipients must contain valid email addresses")
        if email not in seen:
            seen.add(email)
            normalized.append(email)
    if not normalized:
        raise ValueError("At least one recipient is required")
    return normalized


# ===== Analytics Data Schemas =====

class SalesAnalyticsResponse(BaseModel):
    """Sales analytics response schema."""

    total_orders: int = Field(..., description="Total number of orders")
    total_revenue: float = Field(..., description="Total revenue")
    average_order_value: float = Field(..., description="Average order value")
    orders_by_status: list[dict[str, Any]] = Field(default_factory=list, description="Orders by status")
    top_products: list[dict[str, Any]] = Field(default_factory=list, description="Top products")
    top_customers: list[dict[str, Any]] = Field(default_factory=list, description="Top customers")
    period_start: str = Field(..., description="Period start date")
    period_end: str = Field(..., description="Period end date")

    model_config = {"from_attributes": True}


class InventoryAnalyticsResponse(BaseModel):
    """Inventory analytics response schema."""

    total_products: int = Field(..., description="Total products in inventory")
    total_stock_value: float = Field(..., description="Total stock value")
    low_stock_items: int = Field(..., description="Number of low stock items")
    out_of_stock_items: int = Field(..., description="Number of out of stock items")
    overstocked_items: int = Field(..., description="Number of overstocked items")
    stock_turnover_rate: float = Field(..., description="Stock turnover rate")
    days_of_inventory: float = Field(..., description="Days of inventory")
    top_moving_products: list[dict[str, Any]] = Field(default_factory=list, description="Top moving products")
    slow_moving_products: list[dict[str, Any]] = Field(default_factory=list, description="Slow moving products")
    period_start: str = Field(..., description="Period start date")
    period_end: str = Field(..., description="Period end date")

    model_config = {"from_attributes": True}


class CustomerAnalyticsResponse(BaseModel):
    """Customer analytics response schema."""

    total_customers: int = Field(..., description="Total customers")
    new_customers: int = Field(..., description="New customers")
    active_customers: int = Field(..., description="Active customers")
    churned_customers: int = Field(..., description="Churned customers")
    customer_lifetime_value: float = Field(..., description="Customer lifetime value")
    average_order_value: float = Field(..., description="Average order value")
    customer_segments: list[dict[str, Any]] = Field(default_factory=list, description="Customer segments")
    top_customers: list[dict[str, Any]] = Field(default_factory=list, description="Top customers")
    period_start: str = Field(..., description="Period start date")
    period_end: str = Field(..., description="Period end date")

    model_config = {"from_attributes": True}


class FinancialAnalyticsResponse(BaseModel):
    """Financial analytics response schema."""

    total_revenue: float = Field(..., description="Total revenue")
    total_expenses: float = Field(..., description="Total expenses")
    net_profit: float = Field(..., description="Net profit")
    profit_margin: float = Field(..., description="Profit margin percentage")
    accounts_receivable: float = Field(..., description="Accounts receivable")
    accounts_payable: float = Field(..., description="Accounts payable")
    revenue_by_month: list[dict[str, Any]] = Field(default_factory=list, description="Revenue by month")
    expense_by_category: list[dict[str, Any]] = Field(default_factory=list, description="Expenses by category")
    period_start: str = Field(..., description="Period start date")
    period_end: str = Field(..., description="Period end date")

    model_config = {"from_attributes": True}


class OperationalAnalyticsResponse(BaseModel):
    """Operational analytics response schema."""

    total_users: int = Field(..., description="Total users")
    active_users: int = Field(..., description="Active users")
    total_organizations: int = Field(..., description="Total organizations")
    total_transactions: int = Field(..., description="Total transactions")
    uptime: float = Field(..., description="System uptime percentage")
    period_start: str = Field(..., description="Period start date")
    period_end: str = Field(..., description="Period end date")

    model_config = {"from_attributes": True}


# ===== KPI and Trend Schemas =====

class KPIResponse(BaseModel):
    """KPI response schema."""

    name: str = Field(..., description="KPI name")
    value: str = Field(..., description="KPI value")
    change: float = Field(0.0, description="Change percentage")
    unit: str = Field(..., description="Unit of measurement")
    period: str = Field(..., description="Time period")
    trend: Optional[str] = Field(None, description="Trend direction (up, down, stable)")
    target: Optional[str] = Field(None, description="Target value")


class TrendResponse(BaseModel):
    """Trend response schema."""

    period: str = Field(..., description="Time period")
    value: float = Field(..., description="Value for the period")
    change: float = Field(0.0, description="Change percentage from previous period")


# ===== Dashboard Schemas =====

class DashboardCreateRequest(BaseModel):
    """Dashboard creation request schema."""

    name: str = Field(..., min_length=1, max_length=255, description="Dashboard name")
    description: Optional[str] = Field(None, max_length=1000, description="Dashboard description")
    layout: Optional[dict[str, Any]] = Field(None, description="Layout configuration")
    is_default: bool = Field(False, description="Whether this is the default dashboard")
    is_active: bool = Field(True, description="Whether the dashboard is active")
    metadata_: Optional[dict[str, Any]] = _METADATA_FIELD

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: str) -> str:
        return _strip_required(value)

    @field_validator("description")
    @classmethod
    def normalize_description(cls, value: Optional[str]) -> Optional[str]:
        return _strip_optional(value)


class DashboardUpdateRequest(BaseModel):
    """Dashboard update request schema."""

    name: Optional[str] = Field(None, min_length=1, max_length=255, description="Dashboard name")
    description: Optional[str] = Field(None, max_length=1000, description="Dashboard description")
    layout: Optional[dict[str, Any]] = Field(None, description="Layout configuration")
    is_default: Optional[bool] = Field(None, description="Whether this is the default dashboard")
    is_active: Optional[bool] = Field(None, description="Whether the dashboard is active")
    metadata_: Optional[dict[str, Any]] = _METADATA_FIELD

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: Optional[str]) -> Optional[str]:
        return _strip_optional(value)

    @field_validator("description")
    @classmethod
    def normalize_description(cls, value: Optional[str]) -> Optional[str]:
        return _strip_optional(value)


class WidgetCreateRequest(BaseModel):
    """Widget creation request schema."""

    type: WidgetType = Field(..., description="Widget type")
    title: str = Field(..., min_length=1, max_length=255, description="Widget title")
    config: dict[str, Any] = Field(..., description="Widget configuration")
    position: Optional[dict[str, int]] = Field(None, description="Widget position (x, y)")
    size: Optional[dict[str, int]] = Field(None, description="Widget size (width, height)")
    order: int = Field(0, ge=0, description="Display order")
    metadata_: Optional[dict[str, Any]] = _METADATA_FIELD

    @field_validator("title")
    @classmethod
    def normalize_title(cls, value: str) -> str:
        return _strip_required(value)

    @field_validator("position")
    @classmethod
    def validate_position(cls, value: Optional[dict[str, int]]) -> Optional[dict[str, int]]:
        return _validate_position(value)

    @field_validator("size")
    @classmethod
    def validate_size(cls, value: Optional[dict[str, int]]) -> Optional[dict[str, int]]:
        return _validate_size(value)


class WidgetUpdateRequest(BaseModel):
    """Widget update request schema."""

    title: Optional[str] = Field(None, min_length=1, max_length=255, description="Widget title")
    config: Optional[dict[str, Any]] = Field(None, description="Widget configuration")
    position: Optional[dict[str, int]] = Field(None, description="Widget position (x, y)")
    size: Optional[dict[str, int]] = Field(None, description="Widget size (width, height)")
    order: Optional[int] = Field(None, ge=0, description="Display order")
    metadata_: Optional[dict[str, Any]] = _METADATA_FIELD

    @field_validator("title")
    @classmethod
    def normalize_title(cls, value: Optional[str]) -> Optional[str]:
        return _strip_optional(value)

    @field_validator("position")
    @classmethod
    def validate_position(cls, value: Optional[dict[str, int]]) -> Optional[dict[str, int]]:
        return _validate_position(value)

    @field_validator("size")
    @classmethod
    def validate_size(cls, value: Optional[dict[str, int]]) -> Optional[dict[str, int]]:
        return _validate_size(value)


class DashboardResponse(BaseModel):
    """Dashboard response schema."""

    id: UUID
    organization_id: UUID
    name: str
    description: Optional[str]
    layout: dict[str, Any]
    is_default: bool
    is_active: bool
    metadata_: Optional[dict[str, Any]] = _METADATA_FIELD
    created_at: datetime
    updated_at: datetime

    # Nested fields
    widgets: list["WidgetResponse"] = Field(default_factory=list)

    model_config = {"from_attributes": True, "populate_by_name": True}


class WidgetResponse(BaseModel):
    """Widget response schema."""

    id: UUID
    dashboard_id: UUID
    type: WidgetType
    title: str
    config: dict[str, Any]
    position: dict[str, int]
    size: dict[str, int]
    order: int
    metadata_: Optional[dict[str, Any]] = _METADATA_FIELD
    created_at: datetime
    updated_at: datetime

    # Computed fields
    data: Optional[dict[str, Any]] = None

    model_config = {"from_attributes": True, "populate_by_name": True}


# ===== Report Schemas =====

class ReportCreateRequest(BaseModel):
    """Report creation request schema."""

    name: str = Field(..., min_length=1, max_length=255, description="Report name")
    type: str = Field(..., description="Report type (sales, inventory, customer, financial)")
    description: Optional[str] = Field(None, max_length=1000, description="Report description")
    config: dict[str, Any] = Field(..., description="Report configuration")
    expires_at: Optional[datetime] = Field(None, description="Expiration timestamp")
    metadata_: Optional[dict[str, Any]] = _METADATA_FIELD

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: str) -> str:
        return _strip_required(value)

    @field_validator("type")
    @classmethod
    def normalize_type(cls, value: str) -> str:
        return _strip_required(value).lower()

    @field_validator("description")
    @classmethod
    def normalize_description(cls, value: Optional[str]) -> Optional[str]:
        return _strip_optional(value)

    @field_validator("expires_at")
    @classmethod
    def validate_expires_at(cls, value: Optional[datetime]) -> Optional[datetime]:
        return _require_tz_aware(value)

    @field_validator("type")
    @classmethod
    def validate_report_type(cls, value: str) -> str:
        if value not in _REPORT_TYPES:
            raise ValueError(f"Report type must be one of: {', '.join(sorted(_REPORT_TYPES))}")
        return value


class ReportUpdateRequest(BaseModel):
    """Report update request schema."""

    name: Optional[str] = Field(None, min_length=1, max_length=255, description="Report name")
    description: Optional[str] = Field(None, max_length=1000, description="Report description")
    config: Optional[dict[str, Any]] = Field(None, description="Report configuration")
    expires_at: Optional[datetime] = Field(None, description="Expiration timestamp")
    metadata_: Optional[dict[str, Any]] = _METADATA_FIELD

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: Optional[str]) -> Optional[str]:
        return _strip_optional(value)

    @field_validator("description")
    @classmethod
    def normalize_description(cls, value: Optional[str]) -> Optional[str]:
        return _strip_optional(value)

    @field_validator("expires_at")
    @classmethod
    def validate_expires_at(cls, value: Optional[datetime]) -> Optional[datetime]:
        return _require_tz_aware(value)


class ReportResponse(BaseModel):
    """Report response schema."""

    id: UUID
    organization_id: UUID
    name: str
    description: Optional[str]
    type: str
    config: dict[str, Any]
    status: ReportStatus
    generated_at: Optional[datetime]
    expires_at: Optional[datetime]
    data: Optional[dict[str, Any]]
    metadata_: Optional[dict[str, Any]] = _METADATA_FIELD
    created_at: datetime
    updated_at: datetime

    # Nested fields
    schedules: list["ReportScheduleResponse"] = Field(default_factory=list)
    exports: list["ExportResponse"] = Field(default_factory=list)

    model_config = {"from_attributes": True, "populate_by_name": True}


# ===== Schedule Schemas =====

class ReportScheduleCreateRequest(BaseModel):
    """Report schedule creation request schema."""

    frequency: ReportFrequency = Field(..., description="Schedule frequency")
    day_of_week: Optional[int] = Field(None, ge=0, le=6, description="Day of week (0-6)")
    day_of_month: Optional[int] = Field(None, ge=1, le=31, description="Day of month (1-31)")
    time: Optional[str] = Field(None, pattern=r"^([0-1][0-9]|2[0-3]):[0-5][0-9]$", description="Time of day (HH:MM)")
    recipients: list[str] = Field(..., description="List of recipient emails")
    format: ReportFormat = Field(ReportFormat.PDF, description="Export format")
    is_active: bool = Field(True, description="Whether the schedule is active")
    metadata_: Optional[dict[str, Any]] = _METADATA_FIELD

    @field_validator("recipients")
    @classmethod
    def validate_recipients(cls, value: list[str]) -> list[str]:
        """Validate recipient emails."""
        return _validate_recipients(value)

    @model_validator(mode="after")
    def validate_frequency_requirements(self) -> "ReportScheduleCreateRequest":
        if self.frequency == ReportFrequency.WEEKLY and self.day_of_week is None:
            raise ValueError("day_of_week is required for weekly schedules")
        if self.frequency in {ReportFrequency.MONTHLY, ReportFrequency.QUARTERLY, ReportFrequency.YEARLY} and self.day_of_month is None:
            raise ValueError("day_of_month is required for monthly, quarterly, and yearly schedules")
        return self


class ReportScheduleUpdateRequest(BaseModel):
    """Report schedule update request schema."""

    frequency: Optional[ReportFrequency] = Field(None, description="Schedule frequency")
    day_of_week: Optional[int] = Field(None, ge=0, le=6, description="Day of week (0-6)")
    day_of_month: Optional[int] = Field(None, ge=1, le=31, description="Day of month (1-31)")
    time: Optional[str] = Field(None, pattern=r"^([0-1][0-9]|2[0-3]):[0-5][0-9]$", description="Time of day (HH:MM)")
    recipients: Optional[list[str]] = Field(None, description="List of recipient emails")
    format: Optional[ReportFormat] = Field(None, description="Export format")
    is_active: Optional[bool] = Field(None, description="Whether the schedule is active")
    metadata_: Optional[dict[str, Any]] = _METADATA_FIELD

    @field_validator("recipients")
    @classmethod
    def validate_recipients(cls, value: Optional[list[str]]) -> Optional[list[str]]:
        if value is None:
            return None
        return _validate_recipients(value)


class ReportScheduleResponse(BaseModel):
    """Report schedule response schema."""

    id: UUID
    report_id: UUID
    frequency: ReportFrequency
    day_of_week: Optional[int]
    day_of_month: Optional[int]
    time: Optional[str]
    recipients: list[str]
    format: ReportFormat
    is_active: bool
    last_run_at: Optional[datetime]
    next_run_at: Optional[datetime]
    metadata_: Optional[dict[str, Any]] = _METADATA_FIELD
    created_at: datetime
    updated_at: datetime

    # Nested fields
    report_name: Optional[str] = None

    model_config = {"from_attributes": True, "populate_by_name": True}


# ===== Export Schemas =====

class ExportRequest(BaseModel):
    """Export request schema."""

    format: ReportFormat = Field(ReportFormat.PDF, description="Export format")
    expires_at: Optional[datetime] = Field(None, description="Expiration timestamp")

    @field_validator("expires_at")
    @classmethod
    def validate_expires_at(cls, value: Optional[datetime]) -> Optional[datetime]:
        return _require_tz_aware(value)


class ExportResponse(BaseModel):
    """Export response schema."""

    id: UUID
    report_id: UUID
    format: ReportFormat
    file_key: str
    file_size: Optional[int]
    url: Optional[str]
    expires_at: Optional[datetime]
    downloaded_at: Optional[datetime]
    download_count: int
    metadata_: Optional[dict[str, Any]] = _METADATA_FIELD
    created_at: datetime

    model_config = {"from_attributes": True, "populate_by_name": True}


# ===== Filter Schemas =====

class AnalyticsFilterRequest(BaseModel):
    """Analytics filter request schema."""

    organization_id: UUID = Field(..., description="Organization ID")
    period: AnalyticsPeriod = Field(AnalyticsPeriod.THIS_MONTH, description="Time period")
    start_date: Optional[datetime] = Field(None, description="Start date")
    end_date: Optional[datetime] = Field(None, description="End date")
    dimensions: Optional[list[str]] = Field(None, description="Dimensions to group by")
    metrics: Optional[list[str]] = Field(None, description="Metrics to include")
    filters: Optional[dict[str, Any]] = Field(None, description="Additional filters")
    limit: int = Field(100, ge=1, le=1000, description="Maximum results")

    @field_validator("start_date", "end_date")
    @classmethod
    def validate_datetimes(cls, value: Optional[datetime]) -> Optional[datetime]:
        return _require_tz_aware(value)

    @model_validator(mode="after")
    def validate_custom_range(self) -> "AnalyticsFilterRequest":
        if self.period == AnalyticsPeriod.CUSTOM:
            if self.start_date is None or self.end_date is None:
                raise ValueError("start_date and end_date are required for custom analytics periods")
            if self.end_date <= self.start_date:
                raise ValueError("end_date must be after start_date")
        return self


# ===== Summary Schemas =====

class AnalyticsSummaryResponse(BaseModel):
    """Analytics summary response schema."""

    sales: SalesAnalyticsResponse
    inventory: InventoryAnalyticsResponse
    customers: CustomerAnalyticsResponse
    financial: FinancialAnalyticsResponse
    timestamp: str


# ===== Report Data Schemas =====

class ReportDataResponse(BaseModel):
    """Report data response schema."""

    report_id: UUID
    report_type: str
    generated_at: datetime
    data: dict[str, Any]
    metadata: Optional[dict[str, Any]]


# ===== Comparison Schemas =====

class ComparisonResponse(BaseModel):
    """Comparison response schema."""

    current_period: dict[str, Any]
    previous_period: dict[str, Any]
    changes: dict[str, float]
    period_start: str
    period_end: str
    previous_period_start: str
    previous_period_end: str


# Forward references for nested schemas
DashboardResponse.model_rebuild()
ReportResponse.model_rebuild()
