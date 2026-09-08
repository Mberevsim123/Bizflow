"""Authorized Tool Execution Engine.

Handles authorization checks, confirmation workflows, error isolation,
and audit logging in AIToolCall database records.
"""
import time
from typing import Any, Dict, Optional
from uuid import UUID

from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import get_logger
from app.modules.access.models import ScopeType
from app.modules.access.policies import TargetScope
from app.modules.access.service import AccessService, ActorContext
from app.modules.ai.enums import ToolExecutionStatus
from app.modules.ai.exceptions import ToolExecutionException, ToolUnauthorizedException
from app.modules.ai.models import AIToolCall
from app.modules.ai.tools.base import BaseBizFlowTool, ToolContext
from app.modules.ai.tools.registry import tool_registry

logger = get_logger(__name__)


class ToolExecutionResult(BaseModel):
    """Result object returned after executing an operational tool request."""

    tool_call_id: UUID
    tool_name: str
    status: ToolExecutionStatus
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    duration_ms: Optional[int] = None
    requires_user_confirmation: bool = False


class AIToolExecutor:
    """Orchestrates secure, authorized, and audited execution of AI operational tools."""

    def __init__(self, db: AsyncSession):
        self.db = db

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
        arguments: Dict[str, Any],
        message_id: Optional[UUID] = None,
        user_confirmed: bool = False,
        existing_tool_call: Optional[AIToolCall] = None,
    ) -> ToolExecutionResult:
        """Executes a target tool, enforcing permissions and recording audit trails in AIToolCall."""
        tool = tool_registry.get_tool(tool_name)
        if not tool:
            raise ToolExecutionException(f"Unknown tool '{tool_name}' requested.")

        # 1. Initialize Audit Log Entity in PENDING State
        if existing_tool_call is not None:
            if existing_tool_call.organization_id != ctx.organization_id:
                raise ToolExecutionException("Tool call does not belong to the active organization.")
            if existing_tool_call.user_id != ctx.user_id:
                raise ToolExecutionException("Tool call does not belong to the active user.")
            if existing_tool_call.conversation_id != ctx.conversation_id:
                raise ToolExecutionException("Tool call does not belong to the active conversation.")
            if existing_tool_call.tool_name != tool_name:
                raise ToolExecutionException("Tool call name does not match the requested tool.")
            tool_call_record = existing_tool_call
            tool_call_record.arguments = arguments
        else:
            tool_call_record = AIToolCall(
                organization_id=ctx.organization_id,
                user_id=ctx.user_id,
                conversation_id=ctx.conversation_id,
                message_id=message_id,
                tool_name=tool_name,
                arguments=arguments,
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
        if tool.requires_confirmation and not user_confirmed:
            tool_call_record.status = ToolExecutionStatus.CONFIRMATION_REQUIRED
            await self.db.commit()
            return ToolExecutionResult(
                tool_call_id=tool_call_record.id,
                tool_name=tool_name,
                status=ToolExecutionStatus.CONFIRMATION_REQUIRED,
                requires_user_confirmation=True,
                result={
                    "confirmation_prompt": f"Action '{tool_name}' will mutate business data. Please explicitly confirm execution.",
                    "proposed_arguments": arguments,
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
