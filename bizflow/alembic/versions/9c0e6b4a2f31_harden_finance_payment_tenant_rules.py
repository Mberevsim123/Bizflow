"""harden finance payment tenant rules

Revision ID: 9c0e6b4a2f31
Revises: 7b3a1c9d4e62
Create Date: 2026-09-06 00:00:00.000000

"""
from __future__ import annotations

from typing import Sequence, Union

from alembic import op


# revision identifiers, used by Alembic.
revision: str = "9c0e6b4a2f31"
down_revision: Union[str, Sequence[str], None] = "7b3a1c9d4e62"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_unique_constraint(
        "uq_receivables_org_id",
        "receivables",
        ["organization_id", "id"],
    )
    op.create_check_constraint(
        "ck_receivables_payment_balance_consistent",
        "receivables",
        "amount_paid <= amount AND balance <= amount AND amount_paid + balance = amount",
    )
    op.create_foreign_key(
        "fk_receivable_payments_receivable_tenant_match",
        "receivable_payments",
        "receivables",
        ["organization_id", "receivable_id"],
        ["organization_id", "id"],
        ondelete="CASCADE",
    )

    op.create_unique_constraint(
        "uq_payables_org_id",
        "payables",
        ["organization_id", "id"],
    )
    op.create_check_constraint(
        "ck_payables_payment_balance_consistent",
        "payables",
        "amount_paid <= amount AND balance <= amount AND amount_paid + balance = amount",
    )
    op.create_foreign_key(
        "fk_payable_payments_payable_tenant_match",
        "payable_payments",
        "payables",
        ["organization_id", "payable_id"],
        ["organization_id", "id"],
        ondelete="CASCADE",
    )


def downgrade() -> None:
    op.drop_constraint(
        "fk_payable_payments_payable_tenant_match",
        "payable_payments",
        type_="foreignkey",
    )
    op.drop_constraint(
        "ck_payables_payment_balance_consistent",
        "payables",
        type_="check",
    )
    op.drop_constraint("uq_payables_org_id", "payables", type_="unique")

    op.drop_constraint(
        "fk_receivable_payments_receivable_tenant_match",
        "receivable_payments",
        type_="foreignkey",
    )
    op.drop_constraint(
        "ck_receivables_payment_balance_consistent",
        "receivables",
        type_="check",
    )
    op.drop_constraint("uq_receivables_org_id", "receivables", type_="unique")
