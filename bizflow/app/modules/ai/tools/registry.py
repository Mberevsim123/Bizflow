
"""Operational Tool Registry for AI Subsystem."""

from typing import Any, Dict, List, Optional

from app.core.logging import get_logger
from app.modules.ai.enums import ToolCategory
from app.modules.ai.tools.base import BaseBizFlowTool, ToolDefinition
from app.modules.ai.tools.web_search import WebSearchTool

logger = get_logger(__name__)


class ToolRegistry:
    """Central registry tracking available operational tools in BizFlow."""

    def __init__(self) -> None:
        self._tools: Dict[str, BaseBizFlowTool] = {}

    def register(self, tool: BaseBizFlowTool) -> None:
        """Register an operational tool instance."""
        if tool.name in self._tools:
            if self._tools[tool.name].__class__ is tool.__class__:
                return
            logger.warning(
                "Overwriting already registered operational tool: '%s'",
                tool.name,
            )

        self._tools[tool.name] = tool

        logger.info(
            "Registered operational tool '%s' under category '%s'",
            tool.name,
            tool.category.value,
        )

    def get_tool(self, name: str) -> Optional[BaseBizFlowTool]:
        """Look up a registered tool by unique name."""
        return self._tools.get(name)

    def list_tools(
        self,
        category: Optional[ToolCategory] = None,
    ) -> List[BaseBizFlowTool]:
        """Return registered tools, optionally filtered by category."""
        if category is not None:
            return [
                tool
                for tool in self._tools.values()
                if tool.category == category
            ]

        return list(self._tools.values())

    def get_tools_by_names(self, names: List[str] | tuple[str, ...]) -> List[BaseBizFlowTool]:
        """Return tools matching approved names, preserving registry order."""
        allowed = set(names)
        return [
            tool
            for tool in self._tools.values()
            if tool.name in allowed
        ]

    def get_all_specs(self) -> List[Dict[str, Any]]:
        """Export tool definitions for LLM function/tool calling."""
        return [
            {
                "name": tool.name,
                "description": tool.description,
                "parameters": tool.get_parameters_schema(),
            }
            for tool in self._tools.values()
        ]

    def get_specs_for_tools(self, names: List[str] | tuple[str, ...]) -> List[Dict[str, Any]]:
        """Export provider tool specs for an explicitly allowed tool set."""
        return [
            {
                "name": tool.name,
                "description": tool.description,
                "parameters": tool.get_parameters_schema(),
            }
            for tool in self.get_tools_by_names(names)
        ]

    def get_definitions(self) -> List[ToolDefinition]:
        """Return server-side metadata for all registered tools."""
        return [tool.get_definition() for tool in self._tools.values()]


# ---------------------------------------------------------------------------
# Global application registry
# ---------------------------------------------------------------------------

tool_registry = ToolRegistry()


# ---------------------------------------------------------------------------
# Built-in AI tools
# ---------------------------------------------------------------------------

tool_registry.register(WebSearchTool())
