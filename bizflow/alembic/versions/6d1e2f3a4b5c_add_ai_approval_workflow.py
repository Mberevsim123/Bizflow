"""add ai approval workflow

Revision ID: 6d1e2f3a4b5c
Revises: 3f2a9b8c7d61
Create Date: 2026-10-02 00:00:00.000000
"""
from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "6d1e2f3a4b5c"
down_revision: Union[str, Sequence[str], None] = "3f2a9b8c7d61"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    approval_status = postgresql.ENUM(
        "PENDING",
        "APPROVED",
        "REJECTED",
        "EXPIRED",
        "EXECUTED",
        name="aiapprovalstatus",
        create_type=False,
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
    approval_status.create(op.get_bind(), checkfirst=True)

    op.create_table(
        "ai_approvals",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("organization_id", sa.UUID(), nullable=False),
        sa.Column("business_scope_id", sa.UUID(), nullable=False),
        sa.Column("tool_call_id", sa.UUID(), nullable=False),
        sa.Column("conversation_id", sa.UUID(), nullable=False),
        sa.Column("requested_by_user_id", sa.UUID(), nullable=False),
        sa.Column("approved_by_user_id", sa.UUID(), nullable=True),
        sa.Column("agent_id", sa.String(length=100), nullable=True),
        sa.Column("agent_version", sa.String(length=50), nullable=False),
        sa.Column("request_id", sa.String(length=100), nullable=True),
        sa.Column("proposed_action", sa.String(length=100), nullable=False),
        sa.Column("resource_type", sa.String(length=100), nullable=True),
        sa.Column("resource_id", sa.UUID(), nullable=True),
        sa.Column("arguments", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("risk_level", actionrisk, nullable=False),
        sa.Column("status", approval_status, nullable=False),
        sa.Column("result", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("rejection_reason", sa.Text(), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("executed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("metadata", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["approved_by_user_id"],
            ["users.id"],
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["conversation_id"],
            ["ai_conversations.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["requested_by_user_id"],
            ["users.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["tool_call_id"],
            ["ai_tool_calls.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("tool_call_id", name="uq_ai_approvals_tool_call"),
    )
    op.create_index(
        "ix_ai_approvals_business_scope",
        "ai_approvals",
        ["business_scope_id"],
        unique=False,
    )
    op.create_index(
        "ix_ai_approvals_expires_at",
        "ai_approvals",
        ["expires_at"],
        unique=False,
    )
    op.create_index(
        "ix_ai_approvals_org_created",
        "ai_approvals",
        ["organization_id", "created_at"],
        unique=False,
    )
    op.create_index(
        "ix_ai_approvals_org_status",
        "ai_approvals",
        ["organization_id", "status"],
        unique=False,
    )
    op.create_index(
        "ix_ai_approvals_request_id",
        "ai_approvals",
        ["request_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_ai_approvals_request_id", table_name="ai_approvals")
    op.drop_index("ix_ai_approvals_org_status", table_name="ai_approvals")
    op.drop_index("ix_ai_approvals_org_created", table_name="ai_approvals")
    op.drop_index("ix_ai_approvals_expires_at", table_name="ai_approvals")
    op.drop_index("ix_ai_approvals_business_scope", table_name="ai_approvals")
    op.drop_table("ai_approvals")
    postgresql.ENUM(name="aiapprovalstatus").drop(op.get_bind(), checkfirst=True)
