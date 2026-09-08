"""Analytics module SQLAlchemy ORM models.

Defines the database schema for analytics, reporting, and dashboards.
"""
from __future__ import annotations

from calendar import monthrange
from datetime import datetime
from typing import TYPE_CHECKING, Any, Optional
from uuid import UUID, uuid4
from datetime import timedelta

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    Enum as SQLEnum,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.common.types import PrimaryKey
from app.common.utils import utc_now
from app.core.database import Base
from app.modules.analytics.enums import (
    ReportFormat,
    ReportFrequency,
    ReportStatus,
    WidgetType,
)

if TYPE_CHECKING:
    from app.modules.organization.models import Organization


class AnalyticsReport(Base):
    __tablename__ = "analytics_reports"

    id: Mapped[PrimaryKey] = mapped_column(
        primary_key=True,
        default=uuid4,
        doc="Unique report identifier",
    )
    organization_id: Mapped[UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        doc="Organization ID",
    )
    name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        doc="Report name",
    )
    description: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        doc="Report description",
    )
    type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        doc="Report type",
    )
    config: Mapped[dict[str, Any]] = mapped_column(
        JSON,
        default=dict,
        nullable=False,
        doc="Report configuration",
    )
    status: Mapped[ReportStatus] = mapped_column(
        SQLEnum(ReportStatus),
        default=ReportStatus.PENDING,
        nullable=False,
        doc="Report status",
    )
    generated_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        doc="Generation timestamp",
    )
    expires_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        doc="Expiration timestamp",
    )
    data: Mapped[Optional[dict[str, Any]]] = mapped_column(
        JSON,
        nullable=True,
        doc="Report data",
    )
    metadata_: Mapped[Optional[dict[str, Any]]] = mapped_column(
        JSON,
        nullable=True,
        doc="Additional metadata",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
        doc="Creation timestamp",
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        onupdate=utc_now,
        nullable=False,
        doc="Last update timestamp",
    )

    # Relationships
    organization: Mapped["Organization"] = relationship(
        lazy="selectin",
        viewonly=True,
    )
    schedules: Mapped[list["ReportSchedule"]] = relationship(
        back_populates="report",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    exports: Mapped[list["ReportExport"]] = relationship(
        back_populates="report",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    __table_args__ = (
        CheckConstraint("length(trim(name)) > 0", name="ck_analytics_reports_name_not_blank"),
        CheckConstraint("length(trim(type)) > 0", name="ck_analytics_reports_type_not_blank"),
        CheckConstraint(
            "expires_at IS NULL OR generated_at IS NULL OR expires_at > generated_at",
            name="ck_analytics_reports_expires_after_generated",
        ),
        Index("ix_analytics_reports_organization_id", "organization_id"),
        Index("ix_analytics_reports_type", "type"),
        Index("ix_analytics_reports_status", "status"),
        Index("ix_analytics_reports_created_at", "created_at"),
    )

    @classmethod
    def create(
        cls,
        organization_id: UUID,
        name: str,
        type: str,
        **kwargs: Any,
    ) -> "AnalyticsReport":
        """Create a new report instance."""
        return cls(
            organization_id=organization_id,
            name=name.strip(),
            type=type,
            **kwargs,
        )

    def complete(self, data: dict[str, Any]) -> None:
        """Mark the report as completed."""
        self.status = ReportStatus.COMPLETED
        self.data = data
        self.generated_at = utc_now()

    def fail(self, error: str) -> None:
        """Mark the report as failed."""
        self.status = ReportStatus.FAILED
        if self.metadata_ is None:
            self.metadata_ = {}
        self.metadata_["error"] = error

    def __repr__(self) -> str:
        return f"<AnalyticsReport(id={self.id}, name={self.name}, type={self.type})>"


class ReportSchedule(Base):
    __tablename__ = "report_schedules"

    id: Mapped[PrimaryKey] = mapped_column(
        primary_key=True,
        default=uuid4,
        doc="Unique schedule identifier",
    )
    report_id: Mapped[UUID] = mapped_column(
        ForeignKey("analytics_reports.id", ondelete="CASCADE"),
        nullable=False,
        doc="Report ID",
    )
    frequency: Mapped[ReportFrequency] = mapped_column(
        SQLEnum(ReportFrequency),
        nullable=False,
        doc="Schedule frequency",
    )
    day_of_week: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
        doc="Day of week for weekly schedules (0-6)",
    )
    day_of_month: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
        doc="Day of month for monthly schedules (1-31)",
    )
    time: Mapped[Optional[str]] = mapped_column(
        String(8),
        nullable=True,
        doc="Time of day (HH:MM)",
    )
    recipients: Mapped[list[str]] = mapped_column(
        JSON,
        default=list,
        nullable=False,
        doc="List of recipient emails",
    )
    format: Mapped[ReportFormat] = mapped_column(
        SQLEnum(ReportFormat),
        default=ReportFormat.PDF,
        nullable=False,
        doc="Export format",
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
        doc="Whether the schedule is active",
    )
    last_run_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        doc="Last run timestamp",
    )
    next_run_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        doc="Next run timestamp",
    )
    metadata_: Mapped[Optional[dict[str, Any]]] = mapped_column(
        JSON,
        nullable=True,
        doc="Additional metadata",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
        doc="Creation timestamp",
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        onupdate=utc_now,
        nullable=False,
        doc="Last update timestamp",
    )

    # Relationships
    report: Mapped["AnalyticsReport"] = relationship(
        back_populates="schedules",
        lazy="selectin",
    )

    __table_args__ = (
        CheckConstraint(
            "day_of_week IS NULL OR (day_of_week >= 0 AND day_of_week <= 6)",
            name="ck_report_schedules_day_of_week_range",
        ),
        CheckConstraint(
            "day_of_month IS NULL OR (day_of_month >= 1 AND day_of_month <= 31)",
            name="ck_report_schedules_day_of_month_range",
        ),
        CheckConstraint(
            "time IS NULL OR length(time) = 5",
            name="ck_report_schedules_time_length",
        ),
        CheckConstraint(
            "next_run_at IS NULL OR last_run_at IS NULL OR next_run_at > last_run_at",
            name="ck_report_schedules_next_after_last",
        ),
        Index("ix_report_schedules_report_id", "report_id"),
        Index("ix_report_schedules_is_active", "is_active"),
        Index("ix_report_schedules_next_run_at", "next_run_at"),
    )

    @classmethod
    def create(
        cls,
        report_id: UUID,
        frequency: ReportFrequency,
        **kwargs: Any,
    ) -> "ReportSchedule":
        """Create a new schedule instance."""
        return cls(
            report_id=report_id,
            frequency=frequency,
            **kwargs,
        )

    def calculate_next_run(self) -> Optional[datetime]:
        """Calculate the next run time."""
        now = utc_now()

        def apply_time(value: datetime) -> datetime:
            if not self.time:
                return value.replace(hour=0, minute=0, second=0, microsecond=0)
            hour, minute = map(int, self.time.split(":"))
            return value.replace(hour=hour, minute=minute, second=0, microsecond=0)

        def add_months(value: datetime, months: int) -> datetime:
            month = value.month - 1 + months
            year = value.year + month // 12
            month = month % 12 + 1
            day = min(value.day, monthrange(year, month)[1])
            return value.replace(year=year, month=month, day=day)

        if self.frequency == ReportFrequency.DAILY:
            next_run = apply_time(now)
            if next_run <= now:
                next_run = next_run + timedelta(days=1)

        elif self.frequency == ReportFrequency.WEEKLY:
            day_of_week = self.day_of_week if self.day_of_week is not None else now.weekday()
            days_ahead = day_of_week - now.weekday()
            if days_ahead <= 0:
                days_ahead += 7
            next_run = apply_time(now + timedelta(days=days_ahead))

        elif self.frequency == ReportFrequency.MONTHLY:
            day = self.day_of_month or now.day
            next_day = min(day, monthrange(now.year, now.month)[1])
            next_run = apply_time(now.replace(day=next_day))
            if next_run <= now:
                next_month = add_months(now, 1)
                next_day = min(day, monthrange(next_month.year, next_month.month)[1])
                next_run = apply_time(next_month.replace(day=next_day))
        elif self.frequency == ReportFrequency.QUARTERLY:
            next_run = apply_time(add_months(now, 3))
        elif self.frequency == ReportFrequency.YEARLY:
            next_run = apply_time(add_months(now, 12))
        else:
            next_run = now + timedelta(days=30)

        return next_run

    def __repr__(self) -> str:
        return f"<ReportSchedule(id={self.id}, frequency={self.frequency})>"


