"""AI Provider Abstract Base Contract & Common Schemas."""
from abc import ABC, abstractmethod
from typing import Any, AsyncGenerator, Dict, List, Optional

from pydantic import BaseModel, Field, field_validator, model_validator


class ToolCallPayload(BaseModel):
    """Structured tool execution request returned by LLM models."""
    id: str = Field(min_length=1, max_length=255, description="Unique tool call execution identifier")
    name: str = Field(min_length=1, max_length=100, description="Name of target domain tool")
    arguments: Dict[str, Any] = Field(default_factory=dict, description="Parsed input arguments")

    @field_validator("id", "name")
    @classmethod
    def normalize_required_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Value cannot be blank")
        return value


class LLMResponse(BaseModel):
    """Standardized response schema across all AI providers."""
    content: str = Field(default="", description="Generated textual assistant response")
    role: str = Field(default="assistant", description="Response role")
    tool_calls: Optional[List[ToolCallPayload]] = Field(default=None, description="Requested tool invocations")
    finish_reason: str = Field(default="stop", description="Stop condition: stop, tool_calls, max_tokens, safety")
    input_tokens: int = Field(default=0, ge=0, description="Input prompt token count")
    output_tokens: int = Field(default=0, ge=0, description="Generated output token count")
    total_tokens: int = Field(default=0, ge=0, description="Total tokens consumed")
    raw_response: Optional[Any] = Field(default=None, exclude=True, description="Raw underlying vendor response")

    @model_validator(mode="after")
    def align_total_tokens(self) -> "LLMResponse":
        expected_total = self.input_tokens + self.output_tokens
        if self.total_tokens == 0 and expected_total > 0:
            self.total_tokens = expected_total
        return self


class AIProvider(ABC):
    """Abstract base contract for vendor-agnostic LLM providers."""

    def __init__(self, api_key: str, model: str, **kwargs: Any):
        self.api_key = api_key
        self.model = model
        self.config = kwargs

    @abstractmethod
    async def generate_response(
        self,
        messages: List[Dict[str, Any]],
        system_prompt: Optional[str] = None,
        tools: Optional[List[Dict[str, Any]]] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        **kwargs: Any,
    ) -> LLMResponse:
        """Generate a complete completion response from the AI provider."""
        pass

    @abstractmethod
    async def stream_response(
        self,
        messages: List[Dict[str, Any]],
        system_prompt: Optional[str] = None,
        tools: Optional[List[Dict[str, Any]]] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        **kwargs: Any,
    ) -> AsyncGenerator[str, None]:
        """Stream output tokens in real-time from the AI provider."""
        pass

    @abstractmethod
    async def health_check(self) -> bool:
        """Verify API connectivity and model readiness."""
        pass
