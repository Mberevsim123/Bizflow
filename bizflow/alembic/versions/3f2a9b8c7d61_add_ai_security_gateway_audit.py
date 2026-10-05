"""Add AI security gateway execution audit.

Revision ID: 3f2a9b8c7d61
Revises: f9b1d2e3c4a5
Create Date: 2026-10-01 00:00:00.000000
"""
from __future__ import annotations

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision = "3f2a9b8c7d61"
down_revision = "f9b1d2e3c4a5"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        DO $$
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'actionrisk') THEN
                CREATE TYPE actionrisk AS ENUM ('READ', 'ANALYTICAL', 'LOW', 'MEDIUM', 'HIGH', 'CRITICAL');
            END IF;
            IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'aiexecutionstatus') THEN
                CREATE TYPE aiexecutionstatus AS ENUM ('RUNNING', 'SUCCESS', 'ERROR', 'UNAUTHORIZED', 'CANCELLED');
            END IF;
        END
        $$;
        """
    )

    actionrisk = postgresql.ENUM(
        "READ",
        "ANALYTICAL",
        "LOW",
        "MEDIUM",
        "HIGH",
        "CRITICAL",
        name="actionrisk",
        create_type=False,
    )
    aiexecutionstatus = postgresql.ENUM(
        "RUNNING",
        "SUCCESS",
        "ERROR",
        "UNAUTHORIZED",
        "CANCELLED",
        name="aiexecutionstatus",
        create_type=False,
    )
    aiprovider = postgresql.ENUM(
        "gemini",
        "openai",
        "anthropic",
        "azure",
        "custom",
        name="aiprovider",
        create_type=False,
    )

    op.create_table(
        "ai_executions",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("request_id", sa.String(length=100), nullable=False),
        sa.Column("organization_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("business_scope_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("conversation_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("agent_id", sa.String(length=100), nullable=False),
        sa.Column("agent_version", sa.String(length=50), nullable=False, server_default="1.0"),
        sa.Column("provider", aiprovider, nullable=True),
        sa.Column("model", sa.String(length=100), nullable=True),
        sa.Column("intent", sa.String(length=255), nullable=False),
        sa.Column("risk_level", actionrisk, nullable=False, server_default="READ"),
        sa.Column("approval_required", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("tools_requested", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column("tools_executed", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column("status", aiexecutionstatus, nullable=False, server_default="RUNNING"),
        sa.Column("duration_ms", sa.Integer(), nullable=True),
        sa.Column("error", sa.Text(), nullable=True),
        sa.Column("metadata", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["conversation_id"], ["ai_conversations.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_ai_executions_agent_status", "ai_executions", ["agent_id", "status"])
    op.create_index("ix_ai_executions_business_scope", "ai_executions", ["business_scope_id"])
    op.create_index("ix_ai_executions_org_created", "ai_executions", ["organization_id", "created_at"])
    op.create_index("ix_ai_executions_request_id", "ai_executions", ["request_id"])

    op.add_column("ai_tool_calls", sa.Column("business_scope_id", postgresql.UUID(as_uuid=True), nullable=True))
    op.add_column("ai_tool_calls", sa.Column("request_id", sa.String(length=100), nullable=True))
    op.add_column("ai_tool_calls", sa.Column("risk_level", actionrisk, nullable=True))
    op.add_column("ai_tool_calls", sa.Column("approval_required", sa.Boolean(), nullable=False, server_default=sa.false()))
    op.create_index("ix_ai_tool_calls_business_scope", "ai_tool_calls", ["business_scope_id"])
    op.create_index("ix_ai_tool_calls_request_id", "ai_tool_calls", ["request_id"])
    op.alter_column("ai_tool_calls", "approval_required", server_default=None)


def downgrade() -> None:
    op.drop_index("ix_ai_tool_calls_request_id", table_name="ai_tool_calls")
    op.drop_index("ix_ai_tool_calls_business_scope", table_name="ai_tool_calls")
    op.drop_column("ai_tool_calls", "approval_required")
    op.drop_column("ai_tool_calls", "risk_level")
    op.drop_column("ai_tool_calls", "request_id")
    op.drop_column("ai_tool_calls", "business_scope_id")

    op.drop_index("ix_ai_executions_request_id", table_name="ai_executions")
    op.drop_index("ix_ai_executions_org_created", table_name="ai_executions")
    op.drop_index("ix_ai_executions_business_scope", table_name="ai_executions")
    op.drop_index("ix_ai_executions_agent_status", table_name="ai_executions")
    op.drop_table("ai_executions")

    op.execute("DROP TYPE IF EXISTS aiexecutionstatus")
    op.execute("DROP TYPE IF EXISTS actionrisk")
