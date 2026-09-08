"""Analytics module repository layer.

Provides data access operations for analytics, reports, and dashboards.
"""
from __future__ import annotations

from typing import Any, Optional, Tuple
from uuid import UUID

from sqlalchemy import and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import ResourceNotFoundError
from app.core.logging import get_logger
from app.common.utils import utc_now
from app.modules.analytics.models import (
    AnalyticsReport,
    ReportSchedule,
    ReportExport,
    AnalyticsDashboard,
    DashboardWidget,
)
from app.modules.analytics.enums import ReportStatus

logger = get_logger(__name__)


class AnalyticsReportRepository:
    """Repository for AnalyticsReport database operations."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize repository with database session."""
        self._session = session

    async def create(self, **kwargs: Any) -> AnalyticsReport:
        """Create a new report."""
        report = AnalyticsReport.create(**kwargs)
        self._session.add(report)
        await self._session.flush()
        logger.info("analytics_report_created", report_id=str(report.id))
        return report

    async def get_by_id(
        self,
        report_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> Optional[AnalyticsReport]:
        """Get a report by ID."""
        stmt = select(AnalyticsReport).where(AnalyticsReport.id == report_id)
        if organization_id:
            stmt = stmt.where(AnalyticsReport.organization_id == organization_id)
        stmt = stmt.options(
            selectinload(AnalyticsReport.schedules),
            selectinload(AnalyticsReport.exports),
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_id_or_raise(
        self,
        report_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> AnalyticsReport:
        """Get a report by ID or raise ResourceNotFoundError."""
        report = await self.get_by_id(report_id, organization_id)
        if report is None:
            raise ResourceNotFoundError("AnalyticsReport", str(report_id))
        return report

    async def get_by_organization(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        report_type: Optional[str] = None,
        status: Optional[ReportStatus] = None,
        search: Optional[str] = None,
    ) -> Tuple[list[AnalyticsReport], int]:
        """Get reports for an organization with filters."""
        conditions = [AnalyticsReport.organization_id == organization_id]

        if report_type:
            conditions.append(AnalyticsReport.type == report_type)
        if status:
            conditions.append(AnalyticsReport.status == status)
        if search:
            search_term = f"%{search}%"
            conditions.append(
                or_(
                    AnalyticsReport.name.ilike(search_term),
                    AnalyticsReport.description.ilike(search_term),
                )
            )

        count_stmt = select(func.count()).select_from(AnalyticsReport).where(and_(*conditions))
        total = await self._session.scalar(count_stmt) or 0

        stmt = (
            select(AnalyticsReport)
            .where(and_(*conditions))
            .options(
                selectinload(AnalyticsReport.schedules),
                selectinload(AnalyticsReport.exports),
            )
            .offset(offset)
            .limit(limit)
            .order_by(AnalyticsReport.created_at.desc())
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all()), total

    async def update(self, report: AnalyticsReport, **kwargs: Any) -> AnalyticsReport:
        """Update a report."""
        for key, value in kwargs.items():
            if hasattr(report, key):
                setattr(report, key, value)
        await self._session.flush()
        logger.info("analytics_report_updated", report_id=str(report.id))
        return report

    async def delete(self, report: AnalyticsReport) -> None:
        """Delete a report."""
        await self._session.delete(report)
        await self._session.flush()
        logger.info("analytics_report_deleted", report_id=str(report.id))

    async def cleanup_expired(self) -> int:
        """Delete expired reports."""
        now = utc_now()
        stmt = select(AnalyticsReport).where(
            AnalyticsReport.expires_at < now,
            AnalyticsReport.status == ReportStatus.COMPLETED,
        )
        result = await self._session.execute(stmt)
        reports = result.scalars().all()

        count = 0
        for report in reports:
            await self._session.delete(report)
            count += 1

        await self._session.flush()
        return count


class ReportScheduleRepository:
    """Repository for ReportSchedule database operations."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize repository with database session."""
        self._session = session

    async def create(self, **kwargs: Any) -> ReportSchedule:
        """Create a new schedule."""
        schedule = ReportSchedule.create(**kwargs)
        schedule.next_run_at = schedule.calculate_next_run()
        self._session.add(schedule)
        await self._session.flush()
        logger.info("report_schedule_created", schedule_id=str(schedule.id))
        return schedule

    async def get_by_id(
        self,
        schedule_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> Optional[ReportSchedule]:
        """Get a schedule by ID."""
        stmt = (
            select(ReportSchedule)
            .join(AnalyticsReport, AnalyticsReport.id == ReportSchedule.report_id)
            .where(ReportSchedule.id == schedule_id)
            .options(selectinload(ReportSchedule.report))
        )
        if organization_id:
            stmt = stmt.where(AnalyticsReport.organization_id == organization_id)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_id_or_raise(
        self,
        schedule_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> ReportSchedule:
        """Get a schedule by ID or raise ResourceNotFoundError."""
        schedule = await self.get_by_id(schedule_id, organization_id)
        if schedule is None:
            raise ResourceNotFoundError("ReportSchedule", str(schedule_id))
        return schedule

    async def get_by_report(
        self,
        report_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> list[ReportSchedule]:
        """Get schedules for a report."""
        stmt = (
            select(ReportSchedule)
            .join(AnalyticsReport, AnalyticsReport.id == ReportSchedule.report_id)
            .where(
                ReportSchedule.report_id == report_id,
                ReportSchedule.is_active.is_(True),
            )
            .options(selectinload(ReportSchedule.report))
        )
        if organization_id:
            stmt = stmt.where(AnalyticsReport.organization_id == organization_id)
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def get_by_organization(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        include_inactive: bool = False,
    ) -> Tuple[list[ReportSchedule], int]:
        """Get schedules for an organization through their owning reports."""
        conditions = [AnalyticsReport.organization_id == organization_id]
        if not include_inactive:
            conditions.append(ReportSchedule.is_active.is_(True))

        count_stmt = (
            select(func.count())
            .select_from(ReportSchedule)
            .join(AnalyticsReport, AnalyticsReport.id == ReportSchedule.report_id)
            .where(and_(*conditions))
        )
        total = await self._session.scalar(count_stmt) or 0

        stmt = (
            select(ReportSchedule)
            .join(AnalyticsReport, AnalyticsReport.id == ReportSchedule.report_id)
            .where(and_(*conditions))
            .options(selectinload(ReportSchedule.report))
            .offset(offset)
            .limit(limit)
            .order_by(ReportSchedule.next_run_at.asc().nullslast(), ReportSchedule.created_at.desc())
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all()), total

    async def get_pending_schedules(self, limit: int = 100) -> list[ReportSchedule]:
        """Get schedules that are due to run."""
        now = utc_now()
        stmt = (
            select(ReportSchedule)
            .where(
                ReportSchedule.is_active.is_(True),
                ReportSchedule.next_run_at <= now,
            )
            .options(selectinload(ReportSchedule.report))
            .limit(limit)
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def update(self, schedule: ReportSchedule, **kwargs: Any) -> ReportSchedule:
        """Update a schedule."""
        for key, value in kwargs.items():
            if hasattr(schedule, key):
                setattr(schedule, key, value)
        schedule.next_run_at = schedule.calculate_next_run()
        await self._session.flush()
        logger.info("report_schedule_updated", schedule_id=str(schedule.id))
        return schedule

    async def delete(self, schedule: ReportSchedule) -> None:
        """Delete a schedule."""
        await self._session.delete(schedule)
        await self._session.flush()
        logger.info("report_schedule_deleted", schedule_id=str(schedule.id))


class ReportExportRepository:
    """Repository for ReportExport database operations."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize repository with database session."""
        self._session = session

    async def create(self, **kwargs: Any) -> ReportExport:
        """Create a new export."""
        export = ReportExport.create(**kwargs)
        self._session.add(export)
        await self._session.flush()
        logger.info("report_export_created", export_id=str(export.id))
        return export

    async def get_by_id(
        self,
        export_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> Optional[ReportExport]:
        """Get an export by ID."""
        stmt = (
            select(ReportExport)
            .join(AnalyticsReport, AnalyticsReport.id == ReportExport.report_id)
            .where(ReportExport.id == export_id)
            .options(selectinload(ReportExport.report))
        )
        if organization_id:
            stmt = stmt.where(AnalyticsReport.organization_id == organization_id)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_id_or_raise(
        self,
        export_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> ReportExport:
        """Get an export by ID or raise ResourceNotFoundError."""
        export = await self.get_by_id(export_id, organization_id)
        if export is None:
            raise ResourceNotFoundError("ReportExport", str(export_id))
        return export

    async def get_by_report(
        self,
        report_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> list[ReportExport]:
        """Get exports for a report."""
        stmt = (
            select(ReportExport)
            .join(AnalyticsReport, AnalyticsReport.id == ReportExport.report_id)
            .where(ReportExport.report_id == report_id)
            .options(selectinload(ReportExport.report))
            .order_by(ReportExport.created_at.desc())
        )
        if organization_id:
            stmt = stmt.where(AnalyticsReport.organization_id == organization_id)
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def update(self, export: ReportExport, **kwargs: Any) -> ReportExport:
        """Update an export."""
        for key, value in kwargs.items():
            if hasattr(export, key):
                setattr(export, key, value)
        await self._session.flush()
        return export

    async def delete(self, export: ReportExport) -> None:
        """Delete an export."""
        await self._session.delete(export)
        await self._session.flush()
        logger.info("report_export_deleted", export_id=str(export.id))


class AnalyticsDashboardRepository:
    """Repository for AnalyticsDashboard database operations."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize repository with database session."""
        self._session = session

    async def create(self, **kwargs: Any) -> AnalyticsDashboard:
        """Create a new dashboard."""
        dashboard = AnalyticsDashboard.create(**kwargs)
        self._session.add(dashboard)
        await self._session.flush()
        logger.info("analytics_dashboard_created", dashboard_id=str(dashboard.id))
        return dashboard

    async def get_by_id(
        self,
        dashboard_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> Optional[AnalyticsDashboard]:
        """Get a dashboard by ID."""
        stmt = select(AnalyticsDashboard).where(AnalyticsDashboard.id == dashboard_id)
        if organization_id:
            stmt = stmt.where(AnalyticsDashboard.organization_id == organization_id)
        stmt = stmt.options(selectinload(AnalyticsDashboard.widgets))
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_id_or_raise(
        self,
        dashboard_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> AnalyticsDashboard:
        """Get a dashboard by ID or raise ResourceNotFoundError."""
        dashboard = await self.get_by_id(dashboard_id, organization_id)
        if dashboard is None:
            raise ResourceNotFoundError("AnalyticsDashboard", str(dashboard_id))
        return dashboard

    async def get_default(self, organization_id: UUID) -> Optional[AnalyticsDashboard]:
        """Get the default dashboard."""
        stmt = select(AnalyticsDashboard).where(
            AnalyticsDashboard.organization_id == organization_id,
            AnalyticsDashboard.is_default.is_(True),
            AnalyticsDashboard.is_active.is_(True),
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_organization(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        include_inactive: bool = False,
    ) -> Tuple[list[AnalyticsDashboard], int]:
        """Get dashboards for an organization."""
        conditions = [AnalyticsDashboard.organization_id == organization_id]
        if not include_inactive:
            conditions.append(AnalyticsDashboard.is_active.is_(True))

        count_stmt = select(func.count()).select_from(AnalyticsDashboard).where(and_(*conditions))
        total = await self._session.scalar(count_stmt) or 0

        stmt = (
            select(AnalyticsDashboard)
            .where(and_(*conditions))
            .options(selectinload(AnalyticsDashboard.widgets))
            .offset(offset)
            .limit(limit)
            .order_by(AnalyticsDashboard.is_default.desc(), AnalyticsDashboard.name)
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all()), total

    async def update(self, dashboard: AnalyticsDashboard, **kwargs: Any) -> AnalyticsDashboard:
        """Update a dashboard."""
        for key, value in kwargs.items():
            if hasattr(dashboard, key):
                setattr(dashboard, key, value)
        await self._session.flush()
        logger.info("analytics_dashboard_updated", dashboard_id=str(dashboard.id))
        return dashboard

    async def delete(self, dashboard: AnalyticsDashboard) -> None:
        """Delete a dashboard."""
        await self._session.delete(dashboard)
        await self._session.flush()
        logger.info("analytics_dashboard_deleted", dashboard_id=str(dashboard.id))


class DashboardWidgetRepository:
    """Repository for DashboardWidget database operations."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize repository with database session."""
        self._session = session

    async def create(self, **kwargs: Any) -> DashboardWidget:
        """Create a new widget."""
        widget = DashboardWidget.create(**kwargs)
        self._session.add(widget)
        await self._session.flush()
        logger.info("dashboard_widget_created", widget_id=str(widget.id))
        return widget

    async def get_by_id(
        self,
        widget_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> Optional[DashboardWidget]:
        """Get a widget by ID."""
        stmt = (
            select(DashboardWidget)
            .join(AnalyticsDashboard, AnalyticsDashboard.id == DashboardWidget.dashboard_id)
            .where(DashboardWidget.id == widget_id)
            .options(selectinload(DashboardWidget.dashboard))
        )
        if organization_id:
            stmt = stmt.where(AnalyticsDashboard.organization_id == organization_id)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_id_or_raise(
        self,
        widget_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> DashboardWidget:
        """Get a widget by ID or raise ResourceNotFoundError."""
        widget = await self.get_by_id(widget_id, organization_id)
        if widget is None:
            raise ResourceNotFoundError("DashboardWidget", str(widget_id))
        return widget

    async def get_by_dashboard(
        self,
        dashboard_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> list[DashboardWidget]:
        """Get widgets for a dashboard."""
        stmt = (
            select(DashboardWidget)
            .join(AnalyticsDashboard, AnalyticsDashboard.id == DashboardWidget.dashboard_id)
            .where(DashboardWidget.dashboard_id == dashboard_id)
            .order_by(DashboardWidget.order)
        )
        if organization_id:
            stmt = stmt.where(AnalyticsDashboard.organization_id == organization_id)
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def update(self, widget: DashboardWidget, **kwargs: Any) -> DashboardWidget:
        """Update a widget."""
        for key, value in kwargs.items():
            if hasattr(widget, key):
                setattr(widget, key, value)
        await self._session.flush()
        logger.info("dashboard_widget_updated", widget_id=str(widget.id))
        return widget

    async def delete(self, widget: DashboardWidget) -> None:
        """Delete a widget."""
        await self._session.delete(widget)
        await self._session.flush()
        logger.info("dashboard_widget_deleted", widget_id=str(widget.id))

    async def reorder(
        self,
        dashboard_id: UUID,
        widget_order: list[UUID],
        organization_id: Optional[UUID] = None,
    ) -> None:
        """Reorder widgets in a dashboard."""
        widgets = await self.get_by_dashboard(dashboard_id, organization_id)
        widget_map = {str(w.id): w for w in widgets}

        for idx, widget_id in enumerate(widget_order):
            widget = widget_map.get(str(widget_id))
            if widget:
                widget.order = idx

        await self._session.flush()
