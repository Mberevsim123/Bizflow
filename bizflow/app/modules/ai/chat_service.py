"""AI Chat and Conversation Service.

Manages persistent multi-turn conversations, message generation, automatic title
summarization, real-time token streaming, RAG context injection, and agent tool execution.
"""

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
    AIFileRepository,
    AIUsageRepository,
    ConversationRepository,
)
from app.modules.ai.tools.base import ToolContext
from app.modules.ai.tools.executor import AIToolExecutor, ToolExecutionResult
from app.modules.ai.tools.registry import tool_registry

logger = get_logger(__name__)


class AIChatService:
    """Service dedicated to chat conversation lifecycles and agent reasoning execution."""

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
        self._file_repo = AIFileRepository(session)

    # ===== Access Integrity Rules =====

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

    # ===== Dynamic Provider Resolver =====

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

    # ===== Automated Title Generation =====

    async def _generate_title_if_needed(
        self,
        conversation: Conversation,
        user_message_text: str,
    ) -> str:
        if getattr(conversation, "title_generated", False) or (
            conversation.title and conversation.title != "New Conversation"
        ):
            return conversation.title

        # Bounded — this runs on nearly every first message; an unbounded
        # call here can block the whole send with no exception to catch.
        title_timeout = getattr(settings, "ai_title_timeout_seconds", 8)

        try:
            async with self._session.begin_nested():
                provider = await self._get_provider(
                    organization_id=conversation.organization_id,
                    provider_type=conversation.provider,
                    model=conversation.model,
                )
                prompt = (
                    f"Summarize the user request into a concise 3 to 5 word title. "
                    f"Do not use quotes or prefixes:\n\nUser: {user_message_text}"
                )
                response = await asyncio.wait_for(
                    provider.generate_response(
                        messages=[{"role": "user", "content": prompt}],
                        temperature=0.3,
                        max_tokens=20,
                    ),
                    timeout=title_timeout,
                )
                generated_title = (
                    response.content.strip().strip('"') or "New Conversation"
                )
                await self._conversation_repo.update(
                    conversation,
                    title=generated_title,
                    title_generated=True,
                )
                await self._session.flush()
                return generated_title
        except Exception as exc:
            logger.warning(
                f"Title auto-generation skipped for conversation {conversation.id}: {exc}"
            )
            return conversation.title

    # ===== Conversation Lifecycles =====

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
        conversation = await self._conversation_repo.create(
            organization_id=organization_id,
            user_id=user_id,
            title=title,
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
        await self._session.commit()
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
        return await self._conversation_repo.get_active_conversations(
            organization_id=organization_id,
            user_id=user_id,
            limit=limit,
            offset=offset,
        )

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
        return await self._conversation_repo.get_by_organization(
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

    async def archive_conversation(
        self, conversation_id: UUID, user_id: UUID, organization_id: UUID
    ) -> Conversation:
        conv = await self.get_conversation(conversation_id, user_id, organization_id)
        await self._conversation_repo.archive(conv)
        await self._session.commit()
        return conv

    async def restore_conversation(
        self, conversation_id: UUID, user_id: UUID, organization_id: UUID
    ) -> Conversation:
        conv = await self.get_conversation(
            conversation_id, user_id, organization_id, include_deleted=True
        )
        await self._conversation_repo.restore(conv)
        await self._session.commit()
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
        await self._session.commit()

    # ===== Synchronous Chat Processing Loop =====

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

        if conversation_id:
            conv = await self.get_conversation(conversation_id, user_id, organization_id)
        else:
            conv = await self.create_conversation(
                organization_id=organization_id,
                user_id=user_id,
                title=title,
                initial_message=content,
                provider=provider,
                model=model,
                context=context,
            )
            conversation_id = conv.id

        if not conv.is_active:
            raise ValidationError("Cannot send messages to an inactive conversation.")

        if file_ids:
            for fid in file_ids:
                f_rec = await self._file_repo.get_by_id(fid, organization_id)
                if f_rec:
                    await self._file_repo.attach_to_conversation(conversation_id, fid)

        await self._conversation_repo.add_message(
            conversation_id=conversation_id,
            role=MessageRole.USER,
            content=content,
        )

        updated_title = conv.title
        try:
            updated_title = await self._generate_title_if_needed(conv, content)
        except Exception as err:
            logger.warning(f"Title generation skipped safely: {err}")

        sources: List[Dict[str, Any]] = []
        rag_context_text = ""
        if use_rag:
            retriever = AuthAwareRetriever(self._session)
            search_matches = await retriever.retrieve_relevant_context(
                query=content,
                organization_id=organization_id,
                user_id=user_id,
                conversation_id=conversation_id,
            )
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
            {"role": m.role.value, "content": m.content} for m in context_messages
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

        return {
            "conversation_id": conversation_id,
            "conversation": active_conversation,
            "title": updated_title,
            "message": assistant_msg,
            "usage": usage_rec,
            "tool_calls": executed_tool_results if executed_tool_results else None,
            "rag_sources": sources if sources else None,
        }

    # ===== Real-Time Token Streaming Loop =====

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
        use_rag: bool = True,
    ) -> AsyncGenerator[Dict[str, Any], None]:
        start_time = time.perf_counter()

        if conversation_id:
            conv = await self.get_conversation(conversation_id, user_id, organization_id)
        else:
            conv = await self.create_conversation(
                organization_id=organization_id,
                user_id=user_id,
                title=title,
                initial_message=content,
                provider=provider,
                model=model,
                context=context,
            )
            conversation_id = conv.id

        if not conv.is_active:
            raise ValidationError("Cannot send messages to an inactive conversation.")

        await self._conversation_repo.add_message(
            conversation_id=conversation_id,
            role=MessageRole.USER,
            content=content,
        )
        await self._session.commit()

        updated_title = conv.title
        try:
            updated_title = await self._generate_title_if_needed(conv, content)
            await self._session.commit()
        except Exception as err:
            logger.warning(f"Title generation skipped safely during stream: {err}")

        try:
            rag_context_text = ""
            sources: List[Dict[str, Any]] = []

            if use_rag:
                # Isolated with its own timeout — a hung/broken retriever
                # degrades to "answer from general knowledge" instead of
                # taking the whole response down with it.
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
                {"role": m.role.value, "content": m.content} for m in context_messages
            ]

            if rag_context_text:
                formatted_messages.append({"role": "system", "content": rag_context_text})

            tools_schema = tool_registry.get_all_specs()
            ai_provider = await self._get_provider(organization_id, conv.provider, conv.model)

            full_content = ""
            input_tokens = len(content) // 4
            output_tokens = 0

            # Per-chunk timeout — catches a stream that opens fine but
            # then goes silent mid-response (async for alone never would).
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

            yield {
                "type": "complete",
                "message_id": assistant_msg.id,
                "conversation_id": conversation_id,
                "title": updated_title,
                "rag_sources": sources if sources else None,
            }

        except Exception as exc:
            duration_ms = int((time.perf_counter() - start_time) * 1000)

            # Log the real failure first — if the recovery write below
            # also fails, this line is still in the logs to explain why.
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
                # Recovery bookkeeping is best-effort — its failure must
                # never replace the original error in what gets reported.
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