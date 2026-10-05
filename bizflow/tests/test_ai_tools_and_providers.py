from __future__ import annotations

import asyncio
from typing import Any
from uuid import uuid4

import pytest

from app.core.config import Settings
from app.modules.access.models import ScopeType
from app.modules.access.permissions import PermissionRegistry, register_all_permissions
from app.modules.access.policies import TargetScope
from app.modules.ai.domains.inventory import PrepareInventoryMovementTool
from app.modules.ai.enums import ToolCategory
from app.modules.ai.exceptions import ProviderExecutionException
from app.modules.ai.models import AIConfig, Conversation
from app.modules.ai.providers.base import AIProvider, LLMResponse
from app.modules.ai.providers.factory import AIProviderFactory
from app.modules.ai.providers.gateway import AIProviderGateway
from app.modules.ai.providers.gemini import GeminiProvider
from app.modules.ai.schemas import ChatResponse, MessageResponse
from app.modules.ai.tools.base import BaseBizFlowTool, ToolContext
from app.modules.ai.tools.executor import AIToolExecutor
from app.modules.ai.tools.read import register_read_tools
from app.modules.ai.tools.registry import tool_registry


def test_provider_factory_rejects_unknown_provider_without_fallback() -> None:
    with pytest.raises(ProviderExecutionException, match="Unsupported AI provider"):
        AIProviderFactory.create_provider("unknown-provider", api_key="secret")


def test_provider_factory_wraps_vendor_in_gateway() -> None:
    provider = AIProviderFactory.create_provider("gemini", api_key="secret")

    assert isinstance(provider, AIProviderGateway)


def test_ai_default_provider_and_model_aliases_are_supported() -> None:
    cfg = Settings(
        _env_file=None,
        AI_DEFAULT_PROVIDER="openai",
        AI_DEFAULT_MODEL="gpt-4.1",
    )

    assert cfg.ai_provider == "openai"
    assert cfg.ai_model == "gpt-4.1"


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


def test_gemini_tool_schema_sanitizer_flattens_pydantic_refs() -> None:
    provider = GeminiProvider(api_key="secret", model="gemini-3.6-flash")
    tool = PrepareInventoryMovementTool()

    sanitized = provider._sanitize_tool_schema(tool.get_parameters_schema())

    assert "$defs" not in sanitized
    assert "additionalProperties" not in str(sanitized)
    assert "additional_properties" not in str(sanitized)
    assert "$ref" not in sanitized["properties"]["movement_type"]
    assert sanitized["properties"]["movement_type"]["enum"] == [
        "inbound",
        "outbound",
        "adjustment",
        "transfer_in",
        "transfer_out",
        "return",
        "count_adjustment",
        "receipt",
        "shipment",
    ]
    assert sanitized["properties"]["items"]["items"]["properties"]["product_id"]["type"] == "string"

    converted = provider._convert_tools([
        {
            "name": tool.name,
            "description": tool.description,
            "parameters": tool.get_parameters_schema(),
        }
    ])

    assert converted is not None


def test_chat_response_accepts_tool_execution_summary_payload() -> None:
    conversation_id = uuid4()
    tool_call_id = uuid4()

    response = ChatResponse(
        conversation_id=conversation_id,
        title="Prepare movement",
        message=MessageResponse(
            id=uuid4(),
            conversation_id=conversation_id,
            role="assistant",
            content="",
            created_at="2026-10-03T20:01:27Z",
        ),
        tool_calls=[
            {
                "tool_call_id": tool_call_id,
                "tool_name": "prepare_inventory_movement",
                "status": "confirmation_required",
                "requires_user_confirmation": True,
                "result": {
                    "proposed_arguments": {
                        "warehouse_id": str(uuid4()),
                    },
                },
            }
        ],
    )

    serialized = response.model_dump(mode="json")

    assert serialized["tool_calls"][0]["id"] == str(tool_call_id)
    assert serialized["tool_calls"][0]["status"] == "confirmation_required"
    assert serialized["tool_calls"][0]["requires_user_confirmation"] is True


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


class FakeProvider(AIProvider):
    def __init__(self, failures_before_success: int = 0, delay: float = 0.0):
        super().__init__(api_key="fake", model="fake-model")
        self.failures_before_success = failures_before_success
        self.delay = delay
        self.calls = 0
        self.active_calls = 0
        self.max_active_calls = 0

    async def generate_response(
        self,
        messages: list[dict[str, Any]],
        system_prompt: str | None = None,
        tools: list[dict[str, Any]] | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
        **kwargs: Any,
    ) -> LLMResponse:
        del messages, system_prompt, tools, temperature, max_tokens, kwargs
        self.calls += 1
        self.active_calls += 1
        self.max_active_calls = max(self.max_active_calls, self.active_calls)
        try:
            if self.delay:
                await asyncio.sleep(self.delay)
            if self.calls <= self.failures_before_success:
                raise ProviderExecutionException("Transient provider failure")
            return LLMResponse(content="ok", input_tokens=1, output_tokens=1)
        finally:
            self.active_calls -= 1

    async def stream_response(self, *args, **kwargs):
        del args, kwargs
        yield "ok"

    async def health_check(self) -> bool:
        return True


@pytest.mark.asyncio
async def test_gemini_stream_response_awaits_async_chat_stream(monkeypatch: pytest.MonkeyPatch) -> None:
    class FakePart:
        text = "hello"
        function_call = None

    class FakeContent:
        parts = [FakePart()]

    class FakeCandidate:
        content = FakeContent()

    class FakeChunk:
        candidates = [FakeCandidate()]

    class FakeStream:
        def __aiter__(self):
            return self

        async def __anext__(self):
            if getattr(self, "_done", False):
                raise StopAsyncIteration
            self._done = True
            return FakeChunk()

    class FakeChat:
        async def send_message_stream(self, **kwargs):
            self.kwargs = kwargs
            return FakeStream()

    class FakeChats:
        def __init__(self):
            self.chat = FakeChat()

        def create(self, **kwargs):
            self.kwargs = kwargs
            return self.chat

    class FakeAio:
        def __init__(self):
            self.chats = FakeChats()

    class FakeClient:
        def __init__(self):
            self.aio = FakeAio()

    provider = GeminiProvider(api_key="secret", model="gemini-3.6-flash")
    monkeypatch.setattr(provider, "_get_client", lambda: FakeClient())

    chunks = [
        chunk
        async for chunk in provider.stream_response(
            messages=[{"role": "user", "content": "Say hello"}],
        )
    ]

    assert chunks == ["hello"]


@pytest.mark.asyncio
async def test_provider_gateway_retries_retryable_failures() -> None:
    provider = FakeProvider(failures_before_success=2)
    gateway = AIProviderGateway(
        provider,
        max_retries=2,
        base_delay_seconds=0,
        max_delay_seconds=0,
    )

    response = await gateway.generate_response(messages=[{"role": "user", "content": "hi"}])

    assert response.content == "ok"
    assert provider.calls == 3


@pytest.mark.asyncio
async def test_provider_gateway_caps_concurrent_calls() -> None:
    provider = FakeProvider(delay=0.01)
    gateway = AIProviderGateway(
        provider,
        max_concurrency=1,
        max_retries=0,
    )

    await asyncio.gather(
        gateway.generate_response(messages=[{"role": "user", "content": "one"}]),
        gateway.generate_response(messages=[{"role": "user", "content": "two"}]),
        gateway.generate_response(messages=[{"role": "user", "content": "three"}]),
    )

    assert provider.calls == 3
    assert provider.max_active_calls == 1
