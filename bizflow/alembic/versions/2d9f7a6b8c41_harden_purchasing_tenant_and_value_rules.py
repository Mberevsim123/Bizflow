"""harden purchasing tenant and value rules

Revision ID: 2d9f7a6b8c41
Revises: 9c0e6b4a2f31
Create Date: 2026-09-06 00:00:00.000000

"""
from __future__ import annotations

from alembic import op


revision = "2d9f7a6b8c41"
down_revision = "9c0e6b4a2f31"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_unique_constraint(
        "uq_purchase_requisitions_org_number",
        "purchase_requisitions",
        ["organization_id", "requisition_number"],
    )
    op.create_check_constraint(
        "ck_purchase_requisitions_priority",
        "purchase_requisitions",
        "priority IN ('low', 'medium', 'high', 'urgent')",
    )
    op.create_check_constraint(
        "ck_purchase_requisition_items_quantity_positive",
        "purchase_requisition_items",
        "quantity > 0",
    )
    op.create_check_constraint(
        "ck_purchase_requisition_items_unit_price_non_negative",
        "purchase_requisition_items",
        "unit_price IS NULL OR unit_price >= 0",
    )
    op.create_check_constraint(
        "ck_purchase_requisition_items_total_non_negative",
        "purchase_requisition_items",
        "total IS NULL OR total >= 0",
    )

    op.create_unique_constraint(
        "uq_purchase_orders_org_number",
        "purchase_orders",
        ["organization_id", "order_number"],
    )
    op.create_check_constraint(
        "ck_purchase_orders_currency_code",
        "purchase_orders",
        "currency ~ '^[A-Z]{3}$'",
    )
    op.create_check_constraint(
        "ck_purchase_orders_exchange_rate_positive",
        "purchase_orders",
        "exchange_rate IS NULL OR exchange_rate > 0",
    )
    op.create_check_constraint(
        "ck_purchase_orders_totals_non_negative",
        "purchase_orders",
        "subtotal >= 0 AND tax_total >= 0 AND discount_total >= 0 AND total >= 0",
    )
    op.create_check_constraint(
        "ck_purchase_order_items_quantity_positive",
        "purchase_order_items",
        "quantity > 0",
    )
    op.create_check_constraint(
        "ck_purchase_order_items_received_returned_non_negative",
        "purchase_order_items",
        "quantity_received >= 0 AND quantity_returned >= 0",
    )
    op.create_check_constraint(
        "ck_purchase_order_items_quantity_progression",
        "purchase_order_items",
        "quantity_returned <= quantity_received AND quantity_received <= quantity",
    )
    op.create_check_constraint(
        "ck_purchase_order_items_unit_price_non_negative",
        "purchase_order_items",
        "unit_price >= 0",
    )
    op.create_check_constraint(
        "ck_purchase_order_items_discount_type",
        "purchase_order_items",
        "discount_type IS NULL OR discount_type IN ('percentage', 'fixed')",
    )
    op.create_check_constraint(
        "ck_purchase_order_items_discount_non_negative",
        "purchase_order_items",
        "discount_value IS NULL OR discount_value >= 0",
    )
    op.create_check_constraint(
        "ck_purchase_order_items_tax_rate_range",
        "purchase_order_items",
        "tax_rate IS NULL OR (tax_rate >= 0 AND tax_rate <= 100)",
    )
    op.create_check_constraint(
        "ck_purchase_order_items_totals_non_negative",
        "purchase_order_items",
        "subtotal >= 0 AND discount_amount >= 0 AND tax_amount >= 0 AND total >= 0",
    )

    op.create_unique_constraint(
        "uq_goods_receipts_org_number",
        "goods_receipts",
        ["organization_id", "receipt_number"],
    )
    op.create_check_constraint(
        "ck_goods_receipt_items_quantity_positive",
        "goods_receipt_items",
        "quantity > 0",
    )
    op.create_check_constraint(
        "ck_goods_receipt_items_money_non_negative",
        "goods_receipt_items",
        "unit_price >= 0 AND total >= 0",
    )

    op.create_unique_constraint(
        "uq_purchase_returns_org_number",
        "purchase_returns",
        ["organization_id", "return_number"],
    )
    op.create_check_constraint(
        "ck_purchase_return_items_quantity_positive",
        "purchase_return_items",
        "quantity > 0",
    )
    op.create_check_constraint(
        "ck_purchase_return_items_money_non_negative",
        "purchase_return_items",
        "unit_price >= 0 AND total >= 0",
    )


def downgrade() -> None:
    op.drop_constraint("ck_purchase_return_items_money_non_negative", "purchase_return_items", type_="check")
    op.drop_constraint("ck_purchase_return_items_quantity_positive", "purchase_return_items", type_="check")
    op.drop_constraint("uq_purchase_returns_org_number", "purchase_returns", type_="unique")

    op.drop_constraint("ck_goods_receipt_items_money_non_negative", "goods_receipt_items", type_="check")
    op.drop_constraint("ck_goods_receipt_items_quantity_positive", "goods_receipt_items", type_="check")
    op.drop_constraint("uq_goods_receipts_org_number", "goods_receipts", type_="unique")

    op.drop_constraint("ck_purchase_order_items_totals_non_negative", "purchase_order_items", type_="check")
    op.drop_constraint("ck_purchase_order_items_tax_rate_range", "purchase_order_items", type_="check")
    op.drop_constraint("ck_purchase_order_items_discount_non_negative", "purchase_order_items", type_="check")
    op.drop_constraint("ck_purchase_order_items_discount_type", "purchase_order_items", type_="check")
    op.drop_constraint("ck_purchase_order_items_unit_price_non_negative", "purchase_order_items", type_="check")
    op.drop_constraint("ck_purchase_order_items_quantity_progression", "purchase_order_items", type_="check")
    op.drop_constraint("ck_purchase_order_items_received_returned_non_negative", "purchase_order_items", type_="check")
    op.drop_constraint("ck_purchase_order_items_quantity_positive", "purchase_order_items", type_="check")
    op.drop_constraint("ck_purchase_orders_totals_non_negative", "purchase_orders", type_="check")
    op.drop_constraint("ck_purchase_orders_exchange_rate_positive", "purchase_orders", type_="check")
    op.drop_constraint("ck_purchase_orders_currency_code", "purchase_orders", type_="check")
    op.drop_constraint("uq_purchase_orders_org_number", "purchase_orders", type_="unique")

    op.drop_constraint("ck_purchase_requisition_items_total_non_negative", "purchase_requisition_items", type_="check")
    op.drop_constraint("ck_purchase_requisition_items_unit_price_non_negative", "purchase_requisition_items", type_="check")
    op.drop_constraint("ck_purchase_requisition_items_quantity_positive", "purchase_requisition_items", type_="check")
    op.drop_constraint("ck_purchase_requisitions_priority", "purchase_requisitions", type_="check")
    op.drop_constraint("uq_purchase_requisitions_org_number", "purchase_requisitions", type_="unique")
