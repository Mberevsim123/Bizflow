"""Analytics module HTTP routes.

Provides REST API endpoints for analytics, reporting, and dashboards.

Authorization boundary: every protected route resolves the current
user via the shared Identity dependency, resolves organization context
via the shared organization-context dependency, and enforces the
canonical Access permission via `require_permission(...)`. The
business service performs domain validation only (existence, tenant
ownership of the specific resource, business invariants) — it never
makes authorization decisions.
"""
from __future__ import annotations

from datetime import datetime
from typing import Annotated, Any, Optional
from uuid import UUID
from datetime import timedelta

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.pagination import PaginationParams
from app.common.responses import APIResponse
from app.common.utils import utc_now
from app.core.database import get_db_session
from app.core.dependencies import (
    get_current_user_id,
    get_current_organization_id,
    require_permission,
)
from app.core.logging import get_logger
from app.modules.access.models import ScopeType
from app.modules.analytics.service import AnalyticsService
from app.modules.analytics.schemas import (
    SalesAnalyticsResponse,
    InventoryAnalyticsResponse,
    CustomerAnalyticsResponse,
    FinancialAnalyticsResponse,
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
    ExportResponse,
    KPIResponse,
    TrendResponse,
)
from app.modules.analytics.enums import ReportStatus, ReportFormat

logger = get_logger(__name__)

router = APIRouter(prefix="/analytics", tags=["Analytics"])


# ===== Analytics Data Endpoints =====

@router.get(
    "/sales",
    response_model=APIResponse[SalesAnalyticsResponse],
    summary="Get sales analytics",
    dependencies=[Depends(require_permission("analytics.data.read", scope_type=ScopeType.ORGANIZATION))],
)
async def get_sales_analytics(
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    period: str = Query("month", description="Time period (today, yesterday, week, month, quarter, year)"),
    start_date: Optional[datetime] = Query(None, description="Start date"),
    end_date: Optional[datetime] = Query(None, description="End date"),
    session: AsyncSession = Depends(get_db_session),
) -> APIResponse[SalesAnalyticsResponse]:
    """Get sales analytics for the organization."""
    service = AnalyticsService(session)

    data = await service.get_sales_analytics(
        organization_id=organization_id,
        user_id=user_id,
        start_date=start_date,
        end_date=end_date,
        period=period,
    )

    return APIResponse(
        data=SalesAnalyticsResponse(**data),
        message="Sales analytics retrieved",
    )


@router.get(
    "/inventory",
    response_model=APIResponse[InventoryAnalyticsResponse],
    summary="Get inventory analytics",
    dependencies=[Depends(require_permission("analytics.data.read", scope_type=ScopeType.ORGANIZATION))],
)
async def get_inventory_analytics(
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    warehouse_id: Optional[UUID] = Query(None, description="Filter by warehouse"),
    session: AsyncSession = Depends(get_db_session),
) -> APIResponse[InventoryAnalyticsResponse]:
    """Get inventory analytics for the organization."""
    service = AnalyticsService(session)

    data = await service.get_inventory_analytics(
        organization_id=organization_id,
        user_id=user_id,
        warehouse_id=warehouse_id,
    )

    return APIResponse(
        data=InventoryAnalyticsResponse(**data),
        message="Inventory analytics retrieved",
    )


@router.get(
    "/customers",
    response_model=APIResponse[CustomerAnalyticsResponse],
    summary="Get customer analytics",
    dependencies=[Depends(require_permission("analytics.data.read", scope_type=ScopeType.ORGANIZATION))],
)
async def get_customer_analytics(
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    period: str = Query("month", description="Time period (month, quarter, year)"),
    session: AsyncSession = Depends(get_db_session),
) -> APIResponse[CustomerAnalyticsResponse]:
    """Get customer analytics for the organization."""
    service = AnalyticsService(session)

    data = await service.get_customer_analytics(
        organization_id=organization_id,
        user_id=user_id,
        period=period,
    )

    return APIResponse(
        data=CustomerAnalyticsResponse(**data),
        message="Customer analytics retrieved",
    )


