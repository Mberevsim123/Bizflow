"""Asynchronous Background Celery Tasks for Document Ingestion."""
import asyncio
from uuid import UUID

from app.core.database import async_session_factory
from app.core.logging import get_logger
from app.infrastructure.messaging import QueueJob, QueuePublishResult, celery_app, publish_job
from app.modules.ai.ingest.pipeline import DocumentIngestionPipeline

logger = get_logger(__name__)

PROCESS_UPLOADED_DOCUMENT_TASK = "ai.process_uploaded_document"
AI_INGESTION_QUEUE = "ai.ingestion"


def enqueue_uploaded_document_processing(
    file_id: UUID,
    *,
    organization_id: UUID,
    user_id: UUID,
) -> QueuePublishResult:
    """Publish a tenant-scoped AI document ingestion job."""
    return publish_job(
        QueueJob(
            task_name=PROCESS_UPLOADED_DOCUMENT_TASK,
            args=(str(file_id),),
            queue=AI_INGESTION_QUEUE,
            routing_key=AI_INGESTION_QUEUE,
            idempotency_key=f"ai-ingest:{file_id}",
            headers={
                "organization_id": str(organization_id),
                "user_id": str(user_id),
            },
        )
    )


@celery_app.task(
    name=PROCESS_UPLOADED_DOCUMENT_TASK,
    bind=True,
    max_retries=3,
    default_retry_delay=10,
)
def process_uploaded_document_task(self, file_id_str: str) -> None:
    """Celery task wrapper running the async ingestion pipeline inside an event loop."""
    try:
        file_id = UUID(file_id_str)
    except (TypeError, ValueError) as exc:
        logger.error("Invalid AI document task file_id", file_id=file_id_str)
        raise ValueError(f"Invalid AI document task file_id: {file_id_str}") from exc

    async def _runner() -> None:
        async with async_session_factory() as db:
            pipeline = DocumentIngestionPipeline(db)
            await pipeline.process_file(file_id)

    try:
        asyncio.run(_runner())
    except Exception as exc:
        logger.error(
            "Task process_uploaded_document_task failed",
            file_id=file_id_str,
            error_type=type(exc).__name__,
            error=str(exc),
        )
        raise self.retry(exc=exc)
