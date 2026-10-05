"""Provider gateway controls for concurrency, retries, and call normalization."""
from __future__ import annotations

import asyncio
from collections.abc import AsyncGenerator, Awaitable, Callable
from typing import Any

from app.core.config import settings
from app.core.logging import get_logger
from app.modules.ai.exceptions import ProviderExecutionException
from app.modules.ai.providers.base import AIProvider, LLMResponse

logger = get_logger(__name__)


class AIProviderGateway(AIProvider):
    """Wrap a vendor provider with standardized operational controls."""

    _semaphores: dict[str, asyncio.Semaphore] = {}

    def __init__(
        self,
        provider: AIProvider,
        *,
        max_concurrency: int | None = None,
        max_retries: int | None = None,
        base_delay_seconds: float | None = None,
        max_delay_seconds: float | None = None,
    ) -> None:
        super().__init__(
            api_key=provider.api_key,
            model=provider.model,
            **provider.config,
        )
        self.provider = provider
        self.max_concurrency = max(1, int(max_concurrency or settings.ai_provider_max_concurrency))
        self.max_retries = max(0, int(max_retries if max_retries is not None else settings.ai_max_retries))
        self.base_delay_seconds = max(
            0.0,
            float(
                base_delay_seconds
                if base_delay_seconds is not None
                else settings.ai_retry_base_delay_seconds
            ),
        )
        self.max_delay_seconds = max(
            self.base_delay_seconds,
            float(
                max_delay_seconds
                if max_delay_seconds is not None
                else settings.ai_retry_max_delay_seconds
            ),
        )
        self._semaphore_key = (
            f"{provider.__class__.__name__}:{provider.model}:{self.max_concurrency}"
        )

    @classmethod
    def _semaphore_for(cls, key: str, limit: int) -> asyncio.Semaphore:
        semaphore = cls._semaphores.get(key)
        if semaphore is None:
            semaphore = asyncio.Semaphore(limit)
            cls._semaphores[key] = semaphore
        return semaphore

    def _is_retryable(self, exc: BaseException) -> bool:
        if isinstance(exc, ProviderExecutionException):
            message = str(exc).lower()
            non_retryable_fragments = (
                "api key",
                "sdk missing",
                "invalid json arguments",
                "unsupported",
                "missing",
            )
            return not any(fragment in message for fragment in non_retryable_fragments)
        return isinstance(exc, TimeoutError | ConnectionError | OSError | asyncio.TimeoutError)

    def _retry_delay(self, attempt: int) -> float:
        return min(self.max_delay_seconds, self.base_delay_seconds * (2 ** max(0, attempt - 1)))

    async def _call_with_controls(self, operation: str, call: Callable[[], Awaitable[Any]]) -> Any:
        semaphore = self._semaphore_for(self._semaphore_key, self.max_concurrency)
        attempts = self.max_retries + 1
        async with semaphore:
            for attempt in range(1, attempts + 1):
                try:
                    return await call()
                except Exception as exc:
                    if attempt >= attempts or not self._is_retryable(exc):
                        raise
                    delay = self._retry_delay(attempt)
                    logger.warning(
                        "ai_provider_call_retrying",
                        operation=operation,
                        provider=self.provider.__class__.__name__,
                        model=self.provider.model,
                        attempt=attempt,
                        max_attempts=attempts,
                        delay_seconds=delay,
                        error=str(exc),
                    )
                    if delay > 0:
                        await asyncio.sleep(delay)
        raise ProviderExecutionException(f"Provider operation '{operation}' did not complete.")

    async def generate_response(
        self,
        messages: list[dict[str, Any]],
        system_prompt: str | None = None,
        tools: list[dict[str, Any]] | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
        **kwargs: Any,
    ) -> LLMResponse:
        return await self._call_with_controls(
            "generate_response",
            lambda: self.provider.generate_response(
                messages=messages,
                system_prompt=system_prompt,
                tools=tools,
                temperature=temperature,
                max_tokens=max_tokens,
                **kwargs,
            ),
        )

    async def stream_response(
        self,
        messages: list[dict[str, Any]],
        system_prompt: str | None = None,
        tools: list[dict[str, Any]] | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
        **kwargs: Any,
    ) -> AsyncGenerator[str, None]:
        semaphore = self._semaphore_for(self._semaphore_key, self.max_concurrency)
        attempts = self.max_retries + 1
        emitted_any = False
        async with semaphore:
            for attempt in range(1, attempts + 1):
                try:
                    async for chunk in self.provider.stream_response(
                        messages=messages,
                        system_prompt=system_prompt,
                        tools=tools,
                        temperature=temperature,
                        max_tokens=max_tokens,
                        **kwargs,
                    ):
                        emitted_any = True
                        yield chunk
                    return
                except Exception as exc:
                    if emitted_any or attempt >= attempts or not self._is_retryable(exc):
                        raise
                    delay = self._retry_delay(attempt)
                    logger.warning(
                        "ai_provider_stream_retrying",
                        provider=self.provider.__class__.__name__,
                        model=self.provider.model,
                        attempt=attempt,
                        max_attempts=attempts,
                        delay_seconds=delay,
                        error=str(exc),
                    )
                    if delay > 0:
                        await asyncio.sleep(delay)

    async def health_check(self) -> bool:
        return await self._call_with_controls(
            "health_check",
            self.provider.health_check,
        )
