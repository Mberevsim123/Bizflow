"""Vector Database Interface and PostgreSQL/pgvector Implementation.

Provides tenant-isolated vector indexing and similarity search.
"""
from abc import ABC, abstractmethod
from typing import Any, List, Optional
from uuid import UUID

from pydantic import BaseModel
from sqlalchemy import Float, String, cast, func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.logging import get_logger
from app.modules.ai.exceptions import VectorStoreException
from app.modules.ai.models import AIFile, AIFileChunk

logger = get_logger(__name__)

# Check pgvector driver presence
try:
    from pgvector.sqlalchemy import Vector
    HAS_PGVECTOR = True
except ImportError:
    HAS_PGVECTOR = False


class VectorSearchResult(BaseModel):
    """Container for vector similarity search matches."""

    chunk_id: UUID
    file_id: UUID
    organization_id: UUID
    content: str
    score: float
    page_number: Optional[int] = None
    metadata: Optional[dict[str, Any]] = None


class BaseVectorStore(ABC):
    """Abstract interface for vector database implementations."""

    @abstractmethod
    async def save_chunk_embeddings(
        self,
        db: AsyncSession,
        chunk_embeddings: List[dict[str, Any]],
    ) -> None:
        """Store chunk records alongside their vector embeddings."""
        pass

    @abstractmethod
    async def similarity_search(
        self,
        db: AsyncSession,
        organization_id: UUID,
        query_vector: List[float],
        allowed_file_ids: Optional[List[UUID]] = None,
        top_k: int = 5,
        min_score: float = 0.65,
    ) -> List[VectorSearchResult]:
        """Perform tenant-isolated semantic search."""
        pass


class PgVectorStore(BaseVectorStore):
    """PostgreSQL pgvector implementation enforcing strict multi-tenant boundaries."""

    async def save_chunk_embeddings(
        self,
        db: AsyncSession,
        chunk_embeddings: List[dict[str, Any]],
    ) -> None:
        """Update existing AIFileChunk records with generated embedding vectors."""
        if not chunk_embeddings:
            return

        try:
            for item in chunk_embeddings:
                chunk_id = item["chunk_id"]
                embedding = item["embedding"]

                stmt = (
                    select(AIFileChunk)
                    .where(AIFileChunk.id == chunk_id)
                )
                res = await db.execute(stmt)
                chunk = res.scalar_one_or_none()

                if chunk:
                    chunk.embedding = embedding

            await db.flush()
        except Exception as exc:
            logger.error(f"Failed to persist embeddings to PgVectorStore: {exc}")
            raise VectorStoreException(f"Vector storage error: {str(exc)}") from exc

    async def similarity_search(
        self,
        db: AsyncSession,
        organization_id: UUID,
        query_vector: List[float],
        allowed_file_ids: Optional[List[UUID]] = None,
        top_k: int = settings.ai_top_k_retrieval,
        min_score: float = settings.ai_min_similarity_score,
    ) -> List[VectorSearchResult]:
        """Performs cosine similarity search using pgvector.
        
        CRITICAL SECURITY STEP:
        Filters strictly by organization_id AND authorized file_ids BEFORE vector distance computation.
        """
        if not HAS_PGVECTOR:
            raise VectorStoreException("pgvector extension is not installed or enabled in SQLAlchemy environment.")

        try:
            # 1. Base Query with Tenant Enforcement
            stmt = select(
                AIFileChunk,
                (1 - AIFileChunk.embedding.cosine_distance(query_vector)).label("similarity")
            ).join(AIFile, AIFileChunk.file_id == AIFile.id)

            # 2. Strict Tenant Filter
            stmt = stmt.where(AIFileChunk.organization_id == organization_id)

            # 3. Explicit File-Level Authorization Scope Filter
            if allowed_file_ids is not None:
                if not allowed_file_ids:
                    # Empty list means user has no access to any files
                    return []
                stmt = stmt.where(AIFileChunk.file_id.in_(allowed_file_ids))

            # 4. Filter by Minimum Distance/Similarity Threshold and Order
            stmt = stmt.where(
                (1 - AIFileChunk.embedding.cosine_distance(query_vector)) >= min_score
            ).order_by(
                text("similarity DESC")
            ).limit(top_k)

            res = await db.execute(stmt)
            rows = res.all()

            results: List[VectorSearchResult] = []
            for chunk_record, similarity in rows:
                results.append(
                    VectorSearchResult(
                        chunk_id=chunk_record.id,
                        file_id=chunk_record.file_id,
                        organization_id=chunk_record.organization_id,
                        content=chunk_record.content,
                        score=float(similarity),
                        page_number=chunk_record.page_number,
                        metadata=chunk_record.metadata_,
                    )
                )

            return results

        except Exception as exc:
            logger.error(f"PgVector similarity search failed for tenant {organization_id}: {exc}")
            raise VectorStoreException(f"Vector retrieval execution failed: {str(exc)}") from exc