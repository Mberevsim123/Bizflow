from __future__ import annotations

from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.core.exceptions import ValidationError
from app.modules.ai.enums import ToolCategory, ToolRiskLevel
from app.modules.ai.security import AISecurityGateway
from app.modules.ai.tools.base import BaseBizFlowTool, ToolContext


class FakeTool(BaseBizFlowTool):
    name = "fake_tool"
    description = "Fake policy test tool"
    category = ToolCategory.READ
    risk_level = ToolRiskLevel.LOW
    requires_confirmation = False

    async def execute(self, db, ctx: ToolContext, arguments):
        del db, ctx, arguments
        return {"ok": True}

    def get_parameters_schema(self):
        return {"type": "object", "properties": {}}


def make_policy(**overrides):
    values = {
        "ai_enabled": True,
        "analytics_enabled": True,
        "recommendations_enabled": True,
        "catalog_actions_enabled": True,
        "inventory_actions_enabled": True,
        "purchasing_actions_enabled": True,
        "finance_actions_enabled": True,
        "autonomous_actions_enabled": True,
    }
    values.update(overrides)
    return SimpleNamespace(**values)


class FakePolicyRepository:
    policy = make_policy()

    def __init__(self, session) -> None:
        self.session = session

    async def get_or_create(self, organization_id):
        del organization_id
        return self.policy


@pytest.mark.asyncio
async def test_ai_control_policy_blocks_all_ai_when_disabled(monkeypatch) -> None:
    FakePolicyRepository.policy = make_policy(ai_enabled=False)
    monkeypatch.setattr(
        "app.modules.ai.security.AIControlPolicyRepository",
        FakePolicyRepository,
    )

    gateway = AISecurityGateway(session=object())

    with pytest.raises(ValidationError, match="AI is disabled"):
        await gateway.validate_ai_enabled(uuid4())


@pytest.mark.asyncio
async def test_ai_control_policy_blocks_disabled_analytics_tools(monkeypatch) -> None:
    FakePolicyRepository.policy = make_policy(
        analytics_enabled=False,
    )
    monkeypatch.setattr(
        "app.modules.ai.security.AIControlPolicyRepository",
        FakePolicyRepository,
    )
    tool = FakeTool()
    tool.category = ToolCategory.ANALYTICS

    gateway = AISecurityGateway(session=object())

    with pytest.raises(ValidationError, match="analytics tools are disabled"):
        await gateway.validate_tool_allowed_by_control_policy(
            organization_id=uuid4(),
            tool=tool,
        )


@pytest.mark.asyncio
async def test_ai_control_policy_blocks_disabled_inventory_actions(monkeypatch) -> None:
    FakePolicyRepository.policy = make_policy(
        inventory_actions_enabled=False,
    )
    monkeypatch.setattr(
        "app.modules.ai.security.AIControlPolicyRepository",
        FakePolicyRepository,
    )
    tool = FakeTool()
    tool.category = ToolCategory.INVENTORY
    tool.risk_level = ToolRiskLevel.MEDIUM
    tool.requires_confirmation = True

    gateway = AISecurityGateway(session=object())

    with pytest.raises(ValidationError, match="inventory actions are disabled"):
        await gateway.validate_tool_allowed_by_control_policy(
            organization_id=uuid4(),
            tool=tool,
        )


@pytest.mark.asyncio
async def test_ai_control_policy_allows_read_tools_when_actions_disabled(monkeypatch) -> None:
    FakePolicyRepository.policy = make_policy(
        inventory_actions_enabled=False,
        autonomous_actions_enabled=False,
    )
    monkeypatch.setattr(
        "app.modules.ai.security.AIControlPolicyRepository",
        FakePolicyRepository,
    )
    tool = FakeTool()
    tool.category = ToolCategory.INVENTORY
    tool.risk_level = ToolRiskLevel.LOW
    tool.requires_confirmation = False

    gateway = AISecurityGateway(session=object())

    await gateway.validate_tool_allowed_by_control_policy(
        organization_id=uuid4(),
        tool=tool,
    )
