"""AI module repository layer.

Provides optimized data access operations for all AI entities with strict tenant isolation.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple
from uuid import UUID

from sqlalchemy import and_, func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import ResourceNotFoundError
from app.core.logging import get_logger
from app.modules.ai.enums import (
    AIApprovalStatus,
    AIExecutionStatus,
    AIFileScope,
    AIProvider,
    ConversationStatus,
    FileProcessingStatus,
    MessageRole,
)
from app.modules.ai.models import (
    AIApproval,
    AIConfig,
    AIControlPolicy,
    AIExecution,
    AIFile,
    AIFileChunk,
    AIKnowledgeBase,
    AIToolCall,
    AIUsage,
    Conversation,
    ConversationFile,
    Message,
)

logger = get_logger(__name__)


def generate_default_title(content: Optional[str] = None) -> str:
    """Generate a sanitized default title from the initial message content."""
    if not content or not content.strip():
        return "New Conversation"
    cleaned = " ".join(content.strip().split())
    return cleaned[:47] + "..." if len(cleaned) > 50 else cleaned


# ============================================================================
# Conversation Repository
# ============================================================================


class ConversationRepository:
    """Repository for Conversation and Message database operations."""

    SORT_COLUMNS = {
        "created_at": Conversation.created_at,
        "updated_at": Conversation.updated_at,
        "last_message_at": Conversation.last_message_at,
        "title": Conversation.title,
    }

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(
        self,
        organization_id: UUID,
        user_id: UUID,
        title: Optional[str] = None,
        initial_message: Optional[str] = None,
        **kwargs: Any,
    ) -> Conversation:
        """Create a new conversation with auto-titled fallback and tenant boundary."""
        if not title:
            title = generate_default_title(initial_message)

        conversation = Conversation(
            organization_id=organization_id,
            user_id=user_id,
            title=title.strip(),
            status=ConversationStatus.ACTIVE,
            last_message_at=datetime.now(timezone.utc),
            **kwargs,
        )
        self._session.add(conversation)
        await self._session.flush()

        logger.info(
            "conversation_created",
            conversation_id=str(conversation.id),
            organization_id=str(organization_id),
            user_id=str(user_id),
        )
        return conversation

    async def get_by_id(
        self,
        conversation_id: UUID,
        organization_id: Optional[UUID] = None,
        include_deleted: bool = False,
    ) -> Optional[Conversation]:
        """Get a conversation by ID with tenant security boundary checks."""
        stmt = select(Conversation).where(Conversation.id == conversation_id)
        if organization_id:
            stmt = stmt.where(Conversation.organization_id == organization_id)
        if not include_deleted:
            stmt = stmt.where(Conversation.status != ConversationStatus.DELETED)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_id_or_raise(
        self,
        conversation_id: UUID,
        organization_id: Optional[UUID] = None,
        include_deleted: bool = False,
    ) -> Conversation:
        """Get a conversation by ID or raise ResourceNotFoundError."""
        conversation = await self.get_by_id(conversation_id, organization_id, include_deleted)
        if conversation is None:
            raise ResourceNotFoundError("Conversation", str(conversation_id))
        return conversation

    async def get_active_conversations(
        self,
        organization_id: UUID,
        user_id: Optional[UUID] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> Tuple[List[Conversation], int]:
        """Fetch active (non-archived, non-deleted) conversations sorted by recency."""
        conditions = [
            Conversation.organization_id == organization_id,
            Conversation.status == ConversationStatus.ACTIVE,
        ]
        if user_id:
            conditions.append(Conversation.user_id == user_id)

        count_stmt = select(func.count()).select_from(Conversation).where(and_(*conditions))
        total = await self._session.scalar(count_stmt) or 0

        stmt = (
            select(Conversation)
            .where(and_(*conditions))
            .options(selectinload(Conversation.messages))
            .offset(offset)
            .limit(limit)
            .order_by(Conversation.last_message_at.desc().nullslast(), Conversation.updated_at.desc())
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all()), total

    async def get_by_organization(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        user_id: Optional[UUID] = None,
        status: Optional[ConversationStatus] = None,
        search: Optional[str] = None,
        include_deleted: bool = False,
        sort_by: str = "updated_at",
        sort_desc: bool = True,
    ) -> Tuple[List[Conversation], int]:
        """Get conversations for an organization with filtering and pagination."""
        conditions = [Conversation.organization_id == organization_id]

        if not include_deleted:
            conditions.append(Conversation.status != ConversationStatus.DELETED)
        if user_id:
            conditions.append(Conversation.user_id == user_id)
        if status:
            conditions.append(Conversation.status == status)
        if search:
            search_term = f"%{search}%"
            conditions.append(
                or_(
                    Conversation.title.ilike(search_term),
                    Conversation.messages.any(
                        and_(
                            Message.content.ilike(search_term),
                            Message.role == MessageRole.USER,
                        )
                    ),
                )
            )

        count_stmt = select(func.count()).select_from(Conversation).where(and_(*conditions))
        total = await self._session.scalar(count_stmt) or 0

        order_column = self.SORT_COLUMNS.get(sort_by, Conversation.updated_at)
        order = order_column.desc() if sort_desc else order_column.asc()

        stmt = (
            select(Conversation)
            .where(and_(*conditions))
            .options(
                selectinload(Conversation.user),
                selectinload(Conversation.messages),
            )
            .offset(offset)
            .limit(limit)
            .order_by(order)
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all()), total

    async def get_by_user(
        self,
        user_id: UUID,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        include_archived: bool = False,
        include_deleted: bool = False,
    ) -> Tuple[List[Conversation], int]:
        """Get conversations for a specific user within a tenant organization."""
        conditions = [
            Conversation.user_id == user_id,
            Conversation.organization_id == organization_id,
        ]
        if not include_deleted:
            conditions.append(Conversation.status != ConversationStatus.DELETED)
        if not include_archived:
            conditions.append(Conversation.status != ConversationStatus.ARCHIVED)

        count_stmt = select(func.count()).select_from(Conversation).where(and_(*conditions))
        total = await self._session.scalar(count_stmt) or 0

        stmt = (
            select(Conversation)
            .where(and_(*conditions))
            .options(selectinload(Conversation.messages))
            .offset(offset)
            .limit(limit)
            .order_by(Conversation.last_message_at.desc().nullslast(), Conversation.updated_at.desc())
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all()), total

    async def add_message(
        self,
        conversation_id: UUID,
        role: MessageRole | str,
        content: str,
        **kwargs: Any,
    ) -> Message:
        """Add a message to a conversation and atomically update stats."""
        if isinstance(role, str):
            role = MessageRole(role)

        message = Message(
            conversation_id=conversation_id,
            role=role,
            content=content,
            **kwargs,
        )
        self._session.add(message)
        await self._session.flush()

        conversation = await self.get_by_id(conversation_id, include_deleted=True)
        if conversation:
            conversation.message_count += 1
            now = datetime.now(timezone.utc)
            conversation.updated_at = now
            if role in [MessageRole.USER, MessageRole.ASSISTANT]:
                conversation.last_message_at = now
            await self._session.flush()

        return message

    async def get_messages(
        self,
        conversation_id: UUID,
        limit: int = 50,
        offset: int = 0,
        role: Optional[MessageRole] = None,
        include_summaries: bool = True,
        exclude_system: bool = False,
    ) -> Tuple[List[Message], int]:
        """Get messages for a conversation with filtering and pagination."""
        conditions = [Message.conversation_id == conversation_id]

        if exclude_system:
            conditions.append(Message.role != MessageRole.SYSTEM)
        if role:
            conditions.append(Message.role == role)
        if not include_summaries:
            conditions.append(Message.is_summary.is_(False))

        count_stmt = select(func.count()).select_from(Message).where(and_(*conditions))
        total = await self._session.scalar(count_stmt) or 0

        stmt = (
            select(Message)
            .where(and_(*conditions))
            .offset(offset)
            .limit(limit)
            .order_by(Message.created_at.asc())
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all()), total

    async def get_recent_messages(
        self,
        conversation_id: UUID,
        limit: int = 20,
        exclude_system: bool = True,
    ) -> List[Message]:
        """Get recent conversation history for prompt construction."""
        conditions = [Message.conversation_id == conversation_id]
        if exclude_system:
            conditions.append(Message.role != MessageRole.SYSTEM)

        stmt = (
            select(Message)
            .where(and_(*conditions))
            .order_by(Message.created_at.desc())
            .limit(limit)
        )
        result = await self._session.execute(stmt)
        return list(reversed(result.scalars().all()))

    async def get_conversation_context(
        self,
        conversation_id: UUID,
        max_tokens: int = 4000,
    ) -> Tuple[List[Message], int]:
        """Extract messages fitting into token budget using efficient list comprehension."""
        messages, _ = await self.get_messages(conversation_id, limit=100)
        reversed_messages = list(reversed(messages))

        context_messages: List[Message] = []
        total_tokens = 0

        for msg in reversed_messages:
            msg_tokens = len(msg.content) // 4
            if total_tokens + msg_tokens > max_tokens:
                break
            context_messages.append(msg)
            total_tokens += msg_tokens

        return list(reversed(context_messages)), total_tokens

    async def update(self, conversation: Conversation, **kwargs: Any) -> Conversation:
        """Update conversation properties."""
        for key, value in kwargs.items():
            if hasattr(conversation, key) and value is not None:
                setattr(conversation, key, value)
        conversation.updated_at = datetime.now(timezone.utc)
        await self._session.flush()
        logger.info("conversation_updated", conversation_id=str(conversation.id))
        return conversation

    async def update_stats(self, conversation: Conversation) -> None:
        """Update aggregate statistics."""
        conversation.message_count = len(conversation.messages)
        conversation.token_usage_total = sum(
            [m.token_usage.get("total_tokens", 0) for m in conversation.messages if m.token_usage]
        )
        if conversation.messages:
            conversation.last_message_at = max([m.created_at for m in conversation.messages])
        await self._session.flush()

    async def archive(self, conversation: Conversation) -> None:
        """Archive a conversation."""
        conversation.status = ConversationStatus.ARCHIVED
        conversation.archived_at = datetime.now(timezone.utc)
        await self._session.flush()
        logger.info("conversation_archived", conversation_id=str(conversation.id))

    async def restore(self, conversation: Conversation) -> None:
        """Restore an archived conversation."""
        conversation.status = ConversationStatus.ACTIVE
        conversation.archived_at = None
        await self._session.flush()
        logger.info("conversation_restored", conversation_id=str(conversation.id))

    async def delete(self, conversation: Conversation) -> None:
        """Soft delete a conversation."""
        conversation.status = ConversationStatus.DELETED
        conversation.deleted_at = datetime.now(timezone.utc)
        await self._session.flush()
        logger.info("conversation_deleted", conversation_id=str(conversation.id))

    async def hard_delete(self, conversation: Conversation) -> None:
        """Permanently delete a conversation."""
        await self._session.delete(conversation)
        await self._session.flush()
        logger.info("conversation_hard_deleted", conversation_id=str(conversation.id))

    async def cleanup_old_conversations(
        self,
        organization_id: UUID,
        days: int = 90,
        limit: int = 100,
    ) -> int:
        """Archive inactive conversations exceeding retention threshold."""
        cutoff = datetime.now(timezone.utc) - timedelta(days=days)

        stmt = (
            select(Conversation)
            .where(
                Conversation.organization_id == organization_id,
                Conversation.status == ConversationStatus.ACTIVE,
                Conversation.last_message_at < cutoff,
                Conversation.created_at < cutoff,
            )
            .limit(limit)
        )

        result = await self._session.execute(stmt)
        conversations = result.scalars().all()

        for conv in conversations:
            conv.status = ConversationStatus.ARCHIVED
            conv.archived_at = datetime.now(timezone.utc)

        await self._session.flush()
        logger.info("old_conversations_archived", organization_id=str(organization_id), count=len(conversations))
        return len(conversations)


# ============================================================================
# AI File Repository
# ============================================================================


class AIFileRepository:
    """
    Repository for AI file persistence and conversation attachments.

    Enforces organization boundaries, user ownership, conversation ownership,
    and idempotent conversation-file associations.
    """

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    # -------------------------------------------------------------------------
    # File persistence
    # -------------------------------------------------------------------------

    async def create(self, **kwargs: Any) -> AIFile:
        """Create and flush a new AI file record."""
        ai_file = AIFile(**kwargs)
        self._session.add(ai_file)
        await self._session.flush()

        logger.info(
            "ai_file_created",
            file_id=str(ai_file.id),
            organization_id=str(ai_file.organization_id),
            user_id=str(ai_file.user_id),
            scope=ai_file.scope.value,
        )
        return ai_file

    async def get_by_id(
        self,
        file_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> Optional[AIFile]:
        """Retrieve a file by ID, optionally constrained to an organization."""
        stmt = select(AIFile).where(AIFile.id == file_id)

        if organization_id is not None:
            stmt = stmt.where(AIFile.organization_id == organization_id)

        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_id_or_raise(
        self,
        file_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> AIFile:
        """Retrieve a file or raise ResourceNotFoundError."""
        ai_file = await self.get_by_id(
            file_id=file_id,
            organization_id=organization_id,
        )

        if ai_file is None:
            raise ResourceNotFoundError("AIFile", str(file_id))

        return ai_file

    # -------------------------------------------------------------------------
    # Checksum and deduplication
    # -------------------------------------------------------------------------

    async def get_by_checksum(
        self,
        organization_id: UUID,
        checksum: str,
    ) -> Optional[AIFile]:
        """Return the newest reusable file matching a tenant checksum."""
        stmt = (
            select(AIFile)
            .where(
                AIFile.organization_id == organization_id,
                AIFile.checksum == checksum,
                AIFile.processing_status != FileProcessingStatus.FAILED,
            )
            .order_by(AIFile.created_at.desc())
            .limit(1)
        )

        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_by_checksum(
        self,
        organization_id: UUID,
        checksum: str,
    ) -> List[AIFile]:
        """Return reusable checksum candidates within an organization."""
        stmt = (
            select(AIFile)
            .where(
                AIFile.organization_id == organization_id,
                AIFile.checksum == checksum,
                AIFile.processing_status != FileProcessingStatus.FAILED,
            )
            .order_by(AIFile.created_at.desc())
        )

        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    # -------------------------------------------------------------------------
    # File listing
    # -------------------------------------------------------------------------

    async def list_files(
        self,
        organization_id: UUID,
        scope: Optional[AIFileScope] = None,
        user_id: Optional[UUID] = None,
        status: Optional[FileProcessingStatus] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> Tuple[List[AIFile], int]:
        """List files matching tenant and optional ownership criteria."""
        conditions = [AIFile.organization_id == organization_id]

        if scope is not None:
            conditions.append(AIFile.scope == scope)

        if user_id is not None:
            conditions.append(AIFile.user_id == user_id)

        if status is not None:
            conditions.append(AIFile.processing_status == status)

        predicate = and_(*conditions)

        count_stmt = (
            select(func.count())
            .select_from(AIFile)
            .where(predicate)
        )
        total = await self._session.scalar(count_stmt) or 0

        stmt = (
            select(AIFile)
            .where(predicate)
            .order_by(AIFile.created_at.desc())
            .offset(offset)
            .limit(limit)
        )

        result = await self._session.execute(stmt)
        return list(result.scalars().all()), total

    # -------------------------------------------------------------------------
    # Conversation attachments
    # -------------------------------------------------------------------------

    async def get_conversation_link(
        self,
        conversation_id: UUID,
        file_id: UUID,
    ) -> Optional[ConversationFile]:
        """Return an existing conversation-file association."""
        stmt = select(ConversationFile).where(
            ConversationFile.conversation_id == conversation_id,
            ConversationFile.file_id == file_id,
        )

        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def is_attached_to_conversation(
        self,
        conversation_id: UUID,
        file_id: UUID,
    ) -> bool:
        """Return whether a file is already attached to a conversation."""
        stmt = (
            select(ConversationFile.id)
            .where(
                ConversationFile.conversation_id == conversation_id,
                ConversationFile.file_id == file_id,
            )
            .limit(1)
        )

        return await self._session.scalar(stmt) is not None

    async def attach_to_conversation(
        self,
        conversation_id: UUID,
        file_id: UUID,
    ) -> ConversationFile:
        """
        Idempotently create a conversation-file association.

        Authorization must be established before calling this persistence
        primitive.
        """
        existing = await self.get_conversation_link(
            conversation_id=conversation_id,
            file_id=file_id,
        )
        if existing is not None:
            return existing

        association = ConversationFile(
            conversation_id=conversation_id,
            file_id=file_id,
        )

        try:
            # Use a savepoint so a concurrent duplicate insert does not roll
            # back the caller's surrounding transaction.
            async with self._session.begin_nested():
                self._session.add(association)
                await self._session.flush()

            logger.info(
                "ai_file_attached_to_conversation",
                conversation_id=str(conversation_id),
                file_id=str(file_id),
            )
            return association

        except IntegrityError:
            # The unique constraint may have been satisfied concurrently.
            existing = await self.get_conversation_link(
                conversation_id=conversation_id,
                file_id=file_id,
            )
            if existing is not None:
                return existing

            raise

    async def attach_authorized_to_conversation(
        self,
        conversation_id: UUID,
        file_id: UUID,
        organization_id: UUID,
        user_id: UUID,
    ) -> ConversationFile:
        """
        Attach a conversation-scoped file after validating tenant and ownership.

        Both the conversation and file must belong to the current organization
        and user. The file must also be intended for conversation use.
        """
        # Validate conversation and ownership in one query.
        conversation_stmt = (
            select(Conversation.id)
            .where(
                Conversation.id == conversation_id,
                Conversation.organization_id == organization_id,
                Conversation.user_id == user_id,
                Conversation.status != ConversationStatus.DELETED,
            )
            .limit(1)
        )

        if await self._session.scalar(conversation_stmt) is None:
            # Return not-found rather than exposing another user's resource.
            raise ResourceNotFoundError("Conversation", str(conversation_id))

        # Validate file tenant, ownership, scope, and usable processing state
        # in one query to avoid loading an unauthorized record.
        file_stmt = (
            select(AIFile.id)
            .where(
                AIFile.id == file_id,
                AIFile.organization_id == organization_id,
                AIFile.user_id == user_id,
                AIFile.scope == AIFileScope.CONVERSATION,
                AIFile.processing_status != FileProcessingStatus.FAILED,
            )
            .limit(1)
        )

        if await self._session.scalar(file_stmt) is None:
            raise ResourceNotFoundError("AIFile", str(file_id))

        return await self.attach_to_conversation(
            conversation_id=conversation_id,
            file_id=file_id,
        )

    async def list_conversation_files(
        self,
        conversation_id: UUID,
        organization_id: UUID,
        user_id: UUID,
    ) -> List[AIFile]:
        """List files securely attached to a user's conversation."""
        stmt = (
            select(AIFile)
            .join(
                ConversationFile,
                ConversationFile.file_id == AIFile.id,
            )
            .join(
                Conversation,
                Conversation.id == ConversationFile.conversation_id,
            )
            .where(
                Conversation.id == conversation_id,
                Conversation.organization_id == organization_id,
                Conversation.user_id == user_id,
                Conversation.status != ConversationStatus.DELETED,
                AIFile.organization_id == organization_id,
                AIFile.user_id == user_id,
                AIFile.scope == AIFileScope.CONVERSATION,
            )
            .order_by(ConversationFile.created_at.asc())
        )

        result = await self._session.execute(stmt)
        return list(result.scalars().unique().all())

    # -------------------------------------------------------------------------
    # Deletion
    # -------------------------------------------------------------------------

    async def delete(self, ai_file: AIFile) -> None:
        """Delete an AI file record and flush the transaction."""
        file_id = ai_file.id
        organization_id = ai_file.organization_id

        await self._session.delete(ai_file)
        await self._session.flush()

        logger.info(
            "ai_file_deleted",
            file_id=str(file_id),
            organization_id=str(organization_id),
        )


