from __future__ import annotations

from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.core.exceptions import TenantIsolationError, ValidationError
from app.modules.ai.enums import ActionRisk, ToolCategory, ToolRiskLevel
from app.modules.ai.runtime import AgentContext, sanitize_ui_context
from app.modules.ai.security import AISecurityGateway, classify_tool_risk
from app.modules.ai.tools.base import BaseBizFlowTool, ToolContext


class FakeTool(BaseBizFlowTool):
    description = "Fake policy tool"
    category = ToolCategory.READ
    risk_level = ToolRiskLevel.LOW
    required_permission = "ai.fake.read"

    def __init__(
        self,
        name: str = "fake_tool",
        *,
        category: ToolCategory = ToolCategory.READ,
        risk_level: ToolRiskLevel = ToolRiskLevel.LOW,
        requires_confirmation: bool = False,
    ) -> None:
        self.name = name
        self.category = category
        self.risk_level = risk_level
        self.requires_confirmation = requires_confirmation

    async def execute(self, db, ctx: ToolContext, arguments):
        del db, ctx, arguments
        return {"ok": True}

    def get_parameters_schema(self):
        return {"type": "object", "properties": {}}


def _ctx(*, business_scope_id=None, ui_context=None) -> AgentContext:
    return AgentContext(
        actor_id=uuid4(),
        organization_id=uuid4(),
        business_scope_id=business_scope_id or uuid4(),
        permissions=frozenset({"ai.fake.read"}),
        request_id="req-security-test",
        conversation_id=uuid4(),
        ui_context=sanitize_ui_context(ui_context),
    )


def test_risk_classification_maps_tool_metadata_to_r0_r5() -> None:
    assert classify_tool_risk(FakeTool(category=ToolCategory.READ)) == ActionRisk.READ
    assert classify_tool_risk(FakeTool(category=ToolCategory.ANALYTICS)) == ActionRisk.ANALYTICAL
    assert classify_tool_risk(FakeTool(category=ToolCategory.CRM)) == ActionRisk.LOW
    assert classify_tool_risk(FakeTool(risk_level=ToolRiskLevel.MEDIUM)) == ActionRisk.MEDIUM
    assert classify_tool_risk(FakeTool(risk_level=ToolRiskLevel.HIGH)) == ActionRisk.HIGH
    assert classify_tool_risk(FakeTool(risk_level=ToolRiskLevel.CRITICAL)) == ActionRisk.CRITICAL


def test_forged_client_context_does_not_change_agent_authority() -> None:
    attacker_org_id = uuid4()
    ctx = _ctx(
        ui_context={
            "module": "catalog",
            "organization_id": str(attacker_org_id),
            "business_scope_id": str(uuid4()),
            "permissions": ["access.role.manage"],
        }
    )

    assert ctx.organization_id != attacker_org_id
    assert not hasattr(ctx.ui_context, "organization_id")
    assert ctx.permissions == frozenset({"ai.fake.read"})


def test_security_gateway_rejects_disallowed_agent_tool() -> None:
    gateway = AISecurityGateway(session=object())  # type: ignore[arg-type]

    with pytest.raises(ValidationError, match="not available"):
        gateway.evaluate_tool_request(
            ctx=_ctx(),
            tool=FakeTool("dangerous_tool"),
            allowed_tool_names={"safe_tool"},
            requested_tool_count=0,
            max_tool_calls=3,
        )


def test_security_gateway_rejects_tool_limit_exhaustion() -> None:
    gateway = AISecurityGateway(session=object())  # type: ignore[arg-type]

    with pytest.raises(ValidationError, match="limit exceeded"):
        gateway.evaluate_tool_request(
            ctx=_ctx(),
            tool=FakeTool("safe_tool"),
            allowed_tool_names={"safe_tool"},
            requested_tool_count=3,
            max_tool_calls=3,
        )


def test_security_gateway_requires_approval_for_medium_and_higher_risk() -> None:
    gateway = AISecurityGateway(session=object())  # type: ignore[arg-type]

    decision = gateway.evaluate_tool_request(
        ctx=_ctx(),
        tool=FakeTool("risky_tool", risk_level=ToolRiskLevel.MEDIUM),
        allowed_tool_names={"risky_tool"},
        requested_tool_count=0,
        max_tool_calls=3,
    )

    assert decision.risk == ActionRisk.MEDIUM
    assert decision.approval_required is True


@pytest.mark.asyncio
async def test_security_gateway_rejects_cross_business_scope_context(monkeypatch) -> None:
    org_scope_id = uuid4()
    forged_scope_id = uuid4()
    organization_id = uuid4()

    class FakeOrganizationRepository:
        def __init__(self, session) -> None:
            self.session = session

        async def get_by_id_or_raise(self, org_id):
            assert org_id == organization_id
            return SimpleNamespace(id=organization_id, business_scope_id=org_scope_id)

    monkeypatch.setattr(
        "app.modules.ai.security.OrganizationRepository",
        FakeOrganizationRepository,
    )

    gateway = AISecurityGateway(session=object())  # type: ignore[arg-type]

    with pytest.raises(TenantIsolationError, match="business scope"):
        await gateway.validate_tool_context(
            organization_id=organization_id,
            business_scope_id=forged_scope_id,
        )
