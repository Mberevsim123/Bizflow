"""AI System Infrastructure Service.

Handles document uploading, background parsing pipelines, knowledge base management,
provider configuration settings, usage analytics telemetry, and tool confirmations.
"""

from __future__ import annotations

import hashlib
import io
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.exceptions import ExternalServiceError, ResourceNotFoundError, ValidationError
from app.core.logging import get_logger
from app.infrastructure.storage import get_storage_provider
from app.modules.ai.enums import (
    AIFileScope,
    AIProvider,
    FileProcessingStatus,
    ToolExecutionStatus,
)
from app.modules.ai.ingest.tasks import enqueue_uploaded_document_processing
from app.modules.ai.models import AIConfig, AIFile, AIKnowledgeBase, AIUsage
from app.modules.ai.providers.factory import AIProviderFactory
from app.modules.ai.repository import (
    AIConfigRepository,
    AIFileRepository,
    AIKnowledgeBaseRepository,
    AIToolCallRepository,
    AIUsageRepository,
)
from app.modules.ai.tools.base import ToolContext
from app.modules.ai.tools.executor import AIToolExecutor

logger = get_logger(__name__)


class AIService:
    """Application service for BizFlow AI infrastructure and document operations."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._config_repo = AIConfigRepository(session)
        self._usage_repo = AIUsageRepository(session)
        self._tool_call_repo = AIToolCallRepository(session)
        self._file_repo = AIFileRepository(session)
        self._kb_repo = AIKnowledgeBaseRepository(session)

    # -------------------------------------------------------------------------
    # Domain helpers
    # -------------------------------------------------------------------------

    @staticmethod
    def _ensure_belongs_to_organization(resource_organization_id: UUID, organization_id: UUID) -> None:
        if resource_organization_id != organization_id:
            raise ResourceNotFoundError("Resource", str(resource_organization_id))

    @staticmethod
    def _normalize_metadata_kwargs(kwargs: Dict[str, Any]) -> Dict[str, Any]:
        return {("metadata_" if k == "metadata" else k): v for k, v in kwargs.items()}

    @staticmethod
    def _normalize_filename(filename: str) -> str:
        cleaned = Path(filename or "uploaded_file").name.strip()
        if not cleaned or cleaned in {".", ".."}:
            raise ValidationError("Uploaded file must have a valid filename.")
        return cleaned[:255]

    @staticmethod
    def _extension_for(filename: str) -> str:
        ext = Path(filename).suffix.lower().lstrip(".")
        return ext or "bin"

    @staticmethod
    def _is_reusable_duplicate(
        existing: AIFile,
        *,
        user_id: UUID,
        scope: AIFileScope,
        knowledge_base_id: Optional[UUID],
    ) -> bool:
        """Return whether an existing file is safe to reuse for this upload."""
        if existing.scope != scope:
            return False

        if existing.knowledge_base_id != knowledge_base_id:
            return False

        if scope in {AIFileScope.USER, AIFileScope.CONVERSATION}:
            return existing.user_id == user_id

        return True

    async def _validate_file_upload(
        self,
        *,
        organization_id: UUID,
        original_filename: str,
        file_bytes: bytes,
        scope: AIFileScope,
        knowledge_base_id: Optional[UUID],
    ) -> tuple[str, str]:
        """Validate filename, size, extension, scope and knowledge-base usage."""
        filename = self._normalize_filename(original_filename)

        if not file_bytes:
            raise ValidationError("Uploaded file is empty.")

        max_size = getattr(settings, "ai_max_file_size_bytes", 52_428_800)
        if len(file_bytes) > max_size:
            raise ValidationError(
                f"Uploaded file exceeds the {max_size} byte AI file limit."
            )

        ext = self._extension_for(filename)
        allowed = {
            str(item).lower().lstrip(".")
            for item in getattr(settings, "ai_allowed_extensions", [])
        }

        if allowed and ext not in allowed:
            raise ValidationError(
                f"File extension '.{ext}' is not supported for AI ingestion."
            )

        if scope in {AIFileScope.USER, AIFileScope.CONVERSATION} and knowledge_base_id is not None:
            raise ValidationError(
                "Only organization-scoped files can be assigned to a knowledge base."
            )

        if knowledge_base_id is not None:
            await self._kb_repo.get_by_id_or_raise(
                knowledge_base_id,
                organization_id,
            )

        return filename, ext

    # -------------------------------------------------------------------------
    # Document intelligence and file management
    # -------------------------------------------------------------------------

    async def register_file_upload(
        self,
        organization_id: UUID,
        user_id: UUID,
        original_filename: str,
        mime_type: str,
        file_bytes: bytes,
        scope: AIFileScope = AIFileScope.ORGANIZATION,
        knowledge_base_id: Optional[UUID] = None,
    ) -> AIFile:
        """
        Persist an AI file, reuse safe duplicates, and enqueue ingestion.

        File scope determines ownership semantics. Organization files may be
        associated with a knowledge base, while user and conversation files
        remain private to the uploader.
        """
        original_filename, ext = await self._validate_file_upload(
            organization_id=organization_id,
            original_filename=original_filename,
            file_bytes=file_bytes,
            scope=scope,
            knowledge_base_id=knowledge_base_id,
        )

        checksum = hashlib.sha256(file_bytes).hexdigest()

        existing_files = await self._file_repo.list_by_checksum(
            organization_id,
            checksum,
        )
        for existing in existing_files:
            if self._is_reusable_duplicate(
                existing,
                user_id=user_id,
                scope=scope,
                knowledge_base_id=knowledge_base_id,
            ):
                return existing

        storage_key = f"tenants/{organization_id}/files/{checksum}.{ext}"
        storage_service = get_storage_provider()

        await storage_service.upload(
            key=storage_key,
            data=io.BytesIO(file_bytes),
            content_type=mime_type,
        )

        try:
            file_record = await self._file_repo.create(
                organization_id=organization_id,
                user_id=user_id,
                knowledge_base_id=knowledge_base_id,
                scope=scope,
                original_filename=original_filename,
                stored_filename=f"{checksum}.{ext}",
                mime_type=mime_type,
                file_extension=ext,
                file_size_bytes=len(file_bytes),
                storage_provider=getattr(settings, "storage_provider", "local"),
                storage_key=storage_key,
                checksum=checksum,
                processing_status=FileProcessingStatus.UPLOADED,
            )
            await self._session.commit()
        except Exception:
            await self._session.rollback()

            # Avoid leaving an orphaned binary if persistence fails.
            try:
                await storage_service.delete(storage_key)
            except Exception as cleanup_error:
                logger.warning(
                    "ai_file_storage_cleanup_failed",
                    storage_key=storage_key,
                    error=str(cleanup_error),
                )
            raise

        try:
            enqueue_uploaded_document_processing(
                file_record.id,
                organization_id=organization_id,
                user_id=user_id,
            )
        except ExternalServiceError as exc:
            file_record.processing_status = FileProcessingStatus.FAILED
            file_record.processing_error = exc.message
            await self._session.commit()
            raise

        return file_record

    async def get_file(
        self,
        file_id: UUID,
        user_id: UUID,
        organization_id: UUID,
    ) -> AIFile:
        """Retrieve a file while enforcing tenant and private-scope ownership."""
        ai_file = await self._file_repo.get_by_id_or_raise(
            file_id,
            organization_id,
        )

        if (
            ai_file.scope in {AIFileScope.USER, AIFileScope.CONVERSATION}
            and ai_file.user_id != user_id
        ):
            # Treat inaccessible private files as absent to avoid information leaks.
            raise ResourceNotFoundError("AIFile", str(file_id))

        return ai_file

    async def list_files(
        self,
        organization_id: UUID,
        user_id: UUID,
        scope: Optional[AIFileScope] = None,
        status: Optional[FileProcessingStatus] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> Tuple[List[AIFile], int]:
        """List tenant files while preserving private-scope ownership."""
        owner_id = (
            user_id
            if scope in {AIFileScope.USER, AIFileScope.CONVERSATION}
            else None
        )

        return await self._file_repo.list_files(
            organization_id=organization_id,
            scope=scope,
            user_id=owner_id,
            status=status,
            limit=limit,
            offset=offset,
        )

    async def attach_file_to_conversation(
        self,
        conversation_id: UUID,
        file_id: UUID,
        organization_id: UUID,
        user_id: UUID,
    ) -> None:
        """Attach a conversation-scoped file after tenant and ownership checks."""
        await self._file_repo.attach_authorized_to_conversation(
            conversation_id=conversation_id,
            file_id=file_id,
            organization_id=organization_id,
            user_id=user_id,
        )

    async def list_conversation_files(
        self,
        conversation_id: UUID,
        organization_id: UUID,
        user_id: UUID,
    ) -> List[AIFile]:
        """Return files attached to a conversation owned by the current user."""
        return await self._file_repo.list_conversation_files(
            conversation_id=conversation_id,
            organization_id=organization_id,
            user_id=user_id,
        )

    async def delete_file(
        self,
        file_id: UUID,
        user_id: UUID,
        organization_id: UUID,
    ) -> None:
        """Delete file storage and metadata within the current security scope."""
        ai_file = await self.get_file(
            file_id=file_id,
            user_id=user_id,
            organization_id=organization_id,
        )

        storage_service = get_storage_provider()

        try:
            await storage_service.delete(ai_file.storage_key)
        except Exception as exc:
            logger.warning(
                "ai_file_storage_delete_failed",
                file_id=str(ai_file.id),
                storage_key=ai_file.storage_key,
                error=str(exc),
            )

        await self._file_repo.delete(ai_file)
        await self._session.commit()

    # -------------------------------------------------------------------------
    # Organization knowledge bases
    # -------------------------------------------------------------------------

    async def create_knowledge_base(
        self,
        organization_id: UUID,
        name: str,
        description: Optional[str] = None,
    ) -> AIKnowledgeBase:
        """Creates a knowledge base entity for document categorization."""
        kb = await self._kb_repo.create(
            organization_id=organization_id,
            name=name.strip(),
            description=description,
        )
        await self._session.commit()
        return kb

    async def list_knowledge_bases(self, organization_id: UUID) -> List[AIKnowledgeBase]:
        """Lists active knowledge bases for an organization."""
        return await self._kb_repo.list_by_organization(organization_id)

    # -------------------------------------------------------------------------
    # Human-in-the-loop tool confirmations
    # -------------------------------------------------------------------------

    async def confirm_tool_execution(
        self,
        tool_call_id: UUID,
        user_id: UUID,
        organization_id: UUID,
        confirm: bool = True,
    ) -> Dict[str, Any]:
        """Approves or rejects a pending tool execution."""
        tool_call = await self._tool_call_repo.get_by_id(tool_call_id, organization_id)
        if tool_call is None:
            raise ResourceNotFoundError("AIToolCall", str(tool_call_id))

        if tool_call.status != ToolExecutionStatus.CONFIRMATION_REQUIRED:
            raise ValidationError(f"Tool call {tool_call_id} is not pending confirmation.")

        if not confirm:
            tool_call.status = ToolExecutionStatus.CANCELLED
            tool_call.error = "Tool execution declined by user."
            await self._session.commit()
            return {"status": ToolExecutionStatus.CANCELLED.value, "tool_call_id": str(tool_call_id)}

        executor = AIToolExecutor(self._session)
        tool_ctx = ToolContext(
            organization_id=organization_id,
            user_id=user_id,
            conversation_id=tool_call.conversation_id,
        )
        res = await executor.execute_tool(
            ctx=tool_ctx,
            tool_name=tool_call.tool_name,
            arguments=tool_call.arguments,
            message_id=tool_call.message_id,
            user_confirmed=True,
            existing_tool_call=tool_call,
        )
        await self._session.commit()
        return res.model_dump()

    # -------------------------------------------------------------------------
    # AI configuration operations
    # -------------------------------------------------------------------------

    async def create_config(
        self,
        organization_id: UUID,
        provider: AIProvider,
        api_key: str,
        **kwargs: Any,
    ) -> AIConfig:
        """Configures provider credentials for an organization."""
        existing = await self._config_repo.get_active(organization_id, provider)
        if existing is not None:
            raise ValidationError(f"Active config for provider {provider.value} already exists.")

        normalized = self._normalize_metadata_kwargs(kwargs)
        config = await self._config_repo.create(
            organization_id=organization_id,
            provider=provider,
            api_key=api_key,
            **normalized,
        )
        await self._session.commit()
        return config

    async def get_configs(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
    ) -> Tuple[List[AIConfig], int]:
        """Lists tenant AI provider configurations."""
        return await self._config_repo.get_by_organization(
            organization_id=organization_id,
            limit=limit,
            offset=offset,
        )

    async def update_config(
        self,
        config_id: UUID,
        organization_id: UUID,
        **kwargs: Any,
    ) -> AIConfig:
        """Updates provider configuration parameters."""
        config = await self._config_repo.get_by_id_or_raise(config_id, organization_id)
        normalized = self._normalize_metadata_kwargs(kwargs)
        updated_config = await self._config_repo.update(config, **normalized)
        await self._session.commit()
        return updated_config

    async def delete_config(self, config_id: UUID, organization_id: UUID) -> None:
        """Deletes an organization AI provider config."""
        config = await self._config_repo.get_by_id_or_raise(config_id, organization_id)
        await self._config_repo.delete(config)
        await self._session.commit()

    # -------------------------------------------------------------------------
    # Analytics and usage operations
    # -------------------------------------------------------------------------

    async def get_usage(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        user_filter: Optional[UUID] = None,
        provider: Optional[AIProvider] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
    ) -> Tuple[List[AIUsage], int]:
        """Retrieves raw AI token usage logs."""
        return await self._usage_repo.get_by_organization(
            organization_id=organization_id,
            limit=limit,
            offset=offset,
            user_id=user_filter,
            provider=provider,
            start_date=start_date,
            end_date=end_date,
        )

    async def get_usage_summary(
        self,
        organization_id: UUID,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
    ) -> Dict[str, Any]:
        """Retrieves token and cost aggregate metrics."""
        return await self._usage_repo.get_summary(
            organization_id=organization_id,
            start_date=start_date,
            end_date=end_date,
        )

    # -------------------------------------------------------------------------
    # Provider telemetry and health checks
    # -------------------------------------------------------------------------

    async def health_check(self, organization_id: UUID) -> Dict[str, Any]:
        """Performs a provider round-trip health ping."""
        try:
            config = await self._config_repo.get_active(organization_id, AIProvider.GEMINI)
            api_key = config.api_key if config and config.api_key else (
                settings.ai_api_key.get_secret_value() if getattr(settings, "ai_api_key", None) else ""
            )

            provider = AIProviderFactory.create_provider(
                provider_type=AIProvider.GEMINI,
                api_key=api_key,
                model=getattr(settings, "ai_model", "gemini-3.6-flash"),
            )
            is_healthy = await provider.health_check()
            return {
                "status": "healthy" if is_healthy else "unhealthy",
                "provider": provider.__class__.__name__,
            }
        except Exception as exc:
            return {
                "status": "error",
                "error": str(exc),
            }
