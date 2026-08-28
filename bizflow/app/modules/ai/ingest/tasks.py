"""Asynchronous Background Celery Tasks for Document Ingestion."""
from uuid import UUID
from celery import shared_task
import asyncio

from app.core.database import async_session_factory
from app.modules.ai.ingest.pipeline import DocumentIngestionPipeline
from app.core.logging import get_logger

logger = get_logger(__name__)


@shared_task(name="ai.process_uploaded_document", bind=True, max_retries=3, default_retry_delay=10)
def process_uploaded_document_task(self, file_id_str: str) -> None:
    """Celery task wrapper running the async ingestion pipeline inside an event loop."""
    async def _runner():
        async with async_session_factory() as db:
            pipeline = DocumentIngestionPipeline(db)
            await pipeline.process_file(UUID(file_id_str))

    try:
        asyncio.run(_runner())
    except Exception as exc:
        logger.error(f"Task process_uploaded_document_task failed for file_id {file_id_str}: {exc}")
        raise self.retry(exc=exc)