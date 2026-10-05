"""Organization module HTTP routes.

Thin HTTP adapters for organization, branch, warehouse, and membership use
cases. Routes own authentication/authorization dependencies, request/response
serialization, HTTP status codes, and pagination presentation. Business rules
remain in OrganizationService; persistence remains in repositories.

Tenant-routing policy
---------------------
Every tenant-owned nested resource uses an explicit ``organization_id`` path
segment. ``get_current_organization_id`` therefore resolves the same tenant
that appears in the URL, while ``require_permission`` enforces Access-owned
RBAC for that tenant.
"""

from __future__ import annotations

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.pagination import PaginatedResponse, PaginationParams
from app.common.responses import APIResponse
from app.core.dependencies import (
    get_actor_context,
    get_current_organization_id,
    get_current_user_id,
    get_db,
    require_permission,
)
from app.core.exceptions import ValidationError
from app.modules.access.service import ActorContext
from app.modules.organization.schemas import (
    BranchCreateRequest,
    BranchResponse,
    BranchUpdateRequest,
    InviteMemberRequest,
    InviteResponse,
    MembershipCreateRequest,
    MembershipResponse,
    MembershipUpdateRequest,
    OrganizationCreateRequest,
    OrganizationDetailResponse,
    OrganizationResponse,
    OrganizationUpdateRequest,
    WarehouseCreateRequest,
    WarehouseResponse,
    WarehouseUpdateRequest,
)
from app.modules.organization.service import OrganizationService

router = APIRouter(prefix="/organizations", tags=["Organizations"])


# ---------------------------------------------------------------------------
# Response assembly helpers
# ---------------------------------------------------------------------------


def _membership_response(membership, *, role_code: str | None = None, user=None) -> MembershipResponse:
    """Serialize one membership without introducing business queries in routes."""
    item = MembershipResponse.model_validate(membership)
    item.role = role_code
    if user is not None:
        item.user_email = user.email
        item.user_full_name = user.full_name
    return item


