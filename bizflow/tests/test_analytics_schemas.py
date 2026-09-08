from __future__ import annotations

from datetime import datetime, timedelta
from uuid import uuid4

import pytest
from pydantic import ValidationError as PydanticValidationError

from app.modules.analytics.enums import AnalyticsPeriod, ReportFrequency, WidgetType
from app.modules.analytics.schemas import (
    AnalyticsFilterRequest,
    DashboardCreateRequest,
    ReportCreateRequest,
    ReportScheduleCreateRequest,
    ReportScheduleUpdateRequest,
    WidgetCreateRequest,
)


def test_dashboard_and_report_normalize_metadata_aliases() -> None:
    dashboard = DashboardCreateRequest(name="  Executive  ", metadata={"scope": "ops"})
    report = ReportCreateRequest(
        name="  Sales Daily  ",
        type=" SALES ",
        config={"period": "today"},
        metadata={"audience": "owner"},
    )

    assert dashboard.name == "Executive"
    assert dashboard.metadata_ == {"scope": "ops"}
    assert dashboard.model_dump(by_alias=True)["metadata"] == {"scope": "ops"}
    assert report.name == "Sales Daily"
    assert report.type == "sales"
    assert report.metadata_ == {"audience": "owner"}


def test_report_rejects_unsupported_type_and_naive_expiry() -> None:
    with pytest.raises(PydanticValidationError):
        ReportCreateRequest(name="Ops", type="unknown", config={})

    with pytest.raises(PydanticValidationError):
        ReportCreateRequest(
            name="Ops",
            type="sales",
            config={},
            expires_at=datetime.now().replace(microsecond=0),
        )


def test_widget_validates_grid_position_size_and_order() -> None:
    widget = WidgetCreateRequest(
        type=WidgetType.KPI,
        title="  Revenue  ",
        config={"metric": "revenue"},
        position={"x": 1, "y": 2, "extra": 99},
        size={"width": 4, "height": 2},
    )

    assert widget.title == "Revenue"
    assert widget.position == {"x": 1, "y": 2}

    with pytest.raises(PydanticValidationError):
        WidgetCreateRequest(
            type=WidgetType.KPI,
            title="Revenue",
            config={},
            position={"x": -1, "y": 0},
        )

    with pytest.raises(PydanticValidationError):
        WidgetCreateRequest(
            type=WidgetType.KPI,
            title="Revenue",
            config={},
            order=-1,
        )


def test_schedule_validates_frequency_requirements_and_recipients() -> None:
    schedule = ReportScheduleCreateRequest(
        frequency=ReportFrequency.WEEKLY,
        day_of_week=1,
        time="09:30",
        recipients=[" Owner@Example.com ", "owner@example.com"],
    )

    assert schedule.recipients == ["owner@example.com"]

    with pytest.raises(PydanticValidationError):
        ReportScheduleCreateRequest(
            frequency=ReportFrequency.WEEKLY,
            recipients=["owner@example.com"],
        )

    update = ReportScheduleUpdateRequest(recipients=[" Analyst@Example.com "])
    assert update.recipients == ["analyst@example.com"]


def test_custom_filter_requires_timezone_aware_forward_range() -> None:
    now = datetime.now().astimezone().replace(microsecond=0)

    with pytest.raises(PydanticValidationError):
        AnalyticsFilterRequest(
            organization_id=uuid4(),
            period=AnalyticsPeriod.CUSTOM,
            start_date=now,
        )

    with pytest.raises(PydanticValidationError):
        AnalyticsFilterRequest(
            organization_id=uuid4(),
            period=AnalyticsPeriod.CUSTOM,
            start_date=now,
            end_date=now - timedelta(hours=1),
        )
