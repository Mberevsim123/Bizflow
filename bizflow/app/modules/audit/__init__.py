"""Audit module — immutable activity logs and change tracking.

This module provides comprehensive audit logging including:
- Immutable activity logs
- Change tracking for all entities
- User action auditing
- System event logging
- Compliance reporting
"""

from app.modules.audit.models import (
    AuditLog,
    AuditChange,
    AuditAction,
    AuditEntityType,
)
from app.modules.audit.routes import router
from app.modules.audit.service import AuditService
from app.modules.audit.repository import AuditLogRepository
from app.modules.audit.schemas import (
    AuditChangeCreateRequest,
    AuditLogResponse,
    AuditLogCreateRequest,
    AuditLogDetailResponse,
    AuditChangeResponse,
    AuditFilterRequest,
)

__all__ = [
    # Models
    "AuditLog",
    "AuditChange",
    "AuditAction",
    "AuditEntityType",
    # Routes
    "router",
    # Services
    "AuditService",
    # Repositories
    "AuditLogRepository",
    # Schemas
    "AuditChangeCreateRequest",
    "AuditLogResponse",
    "AuditLogCreateRequest",
    "AuditLogDetailResponse",
    "AuditChangeResponse",
    "AuditFilterRequest",
]
