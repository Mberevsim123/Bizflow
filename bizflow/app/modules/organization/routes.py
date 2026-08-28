"""Organization module HTTP routes.

Endpoints for organization, branch, warehouse, and membership management with
tenant isolation and canonical Access authorization.

Path parameter naming matters here: get_current_organization_id resolves organization
context from a path parameter named `organization_id` (or the X-Organization-ID header).
Routes utilize `require_permission` to enforce canonical access control.
"""

from __future__ import annotations

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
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
from app.core.logging import get_logger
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

logger = get_logger(__name__)

router = APIRouter(prefix="/organizations", tags=["Organizations"])


# ===== Organization Endpoints =====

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
    """Create a new organization.

    Deliberately has no require_permission dependency: there is no
    organization yet to check the actor's role against. Authorization
    for everything about this new org starts after
    OrganizationService.create_organization() calls
    AccessService.bootstrap_organization_roles_and_owner() internally.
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
    summary="Get user's organizations",
)
async def get_user_organizations(
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    pagination: Annotated[PaginationParams, Depends()],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[PaginatedResponse[OrganizationResponse]]:
    """Get all organizations the current user is a member of."""
    service = OrganizationService(session)

    orgs = await service.get_user_organizations(actor.actor_id)

    total = len(orgs)
    start = pagination.offset
    end = start + pagination.limit
    paginated_orgs = orgs[start:end]

    response_data = PaginatedResponse[OrganizationResponse].create(
        items=[OrganizationResponse.model_validate(o) for o in paginated_orgs],
        total=total,
        pagination=pagination,
    )

    return APIResponse(data=response_data)


@router.get(
    "/{organization_id}",
    response_model=APIResponse[OrganizationDetailResponse],
    summary="Get organization details",
    dependencies=[Depends(require_permission("org.organization.read"))],
)
async def get_organization(
    organization_id: UUID,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[OrganizationDetailResponse]:
    """Get organization details including memberships, branches, and warehouses."""
    service = OrganizationService(session)

    org = await service.get_organization(organization_id)
    memberships, _ = await service.membership_repo.get_by_organization(organization_id)
    branches, _ = await service.get_organization_branches(organization_id)
    warehouses, _ = await service.get_organization_warehouses(organization_id)

    membership_items = []
    for m in memberships:
        item = MembershipResponse.model_validate(m)
        item.role = await service.get_membership_role_code(actor, m.user_id)
        membership_items.append(item)

    response = OrganizationDetailResponse.model_validate(org)
    response.memberships = membership_items
    response.branches = [BranchResponse.model_validate(b) for b in branches]
    response.warehouses = [WarehouseResponse.model_validate(w) for w in warehouses]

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
    """Update an organization."""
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
    """Soft delete an organization."""
    service = OrganizationService(session)
    await service.delete_organization(organization_id)


# ===== Branch Endpoints =====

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
    """Create a new branch for an organization."""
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
    """Get all branches for an organization."""
    service = OrganizationService(session)

    branches, total = await service.get_organization_branches(
        organization_id=organization_id,
        limit=pagination.limit,
        offset=pagination.offset,
        include_inactive=include_inactive,
    )

    response_data = PaginatedResponse[BranchResponse].create(
        items=[BranchResponse.model_validate(b) for b in branches],
        total=total,
        pagination=pagination,
    )

    return APIResponse(data=response_data)


@router.patch(
    "/branches/{branch_id}",
    response_model=APIResponse[BranchResponse],
    summary="Update a branch",
    dependencies=[Depends(require_permission("org.branch.update"))],
)
async def update_branch(
    branch_id: UUID,
    request_data: BranchUpdateRequest,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[BranchResponse]:
    """Update a branch enforcing tenant isolation."""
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


# ===== Warehouse Endpoints =====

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
    """Create a new warehouse for an organization."""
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
    """Get all warehouses for an organization."""
    service = OrganizationService(session)

    warehouses, total = await service.get_organization_warehouses(
        organization_id=organization_id,
        limit=pagination.limit,
        offset=pagination.offset,
        include_inactive=include_inactive,
    )

    response_data = PaginatedResponse[WarehouseResponse].create(
        items=[WarehouseResponse.model_validate(w) for w in warehouses],
        total=total,
        pagination=pagination,
    )

    return APIResponse(data=response_data)


@router.patch(
    "/warehouses/{warehouse_id}",
    response_model=APIResponse[WarehouseResponse],
    summary="Update a warehouse",
    dependencies=[Depends(require_permission("org.warehouse.update"))],
)
async def update_warehouse(
    warehouse_id: UUID,
    request_data: WarehouseUpdateRequest,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[WarehouseResponse]:
    """Update a warehouse enforcing tenant isolation."""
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


# ===== Membership Endpoints =====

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
    """Add a user as a member of the organization."""
    service = OrganizationService(session)

    role_id = await service.resolve_role_id(actor, request_data.role)

    membership = await service.add_member(
        organization_id=organization_id,
        member_user_id=request_data.user_id,
        role_id=role_id,
        actor_id=actor.actor_id,
    )

    response = MembershipResponse.model_validate(membership)
    response.role = request_data.role

    return APIResponse(
        data=response,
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
    """Get all members of an organization."""
    service = OrganizationService(session)

    memberships, total = await service.membership_repo.get_by_organization(
        organization_id=organization_id,
        limit=pagination.limit,
        offset=pagination.offset,
        include_inactive=include_inactive,
    )

    response_items = []
    for m in memberships:
        user = await service.user_repo.get_by_id(m.user_id)
        item = MembershipResponse.model_validate(m)
        item.role = await service.get_membership_role_code(actor, m.user_id)
        if user:
            item.user_email = user.email
            item.user_full_name = user.full_name
        response_items.append(item)

    response_data = PaginatedResponse[MembershipResponse].create(
        items=response_items,
        total=total,
        pagination=pagination,
    )

    return APIResponse(data=response_data)


@router.patch(
    "/members/{membership_id}",
    response_model=APIResponse[MembershipResponse],
    summary="Update a member's role",
    dependencies=[Depends(require_permission("org.member.manage"))],
)
async def update_member_role(
    membership_id: UUID,
    request_data: MembershipUpdateRequest,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[MembershipResponse]:
    """Update a member's role in the organization."""
    service = OrganizationService(session)

    membership = await service.get_membership(membership_id, actor.organization_id)
    role_id = await service.resolve_role_id(actor, request_data.role)

    updated = await service.update_member_role(
        organization_id=actor.organization_id,
        member_user_id=membership.user_id,
        new_role_id=role_id,
        actor_id=actor.actor_id,
    )

    response = MembershipResponse.model_validate(updated)
    response.role = request_data.role

    return APIResponse(
        data=response,
        message="Member role updated successfully",
    )


