"""Inventory Operational Tools for BizFlow AI."""
from typing import Any, Dict
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.ai.enums import ToolCategory, ToolRiskLevel
from app.modules.ai.tools.base import BaseBizFlowTool, ToolContext
from app.modules.ai.tools.registry import tool_registry
from app.modules.inventory.service import InventoryService


class CheckStockLevelsTool(BaseBizFlowTool):
    """Check stock levels or list items below reorder threshold."""

    name = "check_inventory_stock"
    description = "Retrieves stock levels for catalog products or lists items running low."
    category = ToolCategory.INVENTORY
    risk_level = ToolRiskLevel.LOW
    requires_confirmation = False
    required_permission = "inventory.stock.read"

    def get_parameters_schema(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "only_low_stock": {
                    "type": "boolean",
                    "default": False,
                    "description": "Filter strictly for products equal to or below reorder threshold",
                },
                "search": {"type": "string", "description": "Optional SKU or product name search query"},
            },
        }

    async def execute(
        self,
        db: AsyncSession,
        ctx: ToolContext,
        arguments: Dict[str, Any],
    ) -> Dict[str, Any]:
        inv_service = InventoryService(db)
        only_low = arguments.get("only_low_stock", False)
        search_query = arguments.get("search")

        items, total = await inv_service.get_stock_balances(
            organization_id=ctx.organization_id,
            low_stock_only=only_low,
            search=search_query,
            limit=25,
        )
        return {
            "total_items": total,
            "items": [
                {
                    "product_id": str(item.product_id),
                    "warehouse_id": str(item.warehouse_id),
                    "variant_id": str(item.variant_id) if item.variant_id else None,
                    "available_quantity": item.quantity_available,
                    "on_hand_quantity": item.quantity_on_hand,
                    "reserved_quantity": item.quantity_reserved,
                    "reorder_threshold": item.reorder_point,
                    "is_low_stock": (
                        item.reorder_point is not None
                        and item.quantity_available <= item.reorder_point
                    ),
                }
                for item in items
            ],
        }


# Register Inventory Tools
tool_registry.register(CheckStockLevelsTool())
