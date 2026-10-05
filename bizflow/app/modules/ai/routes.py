"""HTTP routes for BizFlow AI infrastructure and administration.

Provides tenant-scoped endpoints for managed AI files, chat attachments,
knowledge bases, operational tools, provider configuration, usage analytics,
and provider health.
"""
from __future__ import annotations

from datetime import datetime
from typing import Annotated, List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.pagination import PaginationParams
from app.common.responses import APIResponse
from app.core.dependencies import (
    get_current_organization_id,
    get_current_user_id,
    get_db,
    require_permission,
)
from app.core.exceptions import ValidationError
from app.core.logging import get_logger
from app.modules.access.models import ScopeType
from app.modules.ai.enums import AIApprovalStatus, AIFileScope, AIProvider, FileProcessingStatus
from app.modules.ai.exceptions import FileProcessingException
from app.modules.ai.schemas import (
    AIApprovalDecisionRequest,
    AIApprovalResponse,
    AIConfigCreateRequest,
    AIConfigResponse,
    AIConfigUpdateRequest,
    AIControlPolicyResponse,
    AIControlPolicyUpdateRequest,
    AIFileResponse,
    AIUsageResponse,
    AIUsageSummaryResponse,
    KnowledgeBaseCreateRequest,
    KnowledgeBaseResponse,
    ToolConfirmationRequest,
    ToolSpecResponse,
)
from app.modules.ai.service import AIService
from app.modules.ai.tools.registry import tool_registry

logger = get_logger(__name__)

router = APIRouter(prefix="/ai", tags=["AI System Operations"])


# -----------------------------------------------------------------------------
# Managed files and chat attachments
# -----------------------------------------------------------------------------

@router.post(
    "/files/upload",
    status_code=status.HTTP_201_CREATED,
    response_model=APIResponse[AIFileResponse],
    summary="Upload document for ingestion & RAG processing",
    dependencies=[
        Depends(
            require_permission(
                "ai.file.create",
                scope_type=ScopeType.ORGANIZATION,
            )
        )
    ],
)
async def upload_file(
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    file: UploadFile = File(...),
    scope: AIFileScope = Form(AIFileScope.ORGANIZATION),
    knowledge_base_id: Optional[UUID] = Form(None),
    session: Annotated[AsyncSession, Depends(get_db)] = None,
) -> APIResponse[AIFileResponse]:
    if scope == AIFileScope.CONVERSATION:
        raise ValidationError(
            "Conversation attachments must be uploaded through "
            "the chat attachment endpoint."
        )

    file_bytes = await file.read()
    if not file_bytes:
        raise ValidationError("Uploaded file is empty.")

    service = AIService(session)
    file_record = await service.register_file_upload(
        organization_id=organization_id,
        user_id=user_id,
        original_filename=file.filename or "uploaded_file",
        mime_type=file.content_type or "application/octet-stream",
        file_bytes=file_bytes,
        scope=scope,
        knowledge_base_id=knowledge_base_id,
    )
    return APIResponse(
        data=AIFileResponse.model_validate(file_record),
        message="Document uploaded and queued for processing.",
    )


@router.post(
    "/chat/attachments",
    status_code=status.HTTP_201_CREATED,
    response_model=APIResponse[AIFileResponse],
    summary="Upload an attachment for AI conversation context",
    dependencies=[
        Depends(
            require_permission(
                "ai.conversation.create",
                scope_type=ScopeType.ORGANIZATION,
            )
        )
    ],
)
async def upload_chat_attachment(
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    file: UploadFile = File(...),
    session: Annotated[AsyncSession, Depends(get_db)] = None,
) -> APIResponse[AIFileResponse]:
    """
    Upload a user-owned conversation attachment.

    The scope is fixed server-side so clients cannot promote chat attachments
    into organization-managed files or knowledge-base documents.
    """
    file_bytes = await file.read()
    if not file_bytes:
        raise ValidationError("Uploaded file is empty.")

    service = AIService(session)
    file_record = await service.register_file_upload(
        organization_id=organization_id,
        user_id=user_id,
        original_filename=file.filename or "uploaded_file",
        mime_type=file.content_type or "application/octet-stream",
        file_bytes=file_bytes,
        scope=AIFileScope.CONVERSATION,
        knowledge_base_id=None,
        enqueue_processing=False,
    )
    try:
        file_record = await service.process_file_for_rag(
            file_id=file_record.id,
            organization_id=organization_id,
        )
    except FileProcessingException as exc:
        raise ValidationError(str(exc)) from exc

    return APIResponse(
        data=AIFileResponse.model_validate(file_record),
        message="Chat attachment uploaded and processed for conversation context.",
    )