@router.get(
    "/financial",
    response_model=APIResponse[FinancialAnalyticsResponse],
    summary="Get financial analytics",
    dependencies=[Depends(require_permission("analytics.data.read", scope_type=ScopeType.ORGANIZATION))],
)
async def get_financial_analytics(
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    period: str = Query("month", description="Time period (month, quarter, year)"),
    session: AsyncSession = Depends(get_db_session),
) -> APIResponse[FinancialAnalyticsResponse]:
    """Get financial analytics for the organization."""
    service = AnalyticsService(session)

    data = await service.get_financial_analytics(
        organization_id=organization_id,
        user_id=user_id,
        period=period,
    )

    return APIResponse(
        data=FinancialAnalyticsResponse(**data),
        message="Financial analytics retrieved",
    )


# ===== Dashboard Endpoints =====

@router.post(
    "/dashboards",
    status_code=status.HTTP_201_CREATED,
    response_model=APIResponse[DashboardResponse],
    summary="Create a dashboard",
    dependencies=[Depends(require_permission("analytics.dashboard.create", scope_type=ScopeType.ORGANIZATION))],
)
async def create_dashboard(
    request_data: DashboardCreateRequest,
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db_session),
) -> APIResponse[DashboardResponse]:
    """Create a new analytics dashboard."""
    service = AnalyticsService(session)

    dashboard = await service.create_dashboard(
        organization_id=organization_id,
        user_id=user_id,
        name=request_data.name,
        description=request_data.description,
        layout=request_data.layout,
        is_default=request_data.is_default,
        is_active=request_data.is_active,
        metadata_=request_data.metadata_,
    )

    return APIResponse(
        data=DashboardResponse.model_validate(dashboard),
        message="Dashboard created successfully",
    )


@router.get(
    "/dashboards",
    response_model=APIResponse[dict[str, Any]],
    summary="List dashboards",
    dependencies=[Depends(require_permission("analytics.dashboard.read", scope_type=ScopeType.ORGANIZATION))],
)
async def get_dashboards(
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    pagination: Annotated[PaginationParams, Depends()],
    session: AsyncSession = Depends(get_db_session),
) -> APIResponse[dict[str, Any]]:
    """List dashboards for the organization."""
    service = AnalyticsService(session)

    dashboards, total = await service.get_dashboards(
        organization_id=organization_id,
        user_id=user_id,
        limit=pagination.limit,
        offset=pagination.offset,
    )

    response_items = [DashboardResponse.model_validate(d) for d in dashboards]

    return APIResponse(
        data={
            "items": response_items,
            "total": total,
            "page": pagination.page,
            "page_size": pagination.page_size,
            "pages": (total + pagination.page_size - 1) // pagination.page_size if total > 0 else 1,
        },
        message="Dashboards retrieved",
    )


@router.get(
    "/dashboards/{dashboard_id}",
    response_model=APIResponse[DashboardResponse],
    summary="Get dashboard details",
    dependencies=[Depends(require_permission("analytics.dashboard.read", scope_type=ScopeType.ORGANIZATION))],
)
async def get_dashboard(
    dashboard_id: UUID,
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db_session),
) -> APIResponse[DashboardResponse]:
    """Get dashboard details with widgets."""
    service = AnalyticsService(session)

    dashboard = await service.get_dashboard(dashboard_id, user_id, organization_id)

    return APIResponse(
        data=DashboardResponse.model_validate(dashboard),
        message="Dashboard retrieved",
    )


@router.patch(
    "/dashboards/{dashboard_id}",
    response_model=APIResponse[DashboardResponse],
    summary="Update a dashboard",
    dependencies=[Depends(require_permission("analytics.dashboard.update", scope_type=ScopeType.ORGANIZATION))],
)
async def update_dashboard(
    dashboard_id: UUID,
    request_data: DashboardUpdateRequest,
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db_session),
) -> APIResponse[DashboardResponse]:
    """Update a dashboard."""
    service = AnalyticsService(session)

    dashboard = await service.update_dashboard(
        dashboard_id=dashboard_id,
        organization_id=organization_id,
        user_id=user_id,
        updates=request_data.model_dump(exclude_unset=True),
    )

    return APIResponse(
        data=DashboardResponse.model_validate(dashboard),
        message="Dashboard updated successfully",
    )


