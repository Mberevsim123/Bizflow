"""Celery messaging and background job configuration.

Provides task queue for async operations.
"""
from celery import Celery

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

# Create Celery app
celery_app = Celery(
    "bizflow",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
    include=[
        # Task modules will be added here as they are implemented
        # "app.modules.identity.tasks",
        # "app.modules.analytics.tasks",
    ],
)

# Celery configuration
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=3600,  # 1 hour hard limit
    task_soft_time_limit=3000,  # 50 minutes soft limit
    worker_prefetch_multiplier=1,
    worker_max_tasks_per_child=1000,
    result_expires=86400,  # 24 hours
    task_always_eager=settings.celery_task_always_eager,
)

# Task routing (will be configured as modules grow)
celery_app.conf.task_routes = {
    # "app.modules.identity.tasks.*": {"queue": "identity"},
    # "app.modules.analytics.tasks.*": {"queue": "analytics"},
    # "app.modules.ai.tasks.*": {"queue": "ai"},
}

# Beat schedule (will be configured as scheduled tasks are needed)
celery_app.conf.beat_schedule = {
    # "cleanup-expired-sessions": {
    #     "task": "app.modules.identity.tasks.cleanup_expired_sessions",
    #     "schedule": 3600.0,  # every hour
    # },
}


@celery_app.task(bind=True, max_retries=3)
def example_task(self, message: str) -> str:
    """Example background task.

    Args:
        message: A message to process.

    Returns:
        Confirmation string.
    """
    logger.info("example_task_running", message=message)
    return f"Processed: {message}"