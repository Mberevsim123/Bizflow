"""add reliability foundation

Revision ID: 8f2d4c6a9b10
Revises: 7e8f9a0b1c2d
Create Date: 2026-10-02 00:00:00.000000
"""
from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "8f2d4c6a9b10"
down_revision: Union[str, Sequence[str], None] = "7e8f9a0b1c2d"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    incident_status = postgresql.ENUM(
        "OPEN",
        "ACKNOWLEDGED",
        "RESOLVED",
        name="incidentstatus",
        create_type=False,
    )
    reliability_severity = postgresql.ENUM(
        "INFO",
        "WARNING",
        "ERROR",
        "CRITICAL",
        name="reliabilityseverity",
        create_type=False,
    )
    reliability_signal_type = postgresql.ENUM(
        "EXCEPTION",
        "LOG",
        "METRIC",
        "TRACE",
        "FAILED_JOB",
        "HEALTH_EVENT",
        name="reliabilitysignaltype",
        create_type=False,
    )
    health_event_status = postgresql.ENUM(
        "HEALTHY",
        "DEGRADED",
        "UNHEALTHY",
        "RECOVERED",
        name="healtheventstatus",
        create_type=False,
    )
    incident_status.create(op.get_bind(), checkfirst=True)
    reliability_severity.create(op.get_bind(), checkfirst=True)
    reliability_signal_type.create(op.get_bind(), checkfirst=True)
    health_event_status.create(op.get_bind(), checkfirst=True)

    op.create_table(
        "reliability_incidents",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("organization_id", sa.UUID(), nullable=False),
        sa.Column("status", incident_status, nullable=False),
        sa.Column("severity", reliability_severity, nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("summary", sa.Text(), nullable=True),
        sa.Column("service_name", sa.String(length=120), nullable=True),
        sa.Column("environment", sa.String(length=80), nullable=True),
        sa.Column("fingerprint", sa.String(length=128), nullable=False),
        sa.Column("correlation_key", sa.String(length=255), nullable=False),
        sa.Column("signal_count", sa.Integer(), nullable=False),
        sa.Column("first_seen_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("acknowledged_by_user_id", sa.UUID(), nullable=True),
        sa.Column("acknowledged_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("resolved_by_user_id", sa.UUID(), nullable=True),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("resolution_note", sa.Text(), nullable=True),
        sa.Column("metadata", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("length(trim(fingerprint)) > 0", name=op.f("ck_reliability_incidents_ck_reliability_incidents_fingerprint_not_blank")),
        sa.CheckConstraint("length(trim(title)) > 0", name=op.f("ck_reliability_incidents_ck_reliability_incidents_title_not_blank")),
        sa.CheckConstraint("signal_count >= 0", name=op.f("ck_reliability_incidents_ck_reliability_incidents_signal_count_nonnegative")),
        sa.ForeignKeyConstraint(["acknowledged_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["resolved_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_reliability_incidents_last_seen_at", "reliability_incidents", ["last_seen_at"], unique=False)
    op.create_index("ix_reliability_incidents_org_fingerprint", "reliability_incidents", ["organization_id", "fingerprint"], unique=False)
    op.create_index("ix_reliability_incidents_org_severity", "reliability_incidents", ["organization_id", "severity"], unique=False)
    op.create_index("ix_reliability_incidents_org_status", "reliability_incidents", ["organization_id", "status"], unique=False)

    op.create_table(
        "reliability_signals",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("organization_id", sa.UUID(), nullable=False),
        sa.Column("incident_id", sa.UUID(), nullable=True),
        sa.Column("ingested_by_user_id", sa.UUID(), nullable=True),
        sa.Column("signal_type", reliability_signal_type, nullable=False),
        sa.Column("severity", reliability_severity, nullable=False),
        sa.Column("source", sa.String(length=120), nullable=False),
        sa.Column("source_event_id", sa.String(length=255), nullable=True),
        sa.Column("service_name", sa.String(length=120), nullable=True),
        sa.Column("environment", sa.String(length=80), nullable=True),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("message", sa.Text(), nullable=True),
        sa.Column("fingerprint", sa.String(length=128), nullable=False),
        sa.Column("correlation_key", sa.String(length=255), nullable=False),
        sa.Column("trace_id", sa.String(length=128), nullable=True),
        sa.Column("span_id", sa.String(length=128), nullable=True),
        sa.Column("job_name", sa.String(length=255), nullable=True),
        sa.Column("job_id", sa.String(length=255), nullable=True),
        sa.Column("exception_type", sa.String(length=255), nullable=True),
        sa.Column("log_level", sa.String(length=40), nullable=True),
        sa.Column("metric_name", sa.String(length=255), nullable=True),
        sa.Column("metric_value", sa.Float(), nullable=True),
        sa.Column("metric_unit", sa.String(length=80), nullable=True),
        sa.Column("health_status", health_event_status, nullable=True),
        sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("payload", sa.JSON(), nullable=False),
        sa.Column("metadata", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("length(trim(fingerprint)) > 0", name=op.f("ck_reliability_signals_ck_reliability_signals_fingerprint_not_blank")),
        sa.CheckConstraint("length(trim(source)) > 0", name=op.f("ck_reliability_signals_ck_reliability_signals_source_not_blank")),
        sa.CheckConstraint("length(trim(title)) > 0", name=op.f("ck_reliability_signals_ck_reliability_signals_title_not_blank")),
        sa.ForeignKeyConstraint(["incident_id"], ["reliability_incidents.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["ingested_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("organization_id", "signal_type", "source", "source_event_id", name="uq_reliability_signals_source_event"),
    )
    op.create_index("ix_reliability_signals_incident_id", "reliability_signals", ["incident_id"], unique=False)
    op.create_index("ix_reliability_signals_observed_at", "reliability_signals", ["observed_at"], unique=False)
    op.create_index("ix_reliability_signals_org_fingerprint", "reliability_signals", ["organization_id", "fingerprint"], unique=False)
    op.create_index("ix_reliability_signals_org_severity", "reliability_signals", ["organization_id", "severity"], unique=False)
    op.create_index("ix_reliability_signals_org_type", "reliability_signals", ["organization_id", "signal_type"], unique=False)
    op.create_index("ix_reliability_signals_trace_id", "reliability_signals", ["trace_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_reliability_signals_trace_id", table_name="reliability_signals")
    op.drop_index("ix_reliability_signals_org_type", table_name="reliability_signals")
    op.drop_index("ix_reliability_signals_org_severity", table_name="reliability_signals")
    op.drop_index("ix_reliability_signals_org_fingerprint", table_name="reliability_signals")
    op.drop_index("ix_reliability_signals_observed_at", table_name="reliability_signals")
    op.drop_index("ix_reliability_signals_incident_id", table_name="reliability_signals")
    op.drop_table("reliability_signals")
    op.drop_index("ix_reliability_incidents_org_status", table_name="reliability_incidents")
    op.drop_index("ix_reliability_incidents_org_severity", table_name="reliability_incidents")
    op.drop_index("ix_reliability_incidents_org_fingerprint", table_name="reliability_incidents")
    op.drop_index("ix_reliability_incidents_last_seen_at", table_name="reliability_incidents")
    op.drop_table("reliability_incidents")
    postgresql.ENUM(name="healtheventstatus").drop(op.get_bind(), checkfirst=True)
    postgresql.ENUM(name="reliabilitysignaltype").drop(op.get_bind(), checkfirst=True)
    postgresql.ENUM(name="reliabilityseverity").drop(op.get_bind(), checkfirst=True)
    postgresql.ENUM(name="incidentstatus").drop(op.get_bind(), checkfirst=True)
