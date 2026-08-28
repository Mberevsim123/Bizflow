"""AI module schemas for request/response validation."""
from __future__ import annotations

from datetime import datetime
from typing import Annotated, Any, List, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.modules.ai.enums import (
    AIFileScope,
    AIProvider,
    ConversationStatus,
    FileProcessingStatus,
    MessageRole,
    ToolCategory,
    ToolExecutionStatus,
    ToolRiskLevel,
)

MetadataField = Annotated[
    Optional[dict[str, Any]],
    Field(default=None, alias="metadata_")
]


# ============================================================================
# Conversation Schemas
# ============================================================================


class ConversationCreateRequest(BaseModel):
    """Conversation creation request schema."""

    title: Optional[str] = Field("New Conversation", max_length=255, description="Conversation title")
    provider: Optional[AIProvider] = Field(None, description="AI provider")
    model: Optional[str] = Field(None, max_length=100, description="Model name")
    context: Optional[dict[str, Any]] = Field(None, description="Conversation context")
    metadata: MetadataField

    model_config = ConfigDict(populate_by_name=True)


class ConversationUpdateRequest(BaseModel):
    """Conversation update request schema."""

    title: Optional[str] = Field(None, max_length=255, description="Conversation title")
    status: Optional[ConversationStatus] = Field(None, description="Conversation status")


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
    metadata: MetadataField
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
    metadata: MetadataField
    message_count: int = 0
    token_usage_total: int = 0
    last_message_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

    messages: List[MessageResponse] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


class ChatRequest(BaseModel):
    """Chat request schema."""

    message: str = Field(..., min_length=1, description="User message")
    conversation_id: Optional[UUID] = Field(None, description="Existing conversation ID")
    title: Optional[str] = Field(None, max_length=255, description="Conversation title")
    provider: Optional[AIProvider] = Field(None, description="AI provider override")
    model: Optional[str] = Field(None, max_length=100, description="Model name override")
    context: Optional[dict[str, Any]] = Field(None, description="Conversation context")
    file_ids: Optional[List[UUID]] = Field(None, description="File IDs to attach to this interaction")
    stream: bool = Field(False, description="Stream the response")


class ChatResponse(BaseModel):
    """Chat response schema."""

    conversation_id: UUID
    message: MessageResponse
    usage: Optional[AIUsageResponse] = None
    tool_calls: Optional[List[AIToolCallResponse]] = None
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
    metadata: MetadataField
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


class AIFileAttachRequest(BaseModel):
    """Attach file to conversation request schema."""

    file_id: UUID = Field(..., description="Target file ID to attach")


class KnowledgeBaseCreateRequest(BaseModel):
    """Knowledge base creation request schema."""

    name: str = Field(..., max_length=255, description="Knowledge base title")
    description: Optional[str] = Field(None, description="Knowledge base description")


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
    api_key: str = Field(..., description="API key")
    default_model: str = Field("gemini-3.6-flash", description="Default model")
    max_tokens: int = Field(4096, ge=1, le=100000, description="Maximum tokens")
    temperature: float = Field(0.7, ge=0, le=2, description="Temperature")
    is_active: bool = Field(True, description="Whether the config is active")


class AIConfigUpdateRequest(BaseModel):
    """AI config update request schema."""

    api_key: Optional[str] = Field(None, description="API key")
    default_model: Optional[str] = Field(None, description="Default model")
    max_tokens: Optional[int] = Field(None, ge=1, le=100000, description="Maximum tokens")
    temperature: Optional[float] = Field(None, ge=0, le=2, description="Temperature")
    is_active: Optional[bool] = Field(None, description="Whether the config is active")


class AIConfigResponse(BaseModel):
    """AI config response schema."""

    id: UUID
    organization_id: UUID
    provider: AIProvider
    default_model: str
    max_tokens: int
    temperature: float
    is_active: bool
    metadata: MetadataField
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
    metadata: MetadataField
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
    metadata: MetadataField
    created_at: datetime

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


# Backward compatibility alias
ToolCallResponse = AIToolCallResponse


class ToolCallRequest(BaseModel):
    """Tool call request schema."""

    tool_name: str = Field(..., description="Name of the tool to call")
    arguments: dict[str, Any] = Field(..., description="Tool arguments")
    conversation_id: Optional[UUID] = Field(None, description="Associated conversation ID")


class ToolConfirmationRequest(BaseModel):
    """Tool execution confirmation request schema."""

    tool_call_id: UUID = Field(..., description="ID of the pending tool call requiring approval")
    confirm: bool = Field(True, description="Whether the user explicitly approves execution")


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

    query: str = Field(..., description="Business query")
    context: Optional[dict[str, Any]] = Field(None, description="Query context")
    conversation_id: Optional[UUID] = Field(None, description="Associated conversation ID")
    use_rag: bool = Field(True, description="Enable knowledge base retrieval")


class QueryResponse(BaseModel):
    """Business query response schema."""

    answer: str
    sources: Optional[List[dict[str, Any]]] = None
    confidence: Optional[float] = None
    conversation_id: Optional[UUID] = None


# Rebuild forward references
ChatResponse.model_rebuild()