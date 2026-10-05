"""Security gateway policies for BizFlow AI tool execution."""
from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from app.core.exceptions import TenantIsolationError, ValidationError
from app.modules.ai.enums import ActionRisk, ToolCategory, ToolRiskLevel
from app.modules.ai.repository import AIControlPolicyRepository
from app.modules.organization.repository import OrganizationRepository

if TYPE_CHECKING:
    from uuid import UUID

    from sqlalchemy.ext.asyncio import AsyncSession

    from app.modules.ai.runtime import AgentContext
    from app.modules.ai.tools.base import BaseBizFlowTool


RISK_ORDER: dict[ActionRisk, int] = {
    ActionRisk.READ: 0,
    ActionRisk.ANALYTICAL: 1,
    ActionRisk.LOW: 2,
    ActionRisk.MEDIUM: 3,
    ActionRisk.HIGH: 4,
    ActionRisk.CRITICAL: 5,
}


@dataclass(frozen=True, slots=True)
class ToolPolicyDecision:
    """Deterministic policy decision for an AI tool request."""

    tool_name: str
    risk: ActionRisk
    approval_required: bool
    reason: str


class AISecurityGateway:
    """Central policy enforcement before any AI-driven tool execution."""

    DEFAULT_MAX_TOOL_CALLS = 3

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def validate_agent_context(self, ctx: AgentContext) -> None:
        """Verify server-derived tenant and business-scope context."""
        org = await OrganizationRepository(self._session).get_by_id_or_raise(
            ctx.organization_id
        )
        if org.business_scope_id != ctx.business_scope_id:
            raise TenantIsolationError(
                "AI execution business scope does not match the active organization."
            )

    async def validate_tool_context(
        self,
        *,
        organization_id: UUID,
        business_scope_id: UUID | None,
    ) -> None:
        """Verify a lower-level tool context is tenant/scope-consistent."""
        org = await OrganizationRepository(self._session).get_by_id_or_raise(
            organization_id
        )
        if business_scope_id is not None and org.business_scope_id != business_scope_id:
            raise TenantIsolationError(
                "AI tool execution business scope does not match the active organization."
            )

    async def validate_ai_enabled(self, organization_id: UUID) -> None:
        """Block all AI runtime work when the organization disables AI."""
        policy = await AIControlPolicyRepository(self._session).get_or_create(organization_id)
        if not policy.ai_enabled:
            raise ValidationError("AI is disabled for this organization.")

    async def validate_tool_allowed_by_control_policy(
        self,
        *,
        organization_id: UUID,
        tool: BaseBizFlowTool,
    ) -> None:
        """Enforce organization-level Control Center switches for tool execution."""
        policy = await AIControlPolicyRepository(self._session).get_or_create(organization_id)
        if not policy.ai_enabled:
            raise ValidationError("AI is disabled for this organization.")

        if tool.category == ToolCategory.ANALYTICS and not policy.analytics_enabled:
            raise ValidationError("AI analytics tools are disabled for this organization.")

        is_action = (
            tool.requires_confirmation
            or RISK_ORDER[classify_tool_risk(tool)] >= RISK_ORDER[ActionRisk.MEDIUM]
            or tool.category == ToolCategory.WRITE
        )
        if not is_action:
            return

        if not policy.autonomous_actions_enabled and not tool.requires_confirmation:
            raise ValidationError("Autonomous AI actions are disabled for this organization.")

        disabled_action_categories = {
            ToolCategory.WRITE: policy.catalog_actions_enabled,
            ToolCategory.INVENTORY: policy.inventory_actions_enabled,
            ToolCategory.PURCHASING: policy.purchasing_actions_enabled,
            ToolCategory.FINANCIAL: policy.finance_actions_enabled,
        }
        if tool.category == ToolCategory.CRM:
            return

        if tool.category in disabled_action_categories and not disabled_action_categories[tool.category]:
            raise ValidationError(
                f"AI {tool.category.value} actions are disabled for this organization."
            )

    def evaluate_tool_request(
        self,
        *,
        ctx: AgentContext,
        tool: BaseBizFlowTool,
        allowed_tool_names: set[str],
        requested_tool_count: int,
        max_tool_calls: int | None = None,
    ) -> ToolPolicyDecision:
        """Validate allowlist, execution limit, and risk/approval policy."""
        del ctx  # Reserved for future per-actor policy conditions.

        if tool.name not in allowed_tool_names:
            raise ValidationError(
                f"Tool '{tool.name}' is not available to the routed AI agent."
            )

        effective_max = max_tool_calls or self.DEFAULT_MAX_TOOL_CALLS
        if requested_tool_count >= effective_max:
            raise ValidationError(
                f"AI tool execution limit exceeded for this request ({effective_max})."
            )

        risk = classify_tool_risk(tool)
        approval_required = (
            tool.requires_confirmation
            or RISK_ORDER[risk] >= RISK_ORDER[ActionRisk.MEDIUM]
        )
        return ToolPolicyDecision(
            tool_name=tool.name,
            risk=risk,
            approval_required=approval_required,
            reason="Tool request satisfied agent allowlist, tenant, and risk policy.",
        )


def classify_tool_risk(tool: BaseBizFlowTool) -> ActionRisk:
    """Map tool metadata to the canonical R0-R5 BizFlow AI risk model."""
    if tool.risk_level == ToolRiskLevel.CRITICAL:
        return ActionRisk.CRITICAL
    if tool.risk_level == ToolRiskLevel.HIGH:
        return ActionRisk.HIGH
    if tool.risk_level == ToolRiskLevel.MEDIUM:
        return ActionRisk.MEDIUM

    if tool.category == ToolCategory.ANALYTICS:
        return ActionRisk.ANALYTICAL
    if tool.category in {ToolCategory.READ, ToolCategory.DOCUMENT}:
        return ActionRisk.READ

    return ActionRisk.LOW
