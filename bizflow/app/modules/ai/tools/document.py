
from __future__ import annotations

from typing import Any, Dict
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.ai.enums import ToolCategory, ToolRiskLevel
from app.modules.ai.rag.retriever import AuthAwareRetriever
from app.modules.ai.repository import (
    AIFileChunkRepository,
    AIFileRepository,
)
from app.modules.ai.tools.base import BaseBizFlowTool, ToolContext
from app.modules.ai.tools.registry import tool_registry


class KnowledgeBaseSearchTool(BaseBizFlowTool):
    """Perform semantic search over authorized tenant knowledge bases."""

    name = "search_knowledge_base"

    description = (
        "Search the organization's authorized internal knowledge base using "
        "semantic similarity. Use this tool for company documents, uploaded "
        "files, internal policies, procedures, reports, and other private "
        "organizational information. Do not use it for current public web "
        "information."
    )

    category = ToolCategory.DOCUMENT
    risk_level = ToolRiskLevel.LOW
    requires_confirmation = False
    required_permission = "ai.rag.read"

    # ------------------------------------------------------------------
    # Operational limits
    # ------------------------------------------------------------------

    MIN_QUERY_LENGTH = 2
    MAX_QUERY_LENGTH = 1000

    DEFAULT_TOP_K = 5
    MAX_TOP_K = 10

    # ------------------------------------------------------------------
    # Tool schema
    # ------------------------------------------------------------------

    def get_parameters_schema(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": (
                        "A natural-language semantic query describing the "
                        "internal information to retrieve."
                    ),
                },
                "top_k": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": self.MAX_TOP_K,
                    "default": self.DEFAULT_TOP_K,
                    "description": (
                        "Maximum number of relevant document chunks to "
                        f"retrieve. Server limit: {self.MAX_TOP_K}."
                    ),
                },
            },
            "required": ["query"],
            "additionalProperties": False,
        }

    # ------------------------------------------------------------------
    # Execution
    # ------------------------------------------------------------------

    async def execute(
        self,
        db: AsyncSession,
        ctx: ToolContext,
        arguments: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Execute an authorized semantic knowledge-base search."""

        query = self._normalize_query(
            arguments.get("query")
        )

        if not query:
            return {
                "success": False,
                "query": "",
                "results": [],
                "total": 0,
                "error": "Search query cannot be empty.",
            }

        if len(query) < self.MIN_QUERY_LENGTH:
            return {
                "success": False,
                "query": query,
                "results": [],
                "total": 0,
                "error": "Search query is too short.",
            }

        if len(query) > self.MAX_QUERY_LENGTH:
            return {
                "success": False,
                "query": query,
                "results": [],
                "total": 0,
                "error": (
                    "Search query exceeds the maximum allowed length "
                    f"of {self.MAX_QUERY_LENGTH} characters."
                ),
            }

        top_k = self._normalize_top_k(
            arguments.get("top_k")
        )

        retriever = AuthAwareRetriever(db)

        search_matches = await retriever.retrieve_relevant_context(
            query=query,
            organization_id=ctx.organization_id,
            user_id=ctx.user_id,
            conversation_id=ctx.conversation_id,
            top_k=top_k,
        )

        results = []

        for match in search_matches:
            results.append(
                {
                    "chunk_id": str(match.chunk_id),
                    "file_id": str(match.file_id),
                    "content": match.content,
                    "score": self._normalize_score(
                        match.score
                    ),
                }
            )

        return {
            "success": True,
            "query": query,
            "total": len(results),
            "results": results,
            "message": (
                "Relevant internal knowledge retrieved."
                if results
                else "No relevant internal knowledge was found."
            ),
        }

    # ------------------------------------------------------------------
    # Validation helpers
    # ------------------------------------------------------------------

    @classmethod
    def _normalize_query(cls, value: Any) -> str:
        """Normalize semantic search input."""

        if not isinstance(value, str):
            return ""

        return " ".join(
            value.strip().split()
        )

    @classmethod
    def _normalize_top_k(cls, value: Any) -> int:
        """Apply strict server-side retrieval limits."""

        try:
            value = int(value)
        except (TypeError, ValueError):
            return cls.DEFAULT_TOP_K

        return max(
            1,
            min(value, cls.MAX_TOP_K),
        )

    @staticmethod
    def _normalize_score(value: Any) -> Any:
        """Normalize retrieval score without treating it as probability."""

        if value is None:
            return None

        try:
            return round(float(value), 4)
        except (TypeError, ValueError):
            return None


class InspectFileChunksTool(BaseBizFlowTool):
    """Inspect indexed chunks belonging to an authorized tenant file."""

    name = "inspect_file_chunks"

    description = (
        "Inspect indexed text chunks belonging to a specific authorized "
        "document file. Use this when additional context from a known "
        "internal document is required. The file must belong to the current "
        "organization."
    )

    category = ToolCategory.DOCUMENT
    risk_level = ToolRiskLevel.LOW
    requires_confirmation = False
    required_permission = "ai.file.read"

    # ------------------------------------------------------------------
    # Operational limits
    # ------------------------------------------------------------------

    MAX_CHUNKS = 50
    MAX_CONTENT_LENGTH_PER_CHUNK = 6000
    MAX_TOTAL_CONTENT_LENGTH = 50000

    # ------------------------------------------------------------------
    # Tool schema
    # ------------------------------------------------------------------

    def get_parameters_schema(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "file_id": {
                    "type": "string",
                    "description": (
                        "UUID of the authorized document file to inspect."
                    ),
                },
                "max_chunks": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": self.MAX_CHUNKS,
                    "default": 20,
                    "description": (
                        "Maximum number of chunks to return. "
                        f"Server limit: {self.MAX_CHUNKS}."
                    ),
                },
            },
            "required": ["file_id"],
            "additionalProperties": False,
        }

    # ------------------------------------------------------------------
    # Execution
    # ------------------------------------------------------------------

    async def execute(
        self,
        db: AsyncSession,
        ctx: ToolContext,
        arguments: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Return controlled chunks from an authorized document."""

        file_id_raw = arguments.get("file_id", "")

        if not isinstance(file_id_raw, str):
            return {
                "success": False,
                "error": "file_id must be a UUID string.",
            }

        try:
            file_id = UUID(file_id_raw)
        except (ValueError, TypeError):
            return {
                "success": False,
                "error": "Invalid file_id format.",
            }

        max_chunks = self._normalize_max_chunks(
            arguments.get("max_chunks")
        )

        file_repo = AIFileRepository(db)

        # Critical tenant boundary:
        # The file must belong to the current organization.
        file_record = await file_repo.get_by_id(
            file_id,
            ctx.organization_id,
        )

        if not file_record:
            # Do not disclose whether the file exists in another tenant.
            return {
                "success": False,
                "error": "File not found or not accessible.",
            }

        chunk_repo = AIFileChunkRepository(db)

        chunks = await chunk_repo.get_by_file_id(
            file_id,
            organization_id=ctx.organization_id,
            limit=max_chunks,
        )

        output_chunks = []

        total_content_length = 0

        for chunk in chunks:
            content = str(
                getattr(chunk, "content", "") or ""
            )

            # Bound individual chunk size.
            content = content[
                :self.MAX_CONTENT_LENGTH_PER_CHUNK
            ]

            # Bound aggregate response size.
            remaining = (
                self.MAX_TOTAL_CONTENT_LENGTH
                - total_content_length
            )

            if remaining <= 0:
                break

            content = content[:remaining]

            total_content_length += len(content)

            output_chunks.append(
                {
                    "chunk_id": str(chunk.id),
                    "chunk_index": chunk.chunk_index,
                    "content": content,
                    "token_count": chunk.token_count,
                }
            )

        return {
            "success": True,
            "file_id": str(file_id),
            "filename": file_record.original_filename,
            "total_chunks": len(output_chunks),
            "chunks": output_chunks,
            "truncated": (
                len(chunks) >= max_chunks
                or total_content_length >= self.MAX_TOTAL_CONTENT_LENGTH
            ),
        }

    @classmethod
    def _normalize_max_chunks(cls, value: Any) -> int:
        """Apply strict server-side chunk inspection limits."""
        try:
            value = int(value)
        except (TypeError, ValueError):
            return 20
        return max(1, min(value, cls.MAX_CHUNKS))


# ----------------------------------------------------------------------
# Registry integration
# ----------------------------------------------------------------------

def register_document_tools() -> None:
    """Register document intelligence tools with the global registry."""

    tool_registry.register(
        KnowledgeBaseSearchTool()
    )

    tool_registry.register(
        InspectFileChunksTool()
    )
