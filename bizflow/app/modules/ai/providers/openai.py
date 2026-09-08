"""OpenAI Provider Implementation."""
import json
from json import JSONDecodeError
from typing import Any, AsyncGenerator, Dict, List, Optional

from app.core.config import settings
from app.core.logging import get_logger
from app.modules.ai.exceptions import ProviderExecutionException
from app.modules.ai.providers.base import AIProvider, LLMResponse, ToolCallPayload

logger = get_logger(__name__)


class OpenAIProvider(AIProvider):
    """Production-grade OpenAI provider via async OpenAI SDK client."""

    def __init__(self, api_key: str, model: Optional[str] = None, **kwargs: Any):
        effective_model = model or "gpt-4o"
        super().__init__(api_key=api_key, model=effective_model, **kwargs)
        self._client = None

    def _require_api_key(self) -> None:
        if not self.api_key:
            raise ProviderExecutionException("OpenAI API key is required for provider execution.")

    def _get_client(self):
        """Lazy-load the AsyncOpenAI client."""
        self._require_api_key()
        if self._client is None:
            try:
                from openai import AsyncOpenAI

                self._client = AsyncOpenAI(
                    api_key=self.api_key,
                    timeout=getattr(settings, "ai_timeout", 60),
                    max_retries=getattr(settings, "ai_max_retries", 3),
                )
            except ImportError:
                logger.error("openai package is not installed")
                raise ProviderExecutionException("OpenAI SDK missing. Install via `pip install openai`.")
        return self._client

    def _format_messages(
        self,
        messages: List[Dict[str, Any]],
        system_prompt: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Formats conversation message history for OpenAI chat completions."""
        formatted = []
        if system_prompt:
            formatted.append({"role": "system", "content": system_prompt})

        for msg in messages:
            content = str(msg.get("content", "") or "").strip()
            if not content:
                continue
            formatted.append({
                "role": msg.get("role", "user"),
                "content": content,
            })
        return formatted

    def _format_tools(self, tools: Optional[List[Dict[str, Any]]]) -> Optional[List[Dict[str, Any]]]:
        """Converts tool schemas to OpenAI tool call signatures."""
        if not tools:
            return None
        formatted = []
        for tool in tools:
            name = str(tool.get("name", "")).strip()
            if not name:
                continue
            formatted.append({
                "type": "function",
                "function": {
                    "name": name,
                    "description": tool.get("description", ""),
                    "parameters": tool.get("parameters", {}),
                },
            })
        return formatted or None

    async def generate_response(
        self,
        messages: List[Dict[str, Any]],
        system_prompt: Optional[str] = None,
        tools: Optional[List[Dict[str, Any]]] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        **kwargs: Any,
    ) -> LLMResponse:
        """Generates completion using OpenAI Async Client."""
        try:
            client = self._get_client()
            formatted_messages = self._format_messages(messages, system_prompt)
            formatted_tools = self._format_tools(tools)

            request_kwargs: Dict[str, Any] = {
                "model": self.model,
                "messages": formatted_messages,
                "temperature": temperature if temperature is not None else settings.ai_temperature,
                "max_tokens": max_tokens or settings.ai_max_tokens,
            }
            if formatted_tools:
                request_kwargs["tools"] = formatted_tools

            response = await client.chat.completions.create(**request_kwargs)
            choice = response.choices[0]
            message = choice.message

            tool_calls_payload: List[ToolCallPayload] = []
            if message.tool_calls:
                for tc in message.tool_calls:
                    try:
                        args = json.loads(tc.function.arguments) if tc.function.arguments else {}
                    except JSONDecodeError as exc:
                        raise ProviderExecutionException(
                            f"OpenAI returned invalid JSON arguments for tool '{tc.function.name}'."
                        ) from exc
                    tool_calls_payload.append(
                        ToolCallPayload(
                            id=tc.id,
                            name=tc.function.name,
                            arguments=args,
                        )
                    )

            usage = response.usage
            return LLMResponse(
                content=message.content or "",
                role="assistant",
                tool_calls=tool_calls_payload if tool_calls_payload else None,
                finish_reason=choice.finish_reason or "stop",
                input_tokens=usage.prompt_tokens if usage else 0,
                output_tokens=usage.completion_tokens if usage else 0,
                total_tokens=usage.total_tokens if usage else 0,
                raw_response=response,
            )

        except Exception as e:
            logger.error(f"OpenAI provider generate_response error: {e}")
            raise ProviderExecutionException(f"OpenAI execution failed: {str(e)}") from e

    async def stream_response(
        self,
        messages: List[Dict[str, Any]],
        system_prompt: Optional[str] = None,
        tools: Optional[List[Dict[str, Any]]] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        **kwargs: Any,
    ) -> AsyncGenerator[str, None]:
        """Streams response tokens from OpenAI API."""
        if tools:
            logger.info(
                "openai_stream_tools_ignored",
                reason="Tool execution is not supported for streamed responses; use the non-streaming path.",
                tool_count=len(tools),
            )

        try:
            client = self._get_client()
            formatted_messages = self._format_messages(messages, system_prompt)

            response_stream = await client.chat.completions.create(
                model=self.model,
                messages=formatted_messages,
                temperature=temperature if temperature is not None else settings.ai_temperature,
                max_tokens=max_tokens or settings.ai_max_tokens,
                stream=True,
            )

            async for chunk in response_stream:
                if chunk.choices and chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content

        except Exception as e:
            logger.error(f"OpenAI provider streaming error: {e}")
            raise ProviderExecutionException(f"OpenAI streaming failed: {str(e)}") from e

    async def health_check(self) -> bool:
        """Health check for OpenAI API access."""
        try:
            client = self._get_client()
            await client.models.retrieve(self.model)
            return True
        except Exception as e:
            logger.warning(f"OpenAI health check failed: {e}")
            return False