class ReportExport(Base):
    
    __tablename__ = "report_exports"

    id: Mapped[PrimaryKey] = mapped_column(
        primary_key=True,
        default=uuid4,
        doc="Unique export identifier",
    )
    report_id: Mapped[UUID] = mapped_column(
        ForeignKey("analytics_reports.id", ondelete="CASCADE"),
        nullable=False,
        doc="Report ID",
    )
    format: Mapped[ReportFormat] = mapped_column(
        SQLEnum(ReportFormat),
        nullable=False,
        doc="Export format",
    )
    file_key: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        doc="Storage file key",
    )
    file_size: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
        doc="File size in bytes",
    )
    url: Mapped[Optional[str]] = mapped_column(
        String(512),
        nullable=True,
        doc="Download URL",
    )
    expires_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        doc="Expiration timestamp",
    )
    downloaded_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        doc="Download timestamp",
    )
    download_count: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
        doc="Number of downloads",
    )
    metadata_: Mapped[Optional[dict[str, Any]]] = mapped_column(
        JSON,
        nullable=True,
        doc="Additional metadata",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
        doc="Creation timestamp",
    )

    # Relationships
    report: Mapped["AnalyticsReport"] = relationship(
        back_populates="exports",
        lazy="selectin",
    )

    __table_args__ = (
        CheckConstraint("length(trim(file_key)) > 0", name="ck_report_exports_file_key_not_blank"),
        CheckConstraint("file_size IS NULL OR file_size >= 0", name="ck_report_exports_file_size_non_negative"),
        CheckConstraint("download_count >= 0", name="ck_report_exports_download_count_non_negative"),
        Index("ix_report_exports_report_id", "report_id"),
        Index("ix_report_exports_format", "format"),
        Index("ix_report_exports_created_at", "created_at"),
    )

    @classmethod
    def create(
        cls,
        report_id: UUID,
        format: ReportFormat,
        file_key: str,
        **kwargs: Any,
    ) -> "ReportExport":
        """Create a new export instance."""
        return cls(
            report_id=report_id,
            format=format,
            file_key=file_key,
            **kwargs,
        )

    def record_download(self) -> None:
        """Record a download."""
        self.download_count += 1
        self.downloaded_at = utc_now()

    def __repr__(self) -> str:
        return f"<ReportExport(id={self.id}, format={self.format})>"


