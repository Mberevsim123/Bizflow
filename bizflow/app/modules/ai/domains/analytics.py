"""Analytics specialist tools for BizFlow AI."""
from __future__ import annotations

from datetime import timedelta
from typing import TYPE_CHECKING, Any, Literal
from uuid import UUID  # noqa: TC003 - Pydantic resolves this at runtime.

from pydantic import BaseModel, ConfigDict, Field
from pydantic import ValidationError as PydanticValidationError

from app.common.utils import utc_now
from app.core.exceptions import ValidationError
from app.modules.ai.enums import ToolCategory, ToolRiskLevel
from app.modules.ai.tools.base import BaseBizFlowTool, ToolContext
from app.modules.ai.tools.registry import tool_registry
from app.modules.analytics.service import AnalyticsService

if TYPE_CHECKING:
    from datetime import datetime

    from sqlalchemy.ext.asyncio import AsyncSession


AnalyticsPeriod = Literal["this_month", "last_month", "this_quarter", "this_year"]
AnalyticsMetric = Literal[
    "revenue",
    "sales",
    "customer_growth",
    "customers",
    "inventory_turnover",
    "inventory",
    "financial",
    "executive_summary",
]


class BusinessMetricsReportInput(BaseModel):
    """Schema for deterministic KPI report retrieval."""

    metric_type: AnalyticsMetric
    period: AnalyticsPeriod = "this_month"
    warehouse_id: UUID | None = None

    model_config = ConfigDict(extra="forbid")


class BusinessMetricsCompareInput(BaseModel):
    """Schema for comparing two supported analytics domains."""

    primary_metric: AnalyticsMetric
    comparison_metric: AnalyticsMetric
    period: AnalyticsPeriod = "this_month"

    model_config = ConfigDict(extra="forbid")


class SalesTrendInput(BaseModel):
    """Schema for comparing current and previous sales windows."""

    period_days: int = Field(30, ge=1, le=365)

    model_config = ConfigDict(extra="forbid")


def _validate(schema: type[BaseModel], arguments: dict[str, Any]) -> BaseModel:
    try:
        return schema.model_validate(arguments)
    except PydanticValidationError as exc:
        raise ValidationError(f"Invalid analytics tool arguments: {exc}") from exc


def _model_schema(schema: type[BaseModel]) -> dict[str, Any]:
    return schema.model_json_schema()


def _period_to_service_period(period: AnalyticsPeriod) -> str:
    return {
        "this_month": "month",
        "last_month": "last_month",
        "this_quarter": "quarter",
        "this_year": "year",
    }[period]


def _metric_label(metric_type: AnalyticsMetric) -> str:
    aliases = {
        "revenue": "sales",
        "customer_growth": "customers",
        "inventory_turnover": "inventory",
    }
    return aliases.get(metric_type, metric_type)


async def _fetch_metric(
    service: AnalyticsService,
    *,
    ctx: ToolContext,
    metric_type: AnalyticsMetric,
    period: AnalyticsPeriod,
    warehouse_id: UUID | None = None,
) -> dict[str, Any]:
    normalized_period = _period_to_service_period(period)
    metric = _metric_label(metric_type)

    if metric == "sales":
        return await service.get_sales_analytics(
            organization_id=ctx.organization_id,
            user_id=ctx.user_id,
            period=normalized_period,
        )
    if metric == "customers":
        return await service.get_customer_analytics(
            organization_id=ctx.organization_id,
            user_id=ctx.user_id,
            period=normalized_period,
        )
    if metric == "inventory":
        return await service.get_inventory_analytics(
            organization_id=ctx.organization_id,
            user_id=ctx.user_id,
            warehouse_id=warehouse_id,
        )
    if metric == "financial":
        return await service.get_financial_analytics(
            organization_id=ctx.organization_id,
            user_id=ctx.user_id,
            period=normalized_period,
        )

    return {
        "sales": await service.get_sales_analytics(
            organization_id=ctx.organization_id,
            user_id=ctx.user_id,
            period=normalized_period,
        ),
        "customers": await service.get_customer_analytics(
            organization_id=ctx.organization_id,
            user_id=ctx.user_id,
            period=normalized_period,
        ),
        "inventory": await service.get_inventory_analytics(
            organization_id=ctx.organization_id,
            user_id=ctx.user_id,
            warehouse_id=warehouse_id,
        ),
        "finance": await service.get_financial_analytics(
            organization_id=ctx.organization_id,
            user_id=ctx.user_id,
            period=normalized_period,
        ),
    }


