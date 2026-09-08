from __future__ import annotations

from datetime import datetime, timedelta
from types import SimpleNamespace
from uuid import uuid4

import pytest
from pydantic import ValidationError as PydanticValidationError

from app.modules.audit.enums import AuditAction, AuditEntityType
from app.modules.audit.schemas import AuditFilterRequest, AuditLogCreateRequest, AuditLogResponse


def test_audit_log_create_normalizes_metadata_and_requires_business_entity_id() -> None:
    request = AuditLogCreateRequest(
        action=AuditAction.UPDATE,
        entity_type=AuditEntityType.CUSTOMER,
        entity_id=uuid4(),
        ip_address="  127.0.0.1  ",
        user_agent="  browser  ",
        metadata={"source": "api"},
    )

    assert request.ip_address == "127.0.0.1"
    assert request.user_agent == "browser"
    assert request.extra_metadata == {"source": "api"}
    assert request.model_dump(by_alias=True)["metadata"] == {"source": "api"}

    with pytest.raises(PydanticValidationError):
        AuditLogCreateRequest(
            action=AuditAction.UPDATE,
            entity_type=AuditEntityType.CUSTOMER,
        )


def test_audit_log_allows_aggregate_security_events_without_entity_id() -> None:
    request = AuditLogCreateRequest(
        action=AuditAction.EXPORT,
        entity_type=AuditEntityType.AUDIT_LOG,
        metadata={"exported": 10},
    )

    assert request.entity_id is None
    assert request.extra_metadata == {"exported": 10}


def test_audit_filter_requires_timezone_aware_forward_range() -> None:
    now = datetime.now().astimezone().replace(microsecond=0)

    with pytest.raises(PydanticValidationError):
        AuditFilterRequest(start_date=datetime.now().replace(microsecond=0))

    with pytest.raises(PydanticValidationError):
        AuditFilterRequest(start_date=now, end_date=now - timedelta(minutes=1))


def test_audit_log_response_serializes_extra_metadata_as_metadata() -> None:
    log = SimpleNamespace(
        id=uuid4(),
        organization_id=uuid4(),
        user_id=uuid4(),
        action=AuditAction.LOGIN,
        entity_type=AuditEntityType.SECURITY_EVENT,
        entity_id=None,
        changes=None,
        ip_address=None,
        user_agent=None,
        timestamp=datetime.now().astimezone(),
        extra_metadata={"risk": "low"},
        created_at=datetime.now().astimezone(),
        user_name=None,
        user_email=None,
    )

    response = AuditLogResponse.model_validate(log)

    assert response.extra_metadata == {"risk": "low"}
    assert response.model_dump(by_alias=True)["metadata"] == {"risk": "low"}
