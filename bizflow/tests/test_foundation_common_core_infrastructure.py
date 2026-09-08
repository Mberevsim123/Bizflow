from __future__ import annotations

from io import BytesIO

import pytest
from pydantic import ValidationError as PydanticValidationError

from app.core.config import Settings
from app.core.exceptions import ExternalServiceError, ValidationError, bizflow_error_to_http
from app.infrastructure import cache
from app.infrastructure import messaging
from app.infrastructure.messaging import QueueJob, QueuePublisher
from app.infrastructure.storage import LocalStorageProvider


def test_validation_error_maps_to_current_fastapi_422_constant() -> None:
    exc = bizflow_error_to_http(ValidationError("Bad input"))

    assert exc.status_code == 422
    assert exc.detail["message"] == "Bad input"


def test_settings_accepts_supported_payment_provider_policy() -> None:
    settings = Settings(
        APP_SECRET_KEY="secret",
        DATABASE_URL="postgresql+asyncpg://user:pass@localhost:5432/bizflow",
        REDIS_URL="redis://localhost:6379/0",
        PAYMENT_PROVIDER="paystack",
    )

    assert settings.payment_provider == "paystack"

    with pytest.raises(PydanticValidationError):
        Settings(
            APP_SECRET_KEY="secret",
            DATABASE_URL="postgresql+asyncpg://user:pass@localhost:5432/bizflow",
            REDIS_URL="redis://localhost:6379/0",
            PAYMENT_PROVIDER="unsupported",
        )


def test_settings_resolve_queue_configuration_with_celery_compatibility() -> None:
    settings = Settings(
        APP_SECRET_KEY="secret",
        DATABASE_URL="postgresql+asyncpg://user:pass@localhost:5432/bizflow",
        REDIS_URL="redis://localhost:6379/0",
        CELERY_BROKER_URL="pyamqp://guest@localhost//",
        CELERY_TASK_ALWAYS_EAGER=True,
    )

    assert settings.queue_backend == "rabbitmq"
    assert settings.effective_queue_broker_url == "pyamqp://guest@localhost//"
    assert settings.queue_tasks_run_eagerly is True


def test_build_cache_key_rejects_blank_parts_and_normalizes_spaces() -> None:
    assert cache.build_cache_key(" tenant ", "sales order", "123") == "tenant:sales_order:123"

    with pytest.raises(ValueError):
        cache.build_cache_key("tenant", " ")


@pytest.mark.asyncio
async def test_cache_set_requires_positive_ttl(monkeypatch) -> None:
    async def fail_get_redis():
        raise AssertionError("Redis should not be called for invalid TTL")

    monkeypatch.setattr(cache, "get_redis", fail_get_redis)

    with pytest.raises(ValueError):
        await cache.cache_set("key", "value", ttl_seconds=0)


@pytest.mark.asyncio
async def test_cache_delete_pattern_uses_scan_iter(monkeypatch) -> None:
    class FakeRedis:
        def __init__(self) -> None:
            self.deleted: list[str] = []

        async def scan_iter(self, match: str, count: int):
            assert match == "tenant:*"
            assert count == 500
            for key in ["tenant:1", "tenant:2"]:
                yield key

        async def delete(self, key: str) -> None:
            self.deleted.append(key)

    fake = FakeRedis()

    async def fake_get_redis():
        return fake

    monkeypatch.setattr(cache, "get_redis", fake_get_redis)

    await cache.cache_delete_pattern("tenant:*")

    assert fake.deleted == ["tenant:1", "tenant:2"]


@pytest.mark.asyncio
async def test_local_storage_prevents_path_escape(tmp_path) -> None:
    provider = LocalStorageProvider(str(tmp_path))

    await provider.upload("tenant/file.txt", BytesIO(b"ok"))

    assert await provider.exists("tenant/file.txt") is True
    assert await provider.download("tenant/file.txt") == b"ok"

    with pytest.raises(ValidationError):
        await provider.upload("../escape.txt", BytesIO(b"bad"))


def test_queue_job_validates_required_fields() -> None:
    with pytest.raises(ValidationError):
        QueueJob(task_name=" ", queue="ai.ingestion")

    with pytest.raises(ValidationError):
        QueueJob(task_name="ai.process_uploaded_document", queue=" ")


def test_queue_publisher_rejects_kafka_until_adapter_exists(monkeypatch) -> None:
    monkeypatch.setattr(messaging.settings, "queue_backend", "kafka")

    with pytest.raises(ExternalServiceError, match="Kafka queue backend"):
        QueuePublisher().publish(QueueJob(task_name="ai.process_uploaded_document"))


def test_queue_publisher_requires_broker_url_in_production(monkeypatch) -> None:
    monkeypatch.setattr(messaging.settings, "app_env", "production")
    monkeypatch.setattr(messaging.settings, "queue_backend", "rabbitmq")
    monkeypatch.setattr(messaging.settings, "queue_broker_url", None)
    monkeypatch.setattr(messaging.settings, "celery_broker_url", None)

    with pytest.raises(ExternalServiceError, match="queue broker URL"):
        QueuePublisher().publish(QueueJob(task_name="ai.process_uploaded_document"))


def test_queue_publisher_executes_registered_task_eagerly(monkeypatch) -> None:
    executed: list[str] = []

    @messaging.celery_app.task(name="tests.infrastructure.echo")
    def echo_task(value: str) -> str:
        executed.append(value)
        return value

    previous_eager = messaging.celery_app.conf.task_always_eager
    previous_propagates = messaging.celery_app.conf.task_eager_propagates
    monkeypatch.setattr(messaging.settings, "app_env", "testing")
    monkeypatch.setattr(messaging.settings, "queue_backend", "rabbitmq")
    messaging.celery_app.conf.task_always_eager = True
    messaging.celery_app.conf.task_eager_propagates = True

    try:
        result = QueuePublisher().publish(
            QueueJob(
                task_name="tests.infrastructure.echo",
                args=("ok",),
                queue="tests",
                idempotency_key="tests.infrastructure.echo.ok",
            )
        )
    finally:
        messaging.celery_app.conf.task_always_eager = previous_eager
        messaging.celery_app.conf.task_eager_propagates = previous_propagates

    assert result.task_id == "tests.infrastructure.echo.ok"
    assert result.eager is True
    assert executed == ["ok"]
