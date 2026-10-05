"""Reliability module SQLAlchemy ORM models."""
from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any
from uuid import UUID, uuid4

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Enum as SQLEnum,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.common.types import PrimaryKey
from app.common.utils import utc_now
from app.core.database import Base
from app.modules.reliability.enums import (
    HealthEventStatus,
    IncidentStatus,
    ReliabilityAgentRunStatus,
    ReliabilityPRRunStatus,
    ReliabilityRunbookExecutionStatus,
    ReliabilityRunbookRisk,
    ReliabilitySeverity,
    ReliabilitySignalType,
)

if TYPE_CHECKING:
    from app.modules.identity.models import User
    from app.modules.organization.models import Organization


class ReliabilityIncident(Base):
    """Correlated reliability incident for one organization."""

    __tablename__ = "reliability_incidents"

    id: Mapped[PrimaryKey] = mapped_column(primary_key=True, default=uuid4)
    organization_id: Mapped[UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
    )
    status: Mapped[IncidentStatus] = mapped_column(
        SQLEnum(IncidentStatus),
        default=IncidentStatus.OPEN,
        nullable=False,
    )
    severity: Mapped[ReliabilitySeverity] = mapped_column(
        SQLEnum(ReliabilitySeverity),
        default=ReliabilitySeverity.WARNING,
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    service_name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    environment: Mapped[str | None] = mapped_column(String(80), nullable=True)
    fingerprint: Mapped[str] = mapped_column(String(128), nullable=False)
    correlation_key: Mapped[str] = mapped_column(String(255), nullable=False)
    signal_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    first_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    last_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    acknowledged_by_user_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    acknowledged_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    resolved_by_user_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    resolution_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    metadata_: Mapped[dict[str, Any] | None] = mapped_column("metadata", JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        onupdate=utc_now,
        nullable=False,
    )

    organization: Mapped["Organization"] = relationship(lazy="selectin", viewonly=True)
    acknowledged_by: Mapped["User | None"] = relationship(
        lazy="selectin",
        viewonly=True,
        foreign_keys=[acknowledged_by_user_id],
    )
    resolved_by: Mapped["User | None"] = relationship(
        lazy="selectin",
        viewonly=True,
        foreign_keys=[resolved_by_user_id],
    )
    signals: Mapped[list["ReliabilitySignal"]] = relationship(
        back_populates="incident",
        lazy="selectin",
    )

    __table_args__ = (
        CheckConstraint("length(trim(title)) > 0", name="ck_reliability_incidents_title_not_blank"),
        CheckConstraint("length(trim(fingerprint)) > 0", name="ck_reliability_incidents_fingerprint_not_blank"),
        CheckConstraint("signal_count >= 0", name="ck_reliability_incidents_signal_count_nonnegative"),
        Index("ix_reliability_incidents_org_status", "organization_id", "status"),
        Index("ix_reliability_incidents_org_severity", "organization_id", "severity"),
        Index("ix_reliability_incidents_org_fingerprint", "organization_id", "fingerprint"),
        Index("ix_reliability_incidents_last_seen_at", "last_seen_at"),
    )


class ReliabilitySignal(Base):
    """Normalized ingested observability signal."""

    __tablename__ = "reliability_signals"

    id: Mapped[PrimaryKey] = mapped_column(primary_key=True, default=uuid4)
    organization_id: Mapped[UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
    )
    incident_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("reliability_incidents.id", ondelete="SET NULL"),
        nullable=True,
    )
    ingested_by_user_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    signal_type: Mapped[ReliabilitySignalType] = mapped_column(
        SQLEnum(ReliabilitySignalType),
        nullable=False,
    )
    severity: Mapped[ReliabilitySeverity] = mapped_column(
        SQLEnum(ReliabilitySeverity),
        default=ReliabilitySeverity.INFO,
        nullable=False,
    )
    source: Mapped[str] = mapped_column(String(120), nullable=False)
    source_event_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    service_name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    environment: Mapped[str | None] = mapped_column(String(80), nullable=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    message: Mapped[str | None] = mapped_column(Text, nullable=True)
    fingerprint: Mapped[str] = mapped_column(String(128), nullable=False)
    correlation_key: Mapped[str] = mapped_column(String(255), nullable=False)
    trace_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    span_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    job_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    job_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    exception_type: Mapped[str | None] = mapped_column(String(255), nullable=True)
    log_level: Mapped[str | None] = mapped_column(String(40), nullable=True)
    metric_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    metric_value: Mapped[float | None] = mapped_column(Float, nullable=True)
    metric_unit: Mapped[str | None] = mapped_column(String(80), nullable=True)
    health_status: Mapped[HealthEventStatus | None] = mapped_column(
        SQLEnum(HealthEventStatus),
        nullable=True,
    )
    observed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    payload: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    metadata_: Mapped[dict[str, Any] | None] = mapped_column("metadata", JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    organization: Mapped["Organization"] = relationship(lazy="selectin", viewonly=True)
    ingested_by: Mapped["User | None"] = relationship(lazy="selectin", viewonly=True)
    incident: Mapped[ReliabilityIncident | None] = relationship(
        back_populates="signals",
        lazy="selectin",
    )

    __table_args__ = (
        CheckConstraint("length(trim(source)) > 0", name="ck_reliability_signals_source_not_blank"),
        CheckConstraint("length(trim(title)) > 0", name="ck_reliability_signals_title_not_blank"),
        CheckConstraint("length(trim(fingerprint)) > 0", name="ck_reliability_signals_fingerprint_not_blank"),
        UniqueConstraint(
            "organization_id",
            "signal_type",
            "source",
            "source_event_id",
            name="uq_reliability_signals_source_event",
        ),
        Index("ix_reliability_signals_org_type", "organization_id", "signal_type"),
        Index("ix_reliability_signals_org_severity", "organization_id", "severity"),
        Index("ix_reliability_signals_org_fingerprint", "organization_id", "fingerprint"),
        Index("ix_reliability_signals_incident_id", "incident_id"),
        Index("ix_reliability_signals_observed_at", "observed_at"),
        Index("ix_reliability_signals_trace_id", "trace_id"),
    )


class ReliabilityAgentRun(Base):
    """Persisted Reliability Agent diagnosis and draft remediation artifacts."""

    __tablename__ = "reliability_agent_runs"

    id: Mapped[PrimaryKey] = mapped_column(primary_key=True, default=uuid4)
    organization_id: Mapped[UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
    )
    incident_id: Mapped[UUID] = mapped_column(
        ForeignKey("reliability_incidents.id", ondelete="CASCADE"),
        nullable=False,
    )
    requested_by_user_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    status: Mapped[ReliabilityAgentRunStatus] = mapped_column(
        SQLEnum(ReliabilityAgentRunStatus),
        default=ReliabilityAgentRunStatus.RUNNING,
        nullable=False,
    )
    diagnosis: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    root_cause_hypotheses: Mapped[list[dict[str, Any]]] = mapped_column(
        JSON,
        default=list,
        nullable=False,
    )
    source_correlations: Mapped[list[dict[str, Any]]] = mapped_column(
        JSON,
        default=list,
        nullable=False,
    )
    candidate_remediations: Mapped[list[dict[str, Any]]] = mapped_column(
        JSON,
        default=list,
        nullable=False,
    )
    generated_tests: Mapped[list[dict[str, Any]]] = mapped_column(
        JSON,
        default=list,
        nullable=False,
    )
    patch_candidates: Mapped[list[dict[str, Any]]] = mapped_column(
        JSON,
        default=list,
        nullable=False,
    )
    isolated_workspace: Mapped[str | None] = mapped_column(String(500), nullable=True)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    metadata_: Mapped[dict[str, Any] | None] = mapped_column("metadata", JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    organization: Mapped["Organization"] = relationship(lazy="selectin", viewonly=True)
    incident: Mapped[ReliabilityIncident] = relationship(lazy="selectin", viewonly=True)
    requested_by: Mapped["User | None"] = relationship(lazy="selectin", viewonly=True)

    __table_args__ = (
        Index("ix_reliability_agent_runs_org_incident", "organization_id", "incident_id"),
        Index("ix_reliability_agent_runs_status", "status"),
        Index("ix_reliability_agent_runs_created_at", "created_at"),
    )


class ReliabilityPRAutomationRun(Base):
    """Persisted PR automation output for a validated Reliability Agent run."""

    __tablename__ = "reliability_pr_automation_runs"

    id: Mapped[PrimaryKey] = mapped_column(primary_key=True, default=uuid4)
    organization_id: Mapped[UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
    )
    incident_id: Mapped[UUID] = mapped_column(
        ForeignKey("reliability_incidents.id", ondelete="CASCADE"),
        nullable=False,
    )
    agent_run_id: Mapped[UUID] = mapped_column(
        ForeignKey("reliability_agent_runs.id", ondelete="CASCADE"),
        nullable=False,
    )
    requested_by_user_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    status: Mapped[ReliabilityPRRunStatus] = mapped_column(
        SQLEnum(ReliabilityPRRunStatus),
        default=ReliabilityPRRunStatus.PREPARING,
        nullable=False,
    )
    branch_name: Mapped[str] = mapped_column(String(255), nullable=False)
    base_branch: Mapped[str] = mapped_column(String(255), nullable=False)
    worktree_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    commit_sha: Mapped[str | None] = mapped_column(String(80), nullable=True)
    pr_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    pr_title: Mapped[str] = mapped_column(String(255), nullable=False)
    pr_body: Mapped[str] = mapped_column(Text, nullable=False)
    files_changed: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list, nullable=False)
    verification_results: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list, nullable=False)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    metadata_: Mapped[dict[str, Any] | None] = mapped_column("metadata", JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    organization: Mapped["Organization"] = relationship(lazy="selectin", viewonly=True)
    incident: Mapped[ReliabilityIncident] = relationship(lazy="selectin", viewonly=True)
    agent_run: Mapped[ReliabilityAgentRun] = relationship(lazy="selectin", viewonly=True)
    requested_by: Mapped["User | None"] = relationship(lazy="selectin", viewonly=True)

    __table_args__ = (
        Index("ix_reliability_pr_runs_org_incident", "organization_id", "incident_id"),
        Index("ix_reliability_pr_runs_agent_run", "agent_run_id"),
        Index("ix_reliability_pr_runs_status", "status"),
        Index("ix_reliability_pr_runs_created_at", "created_at"),
    )


class ReliabilityRunbookExecution(Base):
    """Audited execution record for a registered controlled self-healing runbook."""

    __tablename__ = "reliability_runbook_executions"

    id: Mapped[PrimaryKey] = mapped_column(primary_key=True, default=uuid4)
    organization_id: Mapped[UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
    )
    incident_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("reliability_incidents.id", ondelete="SET NULL"),
        nullable=True,
    )
    requested_by_user_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    runbook_id: Mapped[str] = mapped_column(String(120), nullable=False)
    status: Mapped[ReliabilityRunbookExecutionStatus] = mapped_column(
        SQLEnum(ReliabilityRunbookExecutionStatus),
        default=ReliabilityRunbookExecutionStatus.PENDING,
        nullable=False,
    )
    risk: Mapped[ReliabilityRunbookRisk] = mapped_column(
        SQLEnum(ReliabilityRunbookRisk),
        nullable=False,
    )
    dry_run: Mapped[bool] = mapped_column(default=True, nullable=False)
    arguments: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    preconditions: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list, nullable=False)
    postconditions: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list, nullable=False)
    result: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    audit_log_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("audit_logs.id", ondelete="SET NULL"),
        nullable=True,
    )
    metadata_: Mapped[dict[str, Any] | None] = mapped_column("metadata", JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    organization: Mapped["Organization"] = relationship(lazy="selectin", viewonly=True)
    incident: Mapped[ReliabilityIncident | None] = relationship(lazy="selectin", viewonly=True)
    requested_by: Mapped["User | None"] = relationship(lazy="selectin", viewonly=True)

    __table_args__ = (
        CheckConstraint("length(trim(runbook_id)) > 0", name="ck_reliability_runbook_id_not_blank"),
        Index("ix_reliability_runbook_exec_org_runbook", "organization_id", "runbook_id"),
        Index("ix_reliability_runbook_exec_org_incident", "organization_id", "incident_id"),
        Index("ix_reliability_runbook_exec_status", "status"),
        Index("ix_reliability_runbook_exec_created_at", "created_at"),
    )
