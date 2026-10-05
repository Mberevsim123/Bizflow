from __future__ import annotations

from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.modules.ai.enums import ActionRisk, AIApprovalStatus, ToolExecutionStatus
from app.modules.ai.service import AIService


class FakeSession:
    def __init__(self) -> None:
        self.commits = 0

    async def commit(self) -> None:
        self.commits += 1


class FakeApprovalRepository:
    def __init__(self, approval) -> None:
        self.approval = approval

    async def get_by_id_or_raise(self, approval_id, organization_id):
        assert approval_id == self.approval.id
        assert organization_id == self.approval.organization_id
        return self.approval

    async def get_expired_pending(self, organization_id, now, *, limit=100):
        del limit
        if (
            self.approval.organization_id == organization_id
            and self.approval.status == AIApprovalStatus.PENDING
            and self.approval.expires_at <= now
        ):
            return [self.approval]
        return []


def make_tool_call(**kwargs):
    defaults = {
        "id": uuid4(),
        "organization_id": uuid4(),
        "user_id": uuid4(),
        "conversation_id": uuid4(),
        "message_id": uuid4(),
        "tool_name": "create_catalog_product",
        "arguments": {"sku": "APPROVED-1", "name": "Approved Item"},
        "status": ToolExecutionStatus.CONFIRMATION_REQUIRED,
        "error": None,
    }
    defaults.update(kwargs)
    return SimpleNamespace(**defaults)


def make_approval(**kwargs):
    organization_id = kwargs.pop("organization_id", uuid4())
    tool_call = kwargs.pop(
        "tool_call",
        make_tool_call(organization_id=organization_id),
    )
    defaults = {
        "id": uuid4(),
        "organization_id": organization_id,
        "business_scope_id": uuid4(),
        "tool_call_id": tool_call.id,
        "conversation_id": tool_call.conversation_id,
        "requested_by_user_id": tool_call.user_id,
        "approved_by_user_id": None,
        "request_id": "approval-test",
        "risk_level": ActionRisk.HIGH,
        "status": AIApprovalStatus.PENDING,
        "result": None,
        "rejection_reason": None,
        "expires_at": datetime.now(UTC) + timedelta(minutes=5),
        "approved_at": None,
        "executed_at": None,
        "metadata_": None,
        "tool_call": tool_call,
    }
    defaults.update(kwargs)
    return SimpleNamespace(**defaults)


def make_service(session: FakeSession, approval) -> AIService:
    service = AIService(session)  # type: ignore[arg-type]
    service._approval_repo = FakeApprovalRepository(approval)  # type: ignore[assignment]  # noqa: SLF001
    return service


@pytest.mark.asyncio
async def test_decide_approval_executes_once_and_duplicate_returns_cached_result(monkeypatch) -> None:
    approval = make_approval()
    session = FakeSession()
    service = make_service(session, approval)
    approver_id = uuid4()
    calls = 0

    class FakeExecutor:
        def __init__(self, db) -> None:
            self.db = db

        async def execute_tool(self, **kwargs):
            nonlocal calls
            calls += 1
            assert kwargs["existing_tool_call"] is approval.tool_call
            return SimpleNamespace(
                model_dump=lambda **_kwargs: {
                    "status": ToolExecutionStatus.SUCCESS.value,
                    "result": {"ok": True},
                }
            )

    monkeypatch.setattr("app.modules.ai.service.AIToolExecutor", FakeExecutor)

    first = await service.decide_approval(
        approval_id=approval.id,
        user_id=approver_id,
        organization_id=approval.organization_id,
        approve=True,
    )
    second = await service.decide_approval(
        approval_id=approval.id,
        user_id=approver_id,
        organization_id=approval.organization_id,
        approve=True,
    )

    assert calls == 1
    assert first["status"] == AIApprovalStatus.EXECUTED.value
    assert second["status"] == AIApprovalStatus.EXECUTED.value
    assert approval.approved_by_user_id == approver_id
    assert approval.executed_at is not None
    assert session.commits == 1


@pytest.mark.asyncio
async def test_expired_approval_is_cancelled_without_execution(monkeypatch) -> None:
    tool_call = make_tool_call()
    approval = make_approval(
        tool_call=tool_call,
        organization_id=tool_call.organization_id,
        expires_at=datetime.now(UTC) - timedelta(seconds=1),
    )
    session = FakeSession()
    service = make_service(session, approval)

    class FakeExecutor:
        def __init__(self, db) -> None:
            self.db = db

        async def execute_tool(self, **kwargs):
            del kwargs
            raise AssertionError("Expired approvals must not execute tools")

    monkeypatch.setattr("app.modules.ai.service.AIToolExecutor", FakeExecutor)

    result = await service.decide_approval(
        approval_id=approval.id,
        user_id=uuid4(),
        organization_id=approval.organization_id,
        approve=True,
    )

    assert result["status"] == AIApprovalStatus.EXPIRED.value
    assert approval.status == AIApprovalStatus.EXPIRED
    assert tool_call.status == ToolExecutionStatus.CANCELLED
    assert tool_call.error == "Tool execution approval expired."
    assert session.commits == 1


@pytest.mark.asyncio
async def test_rejected_approval_is_idempotent() -> None:
    tool_call = make_tool_call()
    approval = make_approval(tool_call=tool_call, organization_id=tool_call.organization_id)
    session = FakeSession()
    service = make_service(session, approval)
    approver_id = uuid4()

    first = await service.decide_approval(
        approval_id=approval.id,
        user_id=approver_id,
        organization_id=approval.organization_id,
        approve=False,
        reason="Rejected by policy.",
    )
    second = await service.decide_approval(
        approval_id=approval.id,
        user_id=approver_id,
        organization_id=approval.organization_id,
        approve=False,
    )

    assert first["status"] == AIApprovalStatus.REJECTED.value
    assert second["status"] == AIApprovalStatus.REJECTED.value
    assert approval.rejection_reason == "Rejected by policy."
    assert tool_call.status == ToolExecutionStatus.CANCELLED
    assert session.commits == 1
