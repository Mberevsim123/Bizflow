"""Catalog Operational Tools for BizFlow AI."""
from typing import Any, Dict
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.ai.enums import ToolCategory, ToolRiskLevel
from app.modules.ai.tools.base import BaseBizFlowTool, ToolContext
from app.modules.ai.tools.registry import tool_registry
from app.modules.catalog.service import CatalogService


class SearchCatalogProductsTool(BaseBizFlowTool):
    """Search and inspect items in the product catalog."""

    name = "search_catalog_products"
    description = "Searches for products in the master catalog by name, SKU, or category."
    category = ToolCategory.READ
    risk_level = ToolRiskLevel.LOW
    requires_confirmation = False
    required_permission = "catalog.product.read"

    def get_parameters_schema(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Search keyword for name, SKU, or category"},
                "category_id": {"type": "string", "description": "Optional category UUID filter"},
                "limit": {"type": "integer", "default": 10, "description": "Maximum records to return"},
            },
            "required": ["query"],
        }

    async def execute(
        self,
        db: AsyncSession,
        ctx: ToolContext,
        arguments: Dict[str, Any],
    ) -> Dict[str, Any]:
        catalog_service = CatalogService(db)
        query_str = arguments.get("query", "")
        limit = arguments.get("limit", 10)

        products = await catalog_service.search_products(
            organization_id=ctx.organization_id,
            query=query_str,
            limit=limit,
        )
        return {
            "count": len(products),
            "products": [
                {
                    "id": str(p.id),
                    "name": getattr(p, "name", ""),
                    "sku": getattr(p, "sku", ""),
                    "price": float(getattr(p, "unit_price", 0.0)),
                    "category": getattr(p, "category_name", None),
                }
                for p in products
            ],
        }


# Register Catalog Tools
tool_registry.register(SearchCatalogProductsTool())