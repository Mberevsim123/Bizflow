"""Harden AI runtime contracts.

Revision ID: e4a7b2c9d6f1
Revises: d2f6a9c3b4e1
Create Date: 2026-09-07 00:00:00.000000
"""
from __future__ import annotations

from alembic import op

revision = "e4a7b2c9d6f1"
down_revision = "d2f6a9c3b4e1"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        DO $$
        BEGIN
            IF EXISTS (SELECT 1 FROM pg_type WHERE typname = 'toolcallstatus')
               AND NOT EXISTS (
                    SELECT 1
                    FROM pg_enum e
                    JOIN pg_type t ON t.oid = e.enumtypid
                    WHERE t.typname = 'toolcallstatus'
                      AND e.enumlabel = 'CANCELLED'
               )
            THEN
                ALTER TYPE toolcallstatus ADD VALUE 'CANCELLED';
            END IF;
        END
        $$;
        """
    )


def downgrade() -> None:
    # PostgreSQL cannot drop an enum value safely without rebuilding every
    # dependent column. Keep downgrade data-safe and preserve existing rows.
    pass
