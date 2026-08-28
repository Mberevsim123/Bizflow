# app/modules/ai/providers/__init__.py

from app.modules.ai.providers.base import AIProvider  # or BaseAIProvider
from app.modules.ai.providers.gemini import GeminiProvider
from app.modules.ai.providers.openai import OpenAIProvider


# Import your factory class from its module (e.g. factory.py or base.py)
try:
    from app.modules.ai.providers.factory import AIProviderFactory
except ImportError:
    # If the factory class is defined directly inside base.py:
    from app.modules.ai.providers.base import AIProviderFactory

__all__ = [
    "AIProvider",
    "AIProviderFactory",
    "GeminiProvider",
    "OpenAIProvider",
    "AnthropicProvider",
]