"""Reliability module HTTP routes."""
from __future__ import annotations

from datetime import datetime
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.pagination import PaginatedResponse, PaginationParams
from app.common.responses import APIResponse
from app.core.dependencies import (
    get_actor_context,
    get_current_organization_id,
    get_db,
    require_permission,
)
from app.modules.access.models import ScopeType
from app.modules.access.service import ActorContext
from app.modules.reliability.agent import ReliabilityAgentService
from app.modules.reliability.enums import IncidentStatus, ReliabilitySeverity, ReliabilitySignalType
from app.modules.reliability.pr_automation import ReliabilityPRAutomationService
from app.modules.reliability.schemas import (
    ReliabilityAgentRunResponse,
    ReliabilityIncidentDetailResponse,
    ReliabilityIncidentResponse,
    ReliabilityIncidentUpdateRequest,
    ReliabilityIngestResponse,
    ReliabilityPRAutomationRequest,
    ReliabilityPRAutomationRunResponse,
    ReliabilityRunbookDefinitionResponse,
    ReliabilityRunbookExecuteRequest,
    ReliabilityRunbookExecutionResponse,
    ReliabilitySignalIngestRequest,
    ReliabilitySignalResponse,
)
from app.modules.reliability.service import ReliabilityService
from app.modules.reliability.self_healing import ReliabilitySelfHealingService

router = APIRouter(prefix="/reliability", tags=["Reliability"])


def _paginated(items: list[Any], total: int, pagination: PaginationParams) -> dict[str, Any]:
    page = PaginatedResponse.create(items=items, total=total, pagination=pagination)
    return page.model_dump()


async def _ingest(
    *,
    signal_type: ReliabilitySignalType,
    request_data: ReliabilitySignalIngestRequest,
    actor: ActorContext,
    organization_id: UUID,
    session: AsyncSession,
) -> APIResponse[ReliabilityIngestResponse]:
    service = ReliabilityService(session)
    signal, incident, correlated = await service.ingest_signal(
        organization_id=organization_id,
        signal_type=signal_type,
        request=request_data,
        ingested_by_user_id=actor.actor_id,
    )
    return APIResponse(
        data=ReliabilityIngestResponse(
            signal=ReliabilitySignalResponse.model_validate(signal),
            incident=ReliabilityIncidentResponse.model_validate(incident) if incident else None,
            correlated=correlated,
        ),
        message="Reliability signal ingested",
    )


