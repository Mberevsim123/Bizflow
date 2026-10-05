"""AI module SQLAlchemy ORM models.

Defines the database schema for AI conversations, messages, usage tracking,
tool calls, file intelligence, and document vector search.
All entities enforce multi-tenant isolation.
"""
from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any, Optional
from uuid import UUID, uuid4

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    and_,
)
from sqlalchemy import (
    Enum as SQLEnum,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as SQLAlchemyUUID
from sqlalchemy.ext.hybrid import hybrid_property
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.common.types import PrimaryKey
from app.common.utils import utc_now
from app.core.database import Base
from app.modules.ai.enums import (
    ActionRisk,
    AIApprovalStatus,
    AIExecutionStatus,
    AIFileScope,
    AIProvider,
    ConversationStatus,
    FileProcessingStatus,
    MessageRole,
    ToolCallStatus,
)

if TYPE_CHECKING:
    from app.modules.identity.models import User
    from app.modules.organization.models import Organization

# Conditional import for pgvector support
try:
    from pgvector.sqlalchemy import Vector
    HAS_PGVECTOR = True
except ImportError:
    HAS_PGVECTOR = False
    Vector = None


class Conversation(Base):
    """AI conversation model representing persistent interactions."""

    __tablename__ = "ai_conversations"

    id: Mapped[PrimaryKey] = mapped_column(primary_key=True, default=uuid4, doc="Unique conversation identifier")
    organization_id: Mapped[UUID] = mapped_column(SQLAlchemyUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, doc="Organization ID (tenant isolation)")
    user_id: Mapped[UUID] = mapped_column(SQLAlchemyUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, doc="User who owns this conversation")
    title: Mapped[str] = mapped_column(String(255), nullable=False, default="New Conversation", doc="Human-readable conversation title")
    title_generated: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, doc="Tracks whether title auto-generation was executed")
    provider: Mapped[AIProvider] = mapped_column(SQLEnum(AIProvider, name="aiprovider"), default=AIProvider.GEMINI, nullable=False, doc="AI provider used for this conversation")
    model: Mapped[str] = mapped_column(String(100), nullable=False, default="gemini-3.6-flash", doc="Model name")
    status: Mapped[ConversationStatus] = mapped_column(SQLEnum(ConversationStatus, name="conversationstatus"), default=ConversationStatus.ACTIVE, nullable=False, doc="Conversation status")
    context: Mapped[Optional[dict[str, Any]]] = mapped_column(JSONB, nullable=True, doc="Structured conversation context/metadata")
    metadata_: Mapped[Optional[dict[str, Any]]] = mapped_column("metadata", JSONB, nullable=True, doc="Additional metadata")
    message_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False, doc="Cached message count")
    token_usage_total: Mapped[int] = mapped_column(Integer, default=0, nullable=False, doc="Total token usage across all messages")
    last_message_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True, doc="Timestamp of the last message")
    archived_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True, doc="Timestamp when archived")
    deleted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True, doc="Timestamp when deleted")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False, doc="Creation timestamp")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False, doc="Last update timestamp")

    # Relationships
    organization: Mapped["Organization"] = relationship(lazy="selectin", viewonly=True)
    user: Mapped["User"] = relationship(lazy="selectin", viewonly=True)
    messages: Mapped[list["Message"]] = relationship(back_populates="conversation", cascade="all, delete-orphan", lazy="selectin", order_by="Message.created_at")
    tool_calls: Mapped[list["AIToolCall"]] = relationship(back_populates="conversation", cascade="all, delete-orphan", lazy="selectin")
    attached_files: Mapped[list["ConversationFile"]] = relationship(back_populates="conversation", cascade="all, delete-orphan", lazy="selectin")

    __table_args__ = (
        Index("ix_ai_conversations_org_user", "organization_id", "user_id"),
        Index("ix_ai_conversations_status", "status"),
        Index("ix_ai_conversations_last_message_at", "last_message_at"),
        Index("ix_ai_conversations_created_at", "created_at"),
    )

    @hybrid_property
    def is_active(self) -> bool:
        """Evaluates active state (unarchived and non-deleted)."""
        return self.archived_at is None and self.deleted_at is None

    @is_active.expression
    def is_active(cls):
        """SQL expression evaluation for conversation active state."""
        return and_(cls.archived_at.is_(None), cls.deleted_at.is_(None))