def _numeric_fields(report: dict[str, Any]) -> dict[str, float]:
    fields: dict[str, float] = {}
    for key, value in report.items():
        if isinstance(value, bool):
            continue
        if isinstance(value, int | float):
            fields[key] = float(value)
    return fields


def _comparison_observations(
    primary: dict[str, Any],
    comparison: dict[str, Any],
) -> dict[str, Any]:
    primary_numbers = _numeric_fields(primary)
    comparison_numbers = _numeric_fields(comparison)
    shared_keys = sorted(set(primary_numbers) & set(comparison_numbers))
    shared = [
        {
            "field": key,
            "primary_value": primary_numbers[key],
            "comparison_value": comparison_numbers[key],
            "difference": round(primary_numbers[key] - comparison_numbers[key], 2),
        }
        for key in shared_keys
    ]
    return {
        "shared_numeric_fields": shared,
        "grounding": {
            "source": "AnalyticsService aggregate methods",
            "limitations": [
                "Only fields returned by both analytics datasets are compared.",
                "No causal explanation is inferred from aggregate values alone.",
            ],
        },
    }


def _sales_window(period_days: int) -> tuple[datetime, datetime, datetime, datetime]:
    current_end = utc_now()
    current_start = current_end - timedelta(days=period_days)
    previous_end = current_start
    previous_start = previous_end - timedelta(days=period_days)
    return current_start, current_end, previous_start, previous_end


def _percentage_change(current: float, previous: float) -> float | None:
    if previous == 0:
        return None
    return round(((current - previous) / previous) * 100, 2)


def _sales_trend(current: dict[str, Any], previous: dict[str, Any]) -> dict[str, Any]:
    current_revenue = float(current.get("total_revenue") or 0)
    previous_revenue = float(previous.get("total_revenue") or 0)
    current_orders = int(current.get("total_orders") or 0)
    previous_orders = int(previous.get("total_orders") or 0)
    current_aov = float(current.get("average_order_value") or 0)
    previous_aov = float(previous.get("average_order_value") or 0)

    limitations = []
    if previous_orders == 0:
        limitations.append(
            "Previous period had no orders, so percentage changes may be unavailable."
        )
    if current_orders == 0:
        limitations.append("Current period has no orders.")

    return {
        "total_revenue": {
            "current": current_revenue,
            "previous": previous_revenue,
            "change": round(current_revenue - previous_revenue, 2),
            "percentage_change": _percentage_change(current_revenue, previous_revenue),
        },
        "total_orders": {
            "current": current_orders,
            "previous": previous_orders,
            "change": current_orders - previous_orders,
            "percentage_change": _percentage_change(current_orders, previous_orders),
        },
        "average_order_value": {
            "current": current_aov,
            "previous": previous_aov,
            "change": round(current_aov - previous_aov, 2),
            "percentage_change": _percentage_change(current_aov, previous_aov),
        },
        "grounding": {
            "source": "AnalyticsService.get_sales_analytics",
            "limitations": limitations,
        },
    }


