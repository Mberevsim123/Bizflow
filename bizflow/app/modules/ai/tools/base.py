"""Operational Tool Specification Interfaces and Schemas.

Defines the contract for all operational business tools exposed to AI agents.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.ai.enums import ToolCategory, ToolRiskLevel


class ToolContext(BaseModel):
    """Runtime execution context injected into operational tools."""

    organization_id: UUID = Field(description="Target tenant organization ID")
    user_id: UUID = Field(description="Actor initiating tool call")
    conversation_id: UUID = Field(description="Associated AI conversation ID")
    business_scope_id: Optional[UUID] = Field(
        None,
        description="Server-derived business workspace boundary",
    )
    request_id: Optional[str] = Field(None, description="Request correlation ID")
    session: Optional[AsyncSession] = Field(None, description="Active database session")

    model_config = ConfigDict(frozen=True, arbitrary_types_allowed=True)


class ToolParameterSpec(BaseModel):
    """JSON-Schema representation of tool arguments for LLM provider binding."""

    name: str
    description: str
    parameters: Dict[str, Any]


class ToolDefinition(BaseModel):
    """Server-side metadata for a registered operational tool."""

    name: str
    description: str
    category: ToolCategory
    risk_level: ToolRiskLevel
    requires_confirmation: bool = False
    required_permission: Optional[str] = None
    domain: Optional[str] = None
    read_only: bool = True


class BaseBizFlowTool(ABC):
    """Abstract base class for all domain-level BizFlow operational tools."""

    name: str
    description: str
    category: ToolCategory
    risk_level: ToolRiskLevel = ToolRiskLevel.LOW
    requires_confirmation: bool = False
    required_permission: Optional[str] = None  # e.g., "inventory.stock.write"

    @abstractmethod
    async def execute(
        self,
        db: AsyncSession,
        ctx: ToolContext,
        arguments: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Execute domain service business logic.

        CRITICAL ARCHITECTURAL RULE:
        Tools must ALWAYS call domain application services — NEVER execute direct DB mutations.
        """
        pass

    @abstractmethod
    def get_parameters_schema(self) -> Dict[str, Any]:
        """Return OpenAPI/JSON Schema describing required and optional parameters."""
        pass

    def get_spec(self) -> ToolParameterSpec:
        """Return function declaration signature formatted for AI provider consumption."""
        return ToolParameterSpec(
            name=self.name,
            description=self.description,
            parameters=self.get_parameters_schema(),
        )

    def get_definition(self) -> ToolDefinition:
        """Return server-side tool metadata used by agent routing and policy."""
        return ToolDefinition(
            name=self.name,
            description=self.description,
            category=self.category,
            risk_level=self.risk_level,
            requires_confirmation=self.requires_confirmation,
            required_permission=self.required_permission,
            domain=getattr(self, "domain", None),
            read_only=not self.requires_confirmation and self.category != ToolCategory.WRITE,
        )


# Backward Compatibility Aliases & Types
AITool = BaseBizFlowTool


class ToolPermission(BaseModel):
    """Permission requirements wrapper for tools."""

    permissions: List[str] = Field(default_factory=list)
    risk_level: ToolRiskLevel = ToolRiskLevel.LOW
    permission_name: Optional[str] = None


class ToolInput(BaseModel):
    """Tool input parameter specification."""

    name: str
    type: type
    description: str
    required: bool = True
    default: Any = None


class ToolOutput(BaseModel):
    """Tool output result wrapper."""

    type: type
    description: str
    data: Optional[Dict[str, Any]] = None
