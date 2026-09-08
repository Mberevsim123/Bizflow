"""CRM Operational Tools for BizFlow AI."""
from typing import Any, Dict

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
        query_str = str(arguments.get("query", "")).strip()
        limit = max(1, min(int(arguments.get("limit", 10) or 10), 25))

        # Execute read via domain application service
        customers, _ = await crm_service.get_customers(
            organization_id=ctx.organization_id,
            search=query_str,
            limit=limit,
        )
        return {
            "count": len(customers),
            "customers": [
                {
                    "id": str(c.id),
                    "name": getattr(c, "display_name", ""),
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
    required_permission = "crm.customer.create"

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
        display_name = str(arguments.get("name", "")).strip()
        customer = await crm_service.create_customer(
            organization_id=ctx.organization_id,
            display_name=display_name,
            actor_id=ctx.user_id,
            email=arguments.get("email"),
            phone=arguments.get("phone"),
            company_name=arguments.get("company_name"),
        )
        return {
            "success": True,
            "customer_id": str(customer.id),
            "message": f"Customer '{customer.display_name}' created successfully.",
        }


# Register CRM Tools
tool_registry.register(SearchCustomersTool())
tool_registry.register(CreateCustomerTool())
