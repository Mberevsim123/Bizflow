from __future__ import annotations

from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest

from app.core.exceptions import ResourceNotFoundError, ValidationError
from app.modules.analytics.enums import WidgetType
from app.modules.analytics.service import AnalyticsService


class FakeSession:
    async def flush(self) -> None:
        return None


class FakeReportRepository:
    def __init__(self, reports: dict[UUID, SimpleNamespace] | None = None) -> None:
        self.reports = reports or {}
        self.created = False

    async def create(self, **kwargs):
        self.created = True
        return SimpleNamespace(id=uuid4(), **kwargs)

    async def get_by_id_or_raise(self, report_id: UUID, organization_id: UUID | None = None):
        report = self.reports.get(report_id)
        if report is None or (organization_id is not None and report.organization_id != organization_id):
            raise ResourceNotFoundError("AnalyticsReport", str(report_id))
        return report


class FakeStockRepository:
    def __init__(self) -> None:
        self.organization_id: UUID | None = None

    async def get_by_warehouse(self, warehouse_id: UUID, organization_id: UUID | None = None, limit: int = 1000):
        self.organization_id = organization_id
        return [], 0

    async def get_by_organization(self, organization_id: UUID, limit: int = 1000):
        self.organization_id = organization_id
        return [], 0


class FakeDashboardRepository:
    def __init__(self, dashboard: SimpleNamespace) -> None:
        self.dashboard = dashboard

    async def get_by_id_or_raise(self, dashboard_id: UUID, organization_id: UUID | None = None):
        if self.dashboard.id != dashboard_id or (
            organization_id is not None and self.dashboard.organization_id != organization_id
        ):
            raise ResourceNotFoundError("AnalyticsDashboard", str(dashboard_id))
        return self.dashboard


class FakeWidgetRepository:
    def __init__(self, widgets: list[SimpleNamespace]) -> None:
        self.widgets = widgets
        self.reordered = False

    async def get_by_id_or_raise(self, widget_id: UUID, organization_id: UUID | None = None):
        for widget in self.widgets:
            if widget.id == widget_id and (
                organization_id is None or widget.dashboard.organization_id == organization_id
            ):
                return widget
        raise ResourceNotFoundError("DashboardWidget", str(widget_id))

    async def get_by_dashboard(self, dashboard_id: UUID, organization_id: UUID | None = None):
        return [
            widget
            for widget in self.widgets
            if widget.dashboard_id == dashboard_id
            and (organization_id is None or widget.dashboard.organization_id == organization_id)
        ]

    async def reorder(self, dashboard_id: UUID, widget_order: list[UUID], organization_id: UUID | None = None):
        self.reordered = True


def build_service() -> AnalyticsService:
    return AnalyticsService(FakeSession())  # type: ignore[arg-type]


@pytest.mark.asyncio
async def test_inventory_analytics_scopes_warehouse_by_organization() -> None:
    organization_id = uuid4()
    stock_repo = FakeStockRepository()
    service = build_service()
    service._stock_repo = stock_repo

    await service.get_inventory_analytics(
        organization_id=organization_id,
        user_id=uuid4(),
        warehouse_id=uuid4(),
    )

    assert stock_repo.organization_id == organization_id


@pytest.mark.asyncio
async def test_create_report_rejects_unknown_report_type() -> None:
    service = build_service()
    report_repo = FakeReportRepository()
    service._report_repo = report_repo

    with pytest.raises(ValidationError):
        await service.create_report(
            organization_id=uuid4(),
            user_id=uuid4(),
            name="Unsupported",
            report_type="unknown",
            config={},
        )

    assert report_repo.created is False


@pytest.mark.asyncio
async def test_get_report_requires_current_organization() -> None:
    report_id = uuid4()
    service = build_service()
    service._report_repo = FakeReportRepository(
        {report_id: SimpleNamespace(id=report_id, organization_id=uuid4())}
    )

    with pytest.raises(ResourceNotFoundError):
        await service.get_report(
            report_id=report_id,
            user_id=uuid4(),
            organization_id=uuid4(),
        )


@pytest.mark.asyncio
async def test_update_widget_requires_current_organization() -> None:
    organization_id = uuid4()
    dashboard = SimpleNamespace(id=uuid4(), organization_id=uuid4())
    widget = SimpleNamespace(id=uuid4(), dashboard_id=dashboard.id, dashboard=dashboard)
    service = build_service()
    service._widget_repo = FakeWidgetRepository([widget])

    with pytest.raises(ResourceNotFoundError):
        await service.update_widget(
            widget_id=widget.id,
            organization_id=organization_id,
            user_id=uuid4(),
            updates={"title": "Revenue"},
        )


@pytest.mark.asyncio
async def test_reorder_widgets_requires_exact_dashboard_widget_set() -> None:
    organization_id = uuid4()
    dashboard = SimpleNamespace(id=uuid4(), organization_id=organization_id)
    widget = SimpleNamespace(
        id=uuid4(),
        dashboard_id=dashboard.id,
        dashboard=dashboard,
        type=WidgetType.KPI,
    )
    widget_repo = FakeWidgetRepository([widget])
    service = build_service()
    service._dashboard_repo = FakeDashboardRepository(dashboard)
    service._widget_repo = widget_repo

    with pytest.raises(ValidationError):
        await service.reorder_widgets(
            dashboard_id=dashboard.id,
            organization_id=organization_id,
            user_id=uuid4(),
            widget_order=[uuid4()],
        )

    assert widget_repo.reordered is False
