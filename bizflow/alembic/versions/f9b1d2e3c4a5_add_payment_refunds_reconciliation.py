"""Add payment refunds and reconciliation runs.

Revision ID: f9b1d2e3c4a5
Revises: f8a2c4d6e9b1
Create Date: 2026-09-14 00:00:00.000000
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "f9b1d2e3c4a5"
down_revision = "f8a2c4d6e9b1"
branch_labels = None
depends_on = None

PROVIDERS = "'paystack', 'flutterwave', 'monnify'"
REFUND_STATUSES = "'pending', 'processing', 'success', 'failed', 'cancelled'"
RECONCILIATION_STATUSES = "'running', 'success', 'partial_success', 'failed'"


def upgrade() -> None:
    op.create_table(
        "payment_refunds",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("transaction_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("organization_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("provider", sa.String(length=30), nullable=False),
        sa.Column("refund_reference", sa.String(length=100), nullable=False),
        sa.Column("provider_reference", sa.String(length=150), nullable=True),
        sa.Column("amount", sa.Numeric(precision=19, scale=4), nullable=False),
        sa.Column("currency", sa.String(length=3), nullable=False),
        sa.Column("status", sa.String(length=40), nullable=False),
        sa.Column("reason", sa.String(length=255), nullable=True),
        sa.Column("metadata", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("amount > 0", name="ck_payment_refunds_amount_positive"),
        sa.CheckConstraint("char_length(currency) = 3", name="ck_payment_refunds_currency_length"),
        sa.CheckConstraint(f"provider IN ({PROVIDERS})", name="ck_payment_refunds_provider_valid"),
        sa.CheckConstraint(f"status IN ({REFUND_STATUSES})", name="ck_payment_refunds_status_valid"),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["transaction_id"], ["payment_transactions.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("provider", "refund_reference", name="uq_payment_refunds_provider_reference"),
    )
    op.create_index("ix_payment_refunds_transaction_id", "payment_refunds", ["transaction_id"])
    op.create_index("ix_payment_refunds_organization_id", "payment_refunds", ["organization_id"])
    op.create_index("ix_payment_refunds_status", "payment_refunds", ["status"])

    op.create_table(
        "payment_reconciliation_runs",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("organization_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("provider", sa.String(length=30), nullable=True),
        sa.Column("status", sa.String(length=40), nullable=False),
        sa.Column("checked_count", sa.Integer(), nullable=False),
        sa.Column("updated_count", sa.Integer(), nullable=False),
        sa.Column("failed_count", sa.Integer(), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("metadata", sa.JSON(), nullable=True),
        sa.CheckConstraint("checked_count >= 0", name="ck_payment_reconciliation_checked_non_negative"),
        sa.CheckConstraint("updated_count >= 0", name="ck_payment_reconciliation_updated_non_negative"),
        sa.CheckConstraint("failed_count >= 0", name="ck_payment_reconciliation_failed_non_negative"),
        sa.CheckConstraint(f"provider IS NULL OR provider IN ({PROVIDERS})", name="ck_payment_reconciliation_provider_valid"),
        sa.CheckConstraint(f"status IN ({RECONCILIATION_STATUSES})", name="ck_payment_reconciliation_status_valid"),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_payment_reconciliation_runs_organization_id", "payment_reconciliation_runs", ["organization_id"])
    op.create_index("ix_payment_reconciliation_runs_status", "payment_reconciliation_runs", ["status"])
    op.create_index("ix_payment_reconciliation_runs_started_at", "payment_reconciliation_runs", ["started_at"])


def downgrade() -> None:
    op.drop_index("ix_payment_reconciliation_runs_started_at", table_name="payment_reconciliation_runs")
    op.drop_index("ix_payment_reconciliation_runs_status", table_name="payment_reconciliation_runs")
    op.drop_index("ix_payment_reconciliation_runs_organization_id", table_name="payment_reconciliation_runs")
    op.drop_table("payment_reconciliation_runs")
    op.drop_index("ix_payment_refunds_status", table_name="payment_refunds")
    op.drop_index("ix_payment_refunds_organization_id", table_name="payment_refunds")
    op.drop_index("ix_payment_refunds_transaction_id", table_name="payment_refunds")
    op.drop_table("payment_refunds")
