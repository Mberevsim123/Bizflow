"""Harden audit trust layer.

Revision ID: c7d4e8a91b20
Revises: b19c4a2f8d63
Create Date: 2026-09-07 00:00:00.000000
"""
from __future__ import annotations

from alembic import op

revision = "c7d4e8a91b20"
down_revision = "b19c4a2f8d63"
branch_labels = None
depends_on = None

_AUDIT_ACTION_VALUES = (
    "LOGIN_FAILED",
    "PASSWORD_RESET",
    "VERIFY",
    "INVITE",
    "ACCEPT",
    "ENABLE",
    "DISABLE",
    "ARCHIVE",
    "RESTORE",
    "RECONCILE",
    "EXECUTE",
    "CONFIGURE",
)

_AUDIT_ENTITY_VALUES = (
    "SUBSCRIPTION",
    "PLAN",
    "LICENSE",
    "FULFILLMENT",
    "STOCK_MOVEMENT",
    "STOCK_TRANSFER",
    "INVENTORY_COUNT",
    "FINANCIAL_PERIOD",
    "INTEGRATION",
    "WEBHOOK",
    "API_KEY",
    "AI_CONVERSATION",
    "AI_TOOL_CALL",
    "AUDIT_LOG",
    "SECURITY_EVENT",
)


def upgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        with op.get_context().autocommit_block():
            for value in _AUDIT_ACTION_VALUES:
                op.execute(f"ALTER TYPE auditaction ADD VALUE IF NOT EXISTS '{value}'")
            for value in _AUDIT_ENTITY_VALUES:
                op.execute(f"ALTER TYPE auditentitytype ADD VALUE IF NOT EXISTS '{value}'")

    op.create_check_constraint(
        "ck_audit_logs_timestamp_not_far_future",
        "audit_logs",
        "timestamp <= created_at",
    )
    op.create_check_constraint(
        "ck_audit_logs_entity_id_required_for_business_entities",
        "audit_logs",
        "entity_id IS NOT NULL OR entity_type IN ('SYSTEM', 'SECURITY_EVENT', 'AUDIT_LOG', 'OTHER')",
    )
    op.create_index(
        "ix_audit_logs_org_entity",
        "audit_logs",
        ["organization_id", "entity_type", "entity_id"],
        unique=False,
    )
    op.create_index(
        "ix_audit_logs_org_user_timestamp",
        "audit_logs",
        ["organization_id", "user_id", "timestamp"],
        unique=False,
    )
    op.create_index(
        "ix_audit_logs_org_action_timestamp",
        "audit_logs",
        ["organization_id", "action", "timestamp"],
        unique=False,
    )

    op.create_check_constraint(
        "ck_audit_changes_field_name_not_blank",
        "audit_changes",
        "char_length(trim(field_name)) > 0",
    )


def downgrade() -> None:
    op.drop_constraint("ck_audit_changes_field_name_not_blank", "audit_changes", type_="check")

    op.drop_index("ix_audit_logs_org_action_timestamp", table_name="audit_logs")
    op.drop_index("ix_audit_logs_org_user_timestamp", table_name="audit_logs")
    op.drop_index("ix_audit_logs_org_entity", table_name="audit_logs")
    op.drop_constraint("ck_audit_logs_entity_id_required_for_business_entities", "audit_logs", type_="check")
    op.drop_constraint("ck_audit_logs_timestamp_not_far_future", "audit_logs", type_="check")