class GetBusinessMetricsReportTool(BaseBizFlowTool):
    """Retrieve synthesized business KPIs and operational metrics."""

    name = "get_business_metrics_report"
    description = (
        "Retrieves tenant KPI reports for sales, customers, inventory, finance, "
        "or an executive summary."
    )
    category = ToolCategory.READ
    risk_level = ToolRiskLevel.LOW
    requires_confirmation = False
    required_permission = "analytics.report.read"

    def get_parameters_schema(self) -> dict[str, Any]:
        return _model_schema(BusinessMetricsReportInput)

    async def execute(
        self,
        db: AsyncSession,
        ctx: ToolContext,
        arguments: dict[str, Any],
    ) -> dict[str, Any]:
        params = _validate(BusinessMetricsReportInput, arguments)
        report_data = await _fetch_metric(
            AnalyticsService(db),
            ctx=ctx,
            metric_type=params.metric_type,
            period=params.period,
            warehouse_id=params.warehouse_id,
        )
        return {
            "metric_type": params.metric_type,
            "period": params.period,
            "warehouse_id": str(params.warehouse_id) if params.warehouse_id else None,
            "report": report_data,
            "grounding": {
                "source": "AnalyticsService aggregate methods",
                "limitations": [
                    "Report reflects aggregate tenant data returned by analytics services.",
                    "Unsupported causal explanations must not be inferred from this report alone.",
                ],
            },
        }


class CompareBusinessMetricsTool(BaseBizFlowTool):
    """Compare two analytics datasets without inferring unsupported causes."""

    name = "compare_business_metrics"
    description = "Compares two tenant analytics metric sets for shared numeric fields."
    category = ToolCategory.READ
    risk_level = ToolRiskLevel.LOW
    requires_confirmation = False
    required_permission = "analytics.report.read"

    def get_parameters_schema(self) -> dict[str, Any]:
        return _model_schema(BusinessMetricsCompareInput)

    async def execute(
        self,
        db: AsyncSession,
        ctx: ToolContext,
        arguments: dict[str, Any],
    ) -> dict[str, Any]:
        params = _validate(BusinessMetricsCompareInput, arguments)
        service = AnalyticsService(db)
        primary = await _fetch_metric(
            service,
            ctx=ctx,
            metric_type=params.primary_metric,
            period=params.period,
        )
        comparison = await _fetch_metric(
            service,
            ctx=ctx,
            metric_type=params.comparison_metric,
            period=params.period,
        )
        return {
            "period": params.period,
            "primary_metric": params.primary_metric,
            "comparison_metric": params.comparison_metric,
            "primary_report": primary,
            "comparison_report": comparison,
            "comparison": _comparison_observations(primary, comparison),
        }


class AnalyzeSalesTrendTool(BaseBizFlowTool):
    """Compare current and previous sales analytics windows."""

    name = "analyze_sales_trend"
    description = "Compares current sales analytics against the immediately previous window."
    category = ToolCategory.READ
    risk_level = ToolRiskLevel.LOW
    requires_confirmation = False
    required_permission = "analytics.report.read"

    def get_parameters_schema(self) -> dict[str, Any]:
        return _model_schema(SalesTrendInput)

    async def execute(
        self,
        db: AsyncSession,
        ctx: ToolContext,
        arguments: dict[str, Any],
    ) -> dict[str, Any]:
        params = _validate(SalesTrendInput, arguments)
        current_start, current_end, previous_start, previous_end = _sales_window(
            params.period_days
        )
        service = AnalyticsService(db)
        current = await service.get_sales_analytics(
            organization_id=ctx.organization_id,
            user_id=ctx.user_id,
            start_date=current_start,
            end_date=current_end,
            period="custom",
        )
        previous = await service.get_sales_analytics(
            organization_id=ctx.organization_id,
            user_id=ctx.user_id,
            start_date=previous_start,
            end_date=previous_end,
            period="custom",
        )
        return {
            "period_days": params.period_days,
            "current_period": {
                "start": current_start.isoformat(),
                "end": current_end.isoformat(),
            },
            "previous_period": {
                "start": previous_start.isoformat(),
                "end": previous_end.isoformat(),
            },
            "current_report": current,
            "previous_report": previous,
            "trend": _sales_trend(current, previous),
        }


tool_registry.register(GetBusinessMetricsReportTool())
tool_registry.register(CompareBusinessMetricsTool())
tool_registry.register(AnalyzeSalesTrendTool())
