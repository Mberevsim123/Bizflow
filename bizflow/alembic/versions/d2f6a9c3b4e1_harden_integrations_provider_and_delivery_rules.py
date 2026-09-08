"""Harden integrations provider and delivery rules.

Revision ID: d2f6a9c3b4e1
Revises: c7d4e8a91b20
Create Date: 2026-09-07 00:00:00.000000
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "d2f6a9c3b4e1"
down_revision = "c7d4e8a91b20"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_check_constraint(
        "ck_integrations_name_not_blank",
        "integrations",
        "char_length(trim(name)) > 0",
    )
    op.create_check_constraint(
        "ck_integrations_provider_not_blank",
        "integrations",
        "char_length(trim(provider)) > 0",
    )
    op.create_index(
        "ix_integrations_org_type_provider",
        "integrations",
        ["organization_id", "type", "provider"],
        unique=False,
    )
    op.create_unique_constraint(
        "uq_integrations_org_type_provider",
        "integrations",
        ["organization_id", "type", "provider"],
    )

    op.create_check_constraint(
        "ck_integration_configs_key_not_blank",
        "integration_configs",
        "char_length(trim(key)) > 0",
    )
    op.create_check_constraint(
        "ck_integration_configs_value_not_blank",
        "integration_configs",
        "char_length(value) > 0",
    )

    op.create_check_constraint(
        "ck_webhooks_name_not_blank",
        "webhooks",
        "char_length(trim(name)) > 0",
    )
    op.create_check_constraint(
        "ck_webhooks_url_not_blank",
        "webhooks",
        "char_length(trim(url)) > 0",
    )
    op.create_check_constraint(
        "ck_webhooks_retry_count_range",
        "webhooks",
        "retry_count >= 0 AND retry_count <= 10",
    )
    op.create_check_constraint(
        "ck_webhooks_timeout_seconds_range",
        "webhooks",
        "timeout_seconds >= 1 AND timeout_seconds <= 60",
    )

    op.add_column(
        "webhook_deliveries",
        sa.Column("idempotency_key", sa.String(length=255), nullable=True),
    )
    op.create_check_constraint(
        "ck_webhook_deliveries_event_not_blank",
        "webhook_deliveries",
        "char_length(trim(event)) > 0",
    )
    op.create_check_constraint(
        "ck_webhook_deliveries_response_status_range",
        "webhook_deliveries",
        "response_status IS NULL OR (response_status >= 100 AND response_status <= 599)",
    )
    op.create_check_constraint(
        "ck_webhook_deliveries_attempts_non_negative",
        "webhook_deliveries",
        "attempts >= 0",
    )
    op.create_check_constraint(
        "ck_webhook_deliveries_delivered_status",
        "webhook_deliveries",
        "delivered_at IS NULL OR status = 'DELIVERED'",
    )
    op.create_unique_constraint(
        "uq_webhook_deliveries_webhook_idempotency_key",
        "webhook_deliveries",
        ["webhook_id", "idempotency_key"],
    )


def downgrade() -> None:
    op.drop_constraint("uq_webhook_deliveries_webhook_idempotency_key", "webhook_deliveries", type_="unique")
    op.drop_constraint("ck_webhook_deliveries_delivered_status", "webhook_deliveries", type_="check")
    op.drop_constraint("ck_webhook_deliveries_attempts_non_negative", "webhook_deliveries", type_="check")
    op.drop_constraint("ck_webhook_deliveries_response_status_range", "webhook_deliveries", type_="check")
    op.drop_constraint("ck_webhook_deliveries_event_not_blank", "webhook_deliveries", type_="check")
    op.drop_column("webhook_deliveries", "idempotency_key")

    op.drop_constraint("ck_webhooks_timeout_seconds_range", "webhooks", type_="check")
    op.drop_constraint("ck_webhooks_retry_count_range", "webhooks", type_="check")
    op.drop_constraint("ck_webhooks_url_not_blank", "webhooks", type_="check")
    op.drop_constraint("ck_webhooks_name_not_blank", "webhooks", type_="check")

    op.drop_constraint("ck_integration_configs_value_not_blank", "integration_configs", type_="check")
    op.drop_constraint("ck_integration_configs_key_not_blank", "integration_configs", type_="check")

    op.drop_constraint("uq_integrations_org_type_provider", "integrations", type_="unique")
    op.drop_index("ix_integrations_org_type_provider", table_name="integrations")
    op.drop_constraint("ck_integrations_provider_not_blank", "integrations", type_="check")
    op.drop_constraint("ck_integrations_name_not_blank", "integrations", type_="check")