# ---------------------------------------------------------------------------
# Organization endpoints
# ---------------------------------------------------------------------------


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=APIResponse[OrganizationResponse],
    summary="Create a new organization",
)
async def create_organization(
    request_data: OrganizationCreateRequest,
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[OrganizationResponse]:
    """Create a tenant and atomically bootstrap its membership, Access roles, and default warehouse.

    No organization-scoped permission is required because the target tenant does
    not exist yet. Authentication is still mandatory through get_current_user_id.
    """
    service = OrganizationService(session)
    org = await service.create_organization(
        name=request_data.name,
        slug=request_data.slug,
        description=request_data.description,
        settings=request_data.settings,
        created_by=user_id,
    )
    return APIResponse(
        data=OrganizationResponse.model_validate(org),
        message="Organization created successfully",
    )


@router.get(
    "",
    response_model=APIResponse[PaginatedResponse[OrganizationResponse]],
    summary="Get user's active organizations",
)
async def get_user_organizations(
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    pagination: Annotated[PaginationParams, Depends()],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[PaginatedResponse[OrganizationResponse]]:
    """Return every active organization the authenticated user belongs to.

    This endpoint is the workspace-discovery boundary used immediately after
    authentication. It deliberately does not require an active organization or
    ActorContext: the client must be able to discover the user's business
    workspaces before selecting one. Tenant switching permissions are enforced
    separately after an active organization has been selected.
    """
    service = OrganizationService(session)
    organizations = await service.get_user_organizations(user_id)

    total = len(organizations)
    items = organizations[pagination.offset : pagination.offset + pagination.limit]
    payload = PaginatedResponse[OrganizationResponse].create(
        items=[OrganizationResponse.model_validate(org) for org in items],
        total=total,
        pagination=pagination,
    )
    return APIResponse(data=payload)


@router.get(
    "/switchable",
    response_model=APIResponse[list[OrganizationResponse]],
    summary="Get organizations switchable from the active business scope",
)
async def get_switchable_organizations(
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[list[OrganizationResponse]]:
    """Return organizations reachable from the currently active tenant session.

    This is intentionally separate from workspace discovery. Ordinary actors
    receive only the active organization; actors with ``org.organization.switch``
    may receive sibling organizations in the same business scope.
    """
    service = OrganizationService(session)
    organizations = await service.get_visible_organizations_for_actor(actor)
    return APIResponse(
        data=[OrganizationResponse.model_validate(org) for org in organizations]
    )


@router.get(
    "/{organization_id}",
    response_model=APIResponse[OrganizationDetailResponse],
    summary="Get organization details",
    dependencies=[Depends(require_permission("org.organization.read"))],
)
async def get_organization_detail(
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[OrganizationDetailResponse]:
    """Return the tenant aggregate using bulk membership/user/role enrichment."""
    service = OrganizationService(session)

    # get_memberships_with_users performs the explicit actor/tenant assertion.
    memberships, _ = await service.get_memberships_with_users(
        organization_id=organization_id,
        actor=actor,
        limit=100,
        offset=0,
        include_inactive=False,
    )
    organization = await service.get_organization(organization_id)
    branches, _ = await service.get_organization_branches(
        organization_id=organization_id,
        limit=100,
        offset=0,
        include_inactive=False,
    )
    warehouses, _ = await service.get_organization_warehouses(
        organization_id=organization_id,
        limit=100,
        offset=0,
        include_inactive=False,
    )

    response = OrganizationDetailResponse.model_validate(organization)
    response.memberships = [
        _membership_response(membership, role_code=role_code, user=user)
        for membership, role_code, user in memberships
    ]
    response.branches = [BranchResponse.model_validate(branch) for branch in branches]
    response.warehouses = [WarehouseResponse.model_validate(warehouse) for warehouse in warehouses]
    return APIResponse(data=response)


@router.patch(
    "/{organization_id}",
    response_model=APIResponse[OrganizationResponse],
    summary="Update organization",
    dependencies=[Depends(require_permission("org.organization.update"))],
)
async def update_organization(
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    request_data: OrganizationUpdateRequest,
    session: AsyncSession = Depends(get_db),
) -> APIResponse[OrganizationResponse]:
    """Update explicitly supplied mutable organization fields."""
    service = OrganizationService(session)
    org = await service.update_organization(
        org_id=organization_id,
        **request_data.model_dump(exclude_unset=True),
    )
    return APIResponse(
        data=OrganizationResponse.model_validate(org),
        message="Organization updated successfully",
    )


@router.delete(
    "/{organization_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_model=None,
    summary="Delete organization",
    dependencies=[Depends(require_permission("org.organization.delete"))],
)
async def delete_organization(
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> None:
    """Soft-delete the active tenant."""
    service = OrganizationService(session)
    await service.delete_organization(organization_id)


# ---------------------------------------------------------------------------
# Branch endpoints
# ---------------------------------------------------------------------------


@router.post(
    "/{organization_id}/branches",
    status_code=status.HTTP_201_CREATED,
    response_model=APIResponse[BranchResponse],
    summary="Create a branch",
    dependencies=[Depends(require_permission("org.branch.create"))],
)
async def create_branch(
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    request_data: BranchCreateRequest,
    session: AsyncSession = Depends(get_db),
) -> APIResponse[BranchResponse]:
    """Create a tenant branch."""
    service = OrganizationService(session)
    branch = await service.create_branch(
        organization_id=organization_id,
        **request_data.model_dump(),
    )
    return APIResponse(
        data=BranchResponse.model_validate(branch),
        message="Branch created successfully",
    )


@router.get(
    "/{organization_id}/branches",
    response_model=APIResponse[PaginatedResponse[BranchResponse]],
    summary="Get organization branches",
    dependencies=[Depends(require_permission("org.branch.read"))],
)
async def get_organization_branches(
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    pagination: Annotated[PaginationParams, Depends()],
    include_inactive: bool = Query(False, description="Include inactive branches"),
    session: AsyncSession = Depends(get_db),
) -> APIResponse[PaginatedResponse[BranchResponse]]:
    """Return paginated branches within the tenant boundary."""
    service = OrganizationService(session)
    branches, total = await service.get_organization_branches(
        organization_id=organization_id,
        limit=pagination.limit,
        offset=pagination.offset,
        include_inactive=include_inactive,
    )
    payload = PaginatedResponse[BranchResponse].create(
        items=[BranchResponse.model_validate(branch) for branch in branches],
        total=total,
        pagination=pagination,
    )
    return APIResponse(data=payload)


@router.get(
    "/{organization_id}/branches/{branch_id}",
    response_model=APIResponse[BranchResponse],
    summary="Get a branch",
    dependencies=[Depends(require_permission("org.branch.read"))],
)
async def get_branch(
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    branch_id: UUID,
    session: AsyncSession = Depends(get_db),
) -> APIResponse[BranchResponse]:
    """Get one branch with tenant isolation enforced in SQL."""
    service = OrganizationService(session)
    branch = await service.get_branch(branch_id=branch_id, organization_id=organization_id)
    return APIResponse(data=BranchResponse.model_validate(branch))


@router.patch(
    "/{organization_id}/branches/{branch_id}",
    response_model=APIResponse[BranchResponse],
    summary="Update a branch",
    dependencies=[Depends(require_permission("org.branch.update"))],
)
async def update_branch(
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    branch_id: UUID,
    request_data: BranchUpdateRequest,
    session: AsyncSession = Depends(get_db),
) -> APIResponse[BranchResponse]:
    """Update explicitly supplied branch fields within the tenant."""
    service = OrganizationService(session)
    branch = await service.update_branch(
        branch_id=branch_id,
        organization_id=organization_id,
        **request_data.model_dump(exclude_unset=True),
    )
    return APIResponse(
        data=BranchResponse.model_validate(branch),
        message="Branch updated successfully",
    )


@router.post(
    "/{organization_id}/branches/{branch_id}/headquarters",
    response_model=APIResponse[BranchResponse],
    summary="Set branch as headquarters",
    dependencies=[Depends(require_permission("org.branch.update"))],
)
async def set_branch_headquarters(
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    branch_id: UUID,
    session: AsyncSession = Depends(get_db),
) -> APIResponse[BranchResponse]:
    """Promote an active branch to the tenant's single headquarters."""
    service = OrganizationService(session)
    branch = await service.set_branch_headquarters(
        branch_id=branch_id,
        organization_id=organization_id,
    )
    return APIResponse(
        data=BranchResponse.model_validate(branch),
        message="Branch set as headquarters successfully",
    )


@router.delete(
    "/{organization_id}/branches/{branch_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_model=None,
    summary="Deactivate a branch",
    dependencies=[Depends(require_permission("org.branch.update"))],
)
async def delete_branch(
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    branch_id: UUID,
    session: AsyncSession = Depends(get_db),
) -> None:
    """Deactivate a branch and detach its warehouses while preserving history."""
    service = OrganizationService(session)
    await service.delete_branch(branch_id=branch_id, organization_id=organization_id)


# ---------------------------------------------------------------------------
# Warehouse endpoints
# ---------------------------------------------------------------------------


@router.post(
    "/{organization_id}/warehouses",
    status_code=status.HTTP_201_CREATED,
    response_model=APIResponse[WarehouseResponse],
    summary="Create a warehouse",
    dependencies=[Depends(require_permission("org.warehouse.create"))],
)
async def create_warehouse(
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    request_data: WarehouseCreateRequest,
    session: AsyncSession = Depends(get_db),
) -> APIResponse[WarehouseResponse]:
    """Create a tenant warehouse."""
    service = OrganizationService(session)
    warehouse = await service.create_warehouse(
        organization_id=organization_id,
        **request_data.model_dump(),
    )
    return APIResponse(
        data=WarehouseResponse.model_validate(warehouse),
        message="Warehouse created successfully",
    )


@router.get(
    "/{organization_id}/warehouses",
    response_model=APIResponse[PaginatedResponse[WarehouseResponse]],
    summary="Get organization warehouses",
    dependencies=[Depends(require_permission("org.warehouse.read"))],
)
async def get_organization_warehouses(
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    pagination: Annotated[PaginationParams, Depends()],
    include_inactive: bool = Query(False, description="Include inactive warehouses"),
    session: AsyncSession = Depends(get_db),
) -> APIResponse[PaginatedResponse[WarehouseResponse]]:
    """Return paginated warehouses within the tenant boundary."""
    service = OrganizationService(session)
    warehouses, total = await service.get_organization_warehouses(
        organization_id=organization_id,
        limit=pagination.limit,
        offset=pagination.offset,
        include_inactive=include_inactive,
    )
    payload = PaginatedResponse[WarehouseResponse].create(
        items=[WarehouseResponse.model_validate(warehouse) for warehouse in warehouses],
        total=total,
        pagination=pagination,
    )
    return APIResponse(data=payload)


@router.get(
    "/{organization_id}/warehouses/{warehouse_id}",
    response_model=APIResponse[WarehouseResponse],
    summary="Get a warehouse",
    dependencies=[Depends(require_permission("org.warehouse.read"))],
)
async def get_warehouse(
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    warehouse_id: UUID,
    session: AsyncSession = Depends(get_db),
) -> APIResponse[WarehouseResponse]:
    """Get one warehouse with tenant isolation enforced in SQL."""
    service = OrganizationService(session)
    warehouse = await service.get_warehouse(
        warehouse_id=warehouse_id,
        organization_id=organization_id,
    )
    return APIResponse(data=WarehouseResponse.model_validate(warehouse))


@router.patch(
    "/{organization_id}/warehouses/{warehouse_id}",
    response_model=APIResponse[WarehouseResponse],
    summary="Update a warehouse",
    dependencies=[Depends(require_permission("org.warehouse.update"))],
)
async def update_warehouse(
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    warehouse_id: UUID,
    request_data: WarehouseUpdateRequest,
    session: AsyncSession = Depends(get_db),
) -> APIResponse[WarehouseResponse]:
    """Update explicitly supplied warehouse fields within the tenant."""
    service = OrganizationService(session)
    warehouse = await service.update_warehouse(
        warehouse_id=warehouse_id,
        organization_id=organization_id,
        **request_data.model_dump(exclude_unset=True),
    )
    return APIResponse(
        data=WarehouseResponse.model_validate(warehouse),
        message="Warehouse updated successfully",
    )


@router.post(
    "/{organization_id}/warehouses/{warehouse_id}/default",
    response_model=APIResponse[WarehouseResponse],
    summary="Set default warehouse",
    dependencies=[Depends(require_permission("org.warehouse.update"))],
)
async def set_default_warehouse(
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    warehouse_id: UUID,
    session: AsyncSession = Depends(get_db),
) -> APIResponse[WarehouseResponse]:
    """Promote an active warehouse to the tenant's single default warehouse."""
    service = OrganizationService(session)
    warehouse = await service.set_default_warehouse(
        warehouse_id=warehouse_id,
        organization_id=organization_id,
    )
    return APIResponse(
        data=WarehouseResponse.model_validate(warehouse),
        message="Default warehouse updated successfully",
    )


@router.delete(
    "/{organization_id}/warehouses/{warehouse_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_model=None,
    summary="Deactivate a warehouse",
    dependencies=[Depends(require_permission("org.warehouse.update"))],
)
async def delete_warehouse(
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    warehouse_id: UUID,
    session: AsyncSession = Depends(get_db),
) -> None:
    """Deactivate a warehouse while preserving historical records."""
    service = OrganizationService(session)
    await service.delete_warehouse(
        warehouse_id=warehouse_id,
        organization_id=organization_id,
    )


# ---------------------------------------------------------------------------
# Membership endpoints
# ---------------------------------------------------------------------------


@router.post(
    "/{organization_id}/members",
    status_code=status.HTTP_201_CREATED,
    response_model=APIResponse[MembershipResponse],
    summary="Add a member",
    dependencies=[Depends(require_permission("org.member.manage"))],
)
async def add_member(
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    request_data: MembershipCreateRequest,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[MembershipResponse]:
    """Create a membership link and assign its organization role through Access."""
    service = OrganizationService(session)
    role_id = await service.resolve_role_id(actor, request_data.role)
    membership = await service.add_member(
        organization_id=organization_id,
        member_user_id=request_data.user_id,
        role_id=role_id,
        actor_id=actor.actor_id,
    )
    role_code = await service.get_membership_role_code(actor, membership.user_id)
    return APIResponse(
        data=_membership_response(membership, role_code=role_code),
        message="Member added successfully",
    )


@router.get(
    "/{organization_id}/members",
    response_model=APIResponse[PaginatedResponse[MembershipResponse]],
    summary="Get organization members",
    dependencies=[Depends(require_permission("org.member.read"))],
)
async def get_organization_members(
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    pagination: Annotated[PaginationParams, Depends()],
    include_inactive: bool = Query(False, description="Include inactive memberships"),
    session: AsyncSession = Depends(get_db),
) -> APIResponse[PaginatedResponse[MembershipResponse]]:
    """Return memberships with users and effective organization roles in bulk."""
    service = OrganizationService(session)
    memberships, total = await service.get_memberships_with_users(
        organization_id=organization_id,
        actor=actor,
        limit=pagination.limit,
        offset=pagination.offset,
        include_inactive=include_inactive,
    )
    payload = PaginatedResponse[MembershipResponse].create(
        items=[
            _membership_response(membership, role_code=role_code, user=user)
            for membership, role_code, user in memberships
        ],
        total=total,
        pagination=pagination,
    )
    return APIResponse(data=payload)


@router.get(
    "/{organization_id}/members/{membership_id}",
    response_model=APIResponse[MembershipResponse],
    summary="Get a member",
    dependencies=[Depends(require_permission("org.member.read"))],
)
async def get_member(
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    membership_id: UUID,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[MembershipResponse]:
    """Get one tenant membership and its effective role."""
    service = OrganizationService(session)
    membership = await service.get_membership(membership_id, organization_id)
    role_code = await service.get_membership_role_code(actor, membership.user_id)
    return APIResponse(data=_membership_response(membership, role_code=role_code))


@router.patch(
    "/{organization_id}/members/{membership_id}",
    response_model=APIResponse[MembershipResponse],
    summary="Update a member's role",
    dependencies=[Depends(require_permission("org.member.manage"))],
)
async def update_member_role(
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    membership_id: UUID,
    request_data: MembershipUpdateRequest,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[MembershipResponse]:
    """Replace a member's organization role while preserving last-owner safety."""
    service = OrganizationService(session)
    membership = await service.get_membership(membership_id, organization_id)
    role_id = await service.resolve_role_id(actor, request_data.role)
    updated = await service.update_member_role(
        organization_id=organization_id,
        member_user_id=membership.user_id,
        new_role_id=role_id,
        actor_id=actor.actor_id,
    )
    role_code = await service.get_membership_role_code(actor, updated.user_id)
    return APIResponse(
        data=_membership_response(updated, role_code=role_code),
        message="Member role updated successfully",
    )


@router.delete(
    "/{organization_id}/members/{membership_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_model=None,
    summary="Remove a member",
    dependencies=[Depends(require_permission("org.member.manage"))],
)
async def remove_member(
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    membership_id: UUID,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    session: AsyncSession = Depends(get_db),
) -> None:
    """Revoke effective tenant assignments and deactivate the membership link."""
    service = OrganizationService(session)
    membership = await service.get_membership(membership_id, organization_id)
    await service.remove_member(
        organization_id=organization_id,
        member_user_id=membership.user_id,
        actor_id=actor.actor_id,
    )


@router.post(
    "/{organization_id}/invite",
    response_model=APIResponse[InviteResponse],
    summary="Invite or add a member",
    dependencies=[Depends(require_permission("org.member.manage"))],
)
async def invite_member(
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    request_data: InviteMemberRequest,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[InviteResponse]:
    """Add an existing BizFlow user by email/phone.

    External invitation persistence and delivery are intentionally not faked.
    Until a dedicated invitation workflow exists, an unknown user produces a
    truthful validation error instead of an "invitation sent" success response.
    """
    service = OrganizationService(session)
    membership, target_user = await service.invite_member(
        organization_id=organization_id,
        email=str(request_data.email) if request_data.email else None,
        phone_number=request_data.phone_number,
        role_code=request_data.role,
        actor=actor,
    )

    if membership is None or target_user is None:
        raise ValidationError(
            "No existing BizFlow user matches that identifier. "
            "External invitation delivery is not configured yet."
        )

    return APIResponse(
        data=InviteResponse(
            message="User added to organization",
            user_exists=True,
            user_id=target_user.id,
            invitation_id=membership.id,
        ),
        message="User added successfully",
    )
