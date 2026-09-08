"""Authorization-Aware Document Context Retriever.

Guarantees that RAG semantic retrieval strictly respects user permissions,
organization isolation, and conversation file scopes.
"""
from typing import List, Optional
from uuid import UUID

from sqlalchemy import and_, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.logging import get_logger
from app.modules.ai.enums import AIFileScope, ConversationStatus, FileProcessingStatus
from app.modules.ai.models import AIFile, Conversation, ConversationFile
from app.modules.ai.rag.embeddings import EmbeddingService
from app.modules.ai.rag.vector_store import PgVectorStore, VectorSearchResult

logger = get_logger(__name__)


class AuthAwareRetriever:
    """Orchestrates security filtering and vector search for user queries."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.vector_store = PgVectorStore()
        self.embedding_service = EmbeddingService()

    @staticmethod
    def _normalize_query(query: str) -> str:
        normalized = " ".join(str(query or "").strip().split())
        return normalized

    @staticmethod
    def _normalize_top_k(value: int) -> int:
        try:
            value = int(value)
        except (TypeError, ValueError):
            value = settings.ai_top_k_retrieval
        return max(1, min(value, 20))

    async def _resolve_authorized_file_ids(
        self,
        organization_id: UUID,
        user_id: UUID,
        conversation_id: Optional[UUID] = None,
    ) -> List[UUID]:
        """Resolves all file IDs accessible to the current actor in the given organization.
        
        Security Hierarchy:
        1. Organization-scoped files (`scope == ORGANIZATION`)
        2. User-owned files (`scope == USER` AND `user_id == actor.id`)
        3. Conversation-attached files linked via `ConversationFile` table
        """
        stmt = (
            select(AIFile.id)
            .where(AIFile.organization_id == organization_id)
            .where(AIFile.processing_status == FileProcessingStatus.READY)
        )

        conditions = [
            AIFile.scope == AIFileScope.ORGANIZATION,
            (AIFile.scope == AIFileScope.USER) & (AIFile.user_id == user_id),
        ]

        # Include files attached to the current active conversation
        if conversation_id:
            conv_file_subquery = (
                select(ConversationFile.file_id)
                .join(Conversation, ConversationFile.conversation_id == Conversation.id)
                .where(ConversationFile.conversation_id == conversation_id)
                .where(
                    Conversation.organization_id == organization_id,
                    Conversation.user_id == user_id,
                    Conversation.status == ConversationStatus.ACTIVE,
                )
            )
            conditions.append(
                and_(
                    AIFile.scope == AIFileScope.CONVERSATION,
                    AIFile.id.in_(conv_file_subquery),
                )
            )

        stmt = stmt.where(or_(*conditions))
        res = await self.db.execute(stmt)
        allowed_ids = list(res.scalars().all())
        return allowed_ids

    async def retrieve_relevant_context(
        self,
        query: str,
        organization_id: UUID,
        user_id: UUID,
        conversation_id: Optional[UUID] = None,
        top_k: int = settings.ai_top_k_retrieval,
    ) -> List[VectorSearchResult]:
        """Retrieves authorized document chunks relevant to the input prompt."""
        query = self._normalize_query(query)
        if not query:
            return []
        top_k = self._normalize_top_k(top_k)

        # Step 1: Pre-retrieval Security Authorization
        allowed_file_ids = await self._resolve_authorized_file_ids(
            organization_id=organization_id,
            user_id=user_id,
            conversation_id=conversation_id,
        )

        if not allowed_file_ids:
            logger.info(f"No accessible processed files found for user {user_id} in org {organization_id}.")
            return []

        # Step 2: Generate Vector Embedding for Query
        query_vector = await self.embedding_service.generate_embedding(query)

        # Step 3: Perform Isolated Vector Similarity Search
        results = await self.vector_store.similarity_search(
            db=self.db,
            organization_id=organization_id,
            query_vector=query_vector,
            allowed_file_ids=allowed_file_ids,
            top_k=top_k,
            min_score=settings.ai_min_similarity_score,
        )

        return results