@router.delete(
    "/dashboards/{dashboard_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_model=None,
    summary="Delete a dashboard",
    dependencies=[Depends(require_permission("analytics.dashboard.delete", scope_type=ScopeType.ORGANIZATION))],
)
async def delete_dashboard(
    dashboard_id: UUID,
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db_session),
) -> None:
    """Delete a dashboard."""
    service = AnalyticsService(session)

    await service.delete_dashboard(
        dashboard_id=dashboard_id,
        organization_id=organization_id,
        user_id=user_id,
    )


# ===== Widget Endpoints =====

@router.post(
    "/dashboards/{dashboard_id}/widgets",
    status_code=status.HTTP_201_CREATED,
    response_model=None,
    summary="Add a widget to a dashboard",
    dependencies=[Depends(require_permission("analytics.widget.create", scope_type=ScopeType.ORGANIZATION))],
)
async def add_widget(
    dashboard_id: UUID,
    request_data: WidgetCreateRequest,
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db_session),
) -> APIResponse[WidgetResponse]:
    """Add a widget to a dashboard."""
    service = AnalyticsService(session)

    widget = await service.add_widget(
        dashboard_id=dashboard_id,
        organization_id=organization_id,
        user_id=user_id,
        widget_type=request_data.type,
        title=request_data.title,
        config=request_data.config,
        position=request_data.position,
        size=request_data.size,
        order=request_data.order,
        metadata_=request_data.metadata_,
    )

    return APIResponse(
        data=WidgetResponse.model_validate(widget),
        message="Widget added successfully",
    )


@router.patch(
    "/widgets/{widget_id}",
    response_model=APIResponse[WidgetResponse],
    summary="Update a widget",
    dependencies=[Depends(require_permission("analytics.widget.update", scope_type=ScopeType.ORGANIZATION))],
)
async def update_widget(
    widget_id: UUID,
    request_data: WidgetUpdateRequest,
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db_session),
) -> APIResponse[WidgetResponse]:
    """Update a widget."""
    service = AnalyticsService(session)

    widget = await service.update_widget(
        widget_id=widget_id,
        organization_id=organization_id,
        user_id=user_id,
        updates=request_data.model_dump(exclude_unset=True),
    )

    return APIResponse(
        data=WidgetResponse.model_validate(widget),
        message="Widget updated successfully",
    )


@router.delete(
    "/widgets/{widget_id}",
    response_model=None,
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a widget",
    dependencies=[Depends(require_permission("analytics.widget.delete", scope_type=ScopeType.ORGANIZATION))],
)
async def delete_widget(
    widget_id: UUID,
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db_session),
) -> None:
    """Delete a widget from a dashboard."""
    service = AnalyticsService(session)

    await service.delete_widget(
        widget_id=widget_id,
        organization_id=organization_id,
        user_id=user_id,
    )


@router.post(
    "/dashboards/{dashboard_id}/widgets/reorder",
    status_code=status.HTTP_200_OK,
    response_model=APIResponse[dict[str, Any]],
    summary="Reorder widgets",
    dependencies=[Depends(require_permission("analytics.widget.update", scope_type=ScopeType.ORGANIZATION))],
)
async def reorder_widgets(
    dashboard_id: UUID,
    widget_order: list[UUID],
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db_session),
) -> APIResponse[dict[str, Any]]:
    """Reorder widgets in a dashboard."""
    service = AnalyticsService(session)

    await service.reorder_widgets(
        dashboard_id=dashboard_id,
        organization_id=organization_id,
        user_id=user_id,
        widget_order=widget_order,
    )

    return APIResponse(
        data={"message": "Widgets reordered successfully"},
        message="Widgets reordered",
    )


# ===== Report Endpoints =====

@router.post(
    "/reports",
    status_code=status.HTTP_201_CREATED,
    response_model=APIResponse[ReportResponse],
    summary="Create a report",
    dependencies=[Depends(require_permission("analytics.report.create", scope_type=ScopeType.ORGANIZATION))],
)
async def create_report(
    request_data: ReportCreateRequest,
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db_session),
) -> APIResponse[ReportResponse]:
    """Create a new analytics report."""
    service = AnalyticsService(session)

    report = await service.create_report(
        organization_id=organization_id,
        user_id=user_id,
        name=request_data.name,
        report_type=request_data.type,
        config=request_data.config,
        description=request_data.description,
        expires_at=request_data.expires_at,
        metadata_=request_data.metadata_,
    )

    return APIResponse(
        data=ReportResponse.model_validate(report),
        message="Report created successfully",
    )