# ============================================================================
# AI Knowledge Base Repository
# ============================================================================


class AIKnowledgeBaseRepository:
    """Repository for organization knowledge base management."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(self, **kwargs: Any) -> AIKnowledgeBase:
        """Create a knowledge base container."""
        kb = AIKnowledgeBase(**kwargs)
        self._session.add(kb)
        await self._session.flush()
        logger.info("ai_knowledge_base_created", kb_id=str(kb.id), organization_id=str(kb.organization_id))
        return kb

    async def get_by_id(self, kb_id: UUID, organization_id: Optional[UUID] = None) -> Optional[AIKnowledgeBase]:
        """Retrieve a knowledge base record."""
        stmt = select(AIKnowledgeBase).where(AIKnowledgeBase.id == kb_id)
        if organization_id:
            stmt = stmt.where(AIKnowledgeBase.organization_id == organization_id)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_id_or_raise(self, kb_id: UUID, organization_id: Optional[UUID] = None) -> AIKnowledgeBase:
        """Retrieve a knowledge base within tenant scope or raise."""
        kb = await self.get_by_id(kb_id, organization_id)
        if kb is None:
            raise ResourceNotFoundError("AIKnowledgeBase", str(kb_id))
        return kb

    async def list_by_organization(self, organization_id: UUID) -> List[AIKnowledgeBase]:
        """List active knowledge bases for an organization."""
        stmt = (
            select(AIKnowledgeBase)
            .where(
                AIKnowledgeBase.organization_id == organization_id,
                AIKnowledgeBase.is_active.is_(True),
            )
            .options(selectinload(AIKnowledgeBase.files))
            .order_by(AIKnowledgeBase.name.asc())
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())


# ============================================================================
# AI File Chunk Repository
# ============================================================================


class AIFileChunkRepository:
    """Repository for document chunk text and embedding operations."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create_batch(self, chunks: List[Dict[str, Any]]) -> List[AIFileChunk]:
        """Bulk insert extracted document chunks."""
        records = [AIFileChunk(**chunk_data) for chunk_data in chunks]
        self._session.add_all(records)
        await self._session.flush()
        return records

    async def get_by_file_id(
        self,
        file_id: UUID,
        organization_id: Optional[UUID] = None,
        limit: Optional[int] = None,
    ) -> List[AIFileChunk]:
        """Get all chunks associated with a file."""
        conditions = [AIFileChunk.file_id == file_id]
        if organization_id:
            conditions.append(AIFileChunk.organization_id == organization_id)

        stmt = (
            select(AIFileChunk)
            .where(and_(*conditions))
            .order_by(AIFileChunk.chunk_index.asc())
        )
        if limit:
            stmt = stmt.limit(limit)
        result = await self._session.execute(stmt)
        return list(result.scalars().all())


