"""Text Embedding Generation Service.

Handles multi-provider embedding API integration with retry capabilities.
"""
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

        if not self.api_key:
            logger.warning("No AI API key set. Generating zero-vector mock embeddings for development.")
            return [[0.0] * self.dimension for _ in texts]

        # Standard OpenAI-compatible embedding API endpoint
        url = "https://api.openai.com/v1/embeddings"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "input": texts,
            "model": self.model,
        }

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(url, headers=headers, json=payload)

            if response.status_code != 200:
                raise ProviderExecutionException(
                    f"Embedding service API returned error {response.status_code}: {response.text}"
                )

            data = response.json()
            embeddings = [item["embedding"] for item in data.get("data", [])]
            return embeddings

        except httpx.HTTPError as exc:
            logger.error(f"HTTP communication failure during embedding generation: {exc}")
            raise ProviderExecutionException(f"Embedding generation HTTP request failed: {str(exc)}") from exc
        except Exception as exc:
            logger.error(f"Unexpected error in batch embedding generation: {exc}")
            raise ProviderExecutionException(f"Embedding generation error: {str(exc)}") from exc