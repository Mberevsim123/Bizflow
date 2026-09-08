"""Harden sales tenant and value rules.

Revision ID: 6a8c1f0d5e92
Revises: 2d9f7a6b8c41
Create Date: 2026-09-06 00:00:00.000000
"""
from __future__ import annotations

from alembic import op

revision = "6a8c1f0d5e92"
down_revision = "2d9f7a6b8c41"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_unique_constraint("uq_sales_quotations_org_number", "sales_quotations", ["organization_id", "quotation_number"])
    op.create_check_constraint("ck_sales_quotations_currency_length", "sales_quotations", "char_length(currency) = 3")
    op.create_check_constraint("ck_sales_quotations_exchange_rate_positive", "sales_quotations", "exchange_rate IS NULL OR exchange_rate > 0")
    op.create_check_constraint("ck_sales_quotations_subtotal_non_negative", "sales_quotations", "subtotal >= 0")
    op.create_check_constraint("ck_sales_quotations_tax_total_non_negative", "sales_quotations", "tax_total >= 0")
    op.create_check_constraint("ck_sales_quotations_discount_total_non_negative", "sales_quotations", "discount_total >= 0")
    op.create_check_constraint("ck_sales_quotations_total_non_negative", "sales_quotations", "total >= 0")

    op.create_check_constraint("ck_sales_quotation_items_quantity_positive", "sales_quotation_items", "quantity > 0")
    op.create_check_constraint("ck_sales_quotation_items_unit_price_non_negative", "sales_quotation_items", "unit_price >= 0")
    op.create_check_constraint("ck_sales_quotation_items_discount_value_non_negative", "sales_quotation_items", "discount_value IS NULL OR discount_value >= 0")
    op.create_check_constraint("ck_sales_quotation_items_tax_rate_range", "sales_quotation_items", "tax_rate IS NULL OR (tax_rate >= 0 AND tax_rate <= 100)")
    op.create_check_constraint("ck_sales_quotation_items_subtotal_non_negative", "sales_quotation_items", "subtotal >= 0")
    op.create_check_constraint("ck_sales_quotation_items_discount_amount_non_negative", "sales_quotation_items", "discount_amount >= 0")
    op.create_check_constraint("ck_sales_quotation_items_tax_amount_non_negative", "sales_quotation_items", "tax_amount >= 0")
    op.create_check_constraint("ck_sales_quotation_items_total_non_negative", "sales_quotation_items", "total >= 0")

    op.create_unique_constraint("uq_sales_orders_org_number", "sales_orders", ["organization_id", "order_number"])
    op.create_check_constraint("ck_sales_orders_currency_length", "sales_orders", "char_length(currency) = 3")
    op.create_check_constraint("ck_sales_orders_exchange_rate_positive", "sales_orders", "exchange_rate IS NULL OR exchange_rate > 0")
    op.create_check_constraint("ck_sales_orders_subtotal_non_negative", "sales_orders", "subtotal >= 0")
    op.create_check_constraint("ck_sales_orders_tax_total_non_negative", "sales_orders", "tax_total >= 0")
    op.create_check_constraint("ck_sales_orders_discount_total_non_negative", "sales_orders", "discount_total >= 0")
    op.create_check_constraint("ck_sales_orders_total_non_negative", "sales_orders", "total >= 0")
    op.create_check_constraint("ck_sales_orders_paid_amount_non_negative", "sales_orders", "paid_amount >= 0")
    op.create_check_constraint("ck_sales_orders_balance_due_non_negative", "sales_orders", "balance_due >= 0")
    op.create_check_constraint("ck_sales_orders_paid_not_above_total", "sales_orders", "paid_amount <= total")

    op.create_check_constraint("ck_sales_order_items_quantity_positive", "sales_order_items", "quantity > 0")
    op.create_check_constraint("ck_sales_order_items_quantity_shipped_non_negative", "sales_order_items", "quantity_shipped >= 0")
    op.create_check_constraint("ck_sales_order_items_quantity_invoiced_non_negative", "sales_order_items", "quantity_invoiced >= 0")
    op.create_check_constraint("ck_sales_order_items_quantity_shipped_not_above_quantity", "sales_order_items", "quantity_shipped <= quantity")
    op.create_check_constraint("ck_sales_order_items_quantity_invoiced_not_above_quantity", "sales_order_items", "quantity_invoiced <= quantity")
    op.create_check_constraint("ck_sales_order_items_unit_price_non_negative", "sales_order_items", "unit_price >= 0")
    op.create_check_constraint("ck_sales_order_items_discount_value_non_negative", "sales_order_items", "discount_value IS NULL OR discount_value >= 0")
    op.create_check_constraint("ck_sales_order_items_tax_rate_range", "sales_order_items", "tax_rate IS NULL OR (tax_rate >= 0 AND tax_rate <= 100)")
    op.create_check_constraint("ck_sales_order_items_subtotal_non_negative", "sales_order_items", "subtotal >= 0")
    op.create_check_constraint("ck_sales_order_items_discount_amount_non_negative", "sales_order_items", "discount_amount >= 0")
    op.create_check_constraint("ck_sales_order_items_tax_amount_non_negative", "sales_order_items", "tax_amount >= 0")
    op.create_check_constraint("ck_sales_order_items_total_non_negative", "sales_order_items", "total >= 0")

    op.create_unique_constraint("uq_invoices_org_number", "invoices", ["organization_id", "invoice_number"])
    op.create_check_constraint("ck_invoices_currency_length", "invoices", "char_length(currency) = 3")
    op.create_check_constraint("ck_invoices_exchange_rate_positive", "invoices", "exchange_rate IS NULL OR exchange_rate > 0")
    op.create_check_constraint("ck_invoices_subtotal_non_negative", "invoices", "subtotal >= 0")
    op.create_check_constraint("ck_invoices_tax_total_non_negative", "invoices", "tax_total >= 0")
    op.create_check_constraint("ck_invoices_discount_total_non_negative", "invoices", "discount_total >= 0")
    op.create_check_constraint("ck_invoices_total_non_negative", "invoices", "total >= 0")
    op.create_check_constraint("ck_invoices_paid_amount_non_negative", "invoices", "paid_amount >= 0")
    op.create_check_constraint("ck_invoices_balance_due_non_negative", "invoices", "balance_due >= 0")
    op.create_check_constraint("ck_invoices_paid_not_above_total", "invoices", "paid_amount <= total")

    op.create_check_constraint("ck_invoice_items_quantity_positive", "invoice_items", "quantity > 0")
    op.create_check_constraint("ck_invoice_items_unit_price_non_negative", "invoice_items", "unit_price >= 0")
    op.create_check_constraint("ck_invoice_items_discount_value_non_negative", "invoice_items", "discount_value IS NULL OR discount_value >= 0")
    op.create_check_constraint("ck_invoice_items_tax_rate_range", "invoice_items", "tax_rate IS NULL OR (tax_rate >= 0 AND tax_rate <= 100)")
    op.create_check_constraint("ck_invoice_items_subtotal_non_negative", "invoice_items", "subtotal >= 0")
    op.create_check_constraint("ck_invoice_items_discount_amount_non_negative", "invoice_items", "discount_amount >= 0")
    op.create_check_constraint("ck_invoice_items_tax_amount_non_negative", "invoice_items", "tax_amount >= 0")
    op.create_check_constraint("ck_invoice_items_total_non_negative", "invoice_items", "total >= 0")

    op.create_unique_constraint("uq_order_fulfillments_org_number", "order_fulfillments", ["organization_id", "fulfillment_number"])
    op.create_check_constraint("ck_order_fulfillments_shipping_cost_non_negative", "order_fulfillments", "shipping_cost IS NULL OR shipping_cost >= 0")
    op.create_check_constraint(
        "ck_order_fulfillments_status_timestamps",
        "order_fulfillments",
        "(status != 'SHIPPED' OR shipped_at IS NOT NULL) AND "
        "(status != 'DELIVERED' OR (shipped_at IS NOT NULL AND delivered_at IS NOT NULL))",
    )

    op.create_check_constraint("ck_fulfillment_items_quantity_positive", "fulfillment_items", "quantity > 0")