class Message(Base):
    """AI message model for granular storage within a conversation."""

    __tablename__ = "ai_messages"

    id: Mapped[PrimaryKey] = mapped_column(primary_key=True, default=uuid4, doc="Unique message identifier")
    conversation_id: Mapped[UUID] = mapped_column(SQLAlchemyUUID(as_uuid=True), ForeignKey("ai_conversations.id", ondelete="CASCADE"), nullable=False, doc="Conversation ID")
    role: Mapped[MessageRole] = mapped_column(SQLEnum(MessageRole, name="messagerole"), nullable=False, doc="Message role")
    content: Mapped[str] = mapped_column(Text, nullable=False, doc="Message content")
    provider: Mapped[Optional[AIProvider]] = mapped_column(SQLEnum(AIProvider, name="aiprovider"), nullable=True, doc="Provider used for this message")
    model: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, doc="Model used for this message")
    token_usage: Mapped[Optional[dict[str, int]]] = mapped_column(JSONB, nullable=True, doc="Token usage (input, output, total)")
    tool_calls: Mapped[Optional[list[dict[str, Any]]]] = mapped_column(JSONB, nullable=True, doc="Tool call payloads associated with assistant role responses")
    parent_message_id: Mapped[Optional[UUID]] = mapped_column(SQLAlchemyUUID(as_uuid=True), ForeignKey("ai_messages.id", ondelete="SET NULL"), nullable=True)
    is_summary: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, doc="Whether this message summarizes prior context")
    metadata_: Mapped[Optional[dict[str, Any]]] = mapped_column("metadata", JSONB, nullable=True, doc="Additional execution metadata")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False, doc="Creation timestamp")

    # Relationships
    conversation: Mapped["Conversation"] = relationship(back_populates="messages", lazy="selectin")
    parent_message: Mapped[Optional["Message"]] = relationship(remote_side=[id], lazy="selectin", viewonly=True)

    __table_args__ = (
        Index("ix_ai_messages_conv_created", "conversation_id", "created_at"),
        Index("ix_ai_messages_role", "role"),
        Index("ix_ai_messages_parent", "parent_message_id"),
    )


class AIConfig(Base):
    """Organization-level AI provider configurations."""

    __tablename__ = "ai_configs"

    id: Mapped[PrimaryKey] = mapped_column(primary_key=True, default=uuid4, doc="Unique configuration identifier")
    organization_id: Mapped[UUID] = mapped_column(SQLAlchemyUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, doc="Organization ID")
    provider: Mapped[AIProvider] = mapped_column(SQLEnum(AIProvider, name="aiprovider"), nullable=False, doc="AI provider")
    api_key: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, doc="Encrypted provider API key")
    default_model: Mapped[str] = mapped_column(String(100), default="gemini-3.6-flash", nullable=False, doc="Default model")
    max_tokens: Mapped[int] = mapped_column(Integer, default=4096, nullable=False, doc="Maximum output tokens allowed")
    temperature: Mapped[float] = mapped_column(Numeric(3, 2), default=0.7, nullable=False, doc="Default temperature")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, doc="Whether this configuration is active")
    metadata_: Mapped[Optional[dict[str, Any]]] = mapped_column("metadata", JSONB, nullable=True, doc="Additional organization parameters")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)

    organization: Mapped["Organization"] = relationship(lazy="selectin", viewonly=True)

    __table_args__ = (
        Index("ix_ai_configs_org_active", "organization_id", "is_active"),
        UniqueConstraint("organization_id", "provider", name="uq_ai_configs_org_provider"),
    )


