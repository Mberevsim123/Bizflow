"""AI Domain Module.

Provides LLM provider abstractions, RAG document intelligence, business context tools,
and conversational agent endpoints.
"""
from app.modules.ai.models import (
    AIConfig,
    AIFile,
    AIFileChunk,
    AIKnowledgeBase,
    AIToolCall,
    AIUsage,
    Conversation,
    Message,
)
from app.modules.ai.routes import router as ai_router

__all__ = [
    # Primary API Router
    "ai_router",
    # SQLAlchemy Models (for Alembic autogeneration discovery)
    "Conversation",
    "Message",
    "AIConfig",
    "AIUsage",
    "AIToolCall",
    "AIFile",
    "AIKnowledgeBase",
    "AIFileChunk",
]