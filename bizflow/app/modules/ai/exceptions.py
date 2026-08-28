"""AI Domain Exception Definitions."""
from typing import Any, Dict, Optional
from app.core.exceptions import BizFlowError


class AIException(BizFlowError):
    """Base exception class for AI subsystem errors."""

    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(message)
        self.details = details or {}


class StorageProviderException(AIException):
    """Raised when object storage binary operations (read/write/delete) fail."""
    pass


class FileUnsupportedException(AIException):
    """Raised when an uploaded document type cannot be extracted or processed."""
    pass


class FileProcessingException(AIException):
    """Raised when asynchronous extraction, chunking, or indexing pipeline fails."""
    pass


class VectorStoreException(AIException):
    """Raised when similarity search or embedding indexing fails."""
    pass


class ProviderExecutionException(AIException):
    """Raised when remote LLM provider APIs return an error or time out."""
    pass


class ToolExecutionException(AIException):
    """Raised when an operational tool execution fails during business domain call."""
    pass


class ToolUnauthorizedException(AIException):
    """Raised when a user attempts an operational tool call without sufficient privileges."""
    pass