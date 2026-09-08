"""Analytics Operational Tools for BizFlow AI."""
from typing import Any, Dict
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.ai.enums import ToolCategory, ToolRiskLevel
from app.modules.ai.tools.base import BaseBizFlowTool, ToolContext
from app.modules.ai.tools.registry import tool_registry
from app.modules.analytics.service import AnalyticsService


class GetBusinessMetricsReportTool(BaseBizFlowTool):
    """Retrieve synthesized business KPIs, revenue trends, and growth indicators."""

    name = "get_business_metrics_report"
    description = "Retrieves executive business KPI reports, revenue breakdowns, and operational metrics."
    category = ToolCategory.ANALYTICS
    risk_level = ToolRiskLevel.LOW
    requires_confirmation = False
    required_permission = "analytics.report.read"

    def get_parameters_schema(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "metric_type": {
                    "type": "string",
                    "enum": ["revenue", "customer_growth", "inventory_turnover", "executive_summary"],
                    "description": "Category of analytics metrics requested",
                },
                "period": {
                    "type": "string",
                    "enum": ["this_month", "last_month", "this_quarter", "this_year"],
                    "default": "this_month",
                    "description": "Reporting timeframe",
                },
            },
            "required": ["metric_type"],
        }

    async def execute(
        self,
        db: AsyncSession,
        ctx: ToolContext,
        arguments: Dict[str, Any],
    ) -> Dict[str, Any]:
        analytics_service = AnalyticsService(db)
        metric_type = arguments["metric_type"]
        period = arguments.get("period", "this_month")

        period_map = {
            "this_month": "month",
            "last_month": "last_month",
            "this_quarter": "quarter",
            "this_year": "year",
        }
        normalized_period = period_map.get(period, "month")

        if metric_type == "revenue":
            report_data = await analytics_service.get_sales_analytics(
                organization_id=ctx.organization_id,
                user_id=ctx.user_id,
                period=normalized_period,
            )
        elif metric_type == "customer_growth":
            report_data = await analytics_service.get_customer_analytics(
                organization_id=ctx.organization_id,
                user_id=ctx.user_id,
                period=normalized_period,
            )
        elif metric_type == "inventory_turnover":
            report_data = await analytics_service.get_inventory_analytics(
                organization_id=ctx.organization_id,
                user_id=ctx.user_id,
            )
        else:
            report_data = {
                "sales": await analytics_service.get_sales_analytics(
                    organization_id=ctx.organization_id,
                    user_id=ctx.user_id,
                    period=normalized_period,
                ),
                "customers": await analytics_service.get_customer_analytics(
                    organization_id=ctx.organization_id,
                    user_id=ctx.user_id,
                    period=normalized_period,
                ),
                "inventory": await analytics_service.get_inventory_analytics(
                    organization_id=ctx.organization_id,
                    user_id=ctx.user_id,
                ),
                "finance": await analytics_service.get_financial_analytics(
                    organization_id=ctx.organization_id,
                    user_id=ctx.user_id,
                    period=normalized_period,
                ),
            }
        return {
            "metric_type": metric_type,
            "period": period,
            "report": report_data,
        }


# Register Analytics Tools
tool_registry.register(GetBusinessMetricsReportTool())
