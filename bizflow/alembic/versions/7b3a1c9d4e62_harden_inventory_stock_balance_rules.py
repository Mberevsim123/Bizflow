"""harden inventory stock balance rules

Revision ID: 7b3a1c9d4e62
Revises: 4f9a1d7b2c3e
Create Date: 2026-09-05 00:00:00.000000

"""
from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "7b3a1c9d4e62"
down_revision: Union[str, Sequence[str], None] = "4f9a1d7b2c3e"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_check_constraint(
        "ck_stock_balances_on_hand_non_negative",
        "stock_balances",
        "quantity_on_hand >= 0",
    )
    op.create_check_constraint(
        "ck_stock_balances_reserved_non_negative",
        "stock_balances",
        "quantity_reserved >= 0",
    )
    op.create_check_constraint(
        "ck_stock_balances_ordered_non_negative",
        "stock_balances",
        "quantity_ordered >= 0",
    )
    op.create_check_constraint(
        "ck_stock_balances_available_non_negative",
        "stock_balances",
        "quantity_available >= 0",
    )
    op.create_check_constraint(
        "ck_stock_balances_available_matches_reserved",
        "stock_balances",
        "quantity_available = quantity_on_hand - quantity_reserved",
    )
    op.create_index(
        "uix_stock_balances_base_product",
        "stock_balances",
        ["warehouse_id", "product_id"],
        unique=True,
        postgresql_where=sa.text("variant_id IS NULL"),
    )


def downgrade() -> None:
    op.drop_index("uix_stock_balances_base_product", table_name="stock_balances")
    op.drop_constraint(
        "ck_stock_balances_available_matches_reserved",
        "stock_balances",
        type_="check",
    )
    op.drop_constraint(
        "ck_stock_balances_available_non_negative",
        "stock_balances",
        type_="check",
    )
    op.drop_constraint(
        "ck_stock_balances_ordered_non_negative",
        "stock_balances",
        type_="check",
    )
    op.drop_constraint(
        "ck_stock_balances_reserved_non_negative",
        "stock_balances",
        type_="check",
    )
    op.drop_constraint(
        "ck_stock_balances_on_hand_non_negative",
        "stock_balances",
        type_="check",
    )
