"""Harden analytics tenant and value rules.

Revision ID: b19c4a2f8d63
Revises: 8b2e91f4a0d7
Create Date: 2026-09-06 00:00:00.000000
"""
from __future__ import annotations

from alembic import op

revision = "b19c4a2f8d63"
down_revision = "8b2e91f4a0d7"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_check_constraint(
        "ck_analytics_reports_name_not_blank",
        "analytics_reports",
        "char_length(trim(name)) > 0",
    )
    op.create_check_constraint(
        "ck_analytics_reports_type_not_blank",
        "analytics_reports",
        "char_length(trim(type)) > 0",
    )
    op.create_check_constraint(
        "ck_analytics_reports_expires_after_generated",
        "analytics_reports",
        "expires_at IS NULL OR generated_at IS NULL OR expires_at > generated_at",
    )

    op.create_check_constraint(
        "ck_report_schedules_day_of_week_range",
        "report_schedules",
        "day_of_week IS NULL OR (day_of_week >= 0 AND day_of_week <= 6)",
    )
    op.create_check_constraint(
        "ck_report_schedules_day_of_month_range",
        "report_schedules",
        "day_of_month IS NULL OR (day_of_month >= 1 AND day_of_month <= 31)",
    )
    op.create_check_constraint(
        "ck_report_schedules_time_length",
        "report_schedules",
        "time IS NULL OR char_length(time) = 5",
    )
    op.create_check_constraint(
        "ck_report_schedules_next_after_last",
        "report_schedules",
        "next_run_at IS NULL OR last_run_at IS NULL OR next_run_at > last_run_at",
    )

    op.create_check_constraint(
        "ck_report_exports_file_key_not_blank",
        "report_exports",
        "char_length(trim(file_key)) > 0",
    )
    op.create_check_constraint(
        "ck_report_exports_file_size_non_negative",
        "report_exports",
        "file_size IS NULL OR file_size >= 0",
    )
    op.create_check_constraint(
        "ck_report_exports_download_count_non_negative",
        "report_exports",
        "download_count >= 0",
    )

    op.create_check_constraint(
        "ck_analytics_dashboards_name_not_blank",
        "analytics_dashboards",
        "char_length(trim(name)) > 0",
    )

    op.create_check_constraint(
        "ck_dashboard_widgets_title_not_blank",
        "dashboard_widgets",
        "char_length(trim(title)) > 0",
    )
    op.create_check_constraint(
        "ck_dashboard_widgets_order_non_negative",
        "dashboard_widgets",
        "\"order\" >= 0",
    )


def downgrade() -> None:
    op.drop_constraint("ck_dashboard_widgets_order_non_negative", "dashboard_widgets", type_="check")
    op.drop_constraint("ck_dashboard_widgets_title_not_blank", "dashboard_widgets", type_="check")

    op.drop_constraint("ck_analytics_dashboards_name_not_blank", "analytics_dashboards", type_="check")

    op.drop_constraint("ck_report_exports_download_count_non_negative", "report_exports", type_="check")
    op.drop_constraint("ck_report_exports_file_size_non_negative", "report_exports", type_="check")
    op.drop_constraint("ck_report_exports_file_key_not_blank", "report_exports", type_="check")

    op.drop_constraint("ck_report_schedules_next_after_last", "report_schedules", type_="check")
    op.drop_constraint("ck_report_schedules_time_length", "report_schedules", type_="check")
    op.drop_constraint("ck_report_schedules_day_of_month_range", "report_schedules", type_="check")
    op.drop_constraint("ck_report_schedules_day_of_week_range", "report_schedules", type_="check")

    op.drop_constraint("ck_analytics_reports_expires_after_generated", "analytics_reports", type_="check")
    op.drop_constraint("ck_analytics_reports_type_not_blank", "analytics_reports", type_="check")
    op.drop_constraint("ck_analytics_reports_name_not_blank", "analytics_reports", type_="check")