class AIControlPolicy(Base):
    """Organization-level AI feature and action policy switches."""

    __tablename__ = "ai_control_policies"

    id: Mapped[PrimaryKey] = mapped_column(primary_key=True, default=uuid4)
    organization_id: Mapped[UUID] = mapped_column(SQLAlchemyUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    ai_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    analytics_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    recommendations_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    catalog_actions_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    inventory_actions_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    purchasing_actions_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    finance_actions_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    autonomous_actions_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    metadata_: Mapped[Optional[dict[str, Any]]] = mapped_column("metadata", JSONB, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)

    organization: Mapped["Organization"] = relationship(lazy="selectin", viewonly=True)

    __table_args__ = (
        UniqueConstraint("organization_id", name="uq_ai_control_policies_org"),
        Index("ix_ai_control_policies_org", "organization_id"),
    )


class AIUsage(Base):
    """Auditing and metrics ledger for AI execution and costs."""

    __tablename__ = "ai_usage"

    id: Mapped[PrimaryKey] = mapped_column(primary_key=True, default=uuid4)
    organization_id: Mapped[UUID] = mapped_column(SQLAlchemyUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    user_id: Mapped[UUID] = mapped_column(SQLAlchemyUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    conversation_id: Mapped[Optional[UUID]] = mapped_column(SQLAlchemyUUID(as_uuid=True), ForeignKey("ai_conversations.id", ondelete="SET NULL"), nullable=True)
    provider: Mapped[AIProvider] = mapped_column(SQLEnum(AIProvider, name="aiprovider"), nullable=False)
    model: Mapped[str] = mapped_column(String(100), nullable=False)
    input_tokens: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    output_tokens: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_tokens: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    estimated_cost: Mapped[float] = mapped_column(Numeric(19, 6), default=0, nullable=False)
    duration_ms: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    success: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    error: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    metadata_: Mapped[Optional[dict[str, Any]]] = mapped_column("metadata", JSONB, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    organization: Mapped["Organization"] = relationship(lazy="selectin", viewonly=True)
    user: Mapped["User"] = relationship(lazy="selectin", viewonly=True)
    conversation: Mapped[Optional["Conversation"]] = relationship(lazy="selectin", viewonly=True)

    __table_args__ = (
        Index("ix_ai_usage_org_created", "organization_id", "created_at"),
        Index("ix_ai_usage_user_id", "user_id"),
        Index("ix_ai_usage_conversation_id", "conversation_id"),
    )


class AIExecution(Base):
    """Structured audit record for a routed AI execution turn."""

    __tablename__ = "ai_executions"

    id: Mapped[PrimaryKey] = mapped_column(primary_key=True, default=uuid4)
    request_id: Mapped[str] = mapped_column(String(100), nullable=False)
    organization_id: Mapped[UUID] = mapped_column(SQLAlchemyUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    business_scope_id: Mapped[UUID] = mapped_column(SQLAlchemyUUID(as_uuid=True), nullable=False)
    user_id: Mapped[UUID] = mapped_column(SQLAlchemyUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    conversation_id: Mapped[Optional[UUID]] = mapped_column(SQLAlchemyUUID(as_uuid=True), ForeignKey("ai_conversations.id", ondelete="SET NULL"), nullable=True)
    agent_id: Mapped[str] = mapped_column(String(100), nullable=False)
    agent_version: Mapped[str] = mapped_column(String(50), nullable=False, default="1.0")
    provider: Mapped[Optional[AIProvider]] = mapped_column(SQLEnum(AIProvider, name="aiprovider"), nullable=True)
    model: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    intent: Mapped[str] = mapped_column(String(255), nullable=False)
    risk_level: Mapped[ActionRisk] = mapped_column(SQLEnum(ActionRisk, name="actionrisk"), default=ActionRisk.READ, nullable=False)
    approval_required: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    tools_requested: Mapped[list[dict[str, Any]]] = mapped_column(JSONB, nullable=False, default=list)
    tools_executed: Mapped[list[dict[str, Any]]] = mapped_column(JSONB, nullable=False, default=list)
    status: Mapped[AIExecutionStatus] = mapped_column(SQLEnum(AIExecutionStatus, name="aiexecutionstatus"), default=AIExecutionStatus.RUNNING, nullable=False)
    duration_ms: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    error: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    metadata_: Mapped[Optional[dict[str, Any]]] = mapped_column("metadata", JSONB, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    organization: Mapped["Organization"] = relationship(lazy="selectin", viewonly=True)
    user: Mapped["User"] = relationship(lazy="selectin", viewonly=True)
    conversation: Mapped[Optional["Conversation"]] = relationship(lazy="selectin", viewonly=True)

    __table_args__ = (
        Index("ix_ai_executions_org_created", "organization_id", "created_at"),
        Index("ix_ai_executions_request_id", "request_id"),
        Index("ix_ai_executions_agent_status", "agent_id", "status"),
        Index("ix_ai_executions_business_scope", "business_scope_id"),
    )


class AIToolCall(Base):
    """Tracks domain service invocations by AI agents."""

    __tablename__ = "ai_tool_calls"

    id: Mapped[PrimaryKey] = mapped_column(primary_key=True, default=uuid4)
    organization_id: Mapped[UUID] = mapped_column(SQLAlchemyUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, doc="Enforces strict tenant boundaries during execution audits")
    user_id: Mapped[UUID] = mapped_column(SQLAlchemyUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, doc="Actor executing the operational tool")
    conversation_id: Mapped[UUID] = mapped_column(SQLAlchemyUUID(as_uuid=True), ForeignKey("ai_conversations.id", ondelete="CASCADE"), nullable=False)
    business_scope_id: Mapped[Optional[UUID]] = mapped_column(SQLAlchemyUUID(as_uuid=True), nullable=True)
    request_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    message_id: Mapped[Optional[UUID]] = mapped_column(SQLAlchemyUUID(as_uuid=True), ForeignKey("ai_messages.id", ondelete="SET NULL"), nullable=True)
    tool_name: Mapped[str] = mapped_column(String(100), nullable=False)
    arguments: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    risk_level: Mapped[Optional[ActionRisk]] = mapped_column(SQLEnum(ActionRisk, name="actionrisk"), nullable=True)
    approval_required: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    status: Mapped[ToolCallStatus] = mapped_column(SQLEnum(ToolCallStatus, name="toolcallstatus"), default=ToolCallStatus.PENDING, nullable=False)
    result: Mapped[Optional[dict[str, Any]]] = mapped_column(JSONB, nullable=True)
    error: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    duration_ms: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    metadata_: Mapped[Optional[dict[str, Any]]] = mapped_column("metadata", JSONB, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    conversation: Mapped["Conversation"] = relationship(back_populates="tool_calls", lazy="selectin")
    message: Mapped[Optional["Message"]] = relationship(lazy="selectin", viewonly=True)
    approval: Mapped[Optional["AIApproval"]] = relationship(back_populates="tool_call", lazy="selectin", uselist=False)

    __table_args__ = (
        Index("ix_ai_tool_calls_org_status", "organization_id", "status"),
        Index("ix_ai_tool_calls_conv_created", "conversation_id", "created_at"),
        Index("ix_ai_tool_calls_tool_name", "tool_name"),
        Index("ix_ai_tool_calls_request_id", "request_id"),
        Index("ix_ai_tool_calls_business_scope", "business_scope_id"),
    )


class AIApproval(Base):
    """Durable human approval request for consequential AI tool execution."""

    __tablename__ = "ai_approvals"

    id: Mapped[PrimaryKey] = mapped_column(primary_key=True, default=uuid4)
    organization_id: Mapped[UUID] = mapped_column(SQLAlchemyUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    business_scope_id: Mapped[UUID] = mapped_column(SQLAlchemyUUID(as_uuid=True), nullable=False)
    tool_call_id: Mapped[UUID] = mapped_column(SQLAlchemyUUID(as_uuid=True), ForeignKey("ai_tool_calls.id", ondelete="CASCADE"), nullable=False)
    conversation_id: Mapped[UUID] = mapped_column(SQLAlchemyUUID(as_uuid=True), ForeignKey("ai_conversations.id", ondelete="CASCADE"), nullable=False)
    requested_by_user_id: Mapped[UUID] = mapped_column(SQLAlchemyUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    approved_by_user_id: Mapped[Optional[UUID]] = mapped_column(SQLAlchemyUUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    agent_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    agent_version: Mapped[str] = mapped_column(String(50), nullable=False, default="1.0")
    request_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    proposed_action: Mapped[str] = mapped_column(String(100), nullable=False)
    resource_type: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    resource_id: Mapped[Optional[UUID]] = mapped_column(SQLAlchemyUUID(as_uuid=True), nullable=True)
    arguments: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    risk_level: Mapped[ActionRisk] = mapped_column(SQLEnum(ActionRisk, name="actionrisk"), nullable=False)
    status: Mapped[AIApprovalStatus] = mapped_column(SQLEnum(AIApprovalStatus, name="aiapprovalstatus"), default=AIApprovalStatus.PENDING, nullable=False)
    result: Mapped[Optional[dict[str, Any]]] = mapped_column(JSONB, nullable=True)
    rejection_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    approved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    executed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    metadata_: Mapped[Optional[dict[str, Any]]] = mapped_column("metadata", JSONB, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)

    organization: Mapped["Organization"] = relationship(lazy="selectin", viewonly=True)
    conversation: Mapped["Conversation"] = relationship(lazy="selectin", viewonly=True)
    tool_call: Mapped["AIToolCall"] = relationship(back_populates="approval", lazy="selectin")
    requested_by_user: Mapped["User"] = relationship(foreign_keys=[requested_by_user_id], lazy="selectin", viewonly=True)
    approved_by_user: Mapped[Optional["User"]] = relationship(foreign_keys=[approved_by_user_id], lazy="selectin", viewonly=True)

    __table_args__ = (
        UniqueConstraint("tool_call_id", name="uq_ai_approvals_tool_call"),
        Index("ix_ai_approvals_org_status", "organization_id", "status"),
        Index("ix_ai_approvals_org_created", "organization_id", "created_at"),
        Index("ix_ai_approvals_expires_at", "expires_at"),
        Index("ix_ai_approvals_request_id", "request_id"),
        Index("ix_ai_approvals_business_scope", "business_scope_id"),
    )


class AIKnowledgeBase(Base):
    """Logical grouping for organizational knowledge and documentation."""

    __tablename__ = "ai_knowledge_bases"

    id: Mapped[PrimaryKey] = mapped_column(primary_key=True, default=uuid4)
    organization_id: Mapped[UUID] = mapped_column(SQLAlchemyUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    metadata_: Mapped[Optional[dict[str, Any]]] = mapped_column("metadata", JSONB, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)

    files: Mapped[list["AIFile"]] = relationship(back_populates="knowledge_base", cascade="all, delete-orphan")

    __table_args__ = (
        Index("ix_ai_kb_org_active", "organization_id", "is_active"),
        UniqueConstraint("organization_id", "name", name="uq_ai_kb_org_name"),
    )


class AIFile(Base):
    """First-class representation of stored documents and business assets."""

    __tablename__ = "ai_files"

    id: Mapped[PrimaryKey] = mapped_column(primary_key=True, default=uuid4)
    organization_id: Mapped[UUID] = mapped_column(SQLAlchemyUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    user_id: Mapped[UUID] = mapped_column(SQLAlchemyUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    knowledge_base_id: Mapped[Optional[UUID]] = mapped_column(SQLAlchemyUUID(as_uuid=True), ForeignKey("ai_knowledge_bases.id", ondelete="SET NULL"), nullable=True)
    scope: Mapped[AIFileScope] = mapped_column(SQLEnum(AIFileScope, name="aifilescope"), default=AIFileScope.ORGANIZATION, nullable=False)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    stored_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    mime_type: Mapped[str] = mapped_column(String(127), nullable=False)
    file_extension: Mapped[str] = mapped_column(String(32), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    storage_provider: Mapped[str] = mapped_column(String(50), default="s3", nullable=False)
    storage_key: Mapped[str] = mapped_column(String(1024), nullable=False)
    checksum: Mapped[str] = mapped_column(String(64), nullable=False, doc="SHA-256 binary hash for deduplication and validation")
    processing_status: Mapped[FileProcessingStatus] = mapped_column(SQLEnum(FileProcessingStatus, name="fileprocessingstatus"), default=FileProcessingStatus.UPLOADED, nullable=False)
    processing_error: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    metadata_: Mapped[Optional[dict[str, Any]]] = mapped_column("metadata", JSONB, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)

    knowledge_base: Mapped[Optional["AIKnowledgeBase"]] = relationship(back_populates="files", lazy="selectin")
    chunks: Mapped[list["AIFileChunk"]] = relationship(back_populates="file", cascade="all, delete-orphan", lazy="selectin")
    conversation_links: Mapped[list["ConversationFile"]] = relationship(back_populates="file", cascade="all, delete-orphan")

    __table_args__ = (
        Index("ix_ai_files_org_scope", "organization_id", "scope"),
        Index("ix_ai_files_user_id", "user_id"),
        Index("ix_ai_files_checksum", "organization_id", "checksum"),
        Index("ix_ai_files_status", "processing_status"),
    )


class ConversationFile(Base):
    """Junction table associating reusable files with individual conversations."""

    __tablename__ = "ai_conversation_files"

    id: Mapped[PrimaryKey] = mapped_column(primary_key=True, default=uuid4)
    conversation_id: Mapped[UUID] = mapped_column(SQLAlchemyUUID(as_uuid=True), ForeignKey("ai_conversations.id", ondelete="CASCADE"), nullable=False)
    file_id: Mapped[UUID] = mapped_column(SQLAlchemyUUID(as_uuid=True), ForeignKey("ai_files.id", ondelete="CASCADE"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    conversation: Mapped["Conversation"] = relationship(back_populates="attached_files", lazy="selectin")
    file: Mapped["AIFile"] = relationship(back_populates="conversation_links", lazy="selectin")

    __table_args__ = (
        Index("ix_ai_conv_files_conv_file", "conversation_id", "file_id"),
        UniqueConstraint("conversation_id", "file_id", name="uq_ai_conv_file"),
    )


class AIFileChunk(Base):
    """Parsed, extracted, and vectorized document fragments for RAG."""

    __tablename__ = "ai_file_chunks"

    id: Mapped[PrimaryKey] = mapped_column(primary_key=True, default=uuid4)
    file_id: Mapped[UUID] = mapped_column(SQLAlchemyUUID(as_uuid=True), ForeignKey("ai_files.id", ondelete="CASCADE"), nullable=False)
    organization_id: Mapped[UUID] = mapped_column(SQLAlchemyUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, doc="Denormalized tenant link to ensure strict RAG query boundaries")
    chunk_index: Mapped[int] = mapped_column(Integer, nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    token_count: Mapped[int] = mapped_column(Integer, nullable=False)
    page_number: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    if HAS_PGVECTOR:
        embedding: Mapped[Optional[Vector]] = mapped_column(Vector(1536), nullable=True)
    else:
        embedding: Mapped[Optional[dict[str, Any]]] = mapped_column(JSONB, nullable=True, doc="Fallback column when pgvector extension is absent")

    metadata_: Mapped[Optional[dict[str, Any]]] = mapped_column("metadata", JSONB, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    file: Mapped["AIFile"] = relationship(back_populates="chunks", lazy="selectin")

    __table_args__ = (
        Index("ix_ai_file_chunks_file_idx", "file_id", "chunk_index"),
        Index("ix_ai_file_chunks_org_id", "organization_id"),
    )
