"""Finance Operational Tools for BizFlow AI."""
from typing import Any, Dict
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.ai.enums import ToolCategory, ToolRiskLevel
from app.modules.ai.tools.base import BaseBizFlowTool, ToolContext
from app.modules.ai.tools.registry import tool_registry
from app.modules.finance.service import FinanceService


class GetOutstandingInvoicesSummaryTool(BaseBizFlowTool):
    """Retrieve summary of open, overdue, and pending customer invoices."""

    name = "get_outstanding_invoices_summary"
    description = "Retrieves outstanding, overdue, and paid billing invoice statistics for accounts receivable analysis."
    category = ToolCategory.FINANCIAL
    risk_level = ToolRiskLevel.LOW
    requires_confirmation = False
    required_permission = "finance.invoice.read"

    def get_parameters_schema(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "status": {
                    "type": "string",
                    "enum": ["all", "overdue", "pending", "paid"],
                    "default": "all",
                    "description": "Invoice payment state filter",
                }
            },
        }

    async def execute(
        self,
        db: AsyncSession,
        ctx: ToolContext,
        arguments: Dict[str, Any],
    ) -> Dict[str, Any]:
        finance_service = FinanceService(db)
        status_filter = arguments.get("status", "all")

        summary = await finance_service.get_invoice_summary(
            organization_id=ctx.organization_id,
            status=status_filter,
        )
        return {"status_filter": status_filter, "summary": summary}


# Register Finance Tools
tool_registry.register(GetOutstandingInvoicesSummaryTool())