@router.delete(
    "/members/{membership_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_model=None,
    summary="Remove a member",
    dependencies=[Depends(require_permission("org.member.manage"))],
)
async def remove_member(
    membership_id: UUID,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    session: AsyncSession = Depends(get_db),
) -> None:
    """Remove a member from the organization."""
    service = OrganizationService(session)

    membership = await service.get_membership(membership_id, actor.organization_id)

    await service.remove_member(
        organization_id=actor.organization_id,
        member_user_id=membership.user_id,
    )


@router.post(
    "/{organization_id}/invite",
    response_model=APIResponse[InviteResponse],
    summary="Invite a member",
    dependencies=[Depends(require_permission("org.member.manage"))],
)
async def invite_member(
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    request_data: InviteMemberRequest,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[InviteResponse]:
    """Invite a user to join the organization."""
    service = OrganizationService(session)

    target_user = None
    if request_data.email:
        target_user = await service.user_repo.get_by_email(request_data.email)
    elif request_data.phone_number:
        target_user = await service.user_repo.get_by_phone(request_data.phone_number)

    if target_user:
        role_id = await service.resolve_role_id(actor, request_data.role)
        membership = await service.add_member(
            organization_id=organization_id,
            member_user_id=target_user.id,
            role_id=role_id,
            actor_id=actor.actor_id,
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

    logger.info(
        "invitation_sent",
        org_id=str(organization_id),
        email=request_data.email,
        phone=request_data.phone_number,
    )

    return APIResponse(
        data=InviteResponse(
            message="Invitation sent",
            user_exists=False,
        ),
        message="Invitation sent successfully",
    )