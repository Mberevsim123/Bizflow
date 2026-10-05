"""Authorized Tool Execution Engine.

Handles authorization checks, confirmation workflows, error isolation,
and audit logging in AIToolCall database records.
"""
import time
from datetime import timedelta
from typing import Any
from uuid import UUID

from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.utils import utc_now
from app.core.config import settings
from app.core.logging import get_logger
from app.modules.access.models import ScopeType
from app.modules.access.policies import TargetScope
from app.modules.access.service import AccessService, ActorContext
from app.modules.ai.enums import ActionRisk, AIApprovalStatus, ToolExecutionStatus
from app.modules.ai.exceptions import ToolExecutionException, ToolUnauthorizedException
from app.modules.ai.models import AIApproval, AIToolCall
from app.modules.ai.security import RISK_ORDER, AISecurityGateway, classify_tool_risk
from app.modules.ai.tools.base import BaseBizFlowTool, ToolContext
from app.modules.ai.tools.registry import tool_registry

logger = get_logger(__name__)


class ToolExecutionResult(BaseModel):
    """Result object returned after executing an operational tool request."""

    tool_call_id: UUID
    tool_name: str
    status: ToolExecutionStatus
    result: dict[str, Any] | None = None
    error: str | None = None
    duration_ms: int | None = None
    requires_user_confirmation: bool = False


