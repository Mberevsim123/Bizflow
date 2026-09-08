"""AI Module HTTP Chat Routes.

Provides REST and SSE endpoints for persistent AI conversations, messaging,
streaming completions, and business RAG queries.
"""
from __future__ import annotations

import asyncio
import json
from typing import Annotated, Optional, Union
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.pagination import PaginationParams
from app.common.responses import APIResponse
from app.core.database import get_db_context
from app.core.dependencies import (
    get_current_organization_id,
    get_current_user_id,
    get_db,
    require_permission,
)
from app.core.logging import get_logger
from app.modules.access.models import ScopeType
from app.modules.ai.chat_service import AIChatService
from app.modules.ai.enums import AIProvider, MessageRole
from app.modules.ai.schemas import (
    ChatRequest,
    ChatResponse,
    ConversationCreateRequest,
    ConversationResponse,
    ConversationUpdateRequest,
    MessageResponse,
    QueryRequest,
    QueryResponse,
)

logger = get_logger(__name__)

chat_router = APIRouter(prefix="/ai", tags=["AI Chat & Conversations"])


def _create_stream_response(
    conversation_id: Optional[UUID],
    user_id: UUID,
    organization_id: UUID,
    message: str,
    title: Optional[str] = None,
    provider: Optional[AIProvider] = None,
    model: Optional[str] = None,
    context: Optional[dict] = None,
    file_ids: Optional[list[UUID]] = None,
    use_rag: bool = True,
) -> StreamingResponse:
    """Generates an SSE stream with client disconnection guards and safe JSON serialization.

    IMPORTANT: this deliberately does NOT accept a pre-built AIChatService or
    the request-scoped `session` from Depends(get_db). A FastAPI yield-style
    dependency is torn down via an AsyncExitStack that closes as soon as the
    route handler *returns* — and for a StreamingResponse, the handler
    returns immediately, before the response body generator has actually
    started running. That means a session captured via closure here would
    likely already be closed (or its connection already returned to the
    pool) by the time `generate_stream()` starts iterating — which can
    manifest as a hang or a swallowed low-level driver error rather than a
    clean exception, i.e. exactly a stream that silently never completes.
    Opening a fresh session with get_db_context() *inside* the generator
    ties its lifetime to the generator's actual execution window instead.
    """

    async def generate_stream():
        try:
            async with get_db_context() as session:
                chat_service = AIChatService(session)
                async for chunk in chat_service.send_message_stream(
                    conversation_id=conversation_id,
                    user_id=user_id,
                    organization_id=organization_id,
                    content=message,
                    title=title,
                    provider=provider,
                    model=model,
                    context=context,
                    file_ids=file_ids,
                    use_rag=use_rag,
                ):
                    yield f"data: {json.dumps(chunk, default=str)}\n\n"
            yield "data: [DONE]\n\n"
        except asyncio.CancelledError:
            logger.info(
                "Client disconnected from chat stream",
                conversation_id=str(conversation_id),
            )
            raise
        except Exception as err:
            logger.error(f"Stream generation failed: {err}")
            err_payload = json.dumps({"type": "error", "error": str(err)}, default=str)
            yield f"data: {err_payload}\n\n"
            yield "data: [DONE]\n\n"

    return StreamingResponse(
        generate_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@chat_router.post(
    "/conversations",
    status_code=status.HTTP_201_CREATED,
    response_model=APIResponse[ConversationResponse],
    summary="Create a new conversation thread",
    dependencies=[
        Depends(require_permission("ai.conversation.create", scope_type=ScopeType.ORGANIZATION))
    ],
)
async def create_conversation(
    request_data: ConversationCreateRequest,
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> APIResponse[ConversationResponse]:
    service = AIChatService(session)
    conversation = await service.create_conversation(
        organization_id=organization_id,
        user_id=user_id,
        title=request_data.title,
        provider=request_data.provider,
        model=request_data.model,
        context=request_data.context,
        metadata=request_data.metadata_,
    )
    return APIResponse(
        data=ConversationResponse.model_validate(conversation),
        message="Conversation thread created successfully.",
    )


@chat_router.get(
    "/conversations/active",
    response_model=APIResponse[dict],
    summary="Get active conversations for current user",
    dependencies=[
        Depends(require_permission("ai.conversation.read", scope_type=ScopeType.ORGANIZATION))
    ],
)
async def get_active_conversations(
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    pagination: Annotated[PaginationParams, Depends()],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> APIResponse[dict]:
    service = AIChatService(session)
    conversations, total = await service.get_active_conversations(
        organization_id=organization_id,
        user_id=user_id,
        limit=pagination.limit,
        offset=pagination.offset,
    )
    items = [ConversationResponse.model_validate(c) for c in conversations]
    return APIResponse(
        data={
            "items": items,
            "total": total,
            "page": pagination.page,
            "page_size": pagination.page_size,
            "pages": (total + pagination.page_size - 1) // pagination.page_size if total > 0 else 1,
        },
        message="Active conversations retrieved successfully.",
    )


@chat_router.get(
    "/conversations",
    response_model=APIResponse[dict],
    summary="List tenant AI conversations",
    dependencies=[
        Depends(require_permission("ai.conversation.read", scope_type=ScopeType.ORGANIZATION))
    ],
)
async def get_conversations(
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    pagination: Annotated[PaginationParams, Depends()],
    session: Annotated[AsyncSession, Depends(get_db)],
    include_archived: bool = Query(False, description="Include archived threads"),
    include_deleted: bool = Query(False, description="Include soft-deleted threads"),
    search: Optional[str] = Query(None, description="Search by title or content"),
    sort_by: str = Query("updated_at", description="Sort field"),
    sort_desc: bool = Query(True, description="Sort descending"),
) -> APIResponse[dict]:
    service = AIChatService(session)
    conversations, total = await service.get_conversations(
        organization_id=organization_id,
        user_id=user_id,
        limit=pagination.limit,
        offset=pagination.offset,
        include_archived=include_archived,
        include_deleted=include_deleted,
        search=search,
        sort_by=sort_by,
        sort_desc=sort_desc,
    )
    items = [ConversationResponse.model_validate(c) for c in conversations]
    return APIResponse(
        data={
            "items": items,
            "total": total,
            "page": pagination.page,
            "page_size": pagination.page_size,
            "pages": (total + pagination.page_size - 1) // pagination.page_size if total > 0 else 1,
        },
        message="Conversations retrieved successfully.",
    )


@chat_router.get(
    "/conversations/{conversation_id}",
    response_model=APIResponse[ConversationResponse],
    summary="Get conversation details",
    dependencies=[
        Depends(require_permission("ai.conversation.read", scope_type=ScopeType.ORGANIZATION))
    ],
)
async def get_conversation(
    conversation_id: UUID,
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> APIResponse[ConversationResponse]:
    service = AIChatService(session)
    conversation = await service.get_conversation(conversation_id, user_id, organization_id)
    return APIResponse(
        data=ConversationResponse.model_validate(conversation),
        message="Conversation details retrieved.",
    )


@chat_router.get(
    "/conversations/{conversation_id}/messages",
    response_model=APIResponse[dict],
    summary="Get messages for a conversation thread",
    dependencies=[
        Depends(require_permission("ai.conversation.read", scope_type=ScopeType.ORGANIZATION))
    ],
)
async def get_conversation_messages(
    conversation_id: UUID,
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    pagination: Annotated[PaginationParams, Depends()],
    session: Annotated[AsyncSession, Depends(get_db)],
    role: Optional[MessageRole] = Query(None, description="Filter messages by role"),
) -> APIResponse[dict]:
    service = AIChatService(session)
    messages, total = await service.get_conversation_messages(
        conversation_id=conversation_id,
        user_id=user_id,
        organization_id=organization_id,
        limit=pagination.limit,
        offset=pagination.offset,
        role=role,
    )
    items = [MessageResponse.model_validate(m) for m in messages]
    return APIResponse(
        data={
            "items": items,
            "total": total,
            "page": pagination.page,
            "page_size": pagination.page_size,
            "pages": (total + pagination.page_size - 1) // pagination.page_size if total > 0 else 1,
        },
        message="Messages retrieved successfully.",
    )


@chat_router.patch(
    "/conversations/{conversation_id}",
    response_model=APIResponse[ConversationResponse],
    summary="Update conversation metadata or title",
    dependencies=[
        Depends(require_permission("ai.conversation.update", scope_type=ScopeType.ORGANIZATION))
    ],
)
async def update_conversation(
    conversation_id: UUID,
    request_data: ConversationUpdateRequest,
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> APIResponse[ConversationResponse]:
    service = AIChatService(session)
    conversation = await service.update_conversation(
        conversation_id=conversation_id,
        user_id=user_id,
        organization_id=organization_id,
        title=request_data.title,
        status=request_data.status,
    )
    return APIResponse(
        data=ConversationResponse.model_validate(conversation),
        message="Conversation updated successfully.",
    )


@chat_router.post(
    "/conversations/{conversation_id}/archive",
    response_model=APIResponse[ConversationResponse],
    summary="Archive a conversation",
    dependencies=[
        Depends(require_permission("ai.conversation.archive", scope_type=ScopeType.ORGANIZATION))
    ],
)
async def archive_conversation(
    conversation_id: UUID,
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> APIResponse[ConversationResponse]:
    service = AIChatService(session)
    conversation = await service.archive_conversation(conversation_id, user_id, organization_id)
    return APIResponse(
        data=ConversationResponse.model_validate(conversation),
        message="Conversation archived successfully.",
    )


@chat_router.post(
    "/conversations/{conversation_id}/restore",
    response_model=APIResponse[ConversationResponse],
    summary="Restore an archived conversation",
    dependencies=[
        Depends(require_permission("ai.conversation.restore", scope_type=ScopeType.ORGANIZATION))
    ],
)
async def restore_conversation(
    conversation_id: UUID,
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> APIResponse[ConversationResponse]:
    service = AIChatService(session)
    conversation = await service.restore_conversation(conversation_id, user_id, organization_id)
    return APIResponse(
        data=ConversationResponse.model_validate(conversation),
        message="Conversation restored successfully.",
    )


@chat_router.delete(
    "/conversations/{conversation_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_model=None,
    summary="Delete a conversation",
    dependencies=[
        Depends(require_permission("ai.conversation.delete", scope_type=ScopeType.ORGANIZATION))
    ],
)
async def delete_conversation(
    conversation_id: UUID,
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: Annotated[AsyncSession, Depends(get_db)],
    hard_delete: bool = Query(False, description="Permanently delete thread"),
) -> None:
    service = AIChatService(session)
    await service.delete_conversation(
        conversation_id,
        user_id,
        organization_id,
        hard_delete=hard_delete,
    )


@chat_router.post(
    "/chat",
    status_code=status.HTTP_200_OK,
    response_model=None,
    summary="Send a chat message (Supports Standard & Streaming Response)",
    dependencies=[Depends(require_permission("ai.chat.send", scope_type=ScopeType.ORGANIZATION))],
)
async def chat(
    request_data: ChatRequest,
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> Union[APIResponse[ChatResponse], StreamingResponse]:
    if request_data.stream:
        # Note: the request-scoped `session` above is intentionally NOT
        # passed into the stream path — see the docstring on
        # _create_stream_response for why.
        return _create_stream_response(
            conversation_id=request_data.conversation_id,
            user_id=user_id,
            organization_id=organization_id,
            message=request_data.message,
            title=request_data.title,
            provider=request_data.provider,
            model=request_data.model,
            context=request_data.context,
            file_ids=request_data.file_ids,
            use_rag=request_data.use_rag,
        )

    service = AIChatService(session)
    result = await service.send_message(
        conversation_id=request_data.conversation_id,
        user_id=user_id,
        organization_id=organization_id,
        content=request_data.message,
        title=request_data.title,
        provider=request_data.provider,
        model=request_data.model,
        context=request_data.context,
        file_ids=request_data.file_ids,
        use_rag=request_data.use_rag,
    )
    return APIResponse(
        data=ChatResponse(
            conversation_id=result["conversation_id"],
            message=MessageResponse.model_validate(result["message"]),
            title=result["title"],
            usage=result["usage"],
            tool_calls=result.get("tool_calls"),
            rag_sources=result.get("rag_sources"),
            conversation=ConversationResponse.model_validate(result["conversation"])
            if result.get("conversation")
            else None,
        ),
        message="AI response generated successfully.",
    )


@chat_router.post(
    "/query",
    response_model=APIResponse[QueryResponse],
    summary="Ask a business RAG query",
    dependencies=[Depends(require_permission("ai.query.ask", scope_type=ScopeType.ORGANIZATION))],
)
async def query_business_knowledge(
    request_data: QueryRequest,
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> APIResponse[QueryResponse]:
    service = AIChatService(session)
    result = await service.send_message(
        conversation_id=request_data.conversation_id,
        user_id=user_id,
        organization_id=organization_id,
        content=request_data.query,
        use_rag=request_data.use_rag,
    )
    return APIResponse(
        data=QueryResponse(
            answer=result["message"].content,
            sources=result.get("rag_sources"),
            conversation_id=result["conversation_id"],
        ),
        message="Query processed successfully.",
    )
