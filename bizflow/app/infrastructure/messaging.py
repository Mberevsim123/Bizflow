"""Application queueing infrastructure.

Provides a small provider-neutral publishing contract for services that need
worker execution. RabbitMQ is supported through Celery in production; Redis can
be used by Celery where configured; Kafka is reserved for a future adapter.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Mapping, Sequence

from celery import Celery

from app.core.config import settings
from app.core.exceptions import ExternalServiceError, ValidationError
from app.core.logging import get_logger

logger = get_logger(__name__)


class QueueBackend(str, Enum):
    """Supported queue backend choices."""

    RABBITMQ = "rabbitmq"
    REDIS = "redis"
    KAFKA = "kafka"
    DISABLED = "disabled"


@dataclass(frozen=True, slots=True)
class QueueJob:
    """Provider-neutral job publish request."""

    task_name: str
    args: Sequence[Any] = field(default_factory=tuple)
    kwargs: Mapping[str, Any] = field(default_factory=dict)
    queue: str = "default"
    routing_key: str | None = None
    idempotency_key: str | None = None
    headers: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        task_name = self.task_name.strip()
        queue = self.queue.strip()
        if not task_name:
            raise ValidationError("Queue task name cannot be blank.")
        if not queue:
            raise ValidationError("Queue name cannot be blank.")
        object.__setattr__(self, "task_name", task_name)
        object.__setattr__(self, "queue", queue)


@dataclass(frozen=True, slots=True)
class QueuePublishResult:
    """Normalized result returned after a job is accepted for execution."""

    task_id: str
    task_name: str
    queue: str
    backend: QueueBackend
    eager: bool = False


def _effective_backend() -> QueueBackend:
    try:
        return QueueBackend(str(settings.queue_backend).lower())
    except ValueError as exc:
        raise ValidationError(f"Unsupported queue backend '{settings.queue_backend}'.") from exc


def _effective_broker_url() -> str | None:
    return settings.effective_queue_broker_url


def _effective_result_backend() -> str | None:
    return settings.effective_queue_result_backend


def _should_run_eagerly() -> bool:
    return settings.queue_tasks_run_eagerly


def _celery_broker_url() -> str:
    broker_url = _effective_broker_url()
    if broker_url:
        return broker_url
    if _should_run_eagerly() or _effective_backend() == QueueBackend.DISABLED:
        return "memory://"
    return "pyamqp://guest@localhost//"


celery_app = Celery(
    "bizflow",
    broker=_celery_broker_url(),
    backend=_effective_result_backend(),
    include=[
        "app.modules.ai.ingest.tasks",
    ],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=3600,
    task_soft_time_limit=3000,
    worker_prefetch_multiplier=1,
    worker_max_tasks_per_child=1000,
    result_expires=86400,
    task_always_eager=_should_run_eagerly(),
    task_eager_propagates=True,
)

celery_app.conf.task_routes = {
    "ai.process_uploaded_document": {"queue": "ai.ingestion", "routing_key": "ai.ingestion"},
}

celery_app.conf.beat_schedule = {}


class QueuePublisher:
    """Publishes jobs to the configured worker backend."""

    def publish(self, job: QueueJob) -> QueuePublishResult:
        backend = _effective_backend()
        if backend == QueueBackend.KAFKA:
            raise ExternalServiceError(
                "Kafka queue backend is not enabled yet.",
                details={"backend": backend.value, "task_name": job.task_name},
            )

        if backend == QueueBackend.DISABLED and not _should_run_eagerly():
            raise ExternalServiceError(
                "Queue backend is disabled.",
                details={"task_name": job.task_name, "queue": job.queue},
            )

        if settings.is_production and not _effective_broker_url():
            raise ExternalServiceError(
                "A queue broker URL is required in production.",
                details={"backend": backend.value, "task_name": job.task_name},
            )

        task = celery_app.tasks.get(job.task_name)
        options = {
            "queue": job.queue,
            "routing_key": job.routing_key or job.queue,
            "headers": dict(job.headers),
        }
        if job.idempotency_key:
            options["task_id"] = job.idempotency_key

        try:
            if task is not None:
                async_result = task.apply_async(
                    args=list(job.args),
                    kwargs=dict(job.kwargs),
                    **options,
                )
            else:
                async_result = celery_app.send_task(
                    job.task_name,
                    args=list(job.args),
                    kwargs=dict(job.kwargs),
                    **options,
                )
        except Exception as exc:
            logger.error(
                "queue_publish_failed",
                task_name=job.task_name,
                queue=job.queue,
                backend=backend.value,
                error=str(exc),
            )
            raise ExternalServiceError(
                "Failed to publish background job.",
                details={"task_name": job.task_name, "queue": job.queue},
            ) from exc

        logger.info(
            "queue_job_published",
            task_id=async_result.id,
            task_name=job.task_name,
            queue=job.queue,
            backend=backend.value,
            eager=bool(celery_app.conf.task_always_eager),
        )
        return QueuePublishResult(
            task_id=str(async_result.id),
            task_name=job.task_name,
            queue=job.queue,
            backend=backend,
            eager=bool(celery_app.conf.task_always_eager),
        )


_publisher: QueuePublisher | None = None


def get_queue_publisher() -> QueuePublisher:
    """Return the process-local queue publisher."""
    global _publisher
    if _publisher is None:
        _publisher = QueuePublisher()
    return _publisher


def publish_job(job: QueueJob) -> QueuePublishResult:
    """Publish a queue job through the configured backend."""
    return get_queue_publisher().publish(job)