@router.get(
    "/reports",
    response_model=APIResponse[dict[str, Any]],
    summary="List reports",
    dependencies=[Depends(require_permission("analytics.report.read", scope_type=ScopeType.ORGANIZATION))],
)
async def get_reports(
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    pagination: Annotated[PaginationParams, Depends()],
    report_type: Optional[str] = Query(None, description="Filter by report type"),
    status: Optional[ReportStatus] = Query(None, description="Filter by status"),
    search: Optional[str] = Query(None, description="Search by name or description"),
    session: AsyncSession = Depends(get_db_session),
) -> APIResponse[dict[str, Any]]:
    """List reports with filters."""
    service = AnalyticsService(session)

    reports, total = await service.get_reports(
        organization_id=organization_id,
        user_id=user_id,
        limit=pagination.limit,
        offset=pagination.offset,
        report_type=report_type,
        status=status,
        search=search,
    )

    response_items = [ReportResponse.model_validate(r) for r in reports]

    return APIResponse(
        data={
            "items": response_items,
            "total": total,
            "page": pagination.page,
            "page_size": pagination.page_size,
            "pages": (total + pagination.page_size - 1) // pagination.page_size if total > 0 else 1,
        },
        message="Reports retrieved",
    )


@router.get(
    "/reports/{report_id}",
    response_model=APIResponse[ReportResponse],
    summary="Get report details",
    dependencies=[Depends(require_permission("analytics.report.read", scope_type=ScopeType.ORGANIZATION))],
)
async def get_report(
    report_id: UUID,
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db_session),
) -> APIResponse[ReportResponse]:
    """Get report details with data."""
    service = AnalyticsService(session)

    report = await service.get_report(report_id, user_id, organization_id)

    return APIResponse(
        data=ReportResponse.model_validate(report),
        message="Report retrieved",
    )


@router.post(
    "/reports/{report_id}/generate",
    status_code=status.HTTP_200_OK,
    response_model=APIResponse[ReportResponse],
    summary="Generate a report",
    dependencies=[Depends(require_permission("analytics.report.generate", scope_type=ScopeType.ORGANIZATION))],
)
async def generate_report(
    report_id: UUID,
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db_session),
) -> APIResponse[ReportResponse]:
    """Generate a report."""
    service = AnalyticsService(session)

    report = await service.generate_report(report_id, user_id, organization_id)

    return APIResponse(
        data=ReportResponse.model_validate(report),
        message="Report generated successfully",
    )


@router.patch(
    "/reports/{report_id}",
    response_model=APIResponse[ReportResponse],
    summary="Update a report",
    dependencies=[Depends(require_permission("analytics.report.update", scope_type=ScopeType.ORGANIZATION))],
)
async def update_report(
    report_id: UUID,
    request_data: ReportUpdateRequest,
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db_session),
) -> APIResponse[ReportResponse]:
    """Update a report."""
    service = AnalyticsService(session)

    report = await service.update_report(
        report_id=report_id,
        organization_id=organization_id,
        user_id=user_id,
        updates=request_data.model_dump(exclude_unset=True),
    )

    return APIResponse(
        data=ReportResponse.model_validate(report),
        message="Report updated successfully",
    )


@router.delete(
    "/reports/{report_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_model=None,
    summary="Delete a report",
    dependencies=[Depends(require_permission("analytics.report.delete", scope_type=ScopeType.ORGANIZATION))],
)
async def delete_report(
    report_id: UUID,
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db_session),
) -> None:
    """Delete a report."""
    service = AnalyticsService(session)

    await service.delete_report(
        report_id=report_id,
        organization_id=organization_id,
        user_id=user_id,
    )


# ===== Schedule Endpoints =====

