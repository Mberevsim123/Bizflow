"""Analytics module — metrics, reporting, dashboards, and KPIs.

This module provides comprehensive analytics including:
- Sales analytics and KPIs
- Inventory analytics
- Customer analytics
- Financial analytics
- Operational analytics
- Custom report generation
- Dashboard data aggregation
- Data export
"""

from app.modules.analytics.models import (
    AnalyticsReport,
    AnalyticsDashboard,
    DashboardWidget,
    ReportSchedule,
    ReportExport,
    ReportFormat,
    ReportFrequency,
    WidgetType,
)
from app.modules.analytics.routes import router
from app.modules.analytics.service import AnalyticsService
from app.modules.analytics.repository import (
    AnalyticsReportRepository,
    AnalyticsDashboardRepository,
    DashboardWidgetRepository,
    ReportScheduleRepository,
    ReportExportRepository,
)
from app.modules.analytics.schemas import (
    SalesAnalyticsResponse,
    InventoryAnalyticsResponse,
    CustomerAnalyticsResponse,
    FinancialAnalyticsResponse,
    OperationalAnalyticsResponse,
    DashboardResponse,
    DashboardCreateRequest,
    DashboardUpdateRequest,
    WidgetResponse,
    WidgetCreateRequest,
    WidgetUpdateRequest,
    ReportCreateRequest,
    ReportUpdateRequest,
    ReportResponse,
    ReportScheduleResponse,
    ReportScheduleCreateRequest,
    ReportScheduleUpdateRequest,
    AnalyticsFilterRequest,
    ExportRequest,
    ExportResponse,
    KPIResponse,
    TrendResponse,
)

__all__ = [
    # Models
    "AnalyticsReport",
    "AnalyticsDashboard",
    "DashboardWidget",
    "ReportSchedule",
    "ReportExport",
    "ReportFormat",
    "ReportFrequency",
    "WidgetType",
    # Routes
    "router",
    # Services
    "AnalyticsService",
    # Repositories
    "AnalyticsReportRepository",
    "AnalyticsDashboardRepository",
    "DashboardWidgetRepository",
    "ReportScheduleRepository",
    "ReportExportRepository",
    # Schemas
    "SalesAnalyticsResponse",
    "InventoryAnalyticsResponse",
    "CustomerAnalyticsResponse",
    "FinancialAnalyticsResponse",
    "OperationalAnalyticsResponse",
    "DashboardResponse",
    "DashboardCreateRequest",
    "DashboardUpdateRequest",
    "WidgetResponse",
    "WidgetCreateRequest",
    "WidgetUpdateRequest",
    "ReportCreateRequest",
    "ReportUpdateRequest",
    "ReportResponse",
    "ReportScheduleResponse",
    "ReportScheduleCreateRequest",
    "ReportScheduleUpdateRequest",
    "AnalyticsFilterRequest",
    "ExportRequest",
    "ExportResponse",
    "KPIResponse",
    "TrendResponse",
]