class AIToolExecutor:
    """Orchestrates secure, authorized, and audited execution of AI operational tools."""

    def __init__(self, db: AsyncSession):
        self.db = db

    @staticmethod
    def _resource_id_from_arguments(arguments: dict[str, Any]) -> UUID | None:
        for key, value in arguments.items():
            if key == "id" or key.endswith("_id"):
                try:
                    return UUID(str(value))
                except (TypeError, ValueError):
                    continue
        return None

    async def _ensure_approval_record(
        self,
        *,
        ctx: ToolContext,
        tool: BaseBizFlowTool,
        tool_call: AIToolCall,
        risk: ActionRisk,
    ) -> AIApproval:
        """Create a durable approval request for a pending tool call."""
        stmt = select(AIApproval).where(
            AIApproval.organization_id == ctx.organization_id,
            AIApproval.tool_call_id == tool_call.id,
        )
        existing = await self.db.scalar(stmt)
        if existing is not None:
            return existing

        expiry_minutes = int(getattr(settings, "ai_approval_expiry_minutes", 30))
        expiry_minutes = max(1, min(expiry_minutes, 24 * 60))
        approval = AIApproval(
            organization_id=ctx.organization_id,
            business_scope_id=ctx.business_scope_id,
            tool_call_id=tool_call.id,
            conversation_id=ctx.conversation_id,
            requested_by_user_id=ctx.user_id,
            request_id=ctx.request_id,
            proposed_action=tool.name,
            resource_type=tool.category.value,
            resource_id=self._resource_id_from_arguments(tool_call.arguments),
            arguments=tool_call.arguments,
            risk_level=risk,
            status=AIApprovalStatus.PENDING,
            expires_at=utc_now() + timedelta(minutes=expiry_minutes),
            metadata_={
                "tool_category": tool.category.value,
                "tool_risk_level": tool.risk_level.value,
            },
        )
        self.db.add(approval)
        await self.db.flush()
        return approval

    async def _verify_tool_authorization(
        self,
        ctx: ToolContext,
        tool: BaseBizFlowTool,
    ) -> None:
        """Verifies actor authorization against BizFlow access management services."""
        if not tool.required_permission:
            return

        actor = ActorContext(actor_id=ctx.user_id, organization_id=ctx.organization_id)
        access_service = AccessService(self.db)

        try:
            auth_context = await access_service.build_authorization_context(actor)
            target_scope = TargetScope(scope_type=ScopeType.ORGANIZATION)
            await access_service.require_permission(
                actor=actor,
                permission_code=tool.required_permission,
                target_scope=target_scope,
                context=auth_context,
            )
        except Exception as exc:
            logger.warning(
                f"Unauthorized tool call attempt '{tool.name}' by user {ctx.user_id} in org {ctx.organization_id}: {exc}"
            )
            raise ToolUnauthorizedException(
                f"User lacks required permission '{tool.required_permission}' for tool '{tool.name}'."
            ) from exc

    async def execute_tool(
        self,
        ctx: ToolContext,
        tool_name: str,
        arguments: dict[str, Any],
        message_id: UUID | None = None,
        user_confirmed: bool = False,
        existing_tool_call: AIToolCall | None = None,
    ) -> ToolExecutionResult:
        """Executes a target tool, enforcing permissions and recording audit trails in AIToolCall."""
        tool = tool_registry.get_tool(tool_name)
        if not tool:
            raise ToolExecutionException(f"Unknown tool '{tool_name}' requested.")

        security_gateway = AISecurityGateway(self.db)
        await security_gateway.validate_tool_context(
            organization_id=ctx.organization_id,
            business_scope_id=ctx.business_scope_id,
        )
        await security_gateway.validate_tool_allowed_by_control_policy(
            organization_id=ctx.organization_id,
            tool=tool,
        )
        risk = classify_tool_risk(tool)
        approval_required = (
            tool.requires_confirmation
            or RISK_ORDER[risk] >= RISK_ORDER[ActionRisk.MEDIUM]
        )

        # 1. Initialize Audit Log Entity in PENDING State
        if existing_tool_call is not None:
            if existing_tool_call.organization_id != ctx.organization_id:
                raise ToolExecutionException("Tool call does not belong to the active organization.")
            if existing_tool_call.conversation_id != ctx.conversation_id:
                raise ToolExecutionException("Tool call does not belong to the active conversation.")
            if existing_tool_call.tool_name != tool_name:
                raise ToolExecutionException("Tool call name does not match the requested tool.")
            tool_call_record = existing_tool_call
            tool_call_record.user_id = ctx.user_id
            tool_call_record.arguments = arguments
            tool_call_record.business_scope_id = ctx.business_scope_id
            tool_call_record.request_id = ctx.request_id
            tool_call_record.risk_level = risk
            tool_call_record.approval_required = approval_required
        else:
            tool_call_record = AIToolCall(
                organization_id=ctx.organization_id,
                user_id=ctx.user_id,
                conversation_id=ctx.conversation_id,
                business_scope_id=ctx.business_scope_id,
                request_id=ctx.request_id,
                message_id=message_id,
                tool_name=tool_name,
                arguments=arguments,
                risk_level=risk,
                approval_required=approval_required,
                status=ToolExecutionStatus.PENDING,
            )
            self.db.add(tool_call_record)
            await self.db.flush()

        # 2. Check Permissions
        try:
            await self._verify_tool_authorization(ctx, tool)
        except ToolUnauthorizedException as exc:
            tool_call_record.status = ToolExecutionStatus.UNAUTHORIZED
            tool_call_record.error = str(exc)
            await self.db.commit()
            return ToolExecutionResult(
                tool_call_id=tool_call_record.id,
                tool_name=tool_name,
                status=ToolExecutionStatus.UNAUTHORIZED,
                error=str(exc),
            )

        # 3. Handle Confirmation Workflows for Sensitive / High-Risk Operations
        if approval_required and not user_confirmed:
            tool_call_record.status = ToolExecutionStatus.CONFIRMATION_REQUIRED
            approval = await self._ensure_approval_record(
                ctx=ctx,
                tool=tool,
                tool_call=tool_call_record,
                risk=risk,
            )
            await self.db.commit()
            return ToolExecutionResult(
                tool_call_id=tool_call_record.id,
                tool_name=tool_name,
                status=ToolExecutionStatus.CONFIRMATION_REQUIRED,
                requires_user_confirmation=True,
                result={
                    "confirmation_prompt": f"Action '{tool_name}' will mutate business data. Please explicitly confirm execution.",
                    "proposed_arguments": arguments,
                    "approval_id": str(approval.id),
                    "expires_at": approval.expires_at.isoformat(),
                },
            )

        # 4. Perform Tool Execution
        tool_call_record.status = ToolExecutionStatus.EXECUTING
        await self.db.flush()

        start_time = time.perf_counter()
        try:
            result_data = await tool.execute(self.db, ctx, arguments)
            duration_ms = int((time.perf_counter() - start_time) * 1000)

            tool_call_record.status = ToolExecutionStatus.SUCCESS
            tool_call_record.result = result_data
            tool_call_record.duration_ms = duration_ms
            await self.db.commit()

            return ToolExecutionResult(
                tool_call_id=tool_call_record.id,
                tool_name=tool_name,
                status=ToolExecutionStatus.SUCCESS,
                result=result_data,
                duration_ms=duration_ms,
            )

        except Exception as exc:
            duration_ms = int((time.perf_counter() - start_time) * 1000)
            logger.error(f"Error executing tool '{tool_name}': {exc}")

            tool_call_record.status = ToolExecutionStatus.ERROR
            tool_call_record.error = str(exc)
            tool_call_record.duration_ms = duration_ms
            await self.db.commit()

            return ToolExecutionResult(
                tool_call_id=tool_call_record.id,
                tool_name=tool_name,
                status=ToolExecutionStatus.ERROR,
                error=str(exc),
                duration_ms=duration_ms,
            )
