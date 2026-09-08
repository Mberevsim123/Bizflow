from __future__ import annotations

import pytest
from pydantic import ValidationError as PydanticValidationError

from app.modules.ai.schemas import ChatRequest, ConversationCreateRequest, KnowledgeBaseCreateRequest


def test_conversation_create_normalizes_title_and_metadata_alias() -> None:
    request = ConversationCreateRequest(
        title="  Board Review  ",
        metadata={"source": "manual"},
    )

    assert request.title == "Board Review"
    assert request.metadata_ == {"source": "manual"}
    assert request.model_dump(by_alias=True)["metadata"] == {"source": "manual"}


def test_chat_request_normalizes_message_and_rejects_blank() -> None:
    request = ChatRequest(message="  What   changed in sales?  ", use_rag=False)

    assert request.message == "What changed in sales?"
    assert request.use_rag is False

    with pytest.raises(PydanticValidationError):
        ChatRequest(message="   ")


def test_knowledge_base_name_cannot_be_blank() -> None:
    with pytest.raises(PydanticValidationError):
        KnowledgeBaseCreateRequest(name="   ")
