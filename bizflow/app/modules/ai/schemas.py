"""AI module schemas for request/response validation."""
from __future__ import annotations

from datetime import datetime
from typing import Any, List, Optional
from uuid import UUID

from pydantic import AliasChoices, BaseModel, ConfigDict, Field, field_validator

from app.modules.ai.enums import (
    ActionRisk,
    AIApprovalStatus,
    AIFileScope,
    AIProvider,
    ConversationStatus,
    FileProcessingStatus,
    MessageRole,
    ToolCategory,
    ToolExecutionStatus,
    ToolRiskLevel,
)

def _metadata_field() -> Any:
    return Field(
        default=None,
        validation_alias=AliasChoices("metadata_", "metadata"),
        serialization_alias="metadata",
        description="Additional metadata",
    )


def _strip_required(value: str) -> str:
    value = value.strip()
    if not value:
        raise ValueError("Value cannot be blank")
    return value


def _strip_optional(value: Optional[str]) -> Optional[str]:
    if value is None:
        return None
    value = value.strip()
    return value or None


def _normalize_message(value: str) -> str:
    normalized = " ".join(value.strip().split())
    if not normalized:
        raise ValueError("Message cannot be blank")
    return normalized


# ============================================================================
# Conversation Schemas
# ============================================================================


class ConversationCreateRequest(BaseModel):
    """Conversation creation request schema."""

    title: Optional[str] = Field(
        None,
        min_length=1,
        max_length=255,
        description="Optional conversation title",
    )
    provider: Optional[AIProvider] = Field(None, description="AI provider")
    model: Optional[str] = Field(
        None,
        min_length=1,
        max_length=100,
        description="Model name",
    )
    context: Optional[dict[str, Any]] = Field(
        None,
        description="Conversation context",
    )
    metadata_: Optional[dict[str, Any]] = _metadata_field()

    @field_validator("title", "model")
    @classmethod
    def normalize_optional_text(
        cls,
        value: Optional[str],
    ) -> Optional[str]:
        return _strip_optional(value)

    model_config = ConfigDict(populate_by_name=True)


class ConversationUpdateRequest(BaseModel):
    """Conversation update request schema."""

    title: Optional[str] = Field(None, min_length=1, max_length=255, description="Conversation title")
    status: Optional[ConversationStatus] = Field(None, description="Conversation status")

    @field_validator("title")
    @classmethod
    def normalize_title(cls, value: Optional[str]) -> Optional[str]:
        return _strip_optional(value)


class MessageResponse(BaseModel):
    """Message response schema."""

    id: UUID
    conversation_id: UUID
    role: MessageRole
    content: str
    provider: Optional[AIProvider] = None
    model: Optional[str] = None
    token_usage: Optional[dict[str, int]] = None
    tool_calls: Optional[List[dict[str, Any]]] = None
    is_summary: bool = False
    metadata_: Optional[dict[str, Any]] = _metadata_field()
    created_at: datetime

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


class ConversationResponse(BaseModel):
    """Conversation response schema."""

    id: UUID
    organization_id: UUID
    user_id: UUID
    title: str
    title_generated: bool = False
    provider: AIProvider
    model: str
    status: ConversationStatus
    context: Optional[dict[str, Any]] = None
    metadata_: Optional[dict[str, Any]] = _metadata_field()
    message_count: int = 0
    token_usage_total: int = 0
    last_message_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
    )


class ChatRequest(BaseModel):
    """Chat request schema."""

    message: str = Field(..., min_length=1, max_length=20000, description="User message")
    conversation_id: Optional[UUID] = Field(None, description="Existing conversation ID")
    title: Optional[str] = Field(None, max_length=255, description="Conversation title")
    provider: Optional[AIProvider] = Field(None, description="AI provider override")
    model: Optional[str] = Field(None, min_length=1, max_length=100, description="Model name override")
    context: Optional[dict[str, Any]] = Field(None, description="Conversation context")
    file_ids: Optional[List[UUID]] = Field(None, description="File IDs to attach to this interaction")
    use_rag: bool = Field(True, description="Enable knowledge base retrieval for this turn")
    stream: bool = Field(False, description="Stream the response")

    @field_validator("message")
    @classmethod
    def normalize_chat_message(cls, value: str) -> str:
        return _normalize_message(value)

    @field_validator("title", "model")
    @classmethod
    def normalize_chat_optional_text(cls, value: Optional[str]) -> Optional[str]:
        return _strip_optional(value)


class ChatToolExecutionResponse(BaseModel):
    """Lightweight tool execution summary returned from chat turns."""

    id: UUID | str = Field(validation_alias=AliasChoices("id", "tool_call_id"))
    tool_name: str
    arguments: dict[str, Any] = Field(default_factory=dict)
    status: ToolExecutionStatus
    result: Optional[dict[str, Any]] = None
    error: Optional[str] = None
    duration_ms: Optional[int] = None
    requires_user_confirmation: bool = False

    model_config = ConfigDict(populate_by_name=True)


