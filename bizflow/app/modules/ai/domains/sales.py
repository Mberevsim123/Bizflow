"""Sales Operational Tools for BizFlow AI."""
from typing import Any, Dict
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.ai.enums import ToolCategory, ToolRiskLevel
from app.modules.ai.tools.base import BaseBizFlowTool, ToolContext
from app.modules.ai.tools.registry import tool_registry
from app.modules.sales.service import SalesService
import UUID


class GetSalesPerformanceSummaryTool(BaseBizFlowTool):
    """Retrieve summarized sales metrics for specified timeframe."""

    name = "get_sales_performance_summary"
    description = "Retrieves total sales volume, completed orders, and revenue metrics for a timeframe."
    category = ToolCategory.SALES
    risk_level = ToolRiskLevel.LOW
    requires_confirmation = False
    required_permission = "sales.order.read"

    def get_parameters_schema(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "period": {
                    "type": "string",
                    "enum": ["today", "this_week", "this_month", "this_quarter", "this_year"],
                    "description": "Target reporting period",
                }
            },
            "required": ["period"],
        }

    async def execute(
        self,
        db: AsyncSession,
        ctx: ToolContext,
        arguments: Dict[str, Any],
    ) -> Dict[str, Any]:
        sales_service = SalesService(db)
        period = arguments.get("period", "this_month")
        metrics = await sales_service.get_summary_metrics(
            organization_id=ctx.organization_id,
            period=period,
        )
        return {"period": period, "metrics": metrics}


class CreateSalesOrderTool(BaseBizFlowTool):
    """Drafts and creates a new customer order."""

    name = "create_sales_order"
    description = "Creates a new customer sales order with specified line items."
    category = ToolCategory.SALES
    risk_level = ToolRiskLevel.HIGH
    requires_confirmation = True
    required_permission = "sales.order.create"

    def get_parameters_schema(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "customer_id": {"type": "string", "description": "Target customer UUID"},
                "items": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "product_id": {"type": "string"},
                            "quantity": {"type": "integer"},
                            "unit_price": {"type": "number"},
                        },
                        "required": ["product_id", "quantity"],
                    },
                    "description": "List of order line items",
                },
            },
            "required": ["customer_id", "items"],
        }

    async def execute(
        self,
        db: AsyncSession,
        ctx: ToolContext,
        arguments: Dict[str, Any],
    ) -> Dict[str, Any]:
        sales_service = SalesService(db)
        order = await sales_service.create_order(
            organization_id=ctx.organization_id,
            user_id=ctx.user_id,
            customer_id=UUID(arguments["customer_id"]),
            items=arguments["items"],
        )
        return {
            "order_id": str(order.id),
            "order_number": getattr(order, "order_number", "DRAFT"),
            "status": "CREATED",
            "message": "Sales order generated successfully.",
        }


# Register Sales Tools
tool_registry.register(GetSalesPerformanceSummaryTool())
tool_registry.register(CreateSalesOrderTool())