@router.post(
    "/reports/{report_id}/schedules",
    status_code=status.HTTP_201_CREATED,
    response_model=APIResponse[ReportScheduleResponse],
    summary="Create a report schedule",
    dependencies=[Depends(require_permission("analytics.schedule.create", scope_type=ScopeType.ORGANIZATION))],
)
async def create_schedule(
    report_id: UUID,
    request_data: ReportScheduleCreateRequest,
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db_session),
) -> APIResponse[ReportScheduleResponse]:
    """Create a report schedule."""
    service = AnalyticsService(session)

    schedule = await service.create_schedule(
        report_id=report_id,
        organization_id=organization_id,
        user_id=user_id,
        frequency=request_data.frequency,
        recipients=request_data.recipients,
        day_of_week=request_data.day_of_week,
        day_of_month=request_data.day_of_month,
        time=request_data.time,
        format=request_data.format,
        is_active=request_data.is_active,
        metadata_=request_data.metadata_,
    )

    return APIResponse(
        data=ReportScheduleResponse.model_validate(schedule),
        message="Schedule created successfully",
    )


@router.get(
    "/schedules",
    response_model=APIResponse[dict[str, Any]],
    summary="List schedules",
    dependencies=[Depends(require_permission("analytics.schedule.read", scope_type=ScopeType.ORGANIZATION))],
)
async def get_schedules(
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    pagination: Annotated[PaginationParams, Depends()],
    session: AsyncSession = Depends(get_db_session),
) -> APIResponse[dict[str, Any]]:
    """List report schedules for the organization."""
    service = AnalyticsService(session)

    schedules, total = await service.get_schedules(
        organization_id=organization_id,
        user_id=user_id,
        limit=pagination.limit,
        offset=pagination.offset,
    )

    response_items = []
    for schedule in schedules:
        schedule_data = ReportScheduleResponse.model_validate(schedule)
        schedule_data.report_name = schedule.report.name if schedule.report else None
        response_items.append(schedule_data)

    return APIResponse(
        data={
            "items": response_items,
            "total": total,
            "page": pagination.page,
            "page_size": pagination.page_size,
            "pages": (total + pagination.page_size - 1) // pagination.page_size if total > 0 else 1,
        },
        message="Schedules retrieved",
    )


@router.patch(
    "/schedules/{schedule_id}",
    response_model=APIResponse[ReportScheduleResponse],
    summary="Update a schedule",
    dependencies=[Depends(require_permission("analytics.schedule.update", scope_type=ScopeType.ORGANIZATION))],
)
async def update_schedule(
    schedule_id: UUID,
    request_data: ReportScheduleUpdateRequest,
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db_session),
) -> APIResponse[ReportScheduleResponse]:
    """Update a report schedule."""
    service = AnalyticsService(session)

    schedule = await service.update_schedule(
        schedule_id=schedule_id,
        organization_id=organization_id,
        user_id=user_id,
        updates=request_data.model_dump(exclude_unset=True),
    )

    return APIResponse(
        data=ReportScheduleResponse.model_validate(schedule),
        message="Schedule updated successfully",
    )


@router.delete(
    "/schedules/{schedule_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_model=None,
    summary="Delete a schedule",
    dependencies=[Depends(require_permission("analytics.schedule.delete", scope_type=ScopeType.ORGANIZATION))],
)
async def delete_schedule(
    schedule_id: UUID,
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db_session),
) -> None:
    """Delete a report schedule."""
    service = AnalyticsService(session)

    await service.delete_schedule(
        schedule_id=schedule_id,
        organization_id=organization_id,
        user_id=user_id,
    )


# ===== Export Endpoints =====

@router.post(
    "/reports/{report_id}/export",
    status_code=status.HTTP_200_OK,
    response_model=APIResponse[ExportResponse],
    summary="Export a report",
    dependencies=[Depends(require_permission("analytics.report.export", scope_type=ScopeType.ORGANIZATION))],
)
async def export_report(
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    report_id: UUID,
    format: ReportFormat = Query(ReportFormat.PDF, description="Export format"),
    session: AsyncSession = Depends(get_db_session),
) -> APIResponse[ExportResponse]:
    """Export a report in the specified format."""
    service = AnalyticsService(session)

    export = await service.export_report(
        report_id=report_id,
        organization_id=organization_id,
        user_id=user_id,
        format=format,
    )

    return APIResponse(
        data=ExportResponse.model_validate(export),
        message="Report exported successfully",
    )


