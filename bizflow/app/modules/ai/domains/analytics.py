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

        report_data = await analytics_service.generate_report(
            organization_id=ctx.organization_id,
            metric_type=metric_type,
            period=period,
        )
        return {
            "metric_type": metric_type,
            "period": period,
            "report": report_data,
        }


# Register Analytics Tools
tool_registry.register(GetBusinessMetricsReportTool())