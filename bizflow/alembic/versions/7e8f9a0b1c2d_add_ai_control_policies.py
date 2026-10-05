"""add ai control policies

Revision ID: 7e8f9a0b1c2d
Revises: 6d1e2f3a4b5c
Create Date: 2026-10-02 00:00:00.000000
"""
from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql


revision: str = "7e8f9a0b1c2d"
down_revision: Union[str, Sequence[str], None] = "6d1e2f3a4b5c"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "ai_control_policies",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("organization_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("ai_enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("analytics_enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("recommendations_enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("catalog_actions_enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("inventory_actions_enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("purchasing_actions_enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("finance_actions_enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("autonomous_actions_enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("metadata", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("organization_id", name="uq_ai_control_policies_org"),
    )
    op.create_index(
        "ix_ai_control_policies_org",
        "ai_control_policies",
        ["organization_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_ai_control_policies_org", table_name="ai_control_policies")
    op.drop_table("ai_control_policies")
