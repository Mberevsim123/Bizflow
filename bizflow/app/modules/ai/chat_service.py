
from __future__ import annotations

import asyncio
import time
from typing import Any, AsyncGenerator, Dict, List, Optional, Tuple
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.exceptions import ForbiddenError, ResourceNotFoundError, ValidationError
from app.core.logging import get_logger
from app.modules.ai.enums import AIProvider, ConversationStatus, MessageRole
from app.modules.ai.models import Conversation, Message
from app.modules.ai.providers.base import AIProvider as AIProviderInterface, LLMResponse
from app.modules.ai.providers.factory import AIProviderFactory
from app.modules.ai.rag.retriever import AuthAwareRetriever
from app.modules.ai.repository import (
    AIConfigRepository,
    AIUsageRepository,
    ConversationRepository,
    generate_default_title,
)
from app.modules.ai.service import AIService
from app.modules.ai.tools.base import ToolContext
from app.modules.ai.tools.executor import AIToolExecutor, ToolExecutionResult
from app.modules.ai.tools.registry import tool_registry

logger = get_logger(__name__)


class AIChatService:
    """Application service for tenant-safe AI conversations and agent execution."""

    SYSTEM_PROMPT = """You are BizFlow AI, the enterprise assistant embedded in the BizFlow business management platform.

Scope:
- Primary: help with BizFlow operations — CRM, Sales, Inventory, Purchasing, Catalog, Analytics, and Finance — retrieving accurate tenant data and executing domain tools on request.
- Secondary: answer general business, technical, and everyday questions using your own knowledge whenever they fall outside BizFlow's data.

Rules:
1. Always respect multi-tenant isolation and the current user's authorization scope.
2. For destructive or state-changing actions, invoke the appropriate tool and require explicit confirmation before executing.
3. Use retrieved knowledge-base context (RAG) when it's provided and relevant. If a knowledge-base search returns nothing relevant, do not repeat the search — answer from general knowledge instead and briefly note that no matching internal documents were found.
4. Be direct, concise, and professional. Prefer plain, well-structured answers over unnecessary formatting or embellishment."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._conversation_repo = ConversationRepository(session)
        self._config_repo = AIConfigRepository(session)
        self._usage_repo = AIUsageRepository(session)
        self._ai_service = AIService(session)

    # -------------------------------------------------------------------------
    # Access and normalization helpers
    # -------------------------------------------------------------------------

    @staticmethod
    def _ensure_conversation_access(
        conversation: Conversation, user_id: UUID, organization_id: UUID
    ) -> None:
        if conversation.organization_id != organization_id:
            raise ResourceNotFoundError("Conversation", str(conversation.id))
        if conversation.user_id != user_id:
            raise ForbiddenError(
                "You do not have permission to access this conversation."
            )

    @staticmethod
    def _normalize_message_content(content: str) -> str:
        normalized = content.strip()
        if not normalized:
            raise ValidationError("Message content cannot be blank.")
        return normalized

    @staticmethod
    def _clean_conversation_title(title: str, fallback: str = "New Conversation") -> str:
        cleaned = " ".join(str(title or "").strip().strip("\"'`").split())
        if not cleaned:
            return fallback
        cleaned = cleaned.replace("\n", " ").replace("\r", " ")
        return cleaned[:252] + "..." if len(cleaned) > 255 else cleaned


    # -------------------------------------------------------------------------
    # Provider resolution
    # -------------------------------------------------------------------------

    async def _get_provider(
        self,
        organization_id: UUID,
        provider_type: Optional[AIProvider] = None,
        model: Optional[str] = None,
    ) -> AIProviderInterface:
        effective_provider = provider_type or AIProviderFactory.get_default_provider()
        config = await self._config_repo.get_active(
            organization_id, effective_provider
        )

        api_key = (
            config.api_key
            if config and config.api_key
            else (
                settings.ai_api_key.get_secret_value()
                if getattr(settings, "ai_api_key", None)
                else ""
            )
        )
        selected_model = model or (
            config.default_model if config else getattr(settings, "ai_model", "gemini-3.6-flash")
        )

        return AIProviderFactory.create_provider(
            provider_type=effective_provider,
            api_key=api_key,
            model=selected_model,
        )

    # -------------------------------------------------------------------------
    # Conversation title generation
    # -------------------------------------------------------------------------

    async def _generate_title_if_needed(
        self,
        conversation: Conversation,
        user_message_text: str,
    ) -> str:
        """
        Generate and persist the initial conversation title.

        Provider I/O runs outside database savepoints so the session does not
        hold transactional resources while waiting on the external model.
        """
        if getattr(conversation, "title_generated", False) or (
            conversation.title and conversation.title != "New Conversation"
        ):
            return conversation.title

        fallback_title = self._clean_conversation_title(
            generate_default_title(user_message_text)
        )
        title_timeout = getattr(settings, "ai_title_timeout_seconds", 8)
        generated_title = fallback_title

        try:
            provider = await self._get_provider(
                organization_id=conversation.organization_id,
                provider_type=conversation.provider,
                model=conversation.model,
            )
            prompt = (
                "Summarize the user request into a concise 3 to 5 word title. "
                "Do not use quotes or prefixes:\n\n"
                f"User: {user_message_text}"
            )
            response = await asyncio.wait_for(
                provider.generate_response(
                    messages=[{"role": "user", "content": prompt}],
                    temperature=0.3,
                    max_tokens=20,
                ),
                timeout=title_timeout,
            )
            generated_title = self._clean_conversation_title(
                response.content,
                fallback=fallback_title,
            )
        except Exception as exc:
            logger.warning(
                "conversation_title_generation_failed",
                conversation_id=str(conversation.id),
                error=str(exc),
            )

        await self._conversation_repo.update(
            conversation,
            title=generated_title,
            title_generated=True,
        )
        await self._session.flush()

        logger.info(
            "conversation_title_resolved",
            conversation_id=str(conversation.id),
            title=generated_title,
        )
        return generated_title

    # -------------------------------------------------------------------------
    # Conversation lifecycle
    # -------------------------------------------------------------------------

    async def create_conversation(
        self,
        organization_id: UUID,
        user_id: UUID,
        title: Optional[str] = None,
        initial_message: Optional[str] = None,
        provider: Optional[AIProvider] = None,
        model: Optional[str] = None,
        context: Optional[Dict[str, Any]] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Conversation:
        eff_provider = provider or AIProviderFactory.get_default_provider()
        eff_model = model or getattr(settings, "ai_model", "gemini-3.6-flash")

        norm_metadata = {
            ("metadata_" if k == "metadata" else k): v
            for k, v in (metadata or {}).items()
        }
        clean_title = self._clean_conversation_title(title) if title else None

        conversation = await self._conversation_repo.create(
            organization_id=organization_id,
            user_id=user_id,
            title=clean_title,
            initial_message=initial_message,
            provider=eff_provider,
            model=eff_model,
            context=context,
            **norm_metadata,
        )
        await self._conversation_repo.add_message(
            conversation_id=conversation.id,
            role=MessageRole.SYSTEM,
            content=self.SYSTEM_PROMPT,
        )

        logger.info(
            "conversation_created_for_chat",
            conversation_id=str(conversation.id),
            organization_id=str(organization_id),
            user_id=str(user_id),
            title=conversation.title,
            status=str(conversation.status),
            provider=str(conversation.provider),
        )
        return conversation

    async def get_conversation(
        self,
        conversation_id: UUID,
        user_id: UUID,
        organization_id: UUID,
        include_deleted: bool = False,
    ) -> Conversation:
        conversation = await self._conversation_repo.get_by_id_or_raise(
            conversation_id,
            organization_id,
            include_deleted,
        )
        self._ensure_conversation_access(conversation, user_id, organization_id)
        return conversation

    async def get_active_conversations(
        self,
        organization_id: UUID,
        user_id: UUID,
        limit: int = 50,
        offset: int = 0,
    ) -> Tuple[List[Conversation], int]:
        conversations, total = await self._conversation_repo.get_active_conversations(
            organization_id=organization_id,
            user_id=user_id,
            limit=limit,
            offset=offset,
        )

        logger.info(
            "get_active_conversations_result",
            organization_id=str(organization_id),
            user_id=str(user_id),
            limit=limit,
            offset=offset,
            total=total,
            returned=len(conversations),
            ids=[str(c.id) for c in conversations],
            titles=[c.title for c in conversations],
        )
        return conversations, total

    async def get_conversation_messages(
        self,
        conversation_id: UUID,
        user_id: UUID,
        organization_id: UUID,
        limit: int = 50,
        offset: int = 0,
        role: Optional[MessageRole] = None,
    ) -> Tuple[List[Message], int]:
        await self.get_conversation(conversation_id, user_id, organization_id)
        return await self._conversation_repo.get_messages(
            conversation_id=conversation_id,
            limit=limit,
            offset=offset,
            role=role,
            exclude_system=True,
        )

    async def update_conversation(
        self,
        conversation_id: UUID,
        user_id: UUID,
        organization_id: UUID,
        title: Optional[str] = None,
        status: Optional[ConversationStatus] = None,
    ) -> Conversation:
        conv = await self.get_conversation(
            conversation_id,
            user_id,
            organization_id,
            include_deleted=status == ConversationStatus.ACTIVE,
        )

        updates: Dict[str, Any] = {}
        if title is not None:
            normalized_title = title.strip()
            if not normalized_title:
                raise ValidationError("Conversation title cannot be blank.")
            updates["title"] = normalized_title
            updates["title_generated"] = False

        if status is not None and status != conv.status:
            if status == ConversationStatus.ACTIVE:
                if conv.status == ConversationStatus.DELETED:
                    conv.deleted_at = None
                conv.status = ConversationStatus.ACTIVE
                conv.archived_at = None
                await self._session.flush()
            elif status == ConversationStatus.ARCHIVED:
                await self._conversation_repo.archive(conv)
            elif status == ConversationStatus.DELETED:
                await self._conversation_repo.delete(conv)
            else:
                raise ValidationError(f"Unsupported conversation status '{status.value}'.")

        if updates:
            await self._conversation_repo.update(conv, **updates)
        return conv

    async def get_conversations(
        self,
        organization_id: UUID,
        user_id: UUID,
        limit: int = 100,
        offset: int = 0,
        include_archived: bool = False,
        include_deleted: bool = False,
        search: Optional[str] = None,
        sort_by: str = "updated_at",
        sort_desc: bool = True,
    ) -> Tuple[List[Conversation], int]:
        conversations, total = await self._conversation_repo.get_by_organization(
            organization_id=organization_id,
            user_id=user_id,
            limit=limit,
            offset=offset,
            status=None if include_archived else ConversationStatus.ACTIVE,
            search=search,
            include_deleted=include_deleted,
            sort_by=sort_by,
            sort_desc=sort_desc,
        )

        logger.info(
            "get_conversations_result",
            organization_id=str(organization_id),
            user_id=str(user_id),
            limit=limit,
            offset=offset,
            include_archived=include_archived,
            include_deleted=include_deleted,
            status_filter=(None if include_archived else ConversationStatus.ACTIVE.value),
            search=search,
            total=total,
            returned=len(conversations),
            ids=[str(c.id) for c in conversations],
            titles=[c.title for c in conversations],
        )
        return conversations, total

    async def archive_conversation(
        self, conversation_id: UUID, user_id: UUID, organization_id: UUID
    ) -> Conversation:
        conv = await self.get_conversation(conversation_id, user_id, organization_id)
        await self._conversation_repo.archive(conv)
        return conv

    async def restore_conversation(
        self, conversation_id: UUID, user_id: UUID, organization_id: UUID
    ) -> Conversation:
        conv = await self.get_conversation(
            conversation_id, user_id, organization_id, include_deleted=True
        )
        if conv.status == ConversationStatus.DELETED:
            conv.deleted_at = None
        await self._conversation_repo.restore(conv)
        return conv

    async def delete_conversation(
        self,
        conversation_id: UUID,
        user_id: UUID,
        organization_id: UUID,
        hard_delete: bool = False,
    ) -> None:
        conv = await self.get_conversation(
            conversation_id, user_id, organization_id, include_deleted=True
        )
        if hard_delete:
            await self._conversation_repo.hard_delete(conv)
        else:
            await self._conversation_repo.delete(conv)

    # -------------------------------------------------------------------------
    # Non-streaming chat
    # -------------------------------------------------------------------------

    async def send_message(
        self,
        conversation_id: Optional[UUID],
        user_id: UUID,
        organization_id: UUID,
        content: str,
        title: Optional[str] = None,
        provider: Optional[AIProvider] = None,
        model: Optional[str] = None,
        context: Optional[Dict[str, Any]] = None,
        file_ids: Optional[List[UUID]] = None,
        use_rag: bool = True,
    ) -> Dict[str, Any]:
        start_time = time.perf_counter()
        content = self._normalize_message_content(content)

        if conversation_id:
            conv = await self.get_conversation(conversation_id, user_id, organization_id)
            is_new_conversation = False
        else:
            conv = await self.create_conversation(
                organization_id=organization_id,
                user_id=user_id,
                title=title,
                initial_message=None,
                provider=provider,
                model=model,
                context=context,
            )
            conversation_id = conv.id
            is_new_conversation = True

        logger.info(
            "send_message_conversation_resolved",
            conversation_id=str(conversation_id),
            organization_id=str(organization_id),
            user_id=str(user_id),
            is_new_conversation=is_new_conversation,
        )

        if conv.status != ConversationStatus.ACTIVE:
            raise ValidationError("Cannot send messages to an inactive conversation.")

        if file_ids:
            for file_id in dict.fromkeys(file_ids):
                await self._ai_service.attach_file_to_conversation(
                    conversation_id=conversation_id,
                    file_id=file_id,
                    organization_id=organization_id,
                    user_id=user_id,
                )

        await self._conversation_repo.add_message(
            conversation_id=conversation_id,
            role=MessageRole.USER,
            content=content,
        )

        updated_title = await self._generate_title_if_needed(
            conv,
            content,
        )

        sources: List[Dict[str, Any]] = []
        rag_context_text = ""
        if use_rag:
            rag_timeout = getattr(settings, "ai_rag_timeout_seconds", 10)
            try:
                retriever = AuthAwareRetriever(self._session)
                search_matches = await asyncio.wait_for(
                    retriever.retrieve_relevant_context(
                        query=content,
                        organization_id=organization_id,
                        user_id=user_id,
                        conversation_id=conversation_id,
                    ),
                    timeout=rag_timeout,
                )
            except asyncio.TimeoutError:
                logger.warning(
                    f"RAG retrieval timed out after {rag_timeout}s for "
                    f"conversation {conversation_id}; answering from general knowledge instead."
                )
                search_matches = []
            except Exception as exc:
                logger.warning(
                    f"RAG retrieval failed for conversation {conversation_id}: {exc}; "
                    f"answering from general knowledge instead."
                )
                search_matches = []
            if search_matches:
                rag_context_text = (
                    "\n\n--- Document Knowledge Base Context ---\n"
                    + "\n".join(
                        [
                            f"[Source {idx+1}]: {m.content}"
                            for idx, m in enumerate(search_matches)
                        ]
                    )
                )
                sources = [
                    {
                        "chunk_id": str(m.chunk_id),
                        "file_id": str(m.file_id),
                        "score": m.score,
                    }
                    for m in search_matches
                ]

        context_messages, _ = await self._conversation_repo.get_conversation_context(
            conversation_id
        )
        formatted_messages = [
            {"role": message.role.value, "content": message.content}
            for message in context_messages
            if message.role != MessageRole.SYSTEM
        ]

        if rag_context_text:
            formatted_messages.append({"role": "system", "content": rag_context_text})

        tools_schema = tool_registry.get_all_specs()
        ai_provider = await self._get_provider(organization_id, conv.provider, conv.model)

        llm_res: LLMResponse = await ai_provider.generate_response(
            messages=formatted_messages,
            system_prompt=self.SYSTEM_PROMPT,
            tools=tools_schema,
        )

        executed_tool_results: List[Dict[str, Any]] = []
        tool_executor = AIToolExecutor(self._session)
        tool_ctx = ToolContext(
            organization_id=organization_id,
            user_id=user_id,
            conversation_id=conversation_id,
        )

        if llm_res.tool_calls:
            for tc in llm_res.tool_calls:
                t_res: ToolExecutionResult = await tool_executor.execute_tool(
                    ctx=tool_ctx,
                    tool_name=tc.name,
                    arguments=tc.arguments,
                )
                executed_tool_results.append(t_res.model_dump())

        assistant_msg = await self._conversation_repo.add_message(
            conversation_id=conversation_id,
            role=MessageRole.ASSISTANT,
            content=llm_res.content,
            provider=conv.provider,
            model=conv.model,
            token_usage={
                "input_tokens": llm_res.input_tokens,
                "output_tokens": llm_res.output_tokens,
                "total_tokens": llm_res.total_tokens,
            },
            tool_calls=[tc.model_dump() for tc in llm_res.tool_calls]
            if llm_res.tool_calls
            else None,
        )

        duration_ms = int((time.perf_counter() - start_time) * 1000)
        total_tokens = llm_res.input_tokens + llm_res.output_tokens
        usage_rec = await self._usage_repo.create(
            organization_id=organization_id,
            user_id=user_id,
            conversation_id=conversation_id,
            provider=conv.provider,
            model=conv.model,
            input_tokens=llm_res.input_tokens,
            output_tokens=llm_res.output_tokens,
            total_tokens=total_tokens,
            estimated_cost=(llm_res.input_tokens * 0.000001)
            + (llm_res.output_tokens * 0.000002),
            duration_ms=duration_ms,
        )

        await self._session.commit()

        active_conversation = await self.get_conversation(
            conversation_id, user_id, organization_id
        )

        logger.info(
            "send_message_result_prepared",
            conversation_id=str(conversation_id),
            organization_id=str(organization_id),
            user_id=str(user_id),
            title=active_conversation.title,
            status=str(active_conversation.status),
            last_message_at=str(active_conversation.last_message_at),
            message_count=active_conversation.message_count,
        )

        return {
            "conversation_id": conversation_id,
            "conversation": active_conversation,
            "title": updated_title,
            "message": assistant_msg,
            "usage": usage_rec,
            "tool_calls": executed_tool_results if executed_tool_results else None,
            "rag_sources": sources if sources else None,
        }

    # -------------------------------------------------------------------------
    # Streaming chat
    # -------------------------------------------------------------------------

    async def send_message_stream(
        self,
        conversation_id: Optional[UUID],
        user_id: UUID,
        organization_id: UUID,
        content: str,
        title: Optional[str] = None,
        provider: Optional[AIProvider] = None,
        model: Optional[str] = None,
        context: Optional[Dict[str, Any]] = None,
        file_ids: Optional[List[UUID]] = None,
        use_rag: bool = True,
    ) -> AsyncGenerator[Dict[str, Any], None]:
        start_time = time.perf_counter()
        content = self._normalize_message_content(content)

        if conversation_id:
            conv = await self.get_conversation(conversation_id, user_id, organization_id)
            is_new_conversation = False
        else:
            conv = await self.create_conversation(
                organization_id=organization_id,
                user_id=user_id,
                title=title,
                initial_message=None,
                provider=provider,
                model=model,
                context=context,
            )
            conversation_id = conv.id
            is_new_conversation = True

        logger.info(
            "send_message_stream_conversation_resolved",
            conversation_id=str(conversation_id),
            organization_id=str(organization_id),
            user_id=str(user_id),
            is_new_conversation=is_new_conversation,
        )

        if conv.status != ConversationStatus.ACTIVE:
            raise ValidationError("Cannot send messages to an inactive conversation.")

        if file_ids:
            for file_id in dict.fromkeys(file_ids):
                await self._ai_service.attach_file_to_conversation(
                    conversation_id=conversation_id,
                    file_id=file_id,
                    organization_id=organization_id,
                    user_id=user_id,
                )

        await self._conversation_repo.add_message(
            conversation_id=conversation_id,
            role=MessageRole.USER,
            content=content,
        )
        await self._session.commit()

        updated_title = await self._generate_title_if_needed(
            conv,
            content,
        )
        await self._session.commit()

        yield {
            "type": "conversation",
            "conversation_id": conversation_id,
            "title": updated_title,
            "is_new": is_new_conversation,
        }

        try:
            rag_context_text = ""
            sources: List[Dict[str, Any]] = []

            if use_rag:
                # Retrieval failures degrade gracefully to general model knowledge.
                rag_timeout = getattr(settings, "ai_rag_timeout_seconds", 10)
                try:
                    retriever = AuthAwareRetriever(self._session)
                    search_matches = await asyncio.wait_for(
                        retriever.retrieve_relevant_context(
                            query=content,
                            organization_id=organization_id,
                            user_id=user_id,
                            conversation_id=conversation_id,
                        ),
                        timeout=rag_timeout,
                    )
                except asyncio.TimeoutError:
                    logger.warning(
                        f"RAG retrieval timed out after {rag_timeout}s for "
                        f"conversation {conversation_id}; answering from "
                        f"general knowledge instead."
                    )
                    search_matches = []
                except Exception as exc:
                    logger.warning(
                        f"RAG retrieval failed for conversation "
                        f"{conversation_id}: {exc}; answering from general "
                        f"knowledge instead."
                    )
                    search_matches = []

                if search_matches:
                    rag_context_text = (
                        "\n\n--- Document Knowledge Base Context ---\n"
                        + "\n".join(
                            [
                                f"[Source {idx+1}]: {m.content}"
                                for idx, m in enumerate(search_matches)
                            ]
                        )
                    )
                    sources = [
                        {
                            "chunk_id": str(m.chunk_id),
                            "file_id": str(m.file_id),
                            "score": m.score,
                        }
                        for m in search_matches
                    ]

            context_messages, _ = await self._conversation_repo.get_conversation_context(
                conversation_id
            )
            formatted_messages = [
                {"role": message.role.value, "content": message.content}
                for message in context_messages
                if message.role != MessageRole.SYSTEM
            ]

            if rag_context_text:
                formatted_messages.append({"role": "system", "content": rag_context_text})

            tools_schema = tool_registry.get_all_specs()
            ai_provider = await self._get_provider(organization_id, conv.provider, conv.model)

            full_content = ""
            input_tokens = len(content) // 4
            output_tokens = 0
            first_chunk_logged = False

            # Bound each provider chunk wait so stalled streams fail predictably.
            chunk_timeout = getattr(settings, "ai_stream_chunk_timeout_seconds", 30)
            stream_iter = ai_provider.stream_response(
                messages=formatted_messages,
                system_prompt=self.SYSTEM_PROMPT,
                tools=tools_schema,
            ).__aiter__()

            while True:
                try:
                    chunk = await asyncio.wait_for(
                        stream_iter.__anext__(), timeout=chunk_timeout
                    )
                except StopAsyncIteration:
                    break
                except asyncio.TimeoutError:
                    raise TimeoutError(
                        f"AI provider stopped sending data (no chunk received "
                        f"for {chunk_timeout}s)."
                    )

                full_content += chunk
                output_tokens += len(chunk.split()) // 2

                if not first_chunk_logged:
                    logger.info(
                        "send_message_stream_first_chunk",
                        conversation_id=str(conversation_id),
                        organization_id=str(organization_id),
                        user_id=str(user_id),
                        title=updated_title,
                    )
                    first_chunk_logged = True

                yield {
                    "type": "chunk",
                    "content": chunk,
                    "conversation_id": conversation_id,
                    "title": updated_title,
                }

            duration_ms = int((time.perf_counter() - start_time) * 1000)

            assistant_msg = await self._conversation_repo.add_message(
                conversation_id=conversation_id,
                role=MessageRole.ASSISTANT,
                content=full_content,
                provider=conv.provider,
                model=conv.model,
                token_usage={
                    "input_tokens": input_tokens,
                    "output_tokens": output_tokens,
                    "total_tokens": input_tokens + output_tokens,
                },
            )

            await self._usage_repo.create(
                organization_id=organization_id,
                user_id=user_id,
                conversation_id=conversation_id,
                provider=conv.provider,
                model=conv.model,
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                total_tokens=input_tokens + output_tokens,
                estimated_cost=(input_tokens * 0.000001)
                + (output_tokens * 0.000002),
                duration_ms=duration_ms,
            )
            await self._session.commit()

            logger.info(
                "send_message_stream_committed",
                conversation_id=str(conversation_id),
                organization_id=str(organization_id),
                user_id=str(user_id),
                title=updated_title,
                status=str(conv.status),
                last_message_at=str(conv.last_message_at),
                message_count=conv.message_count,
            )

            yield {
                "type": "complete",
                "message_id": assistant_msg.id,
                "conversation_id": conversation_id,
                "title": updated_title,
                "rag_sources": sources if sources else None,
            }

        except Exception as exc:
            duration_ms = int((time.perf_counter() - start_time) * 1000)

            # Preserve the original provider or persistence failure.
            logger.error(
                f"send_message_stream failed for conversation {conversation_id}: "
                f"{type(exc).__name__}: {exc}"
            )

            try:
                await self._session.rollback()
                await self._usage_repo.create(
                    organization_id=organization_id,
                    user_id=user_id,
                    conversation_id=conversation_id,
                    provider=conv.provider,
                    model=conv.model,
                    input_tokens=0,
                    output_tokens=0,
                    total_tokens=0,
                    estimated_cost=0.0,
                    duration_ms=duration_ms,
                    success=False,
                    error=str(exc),
                )
                await self._session.commit()
            except Exception as usage_exc:
                # Usage bookkeeping is best-effort and must not mask the original error.
                logger.error(
                    f"Failed to record failed-usage entry for conversation "
                    f"{conversation_id} (original error was: {exc}): "
                    f"{type(usage_exc).__name__}: {usage_exc}"
                )
                try:
                    await self._session.rollback()
                except Exception:
                    pass

            yield {
                "type": "error",
                "error": str(exc),
                "conversation_id": conversation_id,
            }
