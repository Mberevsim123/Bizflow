from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from pydantic import ValidationError as PydanticValidationError

from app.core.exceptions import ValidationError
from app.modules.access.models import ScopeType
from app.modules.access.permissions import PermissionRegistry, RoleTemplate, register_all_permissions
from app.modules.access.policies import AuthorizationContext
from app.modules.access.schemas import (
    PermissionCheckRequest,
    RoleAssignmentCreateRequest,
    RoleCreateRequest,
)
from app.modules.access.service import AccessService, ActorContext


class FakeSession:
    pass


class FakePermissionRepository:
    async def get_by_codes(self, codes):
        return []


class FakeRoleAssignmentRepository:
    def __init__(self, is_owner: bool) -> None:
        self.is_owner = is_owner

    async def user_has_effective_organization_role(self, **kwargs) -> bool:
        return self.is_owner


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


def test_inventory_reservation_read_permission_is_registered_and_granted_to_standard_roles() -> None:
    register_all_permissions()

    assert PermissionRegistry.is_valid_code("inventory.reservation.read")

    roles = RoleTemplate.get_organization_roles()
    for role_code in ("owner", "admin", "manager", "member", "viewer"):
        assert "inventory.reservation.read" in roles[role_code]


def test_cross_organization_switching_requires_explicit_owner_scope_permission() -> None:
    register_all_permissions()

    assert PermissionRegistry.is_valid_code("org.organization.switch")

    roles = RoleTemplate.get_organization_roles()
    assert "org.organization.switch" in roles["owner"]
    for role_code in ("admin", "manager", "member", "viewer"):
        assert "org.organization.switch" not in roles[role_code]


def test_owner_role_includes_enterprise_admin_module_permissions() -> None:
    register_all_permissions()

    owner_permissions = set(RoleTemplate.get_organization_roles()["owner"])

    assert "billing.summary.read" in owner_permissions
    assert "billing.plan.delete" in owner_permissions
    assert "integrations.integration.delete" in owner_permissions
    assert "integrations.webhook.delete" in owner_permissions
    assert "audit.log.read" in owner_permissions
    assert "audit.log.export" in owner_permissions


@pytest.mark.asyncio
async def test_owner_role_implicitly_allows_any_well_formed_permission() -> None:
    register_all_permissions()
    actor = ActorContext(actor_id=uuid4(), organization_id=uuid4())
    context = AuthorizationContext(
        user_id=actor.actor_id,
        organization_id=actor.organization_id,
        effective_assignments=[],
    )
    service = AccessService(FakeSession())  # type: ignore[arg-type]
    service.assignment_repo = FakeRoleAssignmentRepository(is_owner=True)  # type: ignore[assignment]

    assert await service.check_permission(actor, "billing.plan.delete", context=context)
    assert await service.check_permission(actor, "integrations.webhook.delete", context=context)
    assert await service.check_permission(actor, "audit.log.export", context=context)
    assert await service.check_permission(actor, "crm.customer.delete", context=context)
    assert not await service.check_permission(actor, "invalid permission", context=context)
