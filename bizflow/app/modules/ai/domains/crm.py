"""CRM Operational Tools for BizFlow AI."""
from typing import Any, Dict, Optional
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.ai.enums import ToolCategory, ToolRiskLevel
from app.modules.ai.tools.base import BaseBizFlowTool, ToolContext
from app.modules.ai.tools.registry import tool_registry
from app.modules.crm.service import CRMService


class SearchCustomersTool(BaseBizFlowTool):
    """Search and filter customer records by query string or status."""

    name = "search_customers"
    description = "Searches for customers by name, email, or company in the CRM module."
    category = ToolCategory.CRM
    risk_level = ToolRiskLevel.LOW
    requires_confirmation = False
    required_permission = "crm.customer.read"

    def get_parameters_schema(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Search term for customer name, email, or company"},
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
        crm_service = CRMService(db)
        query_str = arguments.get("query", "")
        limit = arguments.get("limit", 10)

        # Execute read via domain application service
        customers = await crm_service.search_customers(
            organization_id=ctx.organization_id,
            query=query_str,
            limit=limit,
        )
        return {
            "count": len(customers),
            "customers": [
                {
                    "id": str(c.id),
                    "name": getattr(c, "name", ""),
                    "email": getattr(c, "email", ""),
                    "company": getattr(c, "company_name", ""),
                }
                for c in customers
            ],
        }


class CreateCustomerTool(BaseBizFlowTool):
    """Creates a new customer record in the CRM."""

    name = "create_customer"
    description = "Creates a new customer record in the CRM system."
    category = ToolCategory.CRM
    risk_level = ToolRiskLevel.MEDIUM
    requires_confirmation = True
    required_permission = "crm.customer.write"

    def get_parameters_schema(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Customer full name or business entity title"},
                "email": {"type": "string", "description": "Primary contact email address"},
                "phone": {"type": "string", "description": "Contact phone number"},
                "company_name": {"type": "string", "description": "Associated company title"},
            },
            "required": ["name", "email"],
        }

    async def execute(
        self,
        db: AsyncSession,
        ctx: ToolContext,
        arguments: Dict[str, Any],
    ) -> Dict[str, Any]:
        crm_service = CRMService(db)
        customer = await crm_service.create_customer(
            organization_id=ctx.organization_id,
            user_id=ctx.user_id,
            payload=arguments,
        )
        return {
            "success": True,
            "customer_id": str(customer.id),
            "message": f"Customer '{customer.name}' created successfully.",
        }


# Register CRM Tools
tool_registry.register(SearchCustomersTool())
tool_registry.register(CreateCustomerTool())