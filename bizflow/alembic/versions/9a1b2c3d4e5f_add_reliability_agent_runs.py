"""add reliability agent runs

Revision ID: 9a1b2c3d4e5f
Revises: 8f2d4c6a9b10
Create Date: 2026-10-02 00:00:00.000000
"""
from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "9a1b2c3d4e5f"
down_revision: Union[str, Sequence[str], None] = "8f2d4c6a9b10"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    run_status = postgresql.ENUM(
        "RUNNING",
        "COMPLETED",
        "FAILED",
        name="reliabilityagentrunstatus",
        create_type=False,
    )
    run_status.create(op.get_bind(), checkfirst=True)

    op.create_table(
        "reliability_agent_runs",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("organization_id", sa.UUID(), nullable=False),
        sa.Column("incident_id", sa.UUID(), nullable=False),
        sa.Column("requested_by_user_id", sa.UUID(), nullable=True),
        sa.Column("status", run_status, nullable=False),
        sa.Column("diagnosis", sa.JSON(), nullable=False),
        sa.Column("root_cause_hypotheses", sa.JSON(), nullable=False),
        sa.Column("source_correlations", sa.JSON(), nullable=False),
        sa.Column("candidate_remediations", sa.JSON(), nullable=False),
        sa.Column("generated_tests", sa.JSON(), nullable=False),
        sa.Column("patch_candidates", sa.JSON(), nullable=False),
        sa.Column("isolated_workspace", sa.String(length=500), nullable=True),
        sa.Column("error", sa.Text(), nullable=True),
        sa.Column("metadata", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["incident_id"], ["reliability_incidents.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["requested_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_reliability_agent_runs_created_at", "reliability_agent_runs", ["created_at"], unique=False)
    op.create_index("ix_reliability_agent_runs_org_incident", "reliability_agent_runs", ["organization_id", "incident_id"], unique=False)
    op.create_index("ix_reliability_agent_runs_status", "reliability_agent_runs", ["status"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_reliability_agent_runs_status", table_name="reliability_agent_runs")
    op.drop_index("ix_reliability_agent_runs_org_incident", table_name="reliability_agent_runs")
    op.drop_index("ix_reliability_agent_runs_created_at", table_name="reliability_agent_runs")
    op.drop_table("reliability_agent_runs")
    postgresql.ENUM(name="reliabilityagentrunstatus").drop(op.get_bind(), checkfirst=True)