class ChatResponse(BaseModel):
    """Chat response schema."""

    conversation_id: UUID
    title: str
    message: MessageResponse
    usage: Optional[AIUsageResponse] = None
    tool_calls: Optional[List[ChatToolExecutionResponse]] = None
    rag_sources: Optional[List[dict[str, Any]]] = None
    conversation: Optional[ConversationResponse] = None


# ============================================================================
# AI File & Document Intelligence Schemas
# ============================================================================


class AIFileResponse(BaseModel):
    """AI File response schema."""

    id: UUID
    organization_id: UUID
    user_id: UUID
    knowledge_base_id: Optional[UUID] = None
    scope: AIFileScope
    original_filename: str
    stored_filename: str
    mime_type: str
    file_extension: str
    file_size_bytes: int
    storage_provider: str
    checksum: str
    processing_status: FileProcessingStatus
    processing_error: Optional[str] = None
    metadata_: Optional[dict[str, Any]] = _metadata_field()
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


class AIFileAttachRequest(BaseModel):
    """Attach file to conversation request schema."""

    file_id: UUID = Field(..., description="Target file ID to attach")


class KnowledgeBaseCreateRequest(BaseModel):
    """Knowledge base creation request schema."""

    name: str = Field(..., min_length=1, max_length=255, description="Knowledge base title")
    description: Optional[str] = Field(None, description="Knowledge base description")

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: str) -> str:
        return _strip_required(value)

    @field_validator("description")
    @classmethod
    def normalize_description(cls, value: Optional[str]) -> Optional[str]:
        return _strip_optional(value)


class KnowledgeBaseResponse(BaseModel):
    """Knowledge base response schema."""

    id: UUID
    organization_id: UUID
    name: str
    description: Optional[str] = None
    is_active: bool
    created_at: datetime
    updated_at: datetime

    files: List[AIFileResponse] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


# ============================================================================
# AI Config Schemas
# ============================================================================


class AIConfigCreateRequest(BaseModel):
    """AI config creation request schema."""

    provider: AIProvider = Field(..., description="AI provider")
    api_key: str = Field(..., min_length=1, max_length=4096, description="API key")
    default_model: str = Field("gemini-3.6-flash", min_length=1, max_length=100, description="Default model")
    max_tokens: int = Field(4096, ge=1, le=100000, description="Maximum tokens")
    temperature: float = Field(0.7, ge=0, le=2, description="Temperature")
    is_active: bool = Field(True, description="Whether the config is active")

    @field_validator("api_key", "default_model")
    @classmethod
    def normalize_config_text(cls, value: str) -> str:
        return _strip_required(value)


class AIConfigUpdateRequest(BaseModel):
    """AI config update request schema."""

    api_key: Optional[str] = Field(None, min_length=1, max_length=4096, description="API key")
    default_model: Optional[str] = Field(None, min_length=1, max_length=100, description="Default model")
    max_tokens: Optional[int] = Field(None, ge=1, le=100000, description="Maximum tokens")
    temperature: Optional[float] = Field(None, ge=0, le=2, description="Temperature")
    is_active: Optional[bool] = Field(None, description="Whether the config is active")

    @field_validator("api_key", "default_model")
    @classmethod
    def normalize_optional_config_text(cls, value: Optional[str]) -> Optional[str]:
        return _strip_optional(value)


class AIConfigResponse(BaseModel):
    """AI config response schema."""

    id: UUID
    organization_id: UUID
    provider: AIProvider
    default_model: str
    max_tokens: int
    temperature: float
    is_active: bool
    metadata_: Optional[dict[str, Any]] = _metadata_field()
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


class AIControlPolicyUpdateRequest(BaseModel):
    """Organization-level AI Control Center switches."""

    ai_enabled: Optional[bool] = None
    analytics_enabled: Optional[bool] = None
    recommendations_enabled: Optional[bool] = None
    catalog_actions_enabled: Optional[bool] = None
    inventory_actions_enabled: Optional[bool] = None
    purchasing_actions_enabled: Optional[bool] = None
    finance_actions_enabled: Optional[bool] = None
    autonomous_actions_enabled: Optional[bool] = None
    metadata_: Optional[dict[str, Any]] = _metadata_field()

    model_config = ConfigDict(populate_by_name=True)


class AIControlPolicyResponse(BaseModel):
    """Current organization AI Control Center policy."""

    id: UUID
    organization_id: UUID
    ai_enabled: bool
    analytics_enabled: bool
    recommendations_enabled: bool
    catalog_actions_enabled: bool
    inventory_actions_enabled: bool
    purchasing_actions_enabled: bool
    finance_actions_enabled: bool
    autonomous_actions_enabled: bool
    metadata_: Optional[dict[str, Any]] = _metadata_field()
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


