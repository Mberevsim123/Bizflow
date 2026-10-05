"""add reliability pr automation

Revision ID: 10b2c3d4e5f6
Revises: 9a1b2c3d4e5f
Create Date: 2026-10-02 00:00:00.000000
"""
from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "10b2c3d4e5f6"
down_revision: Union[str, Sequence[str], None] = "9a1b2c3d4e5f"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pr_status = postgresql.ENUM(
        "PREPARING",
        "VERIFICATION_FAILED",
        "PR_READY",
        "PR_OPENED",
        "FAILED",
        name="reliabilityprrunstatus",
        create_type=False,
    )
    pr_status.create(op.get_bind(), checkfirst=True)
    op.create_table(
        "reliability_pr_automation_runs",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("organization_id", sa.UUID(), nullable=False),
        sa.Column("incident_id", sa.UUID(), nullable=False),
        sa.Column("agent_run_id", sa.UUID(), nullable=False),
        sa.Column("requested_by_user_id", sa.UUID(), nullable=True),
        sa.Column("status", pr_status, nullable=False),
        sa.Column("branch_name", sa.String(length=255), nullable=False),
        sa.Column("base_branch", sa.String(length=255), nullable=False),
        sa.Column("worktree_path", sa.String(length=500), nullable=True),
        sa.Column("commit_sha", sa.String(length=80), nullable=True),
        sa.Column("pr_url", sa.String(length=500), nullable=True),
        sa.Column("pr_title", sa.String(length=255), nullable=False),
        sa.Column("pr_body", sa.Text(), nullable=False),
        sa.Column("files_changed", sa.JSON(), nullable=False),
        sa.Column("verification_results", sa.JSON(), nullable=False),
        sa.Column("error", sa.Text(), nullable=True),
        sa.Column("metadata", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["agent_run_id"], ["reliability_agent_runs.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["incident_id"], ["reliability_incidents.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["requested_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_reliability_pr_runs_agent_run", "reliability_pr_automation_runs", ["agent_run_id"], unique=False)
    op.create_index("ix_reliability_pr_runs_created_at", "reliability_pr_automation_runs", ["created_at"], unique=False)
    op.create_index("ix_reliability_pr_runs_org_incident", "reliability_pr_automation_runs", ["organization_id", "incident_id"], unique=False)
    op.create_index("ix_reliability_pr_runs_status", "reliability_pr_automation_runs", ["status"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_reliability_pr_runs_status", table_name="reliability_pr_automation_runs")
    op.drop_index("ix_reliability_pr_runs_org_incident", table_name="reliability_pr_automation_runs")
    op.drop_index("ix_reliability_pr_runs_created_at", table_name="reliability_pr_automation_runs")
    op.drop_index("ix_reliability_pr_runs_agent_run", table_name="reliability_pr_automation_runs")
    op.drop_table("reliability_pr_automation_runs")
    postgresql.ENUM(name="reliabilityprrunstatus").drop(op.get_bind(), checkfirst=True)
