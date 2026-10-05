"""Document Ingestion Async Pipeline Coordinator."""
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import get_logger
from app.infrastructure.storage import get_storage_provider
from app.modules.ai.enums import FileProcessingStatus
from app.modules.ai.exceptions import FileProcessingException
from app.modules.ai.ingest.chunker import DocumentChunker
from app.modules.ai.ingest.extractors import DocumentExtractorFactory
from app.modules.ai.models import AIFile, AIFileChunk
from app.modules.ai.rag.embeddings import EmbeddingService
from app.modules.ai.rag.vector_store import PgVectorStore

logger = get_logger(__name__)


class DocumentIngestionPipeline:
    """Coordinates file text extraction, chunking, and metadata state management."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.chunker = DocumentChunker()
        self.embedding_service = EmbeddingService()
        self.vector_store = PgVectorStore()

    async def process_file(self, file_id: UUID, organization_id: UUID | None = None) -> AIFile:
        """Executes the extraction and chunking pipeline for an AIFile record."""
        # 1. Fetch File Record
        stmt = select(AIFile).where(AIFile.id == file_id)
        if organization_id:
            stmt = stmt.where(AIFile.organization_id == organization_id)
        res = await self.db.execute(stmt)
        ai_file = res.scalar_one_or_none()

        if not ai_file:
            raise FileProcessingException(f"AIFile with ID {file_id} not found.")

        if ai_file.processing_status == FileProcessingStatus.READY:
            return ai_file

        try:
            # 2. Transition Status to PROCESSING
            ai_file.processing_status = FileProcessingStatus.PROCESSING
            await self.db.flush()

            # 3. Download Binary Object from Abstraction Layer
            storage_service = get_storage_provider()
            file_bytes = await storage_service.download(ai_file.storage_key)

            # 4. Extract Text
            extractor = DocumentExtractorFactory.get_extractor(ai_file.file_extension)
            extracted_text = extractor.extract(file_bytes, ai_file.original_filename)

            if not extracted_text.strip():
                raise FileProcessingException("No readable text content could be extracted from file.")

            # 5. Chunk Extracted Text
            text_chunks = self.chunker.split_text(extracted_text)

            # 6. Save AIFileChunk Records
            chunk_records: list[AIFileChunk] = []
            for chunk_data in text_chunks:
                chunk_record = AIFileChunk(
                    file_id=ai_file.id,
                    organization_id=ai_file.organization_id,
                    chunk_index=chunk_data.chunk_index,
                    content=chunk_data.content,
                    token_count=chunk_data.token_count,
                    page_number=chunk_data.page_number,
                )
                self.db.add(chunk_record)
                chunk_records.append(chunk_record)

            await self.db.flush()

            try:
                embeddings = await self.embedding_service.generate_batch_embeddings(
                    [chunk.content for chunk in chunk_records]
                )
                await self.vector_store.save_chunk_embeddings(
                    self.db,
                    [
                        {
                            "chunk_id": chunk.id,
                            "embedding": embedding,
                        }
                        for chunk, embedding in zip(chunk_records, embeddings)
                    ],
                )
            except Exception as exc:
                logger.warning(
                    "ai_file_embedding_generation_failed",
                    file_id=str(ai_file.id),
                    error=str(exc),
                )

            # 7. Update File Status
            ai_file.processing_status = FileProcessingStatus.READY
            ai_file.processing_error = None
            await self.db.commit()
            return ai_file

        except Exception as exc:
            await self.db.rollback()
            retry_stmt = select(AIFile).where(AIFile.id == file_id)
            if organization_id:
                retry_stmt = retry_stmt.where(AIFile.organization_id == organization_id)
            retry_res = await self.db.execute(retry_stmt)
            failed_file = retry_res.scalar_one_or_none()
            if failed_file:
                failed_file.processing_status = FileProcessingStatus.FAILED
                failed_file.processing_error = str(exc)
            await self.db.commit()
            raise FileProcessingException(f"Failed processing file {file_id}: {str(exc)}") from exc
