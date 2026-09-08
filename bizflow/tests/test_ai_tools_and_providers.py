from __future__ import annotations

from uuid import uuid4

import pytest

from app.modules.access.models import ScopeType
from app.modules.access.permissions import PermissionRegistry, register_all_permissions
from app.modules.access.policies import TargetScope
from app.modules.ai.enums import ToolCategory
from app.modules.ai.exceptions import ProviderExecutionException
from app.modules.ai.models import AIConfig, Conversation
from app.modules.ai.providers.factory import AIProviderFactory
from app.modules.ai.tools.base import BaseBizFlowTool, ToolContext
from app.modules.ai.tools.executor import AIToolExecutor
from app.modules.ai.tools.read import register_read_tools
from app.modules.ai.tools.registry import tool_registry


def test_provider_factory_rejects_unknown_provider_without_fallback() -> None:
    with pytest.raises(ProviderExecutionException, match="Unsupported AI provider"):
        AIProviderFactory.create_provider("unknown-provider", api_key="secret")


def test_registered_ai_tools_exclude_identity_access_and_organization_tools() -> None:
    register_read_tools()

    tool_names = {tool.name for tool in tool_registry.list_tools()}

    assert "web_search" in tool_names
    assert "search_knowledge_base" in tool_names
    assert "inspect_file_chunks" in tool_names
    assert not any("identity" in name for name in tool_names)
    assert not any("access" in name for name in tool_names)
    assert not any("organization" in name or "organisation" in name for name in tool_names)


def test_ai_model_defaults_match_canonical_gemini_default() -> None:
    assert Conversation.__table__.c.model.default.arg == "gemini-3.6-flash"
    assert AIConfig.__table__.c.default_model.default.arg == "gemini-3.6-flash"


def test_registered_ai_tool_permissions_exist_in_access_catalog() -> None:
    register_all_permissions()
    register_read_tools()

    permission_codes = PermissionRegistry.get_codes()
    missing_permissions = sorted(
        {
            tool.required_permission
            for tool in tool_registry.list_tools()
            if tool.required_permission and tool.required_permission not in permission_codes
        }
    )

    assert missing_permissions == []


@pytest.mark.asyncio
async def test_ai_tool_executor_uses_organization_scope_for_permission_checks(monkeypatch: pytest.MonkeyPatch) -> None:
    captured: dict[str, TargetScope] = {}

    class FakeAccessService:
        def __init__(self, db) -> None:
            self.db = db

        async def build_authorization_context(self, actor):
            return object()

        async def require_permission(self, actor, permission_code, target_scope, context) -> None:
            captured["target_scope"] = target_scope

    class FakeTool(BaseBizFlowTool):
        name = "fake_permissioned_ai_tool"
        description = "Fake permissioned tool"
        category = ToolCategory.CRM
        required_permission = "crm.customer.read"

        async def execute(self, db, ctx, arguments):
            return {"ok": True}

        def get_parameters_schema(self):
            return {"type": "object", "properties": {}}

    monkeypatch.setattr("app.modules.ai.tools.executor.AccessService", FakeAccessService)

    ctx = ToolContext(
        organization_id=uuid4(),
        user_id=uuid4(),
        conversation_id=uuid4(),
    )

    await AIToolExecutor(db=object())._verify_tool_authorization(ctx, FakeTool())

    assert captured["target_scope"].scope_type == ScopeType.ORGANIZATION
    assert captured["target_scope"].scope_id is None