def downgrade() -> None:
    op.drop_constraint("ck_fulfillment_items_quantity_positive", "fulfillment_items", type_="check")

    op.drop_constraint("ck_order_fulfillments_status_timestamps", "order_fulfillments", type_="check")
    op.drop_constraint("ck_order_fulfillments_shipping_cost_non_negative", "order_fulfillments", type_="check")
    op.drop_constraint("uq_order_fulfillments_org_number", "order_fulfillments", type_="unique")

    op.drop_constraint("ck_invoice_items_total_non_negative", "invoice_items", type_="check")
    op.drop_constraint("ck_invoice_items_tax_amount_non_negative", "invoice_items", type_="check")
    op.drop_constraint("ck_invoice_items_discount_amount_non_negative", "invoice_items", type_="check")
    op.drop_constraint("ck_invoice_items_subtotal_non_negative", "invoice_items", type_="check")
    op.drop_constraint("ck_invoice_items_tax_rate_range", "invoice_items", type_="check")
    op.drop_constraint("ck_invoice_items_discount_value_non_negative", "invoice_items", type_="check")
    op.drop_constraint("ck_invoice_items_unit_price_non_negative", "invoice_items", type_="check")
    op.drop_constraint("ck_invoice_items_quantity_positive", "invoice_items", type_="check")

    op.drop_constraint("ck_invoices_paid_not_above_total", "invoices", type_="check")
    op.drop_constraint("ck_invoices_balance_due_non_negative", "invoices", type_="check")
    op.drop_constraint("ck_invoices_paid_amount_non_negative", "invoices", type_="check")
    op.drop_constraint("ck_invoices_total_non_negative", "invoices", type_="check")
    op.drop_constraint("ck_invoices_discount_total_non_negative", "invoices", type_="check")
    op.drop_constraint("ck_invoices_tax_total_non_negative", "invoices", type_="check")
    op.drop_constraint("ck_invoices_subtotal_non_negative", "invoices", type_="check")
    op.drop_constraint("ck_invoices_exchange_rate_positive", "invoices", type_="check")
    op.drop_constraint("ck_invoices_currency_length", "invoices", type_="check")
    op.drop_constraint("uq_invoices_org_number", "invoices", type_="unique")

    op.drop_constraint("ck_sales_order_items_total_non_negative", "sales_order_items", type_="check")
    op.drop_constraint("ck_sales_order_items_tax_amount_non_negative", "sales_order_items", type_="check")
    op.drop_constraint("ck_sales_order_items_discount_amount_non_negative", "sales_order_items", type_="check")
    op.drop_constraint("ck_sales_order_items_subtotal_non_negative", "sales_order_items", type_="check")
    op.drop_constraint("ck_sales_order_items_tax_rate_range", "sales_order_items", type_="check")
    op.drop_constraint("ck_sales_order_items_discount_value_non_negative", "sales_order_items", type_="check")
    op.drop_constraint("ck_sales_order_items_unit_price_non_negative", "sales_order_items", type_="check")
    op.drop_constraint("ck_sales_order_items_quantity_invoiced_not_above_quantity", "sales_order_items", type_="check")
    op.drop_constraint("ck_sales_order_items_quantity_shipped_not_above_quantity", "sales_order_items", type_="check")
    op.drop_constraint("ck_sales_order_items_quantity_invoiced_non_negative", "sales_order_items", type_="check")
    op.drop_constraint("ck_sales_order_items_quantity_shipped_non_negative", "sales_order_items", type_="check")
    op.drop_constraint("ck_sales_order_items_quantity_positive", "sales_order_items", type_="check")

    op.drop_constraint("ck_sales_orders_paid_not_above_total", "sales_orders", type_="check")
    op.drop_constraint("ck_sales_orders_balance_due_non_negative", "sales_orders", type_="check")
    op.drop_constraint("ck_sales_orders_paid_amount_non_negative", "sales_orders", type_="check")
    op.drop_constraint("ck_sales_orders_total_non_negative", "sales_orders", type_="check")
    op.drop_constraint("ck_sales_orders_discount_total_non_negative", "sales_orders", type_="check")
    op.drop_constraint("ck_sales_orders_tax_total_non_negative", "sales_orders", type_="check")
    op.drop_constraint("ck_sales_orders_subtotal_non_negative", "sales_orders", type_="check")
    op.drop_constraint("ck_sales_orders_exchange_rate_positive", "sales_orders", type_="check")
    op.drop_constraint("ck_sales_orders_currency_length", "sales_orders", type_="check")
    op.drop_constraint("uq_sales_orders_org_number", "sales_orders", type_="unique")

    op.drop_constraint("ck_sales_quotation_items_total_non_negative", "sales_quotation_items", type_="check")
    op.drop_constraint("ck_sales_quotation_items_tax_amount_non_negative", "sales_quotation_items", type_="check")
    op.drop_constraint("ck_sales_quotation_items_discount_amount_non_negative", "sales_quotation_items", type_="check")
    op.drop_constraint("ck_sales_quotation_items_subtotal_non_negative", "sales_quotation_items", type_="check")
    op.drop_constraint("ck_sales_quotation_items_tax_rate_range", "sales_quotation_items", type_="check")
    op.drop_constraint("ck_sales_quotation_items_discount_value_non_negative", "sales_quotation_items", type_="check")
    op.drop_constraint("ck_sales_quotation_items_unit_price_non_negative", "sales_quotation_items", type_="check")
    op.drop_constraint("ck_sales_quotation_items_quantity_positive", "sales_quotation_items", type_="check")

    op.drop_constraint("ck_sales_quotations_total_non_negative", "sales_quotations", type_="check")
    op.drop_constraint("ck_sales_quotations_discount_total_non_negative", "sales_quotations", type_="check")
    op.drop_constraint("ck_sales_quotations_tax_total_non_negative", "sales_quotations", type_="check")
    op.drop_constraint("ck_sales_quotations_subtotal_non_negative", "sales_quotations", type_="check")
    op.drop_constraint("ck_sales_quotations_exchange_rate_positive", "sales_quotations", type_="check")
    op.drop_constraint("ck_sales_quotations_currency_length", "sales_quotations", type_="check")
    op.drop_constraint("uq_sales_quotations_org_number", "sales_quotations", type_="unique")