@router.get(
    "/files",
    response_model=APIResponse[dict],
    summary="List tenant AI files",
    dependencies=[
        Depends(
            require_permission(
                "ai.file.read",
                scope_type=ScopeType.ORGANIZATION,
            )
        )
    ],
)
async def list_files(
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    pagination: Annotated[PaginationParams, Depends()],
    scope: Optional[AIFileScope] = Query(None),
    status_filter: Optional[FileProcessingStatus] = Query(None, alias="status"),
    session: Annotated[AsyncSession, Depends(get_db)] = None,
) -> APIResponse[dict]:
    if scope == AIFileScope.CONVERSATION:
        raise ValidationError(
            "Conversation attachments are not part of managed AI file listings."
        )

    service = AIService(session)
    files, total = await service.list_files(
        organization_id=organization_id,
        user_id=user_id,
        scope=scope,
        status=status_filter,
        limit=pagination.limit,
        offset=pagination.offset,
    )
    items = [AIFileResponse.model_validate(f) for f in files]
    return APIResponse(
        data={
            "items": items,
            "total": total,
            "page": pagination.page,
            "page_size": pagination.page_size,
            "pages": (
                (total + pagination.page_size - 1) // pagination.page_size
                if total > 0
                else 1
            ),
        },
        message="AI files retrieved.",
    )


