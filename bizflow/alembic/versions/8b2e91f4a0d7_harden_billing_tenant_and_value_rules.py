"""Harden billing tenant and value rules.

Revision ID: 8b2e91f4a0d7
Revises: 6a8c1f0d5e92
Create Date: 2026-09-06 00:00:00.000000
"""
from __future__ import annotations

from alembic import op

revision = "8b2e91f4a0d7"
down_revision = "6a8c1f0d5e92"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_check_constraint("ck_subscription_plans_price_non_negative", "subscription_plans", "price >= 0")
    op.create_check_constraint("ck_subscription_plans_trial_days_non_negative", "subscription_plans", "trial_days >= 0")

    op.create_check_constraint("ck_subscriptions_billing_day_range", "subscriptions", "billing_day >= 1 AND billing_day <= 28")
    op.create_check_constraint("ck_subscriptions_discount_range", "subscriptions", "discount >= 0 AND discount <= 100")
    op.create_check_constraint("ck_subscriptions_currency_length", "subscriptions", "char_length(currency) = 3")
    op.create_check_constraint("ck_subscriptions_end_after_start", "subscriptions", "end_date IS NULL OR end_date >= start_date")
    op.create_check_constraint("ck_subscriptions_trial_after_start", "subscriptions", "trial_end_date IS NULL OR trial_end_date >= start_date")
    op.create_check_constraint("ck_subscriptions_cancelled_at_status", "subscriptions", "cancelled_at IS NULL OR status = 'CANCELLED'")

    op.create_check_constraint("ck_subscription_usage_value_non_negative", "subscription_usage", "value >= 0")
    op.create_check_constraint("ck_subscription_usage_limit_non_negative", "subscription_usage", "\"limit\" IS NULL OR \"limit\" >= 0")
    op.create_check_constraint("ck_subscription_usage_period_valid", "subscription_usage", "period_end > period_start")
    op.create_check_constraint("ck_subscription_usage_metric_not_blank", "subscription_usage", "char_length(metric) > 0")

    op.create_unique_constraint("uq_billing_invoices_org_number", "billing_invoices", ["organization_id", "invoice_number"])
    op.create_check_constraint("ck_billing_invoices_currency_length", "billing_invoices", "char_length(currency) = 3")
    op.create_check_constraint("ck_billing_invoices_subtotal_non_negative", "billing_invoices", "subtotal >= 0")
    op.create_check_constraint("ck_billing_invoices_tax_non_negative", "billing_invoices", "tax >= 0")
    op.create_check_constraint("ck_billing_invoices_discount_non_negative", "billing_invoices", "discount >= 0")
    op.create_check_constraint("ck_billing_invoices_total_non_negative", "billing_invoices", "total >= 0")
    op.create_check_constraint("ck_billing_invoices_paid_amount_non_negative", "billing_invoices", "paid_amount >= 0")
    op.create_check_constraint("ck_billing_invoices_balance_due_non_negative", "billing_invoices", "balance_due >= 0")
    op.create_check_constraint("ck_billing_invoices_paid_not_above_total", "billing_invoices", "paid_amount <= total")

    op.create_check_constraint("ck_billing_invoice_items_quantity_positive", "billing_invoice_items", "quantity > 0")
    op.create_check_constraint("ck_billing_invoice_items_unit_price_non_negative", "billing_invoice_items", "unit_price >= 0")
    op.create_check_constraint("ck_billing_invoice_items_subtotal_non_negative", "billing_invoice_items", "subtotal >= 0")
    op.create_check_constraint("ck_billing_invoice_items_tax_non_negative", "billing_invoice_items", "tax >= 0")
    op.create_check_constraint("ck_billing_invoice_items_discount_non_negative", "billing_invoice_items", "discount >= 0")
    op.create_check_constraint("ck_billing_invoice_items_total_non_negative", "billing_invoice_items", "total >= 0")

    op.create_unique_constraint("uq_billing_payments_org_number", "billing_payments", ["organization_id", "payment_number"])
    op.create_check_constraint("ck_billing_payments_amount_positive", "billing_payments", "amount > 0")

    op.create_check_constraint("ck_plan_features_name_not_blank", "plan_features", "char_length(name) > 0")
    op.create_check_constraint("ck_plan_features_limit_value_non_negative", "plan_features", "limit_value IS NULL OR limit_value >= 0")


def downgrade() -> None:
    op.drop_constraint("ck_plan_features_limit_value_non_negative", "plan_features", type_="check")
    op.drop_constraint("ck_plan_features_name_not_blank", "plan_features", type_="check")

    op.drop_constraint("ck_billing_payments_amount_positive", "billing_payments", type_="check")
    op.drop_constraint("uq_billing_payments_org_number", "billing_payments", type_="unique")

    op.drop_constraint("ck_billing_invoice_items_total_non_negative", "billing_invoice_items", type_="check")
    op.drop_constraint("ck_billing_invoice_items_discount_non_negative", "billing_invoice_items", type_="check")
    op.drop_constraint("ck_billing_invoice_items_tax_non_negative", "billing_invoice_items", type_="check")
    op.drop_constraint("ck_billing_invoice_items_subtotal_non_negative", "billing_invoice_items", type_="check")
    op.drop_constraint("ck_billing_invoice_items_unit_price_non_negative", "billing_invoice_items", type_="check")
    op.drop_constraint("ck_billing_invoice_items_quantity_positive", "billing_invoice_items", type_="check")

    op.drop_constraint("ck_billing_invoices_paid_not_above_total", "billing_invoices", type_="check")
    op.drop_constraint("ck_billing_invoices_balance_due_non_negative", "billing_invoices", type_="check")
    op.drop_constraint("ck_billing_invoices_paid_amount_non_negative", "billing_invoices", type_="check")
    op.drop_constraint("ck_billing_invoices_total_non_negative", "billing_invoices", type_="check")
    op.drop_constraint("ck_billing_invoices_discount_non_negative", "billing_invoices", type_="check")
    op.drop_constraint("ck_billing_invoices_tax_non_negative", "billing_invoices", type_="check")
    op.drop_constraint("ck_billing_invoices_subtotal_non_negative", "billing_invoices", type_="check")
    op.drop_constraint("ck_billing_invoices_currency_length", "billing_invoices", type_="check")
    op.drop_constraint("uq_billing_invoices_org_number", "billing_invoices", type_="unique")

    op.drop_constraint("ck_subscription_usage_metric_not_blank", "subscription_usage", type_="check")
    op.drop_constraint("ck_subscription_usage_period_valid", "subscription_usage", type_="check")
    op.drop_constraint("ck_subscription_usage_limit_non_negative", "subscription_usage", type_="check")
    op.drop_constraint("ck_subscription_usage_value_non_negative", "subscription_usage", type_="check")

    op.drop_constraint("ck_subscriptions_cancelled_at_status", "subscriptions", type_="check")
    op.drop_constraint("ck_subscriptions_trial_after_start", "subscriptions", type_="check")
    op.drop_constraint("ck_subscriptions_end_after_start", "subscriptions", type_="check")
    op.drop_constraint("ck_subscriptions_currency_length", "subscriptions", type_="check")
    op.drop_constraint("ck_subscriptions_discount_range", "subscriptions", type_="check")
    op.drop_constraint("ck_subscriptions_billing_day_range", "subscriptions", type_="check")

    op.drop_constraint("ck_subscription_plans_trial_days_non_negative", "subscription_plans", type_="check")
    op.drop_constraint("ck_subscription_plans_price_non_negative", "subscription_plans", type_="check")
