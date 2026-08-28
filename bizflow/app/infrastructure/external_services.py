"""External service provider abstractions.

Defines interfaces for external integrations so the application
depends on contracts rather than specific implementations.
"""
from abc import ABC, abstractmethod
from typing import Any

from app.core.logging import get_logger

logger = get_logger(__name__)


class EmailProvider(ABC):
    """Abstract email service provider."""

    @abstractmethod
    async def send_email(
        self,
        to: str | list[str],
        subject: str,
        body: str,
        html_body: str | None = None,
        from_address: str | None = None,
    ) -> None:
        """Send an email."""

    @abstractmethod
    async def send_template_email(
        self,
        to: str | list[str],
        template_id: str,
        template_data: dict[str, Any],
        from_address: str | None = None,
    ) -> None:
        """Send a templated email."""


class AIProvider(ABC):
    """Abstract AI/LLM service provider."""

    @abstractmethod
    async def chat_completion(
        self,
        messages: list[dict[str, str]],
        model: str | None = None,
        max_tokens: int | None = None,
        temperature: float = 0.7,
    ) -> str:
        """Send a chat completion request."""

    @abstractmethod
    async def embed_text(self, text: str) -> list[float]:
        """Generate embeddings for text."""


class PaymentProvider(ABC):
    """Abstract payment processing provider."""

    @abstractmethod
    async def create_payment_intent(
        self,
        amount: int,
        currency: str,
        metadata: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Create a payment intent."""

    @abstractmethod
    async def confirm_payment(self, payment_intent_id: str) -> dict[str, Any]:
        """Confirm a payment intent."""

    @abstractmethod
    async def refund_payment(
        self,
        payment_intent_id: str,
        amount: int | None = None,
    ) -> dict[str, Any]:
        """Refund a payment."""

    @abstractmethod
    async def construct_webhook_event(
        self,
        payload: bytes,
        signature: str,
        secret: str,
    ) -> dict[str, Any]:
        """Construct and verify a webhook event."""


class SMSEmailProvider(EmailProvider):
    """SMTP-based email provider (placeholder)."""

    async def send_email(
        self,
        to: str | list[str],
        subject: str,
        body: str,
        html_body: str | None = None,
        from_address: str | None = None,
    ) -> None:
        logger.warning("smtp_email_not_implemented", to=to, subject=subject)

    async def send_template_email(
        self,
        to: str | list[str],
        template_id: str,
        template_data: dict[str, Any],
        from_address: str | None = None,
    ) -> None:
        logger.warning("smtp_template_email_not_implemented", to=to, template=template_id)


class OpenAIProvider(AIProvider):
    """OpenAI API provider (placeholder)."""

    async def chat_completion(
        self,
        messages: list[dict[str, str]],
        model: str | None = None,
        max_tokens: int | None = None,
        temperature: float = 0.7,
    ) -> str:
        logger.warning("openai_chat_not_implemented")
        return "AI response placeholder"

    async def embed_text(self, text: str) -> list[float]:
        logger.warning("openai_embed_not_implemented")
        return []


