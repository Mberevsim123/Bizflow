from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from pydantic import ValidationError as PydanticValidationError

from app.core.exceptions import ValidationError
from app.modules.access.models import ScopeType
from app.modules.access.permissions import register_all_permissions
from app.modules.access.schemas import (
    PermissionCheckRequest,
    RoleAssignmentCreateRequest,
    RoleCreateRequest,
)
from app.modules.access.service import AccessService


class FakeSession:
    pass


class FakePermissionRepository:
    async def get_by_codes(self, codes):
        return []


def test_role_create_normalizes_and_deduplicates_permission_codes() -> None:
    request = RoleCreateRequest(
        code=" Sales_Manager ",
        name="  Sales Manager  ",
        permission_codes=[" SALES.ORDER.READ ", "sales.order.read"],
    )

    assert request.code == "sales_manager"
    assert request.name == "Sales Manager"
    assert request.permission_codes == ["sales.order.read"]


def test_role_assignment_requires_scope_id_for_non_organization_scope() -> None:
    with pytest.raises(PydanticValidationError):
        RoleAssignmentCreateRequest(
            user_id=uuid4(),
            role_id=uuid4(),
            scope_type=ScopeType.BRANCH,
            expires_at=datetime.now(timezone.utc) + timedelta(days=1),
        )


def test_role_assignment_rejects_naive_expiration() -> None:
    with pytest.raises(PydanticValidationError):
        RoleAssignmentCreateRequest(
            user_id=uuid4(),
            role_id=uuid4(),
            expires_at=datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(days=1),
        )


def test_permission_check_rejects_scope_id_for_organization_scope() -> None:
    with pytest.raises(PydanticValidationError):
        PermissionCheckRequest(
            user_id=uuid4(),
            permission_code="org.branch.read",
            scope_type=ScopeType.ORGANIZATION,
            scope_id=uuid4(),
        )


@pytest.mark.asyncio
async def test_access_service_rejects_registered_permissions_missing_from_database() -> None:
    register_all_permissions()
    service = AccessService(FakeSession())  # type: ignore[arg-type]
    service.permission_repo = FakePermissionRepository()  # type: ignore[assignment]

    with pytest.raises(ValidationError):
        await service._resolve_permission_codes(["org.organization.read"])