@router.post(
    "/ingest/exceptions",
    status_code=status.HTTP_201_CREATED,
    response_model=APIResponse[ReliabilityIngestResponse],
    summary="Ingest exception telemetry",
    dependencies=[Depends(require_permission("reliability.signal.ingest", scope_type=ScopeType.ORGANIZATION))],
)
async def ingest_exception(
    request_data: ReliabilitySignalIngestRequest,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[ReliabilityIngestResponse]:
    return await _ingest(
        signal_type=ReliabilitySignalType.EXCEPTION,
        request_data=request_data,
        actor=actor,
        organization_id=organization_id,
        session=session,
    )


@router.post(
    "/ingest/logs",
    status_code=status.HTTP_201_CREATED,
    response_model=APIResponse[ReliabilityIngestResponse],
    summary="Ingest log telemetry",
    dependencies=[Depends(require_permission("reliability.signal.ingest", scope_type=ScopeType.ORGANIZATION))],
)
async def ingest_log(
    request_data: ReliabilitySignalIngestRequest,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[ReliabilityIngestResponse]:
    return await _ingest(
        signal_type=ReliabilitySignalType.LOG,
        request_data=request_data,
        actor=actor,
        organization_id=organization_id,
        session=session,
    )


@router.post(
    "/ingest/metrics",
    status_code=status.HTTP_201_CREATED,
    response_model=APIResponse[ReliabilityIngestResponse],
    summary="Ingest metric telemetry",
    dependencies=[Depends(require_permission("reliability.signal.ingest", scope_type=ScopeType.ORGANIZATION))],
)
async def ingest_metric(
    request_data: ReliabilitySignalIngestRequest,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[ReliabilityIngestResponse]:
    return await _ingest(
        signal_type=ReliabilitySignalType.METRIC,
        request_data=request_data,
        actor=actor,
        organization_id=organization_id,
        session=session,
    )


@router.post(
    "/ingest/traces",
    status_code=status.HTTP_201_CREATED,
    response_model=APIResponse[ReliabilityIngestResponse],
    summary="Ingest trace telemetry",
    dependencies=[Depends(require_permission("reliability.signal.ingest", scope_type=ScopeType.ORGANIZATION))],
)
async def ingest_trace(
    request_data: ReliabilitySignalIngestRequest,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[ReliabilityIngestResponse]:
    return await _ingest(
        signal_type=ReliabilitySignalType.TRACE,
        request_data=request_data,
        actor=actor,
        organization_id=organization_id,
        session=session,
    )


@router.post(
    "/ingest/failed-jobs",
    status_code=status.HTTP_201_CREATED,
    response_model=APIResponse[ReliabilityIngestResponse],
    summary="Ingest failed background job telemetry",
    dependencies=[Depends(require_permission("reliability.signal.ingest", scope_type=ScopeType.ORGANIZATION))],
)
async def ingest_failed_job(
    request_data: ReliabilitySignalIngestRequest,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[ReliabilityIngestResponse]:
    return await _ingest(
        signal_type=ReliabilitySignalType.FAILED_JOB,
        request_data=request_data,
        actor=actor,
        organization_id=organization_id,
        session=session,
    )


@router.post(
    "/ingest/health-events",
    status_code=status.HTTP_201_CREATED,
    response_model=APIResponse[ReliabilityIngestResponse],
    summary="Ingest service health telemetry",
    dependencies=[Depends(require_permission("reliability.signal.ingest", scope_type=ScopeType.ORGANIZATION))],
)
async def ingest_health_event(
    request_data: ReliabilitySignalIngestRequest,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[ReliabilityIngestResponse]:
    return await _ingest(
        signal_type=ReliabilitySignalType.HEALTH_EVENT,
        request_data=request_data,
        actor=actor,
        organization_id=organization_id,
        session=session,
    )


@router.get(
    "/signals",
    response_model=APIResponse[dict[str, Any]],
    summary="List reliability signals",
    dependencies=[Depends(require_permission("reliability.signal.read", scope_type=ScopeType.ORGANIZATION))],
)
async def list_signals(
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    pagination: Annotated[PaginationParams, Depends()],
    signal_type: ReliabilitySignalType | None = Query(None),
    severity: ReliabilitySeverity | None = Query(None),
    incident_id: UUID | None = Query(None),
    start_date: datetime | None = Query(None),
    end_date: datetime | None = Query(None),
    search: str | None = Query(None, max_length=255),
    session: AsyncSession = Depends(get_db),
) -> APIResponse[dict[str, Any]]:
    service = ReliabilityService(session)
    signals, total = await service.get_signals(
        organization_id=organization_id,
        limit=pagination.limit,
        offset=pagination.offset,
        signal_type=signal_type,
        severity=severity,
        incident_id=incident_id,
        start_date=start_date,
        end_date=end_date,
        search=search,
    )
    return APIResponse(
        data=_paginated(
            [ReliabilitySignalResponse.model_validate(signal) for signal in signals],
            total,
            pagination,
        ),
        message="Reliability signals retrieved",
    )


@router.get(
    "/incidents",
    response_model=APIResponse[dict[str, Any]],
    summary="List reliability incidents",
    dependencies=[Depends(require_permission("reliability.incident.read", scope_type=ScopeType.ORGANIZATION))],
)
async def list_incidents(
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    pagination: Annotated[PaginationParams, Depends()],
    incident_status: IncidentStatus | None = Query(None, alias="status"),
    severity: ReliabilitySeverity | None = Query(None),
    service_name: str | None = Query(None, max_length=120),
    environment: str | None = Query(None, max_length=80),
    search: str | None = Query(None, max_length=255),
    session: AsyncSession = Depends(get_db),
) -> APIResponse[dict[str, Any]]:
    service = ReliabilityService(session)
    incidents, total = await service.get_incidents(
        organization_id=organization_id,
        limit=pagination.limit,
        offset=pagination.offset,
        status=incident_status,
        severity=severity,
        service_name=service_name,
        environment=environment,
        search=search,
    )
    return APIResponse(
        data=_paginated(
            [ReliabilityIncidentResponse.model_validate(incident) for incident in incidents],
            total,
            pagination,
        ),
        message="Reliability incidents retrieved",
    )


@router.get(
    "/incidents/{incident_id}",
    response_model=APIResponse[ReliabilityIncidentDetailResponse],
    summary="Get reliability incident details",
    dependencies=[Depends(require_permission("reliability.incident.read", scope_type=ScopeType.ORGANIZATION))],
)
async def get_incident(
    incident_id: UUID,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[ReliabilityIncidentDetailResponse]:
    service = ReliabilityService(session)
    incident = await service.get_incident(incident_id, organization_id)
    return APIResponse(
        data=ReliabilityIncidentDetailResponse.model_validate(incident),
        message="Reliability incident retrieved",
    )


@router.patch(
    "/incidents/{incident_id}",
    response_model=APIResponse[ReliabilityIncidentResponse],
    summary="Update reliability incident lifecycle status",
    dependencies=[Depends(require_permission("reliability.incident.manage", scope_type=ScopeType.ORGANIZATION))],
)
async def update_incident(
    incident_id: UUID,
    request_data: ReliabilityIncidentUpdateRequest,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[ReliabilityIncidentResponse]:
    service = ReliabilityService(session)
    incident = await service.update_incident_status(
        incident_id=incident_id,
        organization_id=organization_id,
        actor_id=actor.actor_id,
        status=request_data.status,
        resolution_note=request_data.resolution_note,
    )
    return APIResponse(
        data=ReliabilityIncidentResponse.model_validate(incident),
        message="Reliability incident updated",
    )


@router.post(
    "/incidents/{incident_id}/agent-runs",
    status_code=status.HTTP_201_CREATED,
    response_model=APIResponse[ReliabilityAgentRunResponse],
    summary="Run Reliability Agent diagnosis for an incident",
    dependencies=[Depends(require_permission("reliability.agent.run", scope_type=ScopeType.ORGANIZATION))],
)
async def run_reliability_agent(
    incident_id: UUID,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[ReliabilityAgentRunResponse]:
    service = ReliabilityAgentService(session)
    run = await service.analyze_incident(
        incident_id=incident_id,
        organization_id=organization_id,
        actor_id=actor.actor_id,
    )
    return APIResponse(
        data=ReliabilityAgentRunResponse.model_validate(run),
        message="Reliability Agent run completed",
    )


@router.get(
    "/incidents/{incident_id}/agent-runs",
    response_model=APIResponse[dict[str, Any]],
    summary="List Reliability Agent runs for an incident",
    dependencies=[Depends(require_permission("reliability.agent.read", scope_type=ScopeType.ORGANIZATION))],
)
async def list_reliability_agent_runs(
    incident_id: UUID,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    pagination: Annotated[PaginationParams, Depends()],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[dict[str, Any]]:
    service = ReliabilityAgentService(session)
    runs, total = await service.get_agent_runs(
        incident_id=incident_id,
        organization_id=organization_id,
        limit=pagination.limit,
        offset=pagination.offset,
    )
    return APIResponse(
        data=_paginated(
            [ReliabilityAgentRunResponse.model_validate(run) for run in runs],
            total,
            pagination,
        ),
        message="Reliability Agent runs retrieved",
    )


@router.get(
    "/agent-runs/{run_id}",
    response_model=APIResponse[ReliabilityAgentRunResponse],
    summary="Get Reliability Agent run output",
    dependencies=[Depends(require_permission("reliability.agent.read", scope_type=ScopeType.ORGANIZATION))],
)
async def get_reliability_agent_run(
    run_id: UUID,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[ReliabilityAgentRunResponse]:
    service = ReliabilityAgentService(session)
    run = await service.get_agent_run(run_id, organization_id)
    return APIResponse(
        data=ReliabilityAgentRunResponse.model_validate(run),
        message="Reliability Agent run retrieved",
    )


@router.post(
    "/incidents/{incident_id}/pr-runs",
    status_code=status.HTTP_201_CREATED,
    response_model=APIResponse[ReliabilityPRAutomationRunResponse],
    summary="Prepare a Reliability Agent pull request",
    dependencies=[Depends(require_permission("reliability.pr.create", scope_type=ScopeType.ORGANIZATION))],
)
async def prepare_reliability_pr(
    incident_id: UUID,
    request_data: ReliabilityPRAutomationRequest,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[ReliabilityPRAutomationRunResponse]:
    service = ReliabilityPRAutomationService(session)
    run = await service.prepare_pull_request(
        organization_id=organization_id,
        incident_id=incident_id,
        agent_run_id=request_data.agent_run_id,
        actor_id=actor.actor_id,
        base_branch=request_data.base_branch,
        branch_name=request_data.branch_name,
        open_pr=request_data.open_pr,
    )
    return APIResponse(
        data=ReliabilityPRAutomationRunResponse.model_validate(run),
        message="Reliability PR automation completed",
    )


@router.get(
    "/incidents/{incident_id}/pr-runs",
    response_model=APIResponse[dict[str, Any]],
    summary="List Reliability Agent PR automation runs",
    dependencies=[Depends(require_permission("reliability.pr.read", scope_type=ScopeType.ORGANIZATION))],
)
async def list_reliability_pr_runs(
    incident_id: UUID,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    pagination: Annotated[PaginationParams, Depends()],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[dict[str, Any]]:
    service = ReliabilityPRAutomationService(session)
    runs, total = await service.get_pr_runs(
        incident_id=incident_id,
        organization_id=organization_id,
        limit=pagination.limit,
        offset=pagination.offset,
    )
    return APIResponse(
        data=_paginated(
            [ReliabilityPRAutomationRunResponse.model_validate(run) for run in runs],
            total,
            pagination,
        ),
        message="Reliability PR automation runs retrieved",
    )


@router.get(
    "/pr-runs/{run_id}",
    response_model=APIResponse[ReliabilityPRAutomationRunResponse],
    summary="Get Reliability Agent PR automation output",
    dependencies=[Depends(require_permission("reliability.pr.read", scope_type=ScopeType.ORGANIZATION))],
)
async def get_reliability_pr_run(
    run_id: UUID,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[ReliabilityPRAutomationRunResponse]:
    service = ReliabilityPRAutomationService(session)
    run = await service.get_pr_run(run_id, organization_id)
    return APIResponse(
        data=ReliabilityPRAutomationRunResponse.model_validate(run),
        message="Reliability PR automation run retrieved",
    )


@router.get(
    "/runbooks",
    response_model=APIResponse[list[ReliabilityRunbookDefinitionResponse]],
    summary="List controlled self-healing runbooks",
    dependencies=[Depends(require_permission("reliability.runbook.read", scope_type=ScopeType.ORGANIZATION))],
)
async def list_reliability_runbooks(
    session: AsyncSession = Depends(get_db),
) -> APIResponse[list[ReliabilityRunbookDefinitionResponse]]:
    service = ReliabilitySelfHealingService(session)
    return APIResponse(
        data=[ReliabilityRunbookDefinitionResponse.model_validate(item) for item in service.list_runbooks()],
        message="Reliability runbooks retrieved",
    )


@router.post(
    "/runbooks/{runbook_id}/executions",
    status_code=status.HTTP_201_CREATED,
    response_model=APIResponse[ReliabilityRunbookExecutionResponse],
    summary="Execute a controlled self-healing runbook",
    dependencies=[Depends(require_permission("reliability.runbook.execute", scope_type=ScopeType.ORGANIZATION))],
)
async def execute_reliability_runbook(
    runbook_id: str,
    request_data: ReliabilityRunbookExecuteRequest,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[ReliabilityRunbookExecutionResponse]:
    service = ReliabilitySelfHealingService(session)
    execution = await service.execute_runbook(
        organization_id=organization_id,
        runbook_id=runbook_id,
        arguments=request_data.arguments,
        actor_id=actor.actor_id,
        incident_id=request_data.incident_id,
        dry_run=request_data.dry_run,
    )
    return APIResponse(
        data=ReliabilityRunbookExecutionResponse.model_validate(execution),
        message="Reliability runbook execution completed",
    )


@router.get(
    "/runbook-executions/{execution_id}",
    response_model=APIResponse[ReliabilityRunbookExecutionResponse],
    summary="Get controlled self-healing runbook execution",
    dependencies=[Depends(require_permission("reliability.runbook.read", scope_type=ScopeType.ORGANIZATION))],
)
async def get_reliability_runbook_execution(
    execution_id: UUID,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[ReliabilityRunbookExecutionResponse]:
    service = ReliabilitySelfHealingService(session)
    execution = await service.get_execution(execution_id, organization_id)
    return APIResponse(
        data=ReliabilityRunbookExecutionResponse.model_validate(execution),
        message="Reliability runbook execution retrieved",
    )


@router.get(
    "/incidents/{incident_id}/runbook-executions",
    response_model=APIResponse[dict[str, Any]],
    summary="List controlled self-healing runbook executions for an incident",
    dependencies=[Depends(require_permission("reliability.runbook.read", scope_type=ScopeType.ORGANIZATION))],
)
async def list_reliability_runbook_executions(
    incident_id: UUID,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    pagination: Annotated[PaginationParams, Depends()],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[dict[str, Any]]:
    service = ReliabilitySelfHealingService(session)
    executions, total = await service.get_executions_for_incident(
        organization_id=organization_id,
        incident_id=incident_id,
        limit=pagination.limit,
        offset=pagination.offset,
    )
    return APIResponse(
        data=_paginated(
            [ReliabilityRunbookExecutionResponse.model_validate(execution) for execution in executions],
            total,
            pagination,
        ),
        message="Reliability runbook executions retrieved",
    )
