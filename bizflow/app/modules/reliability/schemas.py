"""Reliability module Pydantic schemas."""
from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import AliasChoices, BaseModel, Field, field_validator, model_validator

from app.modules.reliability.enums import (
    HealthEventStatus,
    IncidentStatus,
    ReliabilityAgentRunStatus,
    ReliabilityPRRunStatus,
    ReliabilityRunbookExecutionStatus,
    ReliabilityRunbookRisk,
    ReliabilitySeverity,
    ReliabilitySignalType,
)

_METADATA_FIELD = Field(
    default=None,
    alias="metadata",
    validation_alias=AliasChoices("metadata", "metadata_"),
    serialization_alias="metadata",
)


def _strip_optional(value: str | None) -> str | None:
    if value is None:
        return None
    value = value.strip()
    return value or None


def _strip_required(value: str) -> str:
    value = value.strip()
    if not value:
        raise ValueError("value cannot be blank")
    return value


class ReliabilitySignalIngestRequest(BaseModel):
    """Generic observability signal ingestion contract."""

    source: str = Field(..., min_length=1, max_length=120)
    source_event_id: str | None = Field(None, max_length=255)
    severity: ReliabilitySeverity | None = None
    service_name: str | None = Field(None, max_length=120)
    environment: str | None = Field(None, max_length=80)
    title: str | None = Field(None, max_length=255)
    message: str | None = None
    fingerprint: str | None = Field(None, max_length=128)
    correlation_key: str | None = Field(None, max_length=255)
    trace_id: str | None = Field(None, max_length=128)
    span_id: str | None = Field(None, max_length=128)
    job_name: str | None = Field(None, max_length=255)
    job_id: str | None = Field(None, max_length=255)
    exception_type: str | None = Field(None, max_length=255)
    stack_trace: str | None = None
    log_level: str | None = Field(None, max_length=40)
    metric_name: str | None = Field(None, max_length=255)
    metric_value: float | None = None
    metric_unit: str | None = Field(None, max_length=80)
    health_status: HealthEventStatus | None = None
    observed_at: datetime | None = None
    payload: dict[str, Any] = Field(default_factory=dict)
    metadata_: dict[str, Any] | None = _METADATA_FIELD

    @field_validator(
        "source",
        "source_event_id",
        "service_name",
        "environment",
        "title",
        "fingerprint",
        "correlation_key",
        "trace_id",
        "span_id",
        "job_name",
        "job_id",
        "exception_type",
        "log_level",
        "metric_name",
        "metric_unit",
        mode="before",
    )
    @classmethod
    def normalize_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _strip_optional(str(value))

    @field_validator("source")
    @classmethod
    def validate_source(cls, value: str) -> str:
        return _strip_required(value)

    @field_validator("observed_at")
    @classmethod
    def validate_observed_at(cls, value: datetime | None) -> datetime | None:
        if value is not None and value.tzinfo is None:
            raise ValueError("observed_at must include timezone information")
        return value

    @model_validator(mode="after")
    def validate_signal_specific_fields(self) -> "ReliabilitySignalIngestRequest":
        if self.metric_value is not None and self.metric_name is None:
            raise ValueError("metric_name is required when metric_value is provided")
        return self

    model_config = {"populate_by_name": True}


class ReliabilitySignalResponse(BaseModel):
    """Normalized ingested observability signal."""

    id: UUID
    organization_id: UUID
    incident_id: UUID | None
    ingested_by_user_id: UUID | None
    signal_type: ReliabilitySignalType
    severity: ReliabilitySeverity
    source: str
    source_event_id: str | None
    service_name: str | None
    environment: str | None
    title: str
    message: str | None
    fingerprint: str
    correlation_key: str
    trace_id: str | None
    span_id: str | None
    job_name: str | None
    job_id: str | None
    exception_type: str | None
    log_level: str | None
    metric_name: str | None
    metric_value: float | None
    metric_unit: str | None
    health_status: HealthEventStatus | None
    observed_at: datetime
    payload: dict[str, Any]
    metadata_: dict[str, Any] | None = _METADATA_FIELD
    created_at: datetime

    model_config = {"from_attributes": True, "populate_by_name": True}


