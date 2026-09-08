"""Text Embedding Generation Service.

Handles multi-provider embedding API integration with retry capabilities.
"""
import asyncio
from typing import List

import httpx

from app.core.config import settings
from app.core.logging import get_logger
from app.modules.ai.exceptions import ProviderExecutionException

logger = get_logger(__name__)


class EmbeddingService:
    """Generates dense vector embeddings using configured provider APIs."""

    def __init__(self):
        self.model = settings.ai_embedding_model
        self.dimension = settings.ai_embedding_dimension
        self.api_key = settings.ai_api_key.get_secret_value() if settings.ai_api_key else None
        self.timeout_seconds = max(1, int(getattr(settings, "ai_timeout", 60)))
        self.max_retries = max(0, int(getattr(settings, "ai_max_retries", 3)))

    @staticmethod
    def _normalize_text(value: str) -> str:
        normalized = " ".join(str(value or "").strip().split())
        if not normalized:
            raise ProviderExecutionException("Embedding input text cannot be blank.")
        return normalized

    def _normalize_texts(self, texts: List[str]) -> List[str]:
        return [self._normalize_text(text) for text in texts]

    @staticmethod
    def _allow_mock_embeddings() -> bool:
        return settings.app_env in {"development", "testing"}

    def _validate_embeddings(self, embeddings: List[List[float]], expected_count: int) -> List[List[float]]:
        if len(embeddings) != expected_count:
            raise ProviderExecutionException(
                f"Embedding service returned {len(embeddings)} vectors for {expected_count} inputs."
            )

        for idx, embedding in enumerate(embeddings):
            if len(embedding) != self.dimension:
                raise ProviderExecutionException(
                    f"Embedding vector {idx} has dimension {len(embedding)}; expected {self.dimension}."
                )
        return embeddings

    async def generate_embedding(self, text: str) -> List[float]:
        """Generate vector embedding for a single text string."""
        results = await self.generate_batch_embeddings([text])
        if not results:
            raise ProviderExecutionException("Failed to receive embedding vector from provider.")
        return results[0]

    async def generate_batch_embeddings(self, texts: List[str]) -> List[List[float]]:
        """Batch generate embeddings for multiple chunk strings."""
        if not texts:
            return []

        normalized_texts = self._normalize_texts(texts)

        if not self.api_key:
            if self._allow_mock_embeddings():
                logger.warning("No AI API key set. Generating zero-vector mock embeddings for development/testing.")
                return [[0.0] * self.dimension for _ in normalized_texts]
            raise ProviderExecutionException("AI API key is required for embedding generation.")

        # Standard OpenAI-compatible embedding API endpoint
        url = "https://api.openai.com/v1/embeddings"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "input": normalized_texts,
            "model": self.model,
        }

        try:
            response = None
            async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
                for attempt in range(self.max_retries + 1):
                    response = await client.post(url, headers=headers, json=payload)
                    if response.status_code < 500 and response.status_code != 429:
                        break
                    if attempt < self.max_retries:
                        await asyncio.sleep(min(2 ** attempt, 8))

            if response is None:
                raise ProviderExecutionException("Embedding service did not return a response.")

            if response.status_code != 200:
                raise ProviderExecutionException(
                    f"Embedding service API returned error {response.status_code}."
                )

            data = response.json()
            items = sorted(data.get("data", []), key=lambda item: item.get("index", 0))
            embeddings = [item["embedding"] for item in items]
            return self._validate_embeddings(embeddings, len(normalized_texts))

        except httpx.HTTPError as exc:
            logger.error(f"HTTP communication failure during embedding generation: {exc}")
            raise ProviderExecutionException(f"Embedding generation HTTP request failed: {str(exc)}") from exc
        except ProviderExecutionException:
            raise
        except Exception as exc:
            logger.error(f"Unexpected error in batch embedding generation: {exc}")
            raise ProviderExecutionException(f"Embedding generation error: {str(exc)}") from exc
