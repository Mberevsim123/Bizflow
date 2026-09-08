from __future__ import annotations

from uuid import uuid4

import pytest
from pydantic import ValidationError as PydanticValidationError

from app.core.config import settings
from app.modules.ai.exceptions import ProviderExecutionException
from app.modules.ai.ingest.tasks import process_uploaded_document_task
from app.modules.ai.providers.base import LLMResponse, ToolCallPayload
from app.modules.ai.providers.gemini import GeminiProvider
from app.modules.ai.providers.openai import OpenAIProvider
from app.modules.ai.rag.embeddings import EmbeddingService
from app.modules.ai.rag.retriever import AuthAwareRetriever


class FailingDependency:
    async def generate_embedding(self, query: str):
        raise AssertionError("Blank RAG queries should not generate embeddings")

    async def similarity_search(self, **kwargs):
        raise AssertionError("Blank RAG queries should not hit vector search")


class FakeDb:
    async def execute(self, stmt):
        raise AssertionError("Blank RAG queries should not hit the database")


def test_tool_call_payload_and_llm_response_contracts() -> None:
    payload = ToolCallPayload(id=" call_1 ", name=" search_customers ", arguments={"query": "Ada"})
    response = LLMResponse(content="ok", input_tokens=3, output_tokens=5)

    assert payload.id == "call_1"
    assert payload.name == "search_customers"
    assert response.total_tokens == 8

    with pytest.raises(PydanticValidationError):
        ToolCallPayload(id=" ", name="web_search")


@pytest.mark.asyncio
async def test_embedding_service_rejects_blank_text() -> None:
    service = EmbeddingService()

    with pytest.raises(ProviderExecutionException, match="blank"):
        await service.generate_embedding("   ")


@pytest.mark.asyncio
async def test_embedding_service_requires_key_outside_development(monkeypatch) -> None:
    monkeypatch.setattr(settings, "app_env", "production")
    monkeypatch.setattr(settings, "ai_api_key", None)

    service = EmbeddingService()

    with pytest.raises(ProviderExecutionException, match="API key"):
        await service.generate_embedding("tenant document")


@pytest.mark.asyncio
async def test_embedding_service_allows_mock_vectors_in_testing(monkeypatch) -> None:
    monkeypatch.setattr(settings, "app_env", "testing")
    monkeypatch.setattr(settings, "ai_api_key", None)
    monkeypatch.setattr(settings, "ai_embedding_dimension", 4)

    service = EmbeddingService()

    assert await service.generate_batch_embeddings([" tenant document "]) == [[0.0, 0.0, 0.0, 0.0]]


@pytest.mark.asyncio
async def test_retriever_returns_empty_for_blank_query_without_io() -> None:
    retriever = AuthAwareRetriever(FakeDb())  # type: ignore[arg-type]
    retriever.embedding_service = FailingDependency()
    retriever.vector_store = FailingDependency()

    result = await retriever.retrieve_relevant_context(
        query="   ",
        organization_id=uuid4(),
        user_id=uuid4(),
    )

    assert result == []


def test_default_providers_require_api_keys() -> None:
    with pytest.raises(ProviderExecutionException, match="Gemini API key"):
        GeminiProvider(api_key="", model="gemini-1.5-pro")._get_client()

    with pytest.raises(ProviderExecutionException, match="OpenAI API key"):
        OpenAIProvider(api_key="", model="gpt-4o")._get_client()


def test_document_task_rejects_invalid_uuid_without_retry() -> None:
    with pytest.raises(ValueError, match="Invalid AI document task file_id"):
        process_uploaded_document_task.run("not-a-uuid")
