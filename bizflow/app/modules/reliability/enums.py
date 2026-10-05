"""Reliability module enumerations."""
from __future__ import annotations

from enum import Enum


class ReliabilitySignalType(str, Enum):
    """Supported observability signal families."""

    EXCEPTION = "exception"
    LOG = "log"
    METRIC = "metric"
    TRACE = "trace"
    FAILED_JOB = "failed_job"
    HEALTH_EVENT = "health_event"


class ReliabilitySeverity(str, Enum):
    """Normalized severity for reliability signals and incidents."""

    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class IncidentStatus(str, Enum):
    """Incident lifecycle status."""

    OPEN = "open"
    ACKNOWLEDGED = "acknowledged"
    RESOLVED = "resolved"


class ReliabilityAgentRunStatus(str, Enum):
    """Reliability Agent analysis lifecycle status."""

    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class ReliabilityPRRunStatus(str, Enum):
    """Reliability Agent PR automation lifecycle status."""

    PREPARING = "preparing"
    VERIFICATION_FAILED = "verification_failed"
    PR_READY = "pr_ready"
    PR_OPENED = "pr_opened"
    FAILED = "failed"


class ReliabilityRunbookRisk(str, Enum):
    """Operational risk classification for registered self-healing runbooks."""

    LOW = "low"
    MEDIUM = "medium"


class ReliabilityRunbookExecutionStatus(str, Enum):
    """Lifecycle status for controlled self-healing runbook executions."""

    PENDING = "pending"
    SUCCEEDED = "succeeded"
    BLOCKED = "blocked"
    FAILED = "failed"


class HealthEventStatus(str, Enum):
    """Normalized component health states."""

    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"
    RECOVERED = "recovered"