class AnalyticsDashboard(Base):
    __tablename__ = "analytics_dashboards"

    id: Mapped[PrimaryKey] = mapped_column(
        primary_key=True,
        default=uuid4,
        doc="Unique dashboard identifier",
    )
    organization_id: Mapped[UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        doc="Organization ID",
    )
    name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        doc="Dashboard name",
    )
    description: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        doc="Dashboard description",
    )
    layout: Mapped[dict[str, Any]] = mapped_column(
        JSON,
        default=dict,
        nullable=False,
        doc="Layout configuration",
    )
    is_default: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
        doc="Whether this is the default dashboard",
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
        doc="Whether the dashboard is active",
    )
    metadata_: Mapped[Optional[dict[str, Any]]] = mapped_column(
        JSON,
        nullable=True,
        doc="Additional metadata",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
        doc="Creation timestamp",
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        onupdate=utc_now,
        nullable=False,
        doc="Last update timestamp",
    )

    # Relationships
    organization: Mapped["Organization"] = relationship(
        lazy="selectin",
        viewonly=True,
    )
    widgets: Mapped[list["DashboardWidget"]] = relationship(
        back_populates="dashboard",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    __table_args__ = (
        CheckConstraint("length(trim(name)) > 0", name="ck_analytics_dashboards_name_not_blank"),
        Index("ix_analytics_dashboards_organization_id", "organization_id"),
        Index("ix_analytics_dashboards_is_default", "is_default"),
        Index("ix_analytics_dashboards_is_active", "is_active"),
    )

    @classmethod
    def create(
        cls,
        organization_id: UUID,
        name: str,
        **kwargs: Any,
    ) -> "AnalyticsDashboard":
        """Create a new dashboard instance."""
        return cls(
            organization_id=organization_id,
            name=name.strip(),
            **kwargs,
        )

    def __repr__(self) -> str:
        return f"<AnalyticsDashboard(id={self.id}, name={self.name})>"


class DashboardWidget(Base):
    """Dashboard widget model.

    Attributes:
        id: Unique widget identifier.
        dashboard_id: Dashboard ID.
        type: Widget type.
        title: Widget title.
        config: Widget configuration.
        position: Widget position.
        size: Widget size.
        order: Display order.
        metadata: Additional metadata.
        created_at: Creation timestamp.
        updated_at: Last update timestamp.
    """

    __tablename__ = "dashboard_widgets"

    id: Mapped[PrimaryKey] = mapped_column(
        primary_key=True,
        default=uuid4,
        doc="Unique widget identifier",
    )
    dashboard_id: Mapped[UUID] = mapped_column(
        ForeignKey("analytics_dashboards.id", ondelete="CASCADE"),
        nullable=False,
        doc="Dashboard ID",
    )
    type: Mapped[WidgetType] = mapped_column(
        SQLEnum(WidgetType),
        nullable=False,
        doc="Widget type",
    )
    title: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        doc="Widget title",
    )
    config: Mapped[dict[str, Any]] = mapped_column(
        JSON,
        default=dict,
        nullable=False,
        doc="Widget configuration",
    )
    position: Mapped[dict[str, int]] = mapped_column(
        JSON,
        default=dict,
        nullable=False,
        doc="Widget position (x, y)",
    )
    size: Mapped[dict[str, int]] = mapped_column(
        JSON,
        default=lambda: {"width": 6, "height": 4},
        nullable=False,
        doc="Widget size (width, height)",
    )
    order: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
        doc="Display order",
    )
    metadata_: Mapped[Optional[dict[str, Any]]] = mapped_column(
        JSON,
        nullable=True,
        doc="Additional metadata",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
        doc="Creation timestamp",
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        onupdate=utc_now,
        nullable=False,
        doc="Last update timestamp",
    )

    # Relationships
    dashboard: Mapped["AnalyticsDashboard"] = relationship(
        back_populates="widgets",
        lazy="selectin",
    )

    __table_args__ = (
        CheckConstraint("length(trim(title)) > 0", name="ck_dashboard_widgets_title_not_blank"),
        CheckConstraint('"order" >= 0', name="ck_dashboard_widgets_order_non_negative"),
        Index("ix_dashboard_widgets_dashboard_id", "dashboard_id"),
        Index("ix_dashboard_widgets_type", "type"),
        Index("ix_dashboard_widgets_order", "order"),
    )

    @classmethod
    def create(
        cls,
        dashboard_id: UUID,
        type: WidgetType,
        title: str,
        **kwargs: Any,
    ) -> "DashboardWidget":
        """Create a new widget instance."""
        return cls(
            dashboard_id=dashboard_id,
            type=type,
            title=title.strip(),
            **kwargs,
        )

    def __repr__(self) -> str:
        return f"<DashboardWidget(id={self.id}, type={self.type}, title={self.title})>"