# ============================================================================
# AI Config Repository
# ============================================================================


class AIConfigRepository:
    """Repository for AIConfig database operations."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(self, **kwargs: Any) -> AIConfig:
        """Create a new AI config."""
        config = AIConfig(**kwargs)
        self._session.add(config)
        await self._session.flush()
        logger.info("ai_config_created", config_id=str(config.id))
        return config

    async def get_by_id(self, config_id: UUID, organization_id: Optional[UUID] = None) -> Optional[AIConfig]:
        """Get a config by ID."""
        stmt = select(AIConfig).where(AIConfig.id == config_id)
        if organization_id:
            stmt = stmt.where(AIConfig.organization_id == organization_id)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_id_or_raise(self, config_id: UUID, organization_id: Optional[UUID] = None) -> AIConfig:
        """Get a config by ID or raise ResourceNotFoundError."""
        config = await self.get_by_id(config_id, organization_id)
        if config is None:
            raise ResourceNotFoundError("AIConfig", str(config_id))
        return config

    async def get_active(
        self,
        organization_id: UUID,
        provider: Optional[AIProvider] = None,
    ) -> Optional[AIConfig]:
        """Get active config for a provider within an organization."""
        conditions = [
            AIConfig.organization_id == organization_id,
            AIConfig.is_active.is_(True),
        ]
        if provider:
            conditions.append(AIConfig.provider == provider)

        stmt = select(AIConfig).where(and_(*conditions))
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_organization(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
    ) -> Tuple[List[AIConfig], int]:
        """Get AI configs for an organization."""
        conditions = [AIConfig.organization_id == organization_id]

        count_stmt = select(func.count()).select_from(AIConfig).where(and_(*conditions))
        total = await self._session.scalar(count_stmt) or 0

        stmt = (
            select(AIConfig)
            .where(and_(*conditions))
            .offset(offset)
            .limit(limit)
            .order_by(AIConfig.provider)
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all()), total

    async def update(self, config: AIConfig, **kwargs: Any) -> AIConfig:
        """Update an AI config."""
        for key, value in kwargs.items():
            if hasattr(config, key):
                setattr(config, key, value)
        config.updated_at = datetime.now(timezone.utc)
        await self._session.flush()
        logger.info("ai_config_updated", config_id=str(config.id))
        return config

    async def delete(self, config: AIConfig) -> None:
        """Delete an AI config."""
        await self._session.delete(config)
        await self._session.flush()
        logger.info("ai_config_deleted", config_id=str(config.id))


# ============================================================================
# AI Control Policy Repository
# ============================================================================


class AIControlPolicyRepository:
    """Repository for organization-level AI control center policies."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_organization(self, organization_id: UUID) -> Optional[AIControlPolicy]:
        stmt = select(AIControlPolicy).where(AIControlPolicy.organization_id == organization_id)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_or_create(self, organization_id: UUID) -> AIControlPolicy:
        policy = await self.get_by_organization(organization_id)
        if policy is not None:
            return policy

        policy = AIControlPolicy(organization_id=organization_id)
        self._session.add(policy)
        await self._session.flush()
        logger.info("ai_control_policy_created", organization_id=str(organization_id))
        return policy

    async def update(self, policy: AIControlPolicy, **kwargs: Any) -> AIControlPolicy:
        for key, value in kwargs.items():
            if value is not None and hasattr(policy, key):
                setattr(policy, key, value)
        policy.updated_at = datetime.now(timezone.utc)
        await self._session.flush()
        logger.info("ai_control_policy_updated", organization_id=str(policy.organization_id))
        return policy