class ReliabilityIncidentResponse(BaseModel):
    """Correlated reliability incident."""

    id: UUID
    organization_id: UUID
    status: IncidentStatus
    severity: ReliabilitySeverity
    title: str
    summary: str | None
    service_name: str | None
    environment: str | None
    fingerprint: str
    correlation_key: str
    signal_count: int
    first_seen_at: datetime
    last_seen_at: datetime
    acknowledged_by_user_id: UUID | None
    acknowledged_at: datetime | None
    resolved_by_user_id: UUID | None
    resolved_at: datetime | None
    resolution_note: str | None
    metadata_: dict[str, Any] | None = _METADATA_FIELD
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True, "populate_by_name": True}


class ReliabilityIncidentDetailResponse(ReliabilityIncidentResponse):
    """Incident with attached signals."""

    signals: list[ReliabilitySignalResponse] = Field(default_factory=list)


class ReliabilityIngestResponse(BaseModel):
    """Ingestion response containing signal and optional correlated incident."""

    signal: ReliabilitySignalResponse
    incident: ReliabilityIncidentResponse | None = None
    correlated: bool


class ReliabilityIncidentUpdateRequest(BaseModel):
    """Incident lifecycle update request."""

    status: IncidentStatus
    resolution_note: str | None = Field(None, max_length=2000)

    @field_validator("resolution_note")
    @classmethod
    def normalize_resolution_note(cls, value: str | None) -> str | None:
        return _strip_optional(value)


class ReliabilityAgentRunResponse(BaseModel):
    """Reliability Agent diagnosis and draft remediation output."""

    id: UUID
    organization_id: UUID
    incident_id: UUID
    requested_by_user_id: UUID | None
    status: ReliabilityAgentRunStatus
    diagnosis: dict[str, Any]
    root_cause_hypotheses: list[dict[str, Any]]
    source_correlations: list[dict[str, Any]]
    candidate_remediations: list[dict[str, Any]]
    generated_tests: list[dict[str, Any]]
    patch_candidates: list[dict[str, Any]]
    isolated_workspace: str | None
    error: str | None
    metadata_: dict[str, Any] | None = _METADATA_FIELD
    created_at: datetime
    completed_at: datetime | None

    model_config = {"from_attributes": True, "populate_by_name": True}


class ReliabilityPRAutomationRequest(BaseModel):
    """Request to prepare/open a PR from validated Reliability Agent output."""

    agent_run_id: UUID
    base_branch: str | None = Field(None, max_length=255)
    branch_name: str | None = Field(None, max_length=255)
    open_pr: bool = False

    @field_validator("base_branch", "branch_name")
    @classmethod
    def normalize_branch_text(cls, value: str | None) -> str | None:
        return _strip_optional(value)


class ReliabilityPRAutomationRunResponse(BaseModel):
    """PR automation output and review material."""

    id: UUID
    organization_id: UUID
    incident_id: UUID
    agent_run_id: UUID
    requested_by_user_id: UUID | None
    status: ReliabilityPRRunStatus
    branch_name: str
    base_branch: str
    worktree_path: str | None
    commit_sha: str | None
    pr_url: str | None
    pr_title: str
    pr_body: str
    files_changed: list[dict[str, Any]]
    verification_results: list[dict[str, Any]]
    error: str | None
    metadata_: dict[str, Any] | None = _METADATA_FIELD
    created_at: datetime
    completed_at: datetime | None

    model_config = {"from_attributes": True, "populate_by_name": True}


class ReliabilityRunbookDefinitionResponse(BaseModel):
    """Registered controlled self-healing runbook definition."""

    id: str
    name: str
    description: str
    risk: ReliabilityRunbookRisk
    permission: str
    argument_schema: dict[str, Any]
    preconditions: list[str]
    postconditions: list[str]


class ReliabilityRunbookExecuteRequest(BaseModel):
    """Request to execute a registered controlled self-healing runbook."""

    incident_id: UUID | None = None
    dry_run: bool = True
    arguments: dict[str, Any] = Field(default_factory=dict)


class ReliabilityRunbookExecutionResponse(BaseModel):
    """Audited runbook execution result."""

    id: UUID
    organization_id: UUID
    incident_id: UUID | None
    requested_by_user_id: UUID | None
    runbook_id: str
    status: ReliabilityRunbookExecutionStatus
    risk: ReliabilityRunbookRisk
    dry_run: bool
    arguments: dict[str, Any]
    preconditions: list[dict[str, Any]]
    postconditions: list[dict[str, Any]]
    result: dict[str, Any]
    error: str | None
    audit_log_id: UUID | None
    metadata_: dict[str, Any] | None = _METADATA_FIELD
    created_at: datetime
    completed_at: datetime | None

    model_config = {"from_attributes": True, "populate_by_name": True}
