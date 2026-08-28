"""Text Chunking Engine for Vector Indexing."""
from typing import List, Dict, Any
from pydantic import BaseModel

from app.core.config import settings


class TextChunk(BaseModel):
    chunk_index: int
    content: str
    token_count: int
    page_number: int | None = None


class DocumentChunker:
    """Splits raw text strings into overlapping chunks suitable for semantic vector retrieval."""

    def __init__(
        self,
        chunk_size: int = settings.ai_chunk_size,
        chunk_overlap: int = settings.ai_chunk_overlap
    ):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def estimate_tokens(self, text: str) -> int:
        """Approximates token count (4 characters ~ 1 token)."""
        return max(1, len(text) // 4)

    def split_text(self, text: str) -> List[TextChunk]:
        """Performs recursive character splitting with overlap."""
        if not text or not text.strip():
            return []

        chunks: List[TextChunk] = []
        start = 0
        text_len = len(text)
        chunk_idx = 0

        while start < text_len:
            end = start + self.chunk_size

            # Avoid breaking mid-word if possible
            if end < text_len:
                break_point = text.rfind(" ", start, end)
                if break_point != -1 and break_point > start:
                    end = break_point

            chunk_text = text[start:end].strip()
            if chunk_text:
                chunks.append(
                    TextChunk(
                        chunk_index=chunk_idx,
                        content=chunk_text,
                        token_count=self.estimate_tokens(chunk_text),
                    )
                )
                chunk_idx += 1

            start += self.chunk_size - self.chunk_overlap
            if start >= text_len or self.chunk_size <= self.chunk_overlap:
                break

        return chunks