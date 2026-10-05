"""Add external payment foundation.

Revision ID: f8a2c4d6e9b1
Revises: b7a4f2c1d9e8
Create Date: 2026-09-14 00:00:00.000000
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "f8a2c4d6e9b1"
down_revision = "b7a4f2c1d9e8"
branch_labels = None
depends_on = None


PROVIDERS = "'paystack', 'flutterwave', 'monnify'"
PURPOSES = "'commerce_order', 'bizflow_subscription'"
METHODS = "'card', 'bank_transfer'"
STATUSES = "'pending', 'processing', 'success', 'failed', 'cancelled', 'refunded', 'partially_refunded', 'expired'"
SETTLEMENT_STATUSES = "'pending', 'active', 'disabled', 'failed'"
VERIFICATION_STATUSES = "'unverified', 'pending', 'verified', 'failed'"


def upgrade() -> None:
    op.create_table(
        "payment_transactions",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("organization_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("order_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("subscription_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("billing_invoice_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("provider", sa.String(length=32), nullable=False),
        sa.Column("provider_reference", sa.String(length=128), nullable=True),
        sa.Column("internal_reference", sa.String(length=64), nullable=False),
        sa.Column("payment_method", sa.String(length=32), nullable=False),
        sa.Column("payment_purpose", sa.String(length=48), nullable=False),
        sa.Column("amount", sa.Numeric(precision=14, scale=2), nullable=False),
        sa.Column("currency", sa.String(length=3), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("metadata", sa.JSON(), nullable=True),
        sa.Column("paid_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint(f"provider IN ({PROVIDERS})", name="ck_payment_transactions_provider"),
        sa.CheckConstraint(f"payment_purpose IN ({PURPOSES})", name="ck_payment_transactions_purpose"),
        sa.CheckConstraint(f"payment_method IN ({METHODS})", name="ck_payment_transactions_method"),
        sa.CheckConstraint(f"status IN ({STATUSES})", name="ck_payment_transactions_status"),
        sa.CheckConstraint("amount > 0", name="ck_payment_transactions_amount_positive"),
        sa.ForeignKeyConstraint(["billing_invoice_id"], ["billing_invoices.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["order_id"], ["sales_orders.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["subscription_id"], ["subscriptions.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("internal_reference", name="uq_payment_transactions_internal_reference"),
        sa.UniqueConstraint("provider", "provider_reference", name="uq_payment_transactions_provider_reference"),
    )
    op.create_index("ix_payment_transactions_organization_id", "payment_transactions", ["organization_id"])
    op.create_index("ix_payment_transactions_user_id", "payment_transactions", ["user_id"])
    op.create_index("ix_payment_transactions_order_id", "payment_transactions", ["order_id"])
    op.create_index("ix_payment_transactions_subscription_id", "payment_transactions", ["subscription_id"])
    op.create_index("ix_payment_transactions_status", "payment_transactions", ["status"])
    op.create_index("ix_payment_transactions_purpose_status", "payment_transactions", ["payment_purpose", "status"])
    op.create_index("ix_payment_transactions_created_at", "payment_transactions", ["created_at"])

    op.create_table(
        "payment_attempts",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("transaction_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("provider", sa.String(length=32), nullable=False),
        sa.Column("provider_reference", sa.String(length=128), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("failure_code", sa.String(length=64), nullable=True),
        sa.Column("failure_message", sa.String(length=512), nullable=True),
        sa.Column("attempt_number", sa.Integer(), nullable=False),
        sa.Column("metadata", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint(f"provider IN ({PROVIDERS})", name="ck_payment_attempts_provider"),
        sa.CheckConstraint(f"status IN ({STATUSES})", name="ck_payment_attempts_status"),
        sa.ForeignKeyConstraint(["transaction_id"], ["payment_transactions.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_payment_attempts_transaction_id", "payment_attempts", ["transaction_id"])
    op.create_index("ix_payment_attempts_provider_reference", "payment_attempts", ["provider_reference"])

    op.create_table(
        "payment_provider_events",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("transaction_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("provider", sa.String(length=32), nullable=False),
        sa.Column("provider_event_id", sa.String(length=128), nullable=False),
        sa.Column("event_type", sa.String(length=128), nullable=False),
        sa.Column("provider_reference", sa.String(length=128), nullable=True),
        sa.Column("internal_reference", sa.String(length=64), nullable=True),
        sa.Column("payload", sa.JSON(), nullable=False),
        sa.Column("processed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint(f"provider IN ({PROVIDERS})", name="ck_payment_provider_events_provider"),
        sa.ForeignKeyConstraint(["transaction_id"], ["payment_transactions.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("provider", "provider_event_id", name="uq_payment_provider_events_provider_event"),
    )
    op.create_index("ix_payment_provider_events_transaction_id", "payment_provider_events", ["transaction_id"])
    op.create_index("ix_payment_provider_events_reference", "payment_provider_events", ["internal_reference"])

    op.create_table(
        "organization_payment_configs",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("organization_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("provider", sa.String(length=32), nullable=False),
        sa.Column("provider_merchant_id", sa.String(length=128), nullable=True),
        sa.Column("subaccount_id", sa.String(length=128), nullable=True),
        sa.Column("settlement_status", sa.String(length=32), nullable=False),
        sa.Column("verification_status", sa.String(length=32), nullable=False),
        sa.Column("currency", sa.String(length=3), nullable=False),
        sa.Column("enabled_payment_methods", sa.JSON(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("metadata", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint(f"provider IN ({PROVIDERS})", name="ck_organization_payment_configs_provider"),
        sa.CheckConstraint(f"settlement_status IN ({SETTLEMENT_STATUSES})", name="ck_organization_payment_configs_settlement_status"),
        sa.CheckConstraint(f"verification_status IN ({VERIFICATION_STATUSES})", name="ck_organization_payment_configs_verification_status"),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("organization_id", "provider", "currency", name="uq_organization_payment_configs_org_provider_currency"),
    )
    op.create_index("ix_organization_payment_configs_organization_id", "organization_payment_configs", ["organization_id"])
    op.create_index("ix_org_payment_configs_provider_active", "organization_payment_configs", ["provider", "is_active"])


def downgrade() -> None:
    op.drop_index("ix_org_payment_configs_provider_active", table_name="organization_payment_configs")
    op.drop_index("ix_organization_payment_configs_organization_id", table_name="organization_payment_configs")
    op.drop_table("organization_payment_configs")
    op.drop_index("ix_payment_provider_events_reference", table_name="payment_provider_events")
    op.drop_index("ix_payment_provider_events_transaction_id", table_name="payment_provider_events")
    op.drop_table("payment_provider_events")
    op.drop_index("ix_payment_attempts_provider_reference", table_name="payment_attempts")
    op.drop_index("ix_payment_attempts_transaction_id", table_name="payment_attempts")
    op.drop_table("payment_attempts")
    op.drop_index("ix_payment_transactions_created_at", table_name="payment_transactions")
    op.drop_index("ix_payment_transactions_purpose_status", table_name="payment_transactions")
    op.drop_index("ix_payment_transactions_status", table_name="payment_transactions")
    op.drop_index("ix_payment_transactions_subscription_id", table_name="payment_transactions")
    op.drop_index("ix_payment_transactions_order_id", table_name="payment_transactions")
    op.drop_index("ix_payment_transactions_user_id", table_name="payment_transactions")
    op.drop_index("ix_payment_transactions_organization_id", table_name="payment_transactions")
    op.drop_table("payment_transactions")
