"""Add organization business scope.

Revision ID: b7a4f2c1d9e8
Revises: a6e3c1f4d8b2
Create Date: 2026-09-13 00:00:00.000000
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "b7a4f2c1d9e8"
down_revision = "a6e3c1f4d8b2"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "organizations",
        sa.Column("business_scope_id", postgresql.UUID(as_uuid=True), nullable=True),
    )
    op.execute("UPDATE organizations SET business_scope_id = id WHERE business_scope_id IS NULL")
    op.alter_column("organizations", "business_scope_id", nullable=False)
    op.create_index("ix_organizations_business_scope_id", "organizations", ["business_scope_id"])
    op.create_index(
        "ix_organizations_business_scope_status",
        "organizations",
        ["business_scope_id", "status"],
    )


def downgrade() -> None:
    op.drop_index("ix_organizations_business_scope_status", table_name="organizations")
    op.drop_index("ix_organizations_business_scope_id", table_name="organizations")
    op.drop_column("organizations", "business_scope_id")