@router.delete(
    "/files/{file_id}",
    status_code=status.HTTP_200_OK,
    summary="Delete an AI file",
    dependencies=[
        Depends(
            require_permission(
                "ai.file.delete",
                scope_type=ScopeType.ORGANIZATION,
            )
        )
    ],
)
async def delete_file(
    file_id: UUID,
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> None:
    service = AIService(session)
    await service.delete_file(
        file_id=file_id,
        user_id=user_id,
        organization_id=organization_id,
    )


# -----------------------------------------------------------------------------
# Knowledge bases
# -----------------------------------------------------------------------------

@router.post(
    "/knowledge-bases",
    status_code=status.HTTP_201_CREATED,
    response_model=APIResponse[KnowledgeBaseResponse],
    summary="Create an organization knowledge base",
    dependencies=[
        Depends(
            require_permission(
                "ai.knowledge_base.create",
                scope_type=ScopeType.ORGANIZATION,
            )
        )
    ],
)
async def create_knowledge_base(
    request_data: KnowledgeBaseCreateRequest,
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> APIResponse[KnowledgeBaseResponse]:
    service = AIService(session)
    kb = await service.create_knowledge_base(
        organization_id=organization_id,
        name=request_data.name,
        description=request_data.description,
    )
    return APIResponse(
        data=KnowledgeBaseResponse.model_validate(kb),
        message="Knowledge base container created.",
    )


@router.get(
    "/knowledge-bases",
    response_model=APIResponse[List[KnowledgeBaseResponse]],
    summary="List organization knowledge bases",
    dependencies=[
        Depends(
            require_permission(
                "ai.knowledge_base.read",
                scope_type=ScopeType.ORGANIZATION,
            )
        )
    ],
)
async def list_knowledge_bases(
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> APIResponse[List[KnowledgeBaseResponse]]:
    service = AIService(session)
    kbs = await service.list_knowledge_bases(organization_id)
    items = [KnowledgeBaseResponse.model_validate(kb) for kb in kbs]
    return APIResponse(data=items, message="Knowledge bases retrieved.")


# -----------------------------------------------------------------------------
# Operational tools and confirmations
# -----------------------------------------------------------------------------

@router.get(
    "/tools",
    response_model=APIResponse[List[ToolSpecResponse]],
    summary="List registered AI operational tools",
    dependencies=[
        Depends(
            require_permission(
                "ai.tools.read",
                scope_type=ScopeType.ORGANIZATION,
            )
        )
    ],
)
async def list_tools(
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
) -> APIResponse[List[ToolSpecResponse]]:
    tools = tool_registry.list_tools()
    items = [
        ToolSpecResponse(
            name=t.name,
            description=t.description,
            category=t.category,
            risk_level=t.risk_level,
            requires_confirmation=t.requires_confirmation,
            parameters=t.get_parameters_schema(),
        )
        for t in tools
    ]
    return APIResponse(data=items, message="Registered tools retrieved.")


@router.post(
    "/tools/confirm",
    response_model=APIResponse[dict],
    summary="Confirm or reject pending tool execution",
    dependencies=[
        Depends(
            require_permission(
                "ai.tools.execute",
                scope_type=ScopeType.ORGANIZATION,
            )
        )
    ],
)
async def confirm_tool_execution(
    request_data: ToolConfirmationRequest,
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> APIResponse[dict]:
    service = AIService(session)
    result = await service.confirm_tool_execution(
        tool_call_id=request_data.tool_call_id,
        user_id=user_id,
        organization_id=organization_id,
        confirm=request_data.confirm,
    )
    return APIResponse(data=result, message="Tool execution request processed.")


@router.get(
    "/approvals",
    response_model=APIResponse[dict],
    summary="List pending and historical AI approval requests",
    dependencies=[
        Depends(
            require_permission(
                "ai.approval.read",
                scope_type=ScopeType.ORGANIZATION,
            )
        )
    ],
)
async def list_approvals(
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    pagination: Annotated[PaginationParams, Depends()],
    status_filter: Optional[AIApprovalStatus] = Query(None, alias="status"),
    session: Annotated[AsyncSession, Depends(get_db)] = None,
) -> APIResponse[dict]:
    service = AIService(session)
    approvals, total = await service.get_approvals(
        organization_id=organization_id,
        status=status_filter,
        limit=pagination.limit,
        offset=pagination.offset,
    )
    items = [AIApprovalResponse.model_validate(approval) for approval in approvals]
    return APIResponse(
        data={
            "items": items,
            "total": total,
            "page": pagination.page,
            "page_size": pagination.page_size,
            "pages": (
                (total + pagination.page_size - 1) // pagination.page_size
                if total > 0
                else 1
            ),
        },
        message="AI approval requests retrieved.",
    )


@router.get(
    "/approvals/{approval_id}",
    response_model=APIResponse[AIApprovalResponse],
    summary="Get an AI approval request",
    dependencies=[
        Depends(
            require_permission(
                "ai.approval.read",
                scope_type=ScopeType.ORGANIZATION,
            )
        )
    ],
)
async def get_approval(
    approval_id: UUID,
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> APIResponse[AIApprovalResponse]:
    service = AIService(session)
    approval = await service.get_approval(
        approval_id=approval_id,
        organization_id=organization_id,
    )
    return APIResponse(
        data=AIApprovalResponse.model_validate(approval),
        message="AI approval request retrieved.",
    )


@router.post(
    "/approvals/{approval_id}/decision",
    response_model=APIResponse[dict],
    summary="Approve or reject an AI approval request",
    dependencies=[
        Depends(
            require_permission(
                "ai.approval.manage",
                scope_type=ScopeType.ORGANIZATION,
            )
        )
    ],
)
async def decide_approval(
    approval_id: UUID,
    request_data: AIApprovalDecisionRequest,
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> APIResponse[dict]:
    service = AIService(session)
    result = await service.decide_approval(
        approval_id=approval_id,
        user_id=user_id,
        organization_id=organization_id,
        approve=request_data.approve,
        reason=request_data.reason,
    )
    return APIResponse(data=result, message="AI approval decision processed.")


# -----------------------------------------------------------------------------
# AI Control Center
# -----------------------------------------------------------------------------


@router.get(
    "/control-policy",
    response_model=APIResponse[AIControlPolicyResponse],
    summary="Get organization AI Control Center policy",
    dependencies=[
        Depends(
            require_permission(
                "ai.config.read",
                scope_type=ScopeType.ORGANIZATION,
            )
        )
    ],
)
async def get_control_policy(
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> APIResponse[AIControlPolicyResponse]:
    service = AIService(session)
    policy = await service.get_control_policy(organization_id)
    return APIResponse(
        data=AIControlPolicyResponse.model_validate(policy),
        message="AI control policy retrieved.",
    )


@router.patch(
    "/control-policy",
    response_model=APIResponse[AIControlPolicyResponse],
    summary="Update organization AI Control Center policy",
    dependencies=[
        Depends(
            require_permission(
                "ai.config.update",
                scope_type=ScopeType.ORGANIZATION,
            )
        )
    ],
)
async def update_control_policy(
    request_data: AIControlPolicyUpdateRequest,
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> APIResponse[AIControlPolicyResponse]:
    service = AIService(session)
    policy = await service.update_control_policy(
        organization_id=organization_id,
        **request_data.model_dump(exclude_unset=True),
    )
    return APIResponse(
        data=AIControlPolicyResponse.model_validate(policy),
        message="AI control policy updated.",
    )


# -----------------------------------------------------------------------------
# Provider configuration
# -----------------------------------------------------------------------------

@router.post(
    "/configs",
    status_code=status.HTTP_201_CREATED,
    response_model=APIResponse[AIConfigResponse],
    summary="Create AI provider configuration",
    dependencies=[
        Depends(
            require_permission(
                "ai.config.create",
                scope_type=ScopeType.ORGANIZATION,
            )
        )
    ],
)
async def create_config(
    request_data: AIConfigCreateRequest,
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> APIResponse[AIConfigResponse]:
    service = AIService(session)
    config = await service.create_config(
        organization_id=organization_id,
        provider=request_data.provider,
        api_key=request_data.api_key,
        default_model=request_data.default_model,
        max_tokens=request_data.max_tokens,
        temperature=request_data.temperature,
        is_active=request_data.is_active,
    )
    return APIResponse(
        data=AIConfigResponse.model_validate(config),
        message="AI provider configuration created.",
    )


@router.get(
    "/configs",
    response_model=APIResponse[dict],
    summary="List AI provider configurations",
    dependencies=[
        Depends(
            require_permission(
                "ai.config.read",
                scope_type=ScopeType.ORGANIZATION,
            )
        )
    ],
)
async def get_configs(
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    pagination: Annotated[PaginationParams, Depends()],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> APIResponse[dict]:
    service = AIService(session)
    configs, total = await service.get_configs(
        organization_id=organization_id,
        limit=pagination.limit,
        offset=pagination.offset,
    )
    items = [AIConfigResponse.model_validate(c) for c in configs]
    return APIResponse(
        data={
            "items": items,
            "total": total,
            "page": pagination.page,
            "page_size": pagination.page_size,
            "pages": (
                (total + pagination.page_size - 1) // pagination.page_size
                if total > 0
                else 1
            ),
        },
        message="AI configurations retrieved.",
    )


@router.patch(
    "/configs/{config_id}",
    response_model=APIResponse[AIConfigResponse],
    summary="Update AI provider configuration",
    dependencies=[
        Depends(
            require_permission(
                "ai.config.update",
                scope_type=ScopeType.ORGANIZATION,
            )
        )
    ],
)
async def update_config(
    config_id: UUID,
    request_data: AIConfigUpdateRequest,
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> APIResponse[AIConfigResponse]:
    service = AIService(session)
    config = await service.update_config(
        config_id=config_id,
        organization_id=organization_id,
        **request_data.model_dump(exclude_unset=True),
    )
    return APIResponse(
        data=AIConfigResponse.model_validate(config),
        message="AI configuration updated.",
    )


@router.delete(
    "/configs/{config_id}",
    status_code=status.HTTP_200_OK,
    summary="Delete AI provider configuration",
    dependencies=[
        Depends(
            require_permission(
                "ai.config.delete",
                scope_type=ScopeType.ORGANIZATION,
            )
        )
    ],
)
async def delete_config(
    config_id: UUID,
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> None:
    service = AIService(session)
    await service.delete_config(
        config_id=config_id,
        organization_id=organization_id,
    )


# -----------------------------------------------------------------------------
# Usage analytics
# -----------------------------------------------------------------------------

@router.get(
    "/usage",
    response_model=APIResponse[dict],
    summary="Get raw AI usage logs",
    dependencies=[
        Depends(
            require_permission(
                "ai.usage.read",
                scope_type=ScopeType.ORGANIZATION,
            )
        )
    ],
)
async def get_usage(
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    pagination: Annotated[PaginationParams, Depends()],
    user_filter: Optional[UUID] = Query(None, description="Filter by user"),
    provider: Optional[AIProvider] = Query(None, description="Filter by provider"),
    start_date: Optional[datetime] = Query(None),
    end_date: Optional[datetime] = Query(None),
    session: Annotated[AsyncSession, Depends(get_db)] = None,
) -> APIResponse[dict]:
    service = AIService(session)
    usage_records, total = await service.get_usage(
        organization_id=organization_id,
        limit=pagination.limit,
        offset=pagination.offset,
        user_filter=user_filter,
        provider=provider,
        start_date=start_date,
        end_date=end_date,
    )
    items = [AIUsageResponse.model_validate(u) for u in usage_records]
    return APIResponse(
        data={
            "items": items,
            "total": total,
            "page": pagination.page,
            "page_size": pagination.page_size,
            "pages": (
                (total + pagination.page_size - 1) // pagination.page_size
                if total > 0
                else 1
            ),
        },
        message="AI usage records retrieved.",
    )


@router.get(
    "/usage/summary",
    response_model=APIResponse[AIUsageSummaryResponse],
    summary="Get AI usage & cost analytics summary",
    dependencies=[
        Depends(
            require_permission(
                "ai.usage.read",
                scope_type=ScopeType.ORGANIZATION,
            )
        )
    ],
)
async def get_usage_summary(
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    start_date: Optional[datetime] = Query(None),
    end_date: Optional[datetime] = Query(None),
    session: Annotated[AsyncSession, Depends(get_db)] = None,
) -> APIResponse[AIUsageSummaryResponse]:
    service = AIService(session)
    summary = await service.get_usage_summary(
        organization_id=organization_id,
        start_date=start_date,
        end_date=end_date,
    )
    return APIResponse(
        data=AIUsageSummaryResponse(**summary),
        message="Usage summary generated.",
    )


# -----------------------------------------------------------------------------
# Provider health
# -----------------------------------------------------------------------------

@router.get(
    "/health",
    response_model=APIResponse[dict],
    summary="Check AI provider health",
    dependencies=[
        Depends(
            require_permission(
                "ai.health.read",
                scope_type=ScopeType.ORGANIZATION,
            )
        )
    ],
)
async def ai_health(
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> APIResponse[dict]:
    service = AIService(session)
    health = await service.health_check(
        organization_id=organization_id,
    )
    return APIResponse(data=health, message="AI provider health check completed.")
