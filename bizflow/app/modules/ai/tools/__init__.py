"""AI Tool Subsystem Package Initializer.

Provides tool abstractions, central registry access, execution handlers, and tool registration hooks.
"""
from __future__ import annotations

from app.modules.ai.enums import ToolCategory, ToolRiskLevel
from app.modules.ai.tools.base import (
    AITool,
    ToolContext,
    ToolInput,
    ToolOutput,
    ToolPermission,
)
from app.modules.ai.tools.document import (
    InspectFileChunksTool,
    KnowledgeBaseSearchTool,
    register_document_tools,
)
from app.modules.ai.tools.executor import AIToolExecutor, ToolExecutionResult
from app.modules.ai.tools.read import register_read_tools
from app.modules.ai.tools.registry import ToolRegistry, tool_registry

__all__ = [
    # Base Abstractions
    "AITool",
    "ToolInput",
    "ToolOutput",
    "ToolContext",
    "ToolPermission",
    "ToolCategory",
    "ToolRiskLevel",
    # Registries & Executors
    "ToolRegistry",
    "tool_registry",
    "AIToolExecutor",
    "ToolExecutionResult",
    # Specific Document Tools
    "KnowledgeBaseSearchTool",
    "InspectFileChunksTool",
    # Registration Hooks
    "register_read_tools",
    "register_document_tools",
]