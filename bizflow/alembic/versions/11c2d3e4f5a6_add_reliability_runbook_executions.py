"""add reliability runbook executions

Revision ID: 11c2d3e4f5a6
Revises: 10b2c3d4e5f6
Create Date: 2026-10-02 00:00:00.000000
"""
from __future__ import annotations

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "11c2d3e4f5a6"
down_revision: str | None = "10b2c3d4e5f6"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    runbook_status_enum = postgresql.ENUM(
        "PENDING",
        "SUCCEEDED",
        "BLOCKED",
        "FAILED",
        name="reliabilityrunbookexecutionstatus",
        create_type=False,
    )
    runbook_risk_enum = postgresql.ENUM(
        "LOW",
        "MEDIUM",
        name="reliabilityrunbookrisk",
        create_type=False,
    )
    runbook_status_enum.create(op.get_bind(), checkfirst=True)
    runbook_risk_enum.create(op.get_bind(), checkfirst=True)

    op.create_table(
        "reliability_runbook_executions",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("organization_id", sa.UUID(), nullable=False),
        sa.Column("incident_id", sa.UUID(), nullable=True),
        sa.Column("requested_by_user_id", sa.UUID(), nullable=True),
        sa.Column("runbook_id", sa.String(length=120), nullable=False),
        sa.Column("status", runbook_status_enum, nullable=False),
        sa.Column("risk", runbook_risk_enum, nullable=False),
        sa.Column("dry_run", sa.Boolean(), nullable=False),
        sa.Column("arguments", sa.JSON(), nullable=False),
        sa.Column("preconditions", sa.JSON(), nullable=False),
        sa.Column("postconditions", sa.JSON(), nullable=False),
        sa.Column("result", sa.JSON(), nullable=False),
        sa.Column("error", sa.Text(), nullable=True),
        sa.Column("audit_log_id", sa.UUID(), nullable=True),
        sa.Column("metadata", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("length(trim(runbook_id)) > 0", name="ck_reliability_runbook_id_not_blank"),
        sa.ForeignKeyConstraint(["audit_log_id"], ["audit_logs.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["incident_id"], ["reliability_incidents.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["requested_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_reliability_runbook_exec_created_at", "reliability_runbook_executions", ["created_at"], unique=False)
    op.create_index("ix_reliability_runbook_exec_org_incident", "reliability_runbook_executions", ["organization_id", "incident_id"], unique=False)
    op.create_index("ix_reliability_runbook_exec_org_runbook", "reliability_runbook_executions", ["organization_id", "runbook_id"], unique=False)
    op.create_index("ix_reliability_runbook_exec_status", "reliability_runbook_executions", ["status"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_reliability_runbook_exec_status", table_name="reliability_runbook_executions")
    op.drop_index("ix_reliability_runbook_exec_org_runbook", table_name="reliability_runbook_executions")
    op.drop_index("ix_reliability_runbook_exec_org_incident", table_name="reliability_runbook_executions")
    op.drop_index("ix_reliability_runbook_exec_created_at", table_name="reliability_runbook_executions")
    op.drop_table("reliability_runbook_executions")
    postgresql.ENUM(name="reliabilityrunbookrisk").drop(op.get_bind(), checkfirst=True)
    postgresql.ENUM(name="reliabilityrunbookexecutionstatus").drop(op.get_bind(), checkfirst=True)
