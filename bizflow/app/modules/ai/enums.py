"""AI module enumerations.

Defines all status, role, provider, file scope, risk level, and lifecycle
enumerations used across the BizFlow AI subsystem.
"""
from enum import Enum


class AIProvider(str, Enum):
    """Supported AI providers."""

    GEMINI = "gemini"
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    AZURE = "azure"
    CUSTOM = "custom"


class MessageRole(str, Enum):
    """Message role types."""

    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"
    TOOL = "tool"


class ToolCategory(str, Enum):
    """Tool categories for organization and risk assessment."""

    READ = "read"
    ANALYTICS = "analytics"
    WRITE = "write"
    ADMIN = "admin"
    FINANCIAL = "financial"
    INVENTORY = "inventory"
    SALES = "sales"
    CRM = "crm"
    PURCHASING = "purchasing"
    DOCUMENT = "document"


class ToolRiskLevel(str, Enum):
    """Risk levels for AI tool execution."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class ActionRisk(str, Enum):
    """Centralized BizFlow AI action risk classification."""

    READ = "R0"
    ANALYTICAL = "R1"
    LOW = "R2"
    MEDIUM = "R3"
    HIGH = "R4"
    CRITICAL = "R5"


class AIExecutionStatus(str, Enum):
    """Lifecycle status for a routed AI execution turn."""

    RUNNING = "running"
    SUCCESS = "success"
    ERROR = "error"
    UNAUTHORIZED = "unauthorized"
    CANCELLED = "cancelled"


class AIApprovalStatus(str, Enum):
    """Lifecycle state for human approval records."""

    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    EXPIRED = "expired"
    EXECUTED = "executed"


class ConversationStatus(str, Enum):
    """Conversation lifecycle states."""

    ACTIVE = "active"
    ARCHIVED = "archived"
    DELETED = "deleted"


class ToolExecutionStatus(str, Enum):
    """Tool execution status."""

    PENDING = "pending"
    EXECUTING = "executing"
    SUCCESS = "success"
    ERROR = "error"
    TIMEOUT = "timeout"
    UNAUTHORIZED = "unauthorized"
    CONFIRMATION_REQUIRED = "confirmation_required"
    CONFIRMATION_PENDING = "confirmation_pending"
    CANCELLED = "cancelled"


# Alias for backward compatibility with models.py imports
ToolCallStatus = ToolExecutionStatus


class AIFileScope(str, Enum):
    """Multi-tenant security access scopes for business documents."""

    ORGANIZATION = "organization"
    USER = "user"
    CONVERSATION = "conversation"


class FileProcessingStatus(str, Enum):
    """Lifecycle tracking for asynchronous document extraction & vector ingestion."""

    UPLOADED = "uploaded"
    PROCESSING = "processing"
    READY = "ready"
    FAILED = "failed"
    ARCHIVED = "archived"
    DELETED = "deleted"
