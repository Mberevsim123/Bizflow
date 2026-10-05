from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.core.exceptions import ValidationError
from app.modules.ai.domains import analytics as analytics_tools
from app.modules.ai.domains import sales as sales_tools
from app.modules.ai.tools.base import ToolContext

REFERENCE_YEAR = 2026
SUMMARY_TOTAL_ORDERS = 3
CUSTOMER_COUNT = 12
ORDER_TOTAL = 107.5
CURRENT_REVENUE = 200.0
PREVIOUS_REVENUE = 80.0
REVENUE_PERCENTAGE_CHANGE = 150.0


class FakeSalesService:
    def __init__(self, db) -> None:
        self.db = db

    async def get_order_summary(self, organization_id):
        return {
            "organization_id": str(organization_id),
            "total_orders": 3,
            "total_revenue": 420.0,
            "by_status": [{"status": "delivered", "count": 2, "total_value": 420.0}],
        }

    async def get_orders(self, **kwargs):
        order = SimpleNamespace(
            id=uuid4(),
            organization_id=kwargs["organization_id"],
            customer_id=kwargs.get("customer_id") or uuid4(),
            customer=SimpleNamespace(display_name="Acme Corp"),
            order_number="SO-1",
            status="confirmed",
            order_date=datetime(2026, 1, 15, tzinfo=UTC),
            currency="USD",
            subtotal=Decimal("100.00"),
            tax_total=Decimal("7.50"),
            discount_total=Decimal("0.00"),
            total=Decimal("107.50"),
            paid_amount=Decimal("0.00"),
            balance_due=Decimal("107.50"),
            items=[
                SimpleNamespace(
                    product_id=uuid4(),
                    product=SimpleNamespace(name="Widget"),
                    quantity=2,
                    total=Decimal("107.50"),
                )
            ],
        )
        return [order], 1


class FakeAnalyticsService:
    def __init__(self, db) -> None:
        self.db = db
        self.sales_calls = []

    async def get_sales_analytics(self, **kwargs):
        self.sales_calls.append(kwargs)
        start_date = kwargs.get("start_date")
        if start_date and start_date.year < REFERENCE_YEAR:
            return {
                "total_orders": 2,
                "total_revenue": PREVIOUS_REVENUE,
                "average_order_value": 40.0,
            }
        return {
            "total_orders": 4,
            "total_revenue": CURRENT_REVENUE,
            "average_order_value": 50.0,
        }

    async def get_customer_analytics(self, **kwargs):
        del kwargs
        return {
            "total_customers": CUSTOMER_COUNT,
            "active_customers": 3,
            "average_order_value": 50.0,
        }

    async def get_inventory_analytics(self, **kwargs):
        del kwargs
        return {
            "total_products": 8,
            "low_stock_items": 1,
            "out_of_stock_items": 0,
        }

    async def get_financial_analytics(self, **kwargs):
        del kwargs
        return {
            "total_revenue": CURRENT_REVENUE,
            "accounts_receivable": 25.0,
            "accounts_payable": 10.0,
        }


def _ctx() -> ToolContext:
    return ToolContext(
        organization_id=uuid4(),
        user_id=uuid4(),
        conversation_id=uuid4(),
        business_scope_id=uuid4(),
        request_id="req-sales-analytics-test",
    )


@pytest.fixture(autouse=True)
def fake_services(monkeypatch):
    monkeypatch.setattr(sales_tools, "SalesService", FakeSalesService)
    monkeypatch.setattr(analytics_tools, "AnalyticsService", FakeAnalyticsService)


@pytest.mark.asyncio
async def test_sales_summary_returns_grounded_metrics() -> None:
    result = await sales_tools.GetSalesPerformanceSummaryTool().execute(
        db=object(),
        ctx=_ctx(),
        arguments={"period": "this_month"},
    )

    assert result["period"] == "this_month"
    assert result["metrics"]["total_orders"] == SUMMARY_TOTAL_ORDERS
    assert result["grounding"]["source"] == "SalesService.get_order_summary"


@pytest.mark.asyncio
async def test_list_sales_orders_validates_filters_and_summarizes_orders() -> None:
    result = await sales_tools.ListSalesOrdersTool().execute(
        db=object(),
        ctx=_ctx(),
        arguments={"status": "confirmed", "period": "this_month", "limit": 5},
    )

    assert result["total"] == 1
    assert result["orders"][0]["customer_name"] == "Acme Corp"
    assert result["orders"][0]["total"] == ORDER_TOTAL


@pytest.mark.asyncio
async def test_analyze_sales_performance_includes_no_fabrication_limits() -> None:
    result = await sales_tools.AnalyzeSalesPerformanceTool().execute(
        db=object(),
        ctx=_ctx(),
        arguments={"period": "last_30_days", "limit": 10},
    )

    analysis = result["analysis"]
    assert analysis["matching_order_count"] == 1
    assert analysis["sampled_average_order_value"] == ORDER_TOTAL
    assert analysis["grounding"]["source"] == "SalesService.get_orders"
    assert analysis["top_products"][0]["product_name"] == "Widget"


@pytest.mark.asyncio
async def test_sales_tools_reject_malformed_arguments() -> None:
    with pytest.raises(ValidationError, match="Invalid sales tool arguments"):
        await sales_tools.ListSalesOrdersTool().execute(
            db=object(),
            ctx=_ctx(),
            arguments={"limit": 500},
        )


@pytest.mark.asyncio
async def test_business_metrics_report_fetches_requested_domain() -> None:
    result = await analytics_tools.GetBusinessMetricsReportTool().execute(
        db=object(),
        ctx=_ctx(),
        arguments={"metric_type": "customer_growth", "period": "this_month"},
    )

    assert result["report"]["total_customers"] == CUSTOMER_COUNT
    assert result["grounding"]["source"] == "AnalyticsService aggregate methods"


@pytest.mark.asyncio
async def test_compare_business_metrics_uses_shared_numeric_fields_only() -> None:
    result = await analytics_tools.CompareBusinessMetricsTool().execute(
        db=object(),
        ctx=_ctx(),
        arguments={
            "primary_metric": "sales",
            "comparison_metric": "financial",
            "period": "this_month",
        },
    )

    shared = result["comparison"]["shared_numeric_fields"]
    assert shared == [
        {
            "field": "total_revenue",
            "primary_value": CURRENT_REVENUE,
            "comparison_value": CURRENT_REVENUE,
            "difference": 0.0,
        }
    ]
    assert "No causal explanation" in result["comparison"]["grounding"]["limitations"][1]


@pytest.mark.asyncio
async def test_analyze_sales_trend_compares_current_and_previous_windows(monkeypatch) -> None:
    monkeypatch.setattr(
        analytics_tools,
        "utc_now",
        lambda: datetime(2026, 2, 1, tzinfo=UTC),
    )

    result = await analytics_tools.AnalyzeSalesTrendTool().execute(
        db=object(),
        ctx=_ctx(),
        arguments={"period_days": 30},
    )

    assert result["trend"]["total_revenue"]["current"] == CURRENT_REVENUE
    assert result["trend"]["total_revenue"]["previous"] == PREVIOUS_REVENUE
    assert (
        result["trend"]["total_revenue"]["percentage_change"]
        == REVENUE_PERCENTAGE_CHANGE
    )


@pytest.mark.asyncio
async def test_analytics_tools_reject_malformed_arguments() -> None:
    with pytest.raises(ValidationError, match="Invalid analytics tool arguments"):
        await analytics_tools.AnalyzeSalesTrendTool().execute(
            db=object(),
            ctx=_ctx(),
            arguments={"period_days": 400},
        )
