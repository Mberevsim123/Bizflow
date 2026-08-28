"""Access module HTTP routes.

Authoritative endpoints for role management, permission capabilities,
and user role assignments.

Boundary rule: handlers in this file call AccessService's public
methods only — never service.role_repo / service.assignment_repo /
service.permission_repo directly. Reaching into a repository from a
route bypasses the tenant-isolation and membership checks that live in
the service layer (see AccessService's docstring), so every read or
write here has a corresponding service method, even for the simple
"fetch by id" cases.
"""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.pagination import PaginatedResponse, PaginationParams
from app.common.responses import APIResponse
from app.core.dependencies import (
    get_actor_context,
    get_db,
    require_permission,
)
from app.core.logging import get_logger
from app.modules.access.models import ScopeType
from app.modules.access.schemas import (
    PermissionResponse,
    RoleAssignmentCreateRequest,
    RoleAssignmentResponse,
    RoleCreateRequest,
    RoleDetailResponse,
    RoleResponse,
    RoleUpdateRequest,
)
from app.modules.access.service import AccessService, ActorContext, ScopeValidatorCallback

logger = get_logger(__name__)

router = APIRouter(prefix="/access", tags=["Access Control"])


# ===== Scope Ownership Validator Registration =====

_SCOPE_VALIDATORS: dict[ScopeType, ScopeValidatorCallback] = {}


def register_scope_validator(scope_type: ScopeType, validator: ScopeValidatorCallback) -> None:
    """Registers a scope-ownership validator for a granular ScopeType.

    Must be called during application startup by the business module
    that owns that scope type, before any request reaches assign_role.
    """
    _SCOPE_VALIDATORS[scope_type] = validator


def _get_scope_validator(scope_type: ScopeType) -> ScopeValidatorCallback | None:
    validator = _SCOPE_VALIDATORS.get(scope_type)
    if validator is None and scope_type != ScopeType.ORGANIZATION:
        logger.warning(
            "scope_validator_not_registered",
            scope_type=scope_type.value,
        )
    return validator


# ===== Permission Endpoints =====


@router.get(
    "/permissions",
    response_model=APIResponse[PaginatedResponse[PermissionResponse]],
    summary="List permission capabilities",
    dependencies=[Depends(require_permission("access.permission.read"))],
)
async def list_permissions(
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    pagination: Annotated[PaginationParams, Depends()],
    module: str | None = None,
    resource: str | None = None,
    session: AsyncSession = Depends(get_db),
) -> APIResponse[PaginatedResponse[PermissionResponse]]:
    """List all platform permissions with pagination and optional filtering."""
    service = AccessService(session)

    permissions, total = await service.list_permissions(
        actor=actor,
        module=module,
        resource=resource,
        limit=pagination.limit,
        offset=pagination.offset,
    )

    response_data = PaginatedResponse[PermissionResponse].create(
        items=[PermissionResponse.model_validate(p) for p in permissions],
        total=total,
        pagination=pagination,
    )

    return APIResponse(data=response_data)


# ===== Role Endpoints =====


