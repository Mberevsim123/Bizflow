"""Purchasing Operational Tools for BizFlow AI."""
from typing import Any, Dict
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.ai.enums import ToolCategory, ToolRiskLevel
from app.modules.ai.tools.base import BaseBizFlowTool, ToolContext
from app.modules.ai.tools.registry import tool_registry
from app.modules.purchasing.service import PurchasingService


class CreatePurchaseOrderTool(BaseBizFlowTool):
    """Generates a draft purchase order for low-stock supplier restocking."""

    name = "create_purchase_order"
    description = "Creates a draft purchase order for specified supplier and restocking items."
    category = ToolCategory.PURCHASING
    risk_level = ToolRiskLevel.HIGH
    requires_confirmation = True
    required_permission = "purchasing.po.create"

    def get_parameters_schema(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "supplier_id": {"type": "string", "description": "Supplier UUID"},
                "items": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "product_id": {"type": "string"},
                            "quantity": {"type": "integer"},
                            "unit_cost": {"type": "number"},
                        },
                        "required": ["product_id", "quantity"],
                    },
                },
            },
            "required": ["supplier_id", "items"],
        }

    async def execute(
        self,
        db: AsyncSession,
        ctx: ToolContext,
        arguments: Dict[str, Any],
    ) -> Dict[str, Any]:
        purchasing_service = PurchasingService(db)
        po = await purchasing_service.create_purchase_order(
            organization_id=ctx.organization_id,
            user_id=ctx.user_id,
            supplier_id=UUID(arguments["supplier_id"]),
            items=arguments["items"],
        )
        return {
            "purchase_order_id": str(po.id),
            "po_number": getattr(po, "po_number", "DRAFT"),
            "status": "DRAFT",
            "message": "Purchase order created successfully.",
        }


# Register Purchasing Tools
tool_registry.register(CreatePurchaseOrderTool())