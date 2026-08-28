"""Read-only AI tools registrar module.

Aggregates domain-specific read-only tools across CRM, Sales, Catalog, Inventory,
Purchasing, Finance, Analytics, and Audit, registering them into the global ToolRegistry.
"""
from __future__ import annotations

from app.core.logging import get_logger
from app.modules.ai.tools.document import register_document_tools
from app.modules.ai.tools.registry import tool_registry

logger = get_logger(__name__)


def register_read_tools() -> None:
    """Register all domain read-only tools into the central tool registry."""
    # Register Document & RAG Intelligence Tools
    register_document_tools()

    # Domain read tools are auto-discovered or registered via their domain modules
    logger.info("read_tools_registered", registered_count=len(tool_registry.list_tools()))