# ============================================================================
# AI Usage Repository
# ============================================================================


class AIUsageRepository:
    """Repository for AIUsage database operations."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(self, **kwargs: Any) -> AIUsage:
        """Create a new usage record."""
        usage = AIUsage(**kwargs)
        self._session.add(usage)
        await self._session.flush()
        return usage

    async def get_by_id(self, usage_id: UUID) -> Optional[AIUsage]:
        """Get a usage record by ID."""
        stmt = select(AIUsage).where(AIUsage.id == usage_id)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_organization(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        user_id: Optional[UUID] = None,
        provider: Optional[AIProvider] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
    ) -> Tuple[List[AIUsage], int]:
        """Get usage records for an organization."""
        conditions = [AIUsage.organization_id == organization_id]

        if user_id:
            conditions.append(AIUsage.user_id == user_id)
        if provider:
            conditions.append(AIUsage.provider == provider)
        if start_date:
            conditions.append(AIUsage.created_at >= start_date)
        if end_date:
            conditions.append(AIUsage.created_at <= end_date)

        count_stmt = select(func.count()).select_from(AIUsage).where(and_(*conditions))
        total = await self._session.scalar(count_stmt) or 0

        stmt = (
            select(AIUsage)
            .where(and_(*conditions))
            .options(
                selectinload(AIUsage.user),
                selectinload(AIUsage.conversation),
            )
            .offset(offset)
            .limit(limit)
            .order_by(AIUsage.created_at.desc())
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all()), total

    async def get_summary(
        self,
        organization_id: UUID,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
    ) -> Dict[str, Any]:
        """Get usage summary metrics using clean python comprehension."""
        conditions = [AIUsage.organization_id == organization_id]
        if start_date:
            conditions.append(AIUsage.created_at >= start_date)
        if end_date:
            conditions.append(AIUsage.created_at <= end_date)

        summary_stmt = select(
            func.sum(AIUsage.total_tokens).label("total_tokens"),
            func.sum(AIUsage.estimated_cost).label("total_cost"),
            func.count().label("total_requests"),
            func.avg(AIUsage.duration_ms).label("avg_duration_ms"),
        ).where(and_(*conditions))
        result = await self._session.execute(summary_stmt)
        summary = result.one()

        provider_stmt = select(
            AIUsage.provider,
            func.sum(AIUsage.total_tokens).label("tokens"),
            func.sum(AIUsage.estimated_cost).label("cost"),
            func.count().label("requests"),
        ).where(and_(*conditions)).group_by(AIUsage.provider)
        provider_result = await self._session.execute(provider_stmt)

        return {
            "total_tokens": summary[0] or 0,
            "total_cost": float(summary[1] or 0),
            "total_requests": summary[2] or 0,
            "avg_duration_ms": float(summary[3] or 0.0),
            "by_provider": [
                {
                    "provider": row[0].value if hasattr(row[0], "value") else str(row[0]),
                    "tokens": row[1] or 0,
                    "cost": float(row[2] or 0),
                    "requests": row[3] or 0,
                }
                for row in provider_result.all()
            ],
        }


# ============================================================================
# AI Execution Repository
# ============================================================================


class AIExecutionRepository:
    """Repository for structured AI execution audit records."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(self, **kwargs: Any) -> AIExecution:
        """Create a running AI execution audit record."""
        execution = AIExecution(**kwargs)
        self._session.add(execution)
        await self._session.flush()
        logger.info(
            "ai_execution_created",
            execution_id=str(execution.id),
            request_id=execution.request_id,
            agent_id=execution.agent_id,
        )
        return execution

    async def complete(
        self,
        execution: AIExecution,
        *,
        status: AIExecutionStatus,
        duration_ms: int,
        tools_requested: list[dict[str, Any]] | None = None,
        tools_executed: list[dict[str, Any]] | None = None,
        error: str | None = None,
        risk_level: Any | None = None,
        approval_required: bool | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> AIExecution:
        """Finalize an AI execution audit record."""
        execution.status = status
        execution.duration_ms = duration_ms
        execution.completed_at = datetime.now(timezone.utc)
        execution.error = error
        if tools_requested is not None:
            execution.tools_requested = tools_requested
        if tools_executed is not None:
            execution.tools_executed = tools_executed
        if risk_level is not None:
            execution.risk_level = risk_level
        if approval_required is not None:
            execution.approval_required = approval_required
        if metadata:
            execution.metadata_ = {
                **(execution.metadata_ or {}),
                **metadata,
            }
        await self._session.flush()
        return execution


# ============================================================================
# AI Approval Repository
# ============================================================================


class AIApprovalRepository:
    """Repository for durable human approval workflow records."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(self, **kwargs: Any) -> AIApproval:
        """Create a new approval request."""
        approval = AIApproval(**kwargs)
        self._session.add(approval)
        await self._session.flush()
        logger.info(
            "ai_approval_created",
            approval_id=str(approval.id),
            tool_call_id=str(approval.tool_call_id),
            organization_id=str(approval.organization_id),
        )
        return approval

    async def get_by_id(
        self,
        approval_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> Optional[AIApproval]:
        """Get an approval by ID with optional tenant boundary."""
        stmt = select(AIApproval).where(AIApproval.id == approval_id).options(
            selectinload(AIApproval.tool_call)
        )
        if organization_id:
            stmt = stmt.where(AIApproval.organization_id == organization_id)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_id_or_raise(
        self,
        approval_id: UUID,
        organization_id: UUID,
    ) -> AIApproval:
        """Get an approval by ID or raise."""
        approval = await self.get_by_id(approval_id, organization_id)
        if approval is None:
            raise ResourceNotFoundError("AIApproval", str(approval_id))
        return approval

    async def get_by_tool_call(
        self,
        tool_call_id: UUID,
        organization_id: UUID,
    ) -> Optional[AIApproval]:
        """Get approval attached to a tool call."""
        stmt = (
            select(AIApproval)
            .where(AIApproval.tool_call_id == tool_call_id)
            .where(AIApproval.organization_id == organization_id)
            .options(selectinload(AIApproval.tool_call))
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_organization(
        self,
        organization_id: UUID,
        *,
        status: AIApprovalStatus | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> Tuple[List[AIApproval], int]:
        """List approval records for an organization."""
        conditions = [AIApproval.organization_id == organization_id]
        if status is not None:
            conditions.append(AIApproval.status == status)

        count_stmt = select(func.count()).select_from(AIApproval).where(and_(*conditions))
        total = await self._session.scalar(count_stmt) or 0

        stmt = (
            select(AIApproval)
            .where(and_(*conditions))
            .options(selectinload(AIApproval.tool_call))
            .offset(offset)
            .limit(limit)
            .order_by(AIApproval.created_at.desc())
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all()), total

    async def get_expired_pending(
        self,
        organization_id: UUID,
        now: datetime,
        *,
        limit: int = 100,
    ) -> List[AIApproval]:
        """Return pending approvals that have expired."""
        stmt = (
            select(AIApproval)
            .where(AIApproval.organization_id == organization_id)
            .where(AIApproval.status == AIApprovalStatus.PENDING)
            .where(AIApproval.expires_at <= now)
            .options(selectinload(AIApproval.tool_call))
            .limit(limit)
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())


# ============================================================================
# AI Tool Call Repository
# ============================================================================


class AIToolCallRepository:
    """Repository for AIToolCall database operations."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(self, **kwargs: Any) -> AIToolCall:
        """Create a new tool call audit record."""
        tool_call = AIToolCall(**kwargs)
        self._session.add(tool_call)
        await self._session.flush()
        logger.info("ai_tool_call_created", tool_call_id=str(tool_call.id))
        return tool_call

    async def get_by_id(self, tool_call_id: UUID, organization_id: Optional[UUID] = None) -> Optional[AIToolCall]:
        """Get a tool call by ID with optional tenant check."""
        stmt = select(AIToolCall).where(AIToolCall.id == tool_call_id)
        if organization_id:
            stmt = stmt.where(AIToolCall.organization_id == organization_id)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_conversation(
        self,
        conversation_id: UUID,
        limit: int = 100,
        offset: int = 0,
    ) -> Tuple[List[AIToolCall], int]:
        """Get tool calls for a conversation."""
        conditions = [AIToolCall.conversation_id == conversation_id]

        count_stmt = select(func.count()).select_from(AIToolCall).where(and_(*conditions))
        total = await self._session.scalar(count_stmt) or 0

        stmt = (
            select(AIToolCall)
            .where(and_(*conditions))
            .offset(offset)
            .limit(limit)
            .order_by(AIToolCall.created_at.desc())
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all()), total

    async def update(self, tool_call: AIToolCall, **kwargs: Any) -> AIToolCall:
        """Update a tool call record."""
        for key, value in kwargs.items():
            if hasattr(tool_call, key):
                setattr(tool_call, key, value)
        await self._session.flush()
        return tool_call