@router.post(
    "/roles",
    status_code=status.HTTP_201_CREATED,
    response_model=APIResponse[RoleResponse],
    summary="Create a custom organization role",
    dependencies=[Depends(require_permission("access.role.create"))],
)
async def create_role(
    request_data: RoleCreateRequest,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[RoleResponse]:
    """Create a new tenant-bound organization role with canonical permission codes."""
    service = AccessService(session)

    role = await service.create_organization_role(
        actor=actor,
        code=request_data.code,
        name=request_data.name,
        description=request_data.description,
        permission_codes=request_data.permission_codes,
    )

    return APIResponse(
        data=RoleResponse.model_validate(role),
        message="Organization role created successfully",
    )


@router.get(
    "/roles",
    response_model=APIResponse[PaginatedResponse[RoleResponse]],
    summary="List organization roles",
    dependencies=[Depends(require_permission("access.role.read"))],
)
async def list_roles(
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    pagination: Annotated[PaginationParams, Depends()],
    include_system_roles: bool = True,
    active_only: bool = True,
    session: AsyncSession = Depends(get_db),
) -> APIResponse[PaginatedResponse[RoleResponse]]:
    """List accessible roles for the tenant organization with pagination."""
    service = AccessService(session)

    roles, total = await service.list_organization_roles(
        actor=actor,
        include_system_roles=include_system_roles,
        active_only=active_only,
        limit=pagination.limit,
        offset=pagination.offset,
    )

    response_data = PaginatedResponse[RoleResponse].create(
        items=[RoleResponse.model_validate(r) for r in roles],
        total=total,
        pagination=pagination,
    )

    return APIResponse(data=response_data)


@router.get(
    "/roles/{role_id}",
    response_model=APIResponse[RoleDetailResponse],
    summary="Get role details",
    dependencies=[Depends(require_permission("access.role.read"))],
)
async def get_role(
    role_id: UUID,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[RoleDetailResponse]:
    """Get detailed information for a specific role, including assigned permissions."""
    service = AccessService(session)

    role, permissions = await service.get_role_detail(actor=actor, role_id=role_id)

    role_detail = RoleDetailResponse.model_validate(role)
    role_detail.permissions = [PermissionResponse.model_validate(p) for p in permissions]
    role_detail.permission_codes = [p.code for p in permissions]

    return APIResponse(
        data=role_detail,
        message="Role details retrieved",
    )


@router.patch(
    "/roles/{role_id}",
    response_model=APIResponse[RoleResponse],
    summary="Update a role",
    dependencies=[Depends(require_permission("access.role.update"))],
)
async def update_role(
    role_id: UUID,
    request_data: RoleUpdateRequest,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[RoleResponse]:
    """Update a custom organization role's metadata or permission codes."""
    service = AccessService(session)

    updated_role = await service.update_organization_role(
        actor=actor,
        role_id=role_id,
        name=request_data.name,
        description=request_data.description,
        is_active=request_data.is_active,
        permission_codes=request_data.permission_codes,
    )

    return APIResponse(
        data=RoleResponse.model_validate(updated_role),
        message="Role updated successfully",
    )


@router.delete(
    "/roles/{role_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a custom organization role",
    dependencies=[Depends(require_permission("access.role.delete"))],
)
async def delete_role(
    role_id: UUID,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    session: AsyncSession = Depends(get_db),
) -> None:
    """Delete a custom organization role."""
    service = AccessService(session)
    await service.delete_organization_role(actor=actor, role_id=role_id)


# ===== Role Assignment Endpoints =====


@router.post(
    "/assignments",
    status_code=status.HTTP_201_CREATED,
    response_model=APIResponse[RoleAssignmentResponse],
    summary="Assign role to a user",
    dependencies=[Depends(require_permission("access.role.assign"))],
)
async def assign_role(
    request_data: RoleAssignmentCreateRequest,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[RoleAssignmentResponse]:
    """Assign an organization role to a user within the tenant scope."""
    service = AccessService(session)

    scope_validator = _get_scope_validator(request_data.scope_type)

    assignment = await service.assign_role_to_user(
        actor=actor,
        target_user_id=request_data.user_id,
        role_id=request_data.role_id,
        scope_type=request_data.scope_type,
        scope_id=request_data.scope_id,
        expires_at=request_data.expires_at,
        scope_validator=scope_validator,
    )

    return APIResponse(
        data=RoleAssignmentResponse.model_validate(assignment),
        message="Role assigned successfully",
    )


@router.delete(
    "/assignments/{assignment_id}",
    response_model=APIResponse[RoleAssignmentResponse],
    summary="Revoke role assignment",
    dependencies=[Depends(require_permission("access.role.assign"))],
)
async def revoke_role_assignment(
    assignment_id: UUID,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[RoleAssignmentResponse]:
    """Revoke an active role assignment from a user."""
    service = AccessService(session)

    revoked_assignment = await service.revoke_role_assignment(
        actor=actor,
        assignment_id=assignment_id,
    )

    return APIResponse(
        data=RoleAssignmentResponse.model_validate(revoked_assignment),
        message="Role assignment revoked successfully",
    )


@router.get(
    "/users/{user_id}/assignments",
    response_model=APIResponse[PaginatedResponse[RoleAssignmentResponse]],
    summary="List user's role assignments",
    dependencies=[Depends(require_permission("access.role.read"))],
)
async def list_user_assignments(
    user_id: UUID,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    pagination: Annotated[PaginationParams, Depends()],
    active_only: bool = True,
    session: AsyncSession = Depends(get_db),
) -> APIResponse[PaginatedResponse[RoleAssignmentResponse]]:
    """List all role assignments for a specific user in the tenant organization."""
    service = AccessService(session)

    assignments, total = await service.list_assignments_for_user(
        actor=actor,
        user_id=user_id,
        active_only=active_only,
        limit=pagination.limit,
        offset=pagination.offset,
    )

    response_data = PaginatedResponse[RoleAssignmentResponse].create(
        items=[RoleAssignmentResponse.model_validate(a) for a in assignments],
        total=total,
        pagination=pagination,
    )

    return APIResponse(data=response_data)