from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest

from app.core.exceptions import ForbiddenError, ValidationError
from app.modules.ai.chat_service import AIChatService
from app.modules.ai.enums import AIFileScope, AIProvider, ConversationStatus, MessageRole
from app.modules.ai.providers.base import LLMResponse


@dataclass
class FakeConversation:
    id: UUID
    organization_id: UUID
    user_id: UUID
    title: str = "Existing Conversation"
    title_generated: bool = False
    provider: AIProvider = AIProvider.GEMINI
    model: str = "gemini-test"
    status: ConversationStatus = ConversationStatus.ACTIVE
    archived_at: datetime | None = None
    deleted_at: datetime | None = None
    message_count: int = 0
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    @property
    def is_active(self) -> bool:
        return self.archived_at is None and self.deleted_at is None


class FakeSession:
    def __init__(self) -> None:
        self.flushed = 0

    async def flush(self) -> None:
        self.flushed += 1


class FakeConversationRepository:
    def __init__(self, conversation: FakeConversation) -> None:
        self.conversation = conversation
        self.messages: list[SimpleNamespace] = []

    async def get_by_id_or_raise(
        self,
        conversation_id: UUID,
        organization_id: UUID,
        include_deleted: bool = False,
    ) -> FakeConversation:
        assert conversation_id == self.conversation.id
        assert organization_id == self.conversation.organization_id
        if self.conversation.status == ConversationStatus.DELETED and not include_deleted:
            raise AssertionError("deleted conversation was fetched without include_deleted")
        return self.conversation

    async def add_message(self, conversation_id: UUID, role: MessageRole, content: str, **kwargs):
        message = SimpleNamespace(
            id=uuid4(),
            conversation_id=conversation_id,
            role=role,
            content=content,
            **kwargs,
        )
        self.messages.append(message)
        self.conversation.message_count += 1
        return message

    async def get_conversation_context(self, conversation_id: UUID):
        return self.messages, 0

    async def update(self, conversation: FakeConversation, **kwargs):
        for key, value in kwargs.items():
            setattr(conversation, key, value)
        return conversation

    async def archive(self, conversation: FakeConversation) -> None:
        conversation.status = ConversationStatus.ARCHIVED
        conversation.archived_at = datetime.now(timezone.utc)

    async def delete(self, conversation: FakeConversation) -> None:
        conversation.status = ConversationStatus.DELETED
        conversation.deleted_at = datetime.now(timezone.utc)


class FakeFileRepository:
    def __init__(self, file_record: SimpleNamespace | None = None) -> None:
        self.file_record = file_record
        self.attached: list[tuple[UUID, UUID]] = []

    async def get_by_id_or_raise(self, file_id: UUID, organization_id: UUID):
        assert self.file_record is not None
        assert file_id == self.file_record.id
        assert organization_id == self.file_record.organization_id
        return self.file_record

    async def attach_to_conversation(self, conversation_id: UUID, file_id: UUID):
        self.attached.append((conversation_id, file_id))
        return SimpleNamespace(conversation_id=conversation_id, file_id=file_id)

    async def attach_authorized_to_conversation(
        self,
        conversation_id: UUID,
        file_id: UUID,
        organization_id: UUID,
        user_id: UUID,
    ):
        assert self.file_record is not None
        assert organization_id == self.file_record.organization_id
        if (
            self.file_record.scope == AIFileScope.USER
            and self.file_record.user_id != user_id
        ):
            raise ForbiddenError("Cannot attach another user's private file")
        return await self.attach_to_conversation(conversation_id, file_id)


class FakeUsageRepository:
    async def create(self, **kwargs):
        return SimpleNamespace(id=uuid4(), **kwargs)


class FakeProvider:
    async def generate_response(self, **kwargs):
        return LLMResponse(content="Done", input_tokens=4, output_tokens=2, total_tokens=6)


def build_service(
    conversation: FakeConversation,
    file_repo: FakeFileRepository | None = None,
) -> AIChatService:
    service = AIChatService(FakeSession())  # type: ignore[arg-type]
    service._conversation_repo = FakeConversationRepository(conversation)
    service._file_repo = file_repo or FakeFileRepository()
    service._ai_service._file_repo = service._file_repo
    service._usage_repo = FakeUsageRepository()
    return service


@pytest.mark.asyncio
async def test_send_message_rejects_blank_content() -> None:
    conversation = FakeConversation(id=uuid4(), organization_id=uuid4(), user_id=uuid4())
    service = build_service(conversation)

    with pytest.raises(ValidationError, match="blank"):
        await service.send_message(
            conversation_id=conversation.id,
            user_id=conversation.user_id,
            organization_id=conversation.organization_id,
            content="   ",
            use_rag=False,
        )


@pytest.mark.asyncio
async def test_send_message_denies_private_file_owned_by_another_user(monkeypatch) -> None:
    organization_id = uuid4()
    user_id = uuid4()
    conversation = FakeConversation(id=uuid4(), organization_id=organization_id, user_id=user_id)
    file_record = SimpleNamespace(
        id=uuid4(),
        organization_id=organization_id,
        user_id=uuid4(),
        scope=AIFileScope.USER,
    )
    file_repo = FakeFileRepository(file_record)
    service = build_service(conversation, file_repo)
    monkeypatch.setattr(service, "_get_provider", lambda *args, **kwargs: FakeProvider())

    class FakeSecurityGateway:
        def __init__(self, session) -> None:
            self.session = session

        async def validate_ai_enabled(self, organization_id) -> None:
            del organization_id

    monkeypatch.setattr("app.modules.ai.chat_service.AISecurityGateway", FakeSecurityGateway)

    with pytest.raises(ForbiddenError, match="private file"):
        await service.send_message(
            conversation_id=conversation.id,
            user_id=user_id,
            organization_id=organization_id,
            content="Use this file",
            file_ids=[file_record.id],
            use_rag=False,
        )

    assert file_repo.attached == []


@pytest.mark.asyncio
async def test_update_conversation_restore_clears_lifecycle_timestamps() -> None:
    deleted_at = datetime.now(timezone.utc)
    archived_at = datetime.now(timezone.utc)
    conversation = FakeConversation(
        id=uuid4(),
        organization_id=uuid4(),
        user_id=uuid4(),
        status=ConversationStatus.DELETED,
        archived_at=archived_at,
        deleted_at=deleted_at,
    )
    service = build_service(conversation)

    updated = await service.update_conversation(
        conversation_id=conversation.id,
        user_id=conversation.user_id,
        organization_id=conversation.organization_id,
        status=ConversationStatus.ACTIVE,
    )

    assert updated.status == ConversationStatus.ACTIVE
    assert updated.archived_at is None
    assert updated.deleted_at is None


def test_clean_conversation_title_is_bounded_and_plain() -> None:
    title = AIChatService._clean_conversation_title('  "Quarterly\nRevenue Review"  ')
    long_title = AIChatService._clean_conversation_title("x" * 300)

    assert title == "Quarterly Revenue Review"
    assert len(long_title) == 255
    assert long_title.endswith("...")
