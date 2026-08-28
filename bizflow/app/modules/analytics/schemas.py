"""Analytics module Pydantic schemas for request/response validation."""
from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any, Optional
from uuid import UUID

from pydantic import BaseModel, Field, field_validator

from app.modules.analytics.enums import (
    ReportFormat,
    ReportFrequency,
    WidgetType,
    ReportStatus,
    AnalyticsPeriod,
    MetricType,
)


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
    metadata: Optional[dict[str, Any]] = Field(None, description="Additional metadata")


class DashboardUpdateRequest(BaseModel):
    """Dashboard update request schema."""

    name: Optional[str] = Field(None, min_length=1, max_length=255, description="Dashboard name")
    description: Optional[str] = Field(None, max_length=1000, description="Dashboard description")
    layout: Optional[dict[str, Any]] = Field(None, description="Layout configuration")
    is_default: Optional[bool] = Field(None, description="Whether this is the default dashboard")
    is_active: Optional[bool] = Field(None, description="Whether the dashboard is active")
    metadata: Optional[dict[str, Any]] = Field(None, description="Additional metadata")


class WidgetCreateRequest(BaseModel):
    """Widget creation request schema."""

    type: WidgetType = Field(..., description="Widget type")
    title: str = Field(..., min_length=1, max_length=255, description="Widget title")
    config: dict[str, Any] = Field(..., description="Widget configuration")
    position: Optional[dict[str, int]] = Field(None, description="Widget position (x, y)")
    size: Optional[dict[str, int]] = Field(None, description="Widget size (width, height)")
    order: int = Field(0, description="Display order")
    metadata: Optional[dict[str, Any]] = Field(None, description="Additional metadata")


class WidgetUpdateRequest(BaseModel):
    """Widget update request schema."""

    title: Optional[str] = Field(None, min_length=1, max_length=255, description="Widget title")
    config: Optional[dict[str, Any]] = Field(None, description="Widget configuration")
    position: Optional[dict[str, int]] = Field(None, description="Widget position (x, y)")
    size: Optional[dict[str, int]] = Field(None, description="Widget size (width, height)")
    order: Optional[int] = Field(None, description="Display order")
    metadata: Optional[dict[str, Any]] = Field(None, description="Additional metadata")


class DashboardResponse(BaseModel):
    """Dashboard response schema."""

    id: UUID
    organization_id: UUID
    name: str
    description: Optional[str]
    layout: dict[str, Any]
    is_default: bool
    is_active: bool
    metadata: Optional[dict[str, Any]]
    created_at: datetime
    updated_at: datetime

    # Nested fields
    widgets: list["WidgetResponse"] = Field(default_factory=list)

    model_config = {"from_attributes": True}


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
    metadata: Optional[dict[str, Any]]
    created_at: datetime
    updated_at: datetime

    # Computed fields
    data: Optional[dict[str, Any]] = None

    model_config = {"from_attributes": True}


# ===== Report Schemas =====

class ReportCreateRequest(BaseModel):
    """Report creation request schema."""

    name: str = Field(..., min_length=1, max_length=255, description="Report name")
    type: str = Field(..., description="Report type (sales, inventory, customer, financial)")
    description: Optional[str] = Field(None, max_length=1000, description="Report description")
    config: dict[str, Any] = Field(..., description="Report configuration")
    expires_at: Optional[datetime] = Field(None, description="Expiration timestamp")
    metadata: Optional[dict[str, Any]] = Field(None, description="Additional metadata")


class ReportUpdateRequest(BaseModel):
    """Report update request schema."""

    name: Optional[str] = Field(None, min_length=1, max_length=255, description="Report name")
    description: Optional[str] = Field(None, max_length=1000, description="Report description")
    config: Optional[dict[str, Any]] = Field(None, description="Report configuration")
    expires_at: Optional[datetime] = Field(None, description="Expiration timestamp")
    metadata: Optional[dict[str, Any]] = Field(None, description="Additional metadata")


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
    metadata: Optional[dict[str, Any]]
    created_at: datetime
    updated_at: datetime

    # Nested fields
    schedules: list["ReportScheduleResponse"] = Field(default_factory=list)
    exports: list["ExportResponse"] = Field(default_factory=list)

    model_config = {"from_attributes": True}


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
    metadata: Optional[dict[str, Any]] = Field(None, description="Additional metadata")

    @field_validator("recipients")
    @classmethod
    def validate_recipients(cls, value: list[str]) -> list[str]:
        """Validate recipient emails."""
        if not value:
            raise ValueError("At least one recipient is required")
        return value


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
    metadata: Optional[dict[str, Any]]
    created_at: datetime
    updated_at: datetime

    # Nested fields
    report_name: Optional[str] = None

    model_config = {"from_attributes": True}


# ===== Export Schemas =====

class ExportRequest(BaseModel):
    """Export request schema."""

    format: ReportFormat = Field(ReportFormat.PDF, description="Export format")
    expires_at: Optional[datetime] = Field(None, description="Expiration timestamp")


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
    metadata: Optional[dict[str, Any]]
    created_at: datetime

    model_config = {"from_attributes": True}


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