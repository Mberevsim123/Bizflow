"""Finance Operational Tools for BizFlow AI."""
from typing import Any, Dict
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.enums import PaymentStatus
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

        status_map = {
            "pending": PaymentStatus.PENDING,
            "paid": PaymentStatus.PAID,
            "overdue": PaymentStatus.OVERDUE,
        }
        receivables, total = await finance_service.get_receivables(
            organization_id=ctx.organization_id,
            status=status_map.get(status_filter),
            limit=100,
        )
        overdue_receivables = (
            await finance_service.get_overdue_receivables(ctx.organization_id)
            if status_filter in {"all", "overdue"}
            else []
        )
        summary = {
            "total_matching": total,
            "outstanding_amount": float(sum(item.balance for item in receivables)),
            "overdue_count": len(overdue_receivables),
            "overdue_amount": float(sum(item.balance for item in overdue_receivables)),
            "sample": [
                {
                    "receivable_id": str(item.id),
                    "reference_number": item.reference_number,
                    "customer_id": str(item.customer_id),
                    "status": item.status.value,
                    "amount": float(item.amount),
                    "balance": float(item.balance),
                    "due_date": item.due_date.isoformat() if item.due_date else None,
                }
                for item in receivables[:10]
            ],
        }
        return {
            "status_filter": status_filter,
            "summary": summary,
        }


# Register Finance Tools
tool_registry.register(GetOutstandingInvoicesSummaryTool())