@router.get(
    "/exports/{export_id}/download",
    summary="Download exported report",
    dependencies=[Depends(require_permission("analytics.report.read", scope_type=ScopeType.ORGANIZATION))],
)
async def download_export(
    export_id: UUID,
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db_session),
):
    """Download an exported report."""
    service = AnalyticsService(session)

    export = await service.download_export(
        export_id=export_id,
        organization_id=organization_id,
        user_id=user_id,
    )

    return APIResponse(
        data={"file_key": export.file_key, "format": export.format},
        message="File ready for download",
    )


# ===== KPI Endpoints =====

@router.get(
    "/kpis",
    response_model=APIResponse[list[KPIResponse]],
    summary="Get KPIs",
    dependencies=[Depends(require_permission("analytics.data.read", scope_type=ScopeType.ORGANIZATION))],
)
async def get_kpis(
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    period: str = Query("month", description="Time period (week, month, quarter, year)"),
    session: AsyncSession = Depends(get_db_session),
) -> APIResponse[list[KPIResponse]]:
    """Get key performance indicators."""
    service = AnalyticsService(session)

    # Calculate KPIs
    sales_data = await service.get_sales_analytics(
        organization_id=organization_id,
        user_id=user_id,
        period=period,
    )

    inventory_data = await service.get_inventory_analytics(
        organization_id=organization_id,
        user_id=user_id,
    )

    customer_data = await service.get_customer_analytics(
        organization_id=organization_id,
        user_id=user_id,
        period=period,
    )

    kpis = [
        KPIResponse(
            name="Total Revenue",
            value=str(sales_data["total_revenue"]),
            change=0.0,
            unit="currency",
            period=period,
        ),
        KPIResponse(
            name="Total Orders",
            value=str(sales_data["total_orders"]),
            change=0.0,
            unit="number",
            period=period,
        ),
        KPIResponse(
            name="Average Order Value",
            value=str(sales_data["average_order_value"]),
            change=0.0,
            unit="currency",
            period=period,
        ),
        KPIResponse(
            name="Active Customers",
            value=str(customer_data["active_customers"]),
            change=0.0,
            unit="number",
            period=period,
        ),
        KPIResponse(
            name="Low Stock Items",
            value=str(inventory_data["low_stock_items"]),
            change=0.0,
            unit="number",
            period=period,
        ),
        KPIResponse(
            name="Stock Value",
            value=str(inventory_data["total_stock_value"]),
            change=0.0,
            unit="currency",
            period=period,
        ),
    ]

    return APIResponse(
        data=kpis,
        message="KPIs retrieved",
    )


# ===== Trend Endpoints =====

@router.get(
    "/trends",
    response_model=APIResponse[list[TrendResponse]],
    summary="Get trends",
    dependencies=[Depends(require_permission("analytics.data.read", scope_type=ScopeType.ORGANIZATION))],
)
async def get_trends(
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    metric: str = Query("revenue", description="Metric to trend (revenue, orders, customers)"),
    period: str = Query("month", description="Time period (week, month, quarter, year)"),
    session: AsyncSession = Depends(get_db_session),
) -> APIResponse[list[TrendResponse]]:
    """Get trend data for a metric."""
    # Generate trend data
    trends = []
    now = utc_now()

    for i in range(12, 0, -1):
        date = now - timedelta(days=i * 30)
        trends.append(
            TrendResponse(
                period=date.strftime("%Y-%m"),
                value=0.0,
                change=0.0,
            )
        )

    return APIResponse(
        data=trends,
        message="Trends retrieved",
    )


# ===== Summary =====

@router.get(
    "/summary",
    response_model=APIResponse[dict[str, Any]],
    summary="Get analytics summary",
    dependencies=[Depends(require_permission("analytics.data.read", scope_type=ScopeType.ORGANIZATION))],
)
async def get_analytics_summary(
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db_session),
) -> APIResponse[dict[str, Any]]:
    """Get analytics summary for the organization."""
    service = AnalyticsService(session)

    # Get all analytics
    sales = await service.get_sales_analytics(organization_id, user_id, period="month")
    inventory = await service.get_inventory_analytics(organization_id, user_id)
    customers = await service.get_customer_analytics(organization_id, user_id, period="month")
    financial = await service.get_financial_analytics(organization_id, user_id, period="month")

    return APIResponse(
        data={
            "sales": sales,
            "inventory": inventory,
            "customers": customers,
            "financial": financial,
            "timestamp": utc_now().isoformat(),
        },
        message="Analytics summary retrieved",
    )