# ============================================================================
# Usage Schemas
# ============================================================================


class AIUsageResponse(BaseModel):
    """AI usage response schema."""

    id: UUID
    organization_id: UUID
    user_id: UUID
    conversation_id: Optional[UUID] = None
    provider: AIProvider
    model: str
    input_tokens: int
    output_tokens: int
    total_tokens: int
    estimated_cost: float
    duration_ms: Optional[int] = None
    success: bool
    error: Optional[str] = None
    metadata_: Optional[dict[str, Any]] = _metadata_field()
    created_at: datetime

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


class AIUsageSummaryResponse(BaseModel):
    """AI usage summary response schema."""

    total_tokens: int
    total_cost: float
    total_requests: int
    avg_duration_ms: float
    by_provider: List[dict[str, Any]]


# ============================================================================
# Tool Call Schemas
# ============================================================================


class AIToolCallResponse(BaseModel):
    """AI tool call response schema."""

    id: UUID
    organization_id: UUID
    user_id: UUID
    conversation_id: UUID
    message_id: Optional[UUID] = None
    tool_name: str
    arguments: dict[str, Any]
    status: ToolExecutionStatus
    result: Optional[dict[str, Any]] = None
    error: Optional[str] = None
    duration_ms: Optional[int] = None
    metadata_: Optional[dict[str, Any]] = _metadata_field()
    created_at: datetime

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


# Backward compatibility alias
ToolCallResponse = AIToolCallResponse


class ToolCallRequest(BaseModel):
    """Tool call request schema."""

    tool_name: str = Field(..., min_length=1, max_length=100, description="Name of the tool to call")
    arguments: dict[str, Any] = Field(..., description="Tool arguments")
    conversation_id: Optional[UUID] = Field(None, description="Associated conversation ID")

    @field_validator("tool_name")
    @classmethod
    def normalize_tool_name(cls, value: str) -> str:
        return _strip_required(value)


class ToolConfirmationRequest(BaseModel):
    """Tool execution confirmation request schema."""

    tool_call_id: UUID = Field(..., description="ID of the pending tool call requiring approval")
    confirm: bool = Field(True, description="Whether the user explicitly approves execution")


class AIApprovalDecisionRequest(BaseModel):
    """Approve or reject an AI approval request."""

    approve: bool = Field(True, description="Approve when true, reject when false")
    reason: Optional[str] = Field(None, max_length=1000, description="Optional rejection or approval note")

    @field_validator("reason")
    @classmethod
    def normalize_reason(cls, value: Optional[str]) -> Optional[str]:
        return _strip_optional(value)


class AIApprovalResponse(BaseModel):
    """Human approval workflow response."""

    id: UUID
    organization_id: UUID
    business_scope_id: UUID
    tool_call_id: UUID
    conversation_id: UUID
    requested_by_user_id: UUID
    approved_by_user_id: Optional[UUID] = None
    agent_id: Optional[str] = None
    agent_version: str
    request_id: Optional[str] = None
    proposed_action: str
    resource_type: Optional[str] = None
    resource_id: Optional[UUID] = None
    arguments: dict[str, Any]
    risk_level: ActionRisk
    status: AIApprovalStatus
    result: Optional[dict[str, Any]] = None
    rejection_reason: Optional[str] = None
    expires_at: datetime
    approved_at: Optional[datetime] = None
    executed_at: Optional[datetime] = None
    metadata_: Optional[dict[str, Any]] = _metadata_field()
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


class ToolSpecResponse(BaseModel):
    """Exposed tool parameter signature schema."""

    name: str
    description: str
    category: ToolCategory
    risk_level: ToolRiskLevel
    requires_confirmation: bool
    parameters: dict[str, Any]


# ============================================================================
# Query & RAG Schemas
# ============================================================================


class QueryRequest(BaseModel):
    """Business query request schema."""

    query: str = Field(..., min_length=1, max_length=20000, description="Business query")
    context: Optional[dict[str, Any]] = Field(None, description="Query context")
    conversation_id: Optional[UUID] = Field(None, description="Associated conversation ID")
    use_rag: bool = Field(True, description="Enable knowledge base retrieval")

    @field_validator("query")
    @classmethod
    def normalize_query(cls, value: str) -> str:
        return _normalize_message(value)


class QueryResponse(BaseModel):
    """Business query response schema."""

    answer: str
    sources: Optional[List[dict[str, Any]]] = None
    confidence: Optional[float] = None
    conversation_id: Optional[UUID] = None


# Rebuild forward references
ChatResponse.model_rebuild()
