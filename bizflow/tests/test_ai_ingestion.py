from __future__ import annotations

from types import SimpleNamespace
from uuid import uuid4

import pytest

import app.modules.identity.models  # noqa: F401
import app.modules.organization.models  # noqa: F401
from app.modules.ai import service as ai_service_module
from app.modules.ai.enums import AIFileScope, FileProcessingStatus
from app.modules.ai.ingest import pipeline as pipeline_module
from app.modules.ai.ingest.pipeline import DocumentIngestionPipeline
from app.modules.ai.service import AIService


class FakeScalarResult:
    def __init__(self, record):
        self.record = record

    def scalar_one_or_none(self):
        return self.record


class FakeSession:
    def __init__(self, file_record) -> None:
        self.file_record = file_record
        self.added = []
        self.commits = 0
        self.rollbacks = 0
        self.flushes = 0

    async def execute(self, stmt):
        return FakeScalarResult(self.file_record)

    def add(self, record) -> None:
        self.added.append(record)

    async def flush(self) -> None:
        self.flushes += 1

    async def commit(self) -> None:
        self.commits += 1

    async def rollback(self) -> None:
        self.rollbacks += 1


class FakeStorage:
    def __init__(self) -> None:
        self.downloaded = []

    async def download(self, key: str) -> bytes:
        self.downloaded.append(key)
        return b"enterprise ai knowledge base"


class FakeExtractor:
    def extract(self, file_bytes: bytes, filename: str) -> str:
        assert file_bytes == b"enterprise ai knowledge base"
        assert filename == "handbook.txt"
        return "Enterprise AI knowledge base content."


class FakeUploadStorage:
    def __init__(self) -> None:
        self.uploaded = []

    async def upload(self, key: str, data, content_type: str | None = None) -> str:
        self.uploaded.append((key, data.read(), content_type))
        return key


class FakeUploadFileRepository:
    def __init__(self, file_record) -> None:
        self.file_record = file_record
        self.created_kwargs = None

    async def list_by_checksum(self, organization_id, checksum):
        return []

    async def create(self, **kwargs):
        self.created_kwargs = kwargs
        for key, value in kwargs.items():
            setattr(self.file_record, key, value)
        return self.file_record


@pytest.mark.asyncio
async def test_ingestion_pipeline_uses_configured_storage_and_marks_ready(monkeypatch) -> None:
    file_record = SimpleNamespace(
        id=uuid4(),
        organization_id=uuid4(),
        storage_key="tenants/org/files/handbook.txt",
        file_extension="txt",
        original_filename="handbook.txt",
        processing_status=FileProcessingStatus.UPLOADED,
        processing_error=None,
    )
    storage = FakeStorage()
    session = FakeSession(file_record)

    monkeypatch.setattr(pipeline_module, "get_storage_provider", lambda: storage)
    monkeypatch.setattr(
        pipeline_module.DocumentExtractorFactory,
        "get_extractor",
        lambda ext: FakeExtractor(),
    )

    processed = await DocumentIngestionPipeline(session).process_file(
        file_record.id,
        organization_id=file_record.organization_id,
    )

    assert processed is file_record
    assert file_record.processing_status == FileProcessingStatus.READY
    assert file_record.processing_error is None
    assert storage.downloaded == ["tenants/org/files/handbook.txt"]
    assert len(session.added) == 1
    assert session.commits == 1
    assert session.rollbacks == 0


@pytest.mark.asyncio
async def test_ai_file_upload_enqueues_ingestion_job_after_persistence(monkeypatch) -> None:
    organization_id = uuid4()
    user_id = uuid4()
    file_id = uuid4()
    file_record = SimpleNamespace(id=file_id)
    session = FakeSession(file_record)
    storage = FakeUploadStorage()
    enqueued = []

    def fake_enqueue(file_id_arg, *, organization_id, user_id):
        enqueued.append((file_id_arg, organization_id, user_id))
        return SimpleNamespace(task_id=f"ai-ingest:{file_id_arg}")

    monkeypatch.setattr(ai_service_module, "get_storage_provider", lambda: storage)
    monkeypatch.setattr(ai_service_module, "enqueue_uploaded_document_processing", fake_enqueue)
    monkeypatch.setattr(ai_service_module.settings, "ai_allowed_extensions", ["txt"])
    monkeypatch.setattr(ai_service_module.settings, "ai_max_file_size_bytes", 100)

    service = AIService(session)
    service._file_repo = FakeUploadFileRepository(file_record)

    uploaded = await service.register_file_upload(
        organization_id=organization_id,
        user_id=user_id,
        original_filename="handbook.txt",
        mime_type="text/plain",
        file_bytes=b"queue me",
        scope=AIFileScope.ORGANIZATION,
    )

    assert uploaded is file_record
    assert session.commits == 1
    assert file_record.processing_status == FileProcessingStatus.UPLOADED
    assert storage.uploaded[0][1] == b"queue me"
    assert enqueued == [(file_id, organization_id, user_id)]
