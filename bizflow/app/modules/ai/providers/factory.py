"""Provider Factory for Dynamic AI Provider Resolution."""
from typing import Any, Optional

from app.core.config import settings
from app.core.logging import get_logger
from app.modules.ai.enums import AIProvider as AIProviderEnum
from app.modules.ai.exceptions import ProviderExecutionException
from app.modules.ai.providers.base import AIProvider
from app.modules.ai.providers.gemini import GeminiProvider
from app.modules.ai.providers.gateway import AIProviderGateway
from app.modules.ai.providers.openai import OpenAIProvider

logger = get_logger(__name__)


class AIProviderFactory:
    """Factory creating and configuring multi-vendor AIProvider instances."""

    @staticmethod
    def create_provider(
        provider_type: AIProviderEnum | str,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
        **kwargs: Any,
    ) -> AIProvider:
        """Instantiates an AIProvider for the requested backend vendor."""
        if isinstance(provider_type, str):
            try:
                provider_type = AIProviderEnum(provider_type.lower())
            except ValueError:
                raise ProviderExecutionException(f"Unsupported AI provider type: {provider_type}")

        effective_key = api_key or (settings.ai_api_key.get_secret_value() if settings.ai_api_key else "")
        if not effective_key:
            logger.warning(f"No API key provided for {provider_type.value}. Provider execution may fail.")

        if provider_type == AIProviderEnum.GEMINI:
            provider = GeminiProvider(
                api_key=effective_key,
                model=model or settings.ai_model,
                **kwargs,
            )
        elif provider_type == AIProviderEnum.OPENAI:
            provider = OpenAIProvider(
                api_key=effective_key,
                model=model or "gpt-4o",
                **kwargs,
            )
        else:
            raise ProviderExecutionException(f"Unsupported AI provider type: {provider_type}")
        return AIProviderGateway(provider)

    @staticmethod
    def get_default_provider() -> AIProviderEnum:
        """Resolves system default provider from core configuration."""
        raw_provider = getattr(settings, "ai_provider", "gemini")
        try:
            return AIProviderEnum(str(raw_provider).lower())
        except ValueError:
            raise ProviderExecutionException(f"Unsupported default AI provider configured: {raw_provider}")
