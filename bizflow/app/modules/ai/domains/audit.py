"""Audit Operational Tools for BizFlow AI."""
from typing import Any, Dict
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.ai.enums import ToolCategory, ToolRiskLevel
from app.modules.ai.tools.base import BaseBizFlowTool, ToolContext
from app.modules.ai.tools.registry import tool_registry
from app.modules.audit.service import AuditService


class SearchAuditLogsTool(BaseBizFlowTool):
    """Search tenant operational audit logs for compliance officers."""

    name = "search_audit_logs"
    description = "Queries system security and operational audit logs for specific actions or actors."
    category = ToolCategory.ADMIN
    risk_level = ToolRiskLevel.MEDIUM
    requires_confirmation = False
    required_permission = "audit.log.read"

    def get_parameters_schema(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "action": {"type": "string", "description": "Action code filter (e.g. 'order.create', 'user.login')"},
                "limit": {"type": "integer", "default": 20, "description": "Maximum records to fetch"},
            },
        }

    async def execute(
        self,
        db: AsyncSession,
        ctx: ToolContext,
        arguments: Dict[str, Any],
    ) -> Dict[str, Any]:
        audit_service = AuditService(db)
        action_filter = arguments.get("action")
        limit = arguments.get("limit", 20)

        logs = await audit_service.get_audit_logs(
            organization_id=ctx.organization_id,
            action=action_filter,
            limit=limit,
        )
        return {
            "count": len(logs),
            "logs": [
                {
                    "id": str(log.id),
                    "action": getattr(log, "action", ""),
                    "actor_id": str(getattr(log, "actor_id", "")),
                    "timestamp": str(getattr(log, "created_at", "")),
                }
                for log in logs
            ],
        }


# Register Audit Tools
tool_registry.register(SearchAuditLogsTool())