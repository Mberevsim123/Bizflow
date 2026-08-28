"""Organization module business logic layer.

Handles organization management, membership, and branch/warehouse domain logic.

Role ownership: this service creates and deactivates membership LINKS
(who belongs to which organization) but does not decide, store, or
mutate what role a membership carries. Every place that used to write
or read `membership.role` delegates to AccessService's API:
- create_organization() calls AccessService.bootstrap_organization_roles_and_owner(),
  which seeds default tenant roles ('owner', 'admin', 'manager', 'member') and grants
  full authority to the organization creator without triggering cyclic authorization deadlocks.
- add_member() / update_member_role() call AccessService.assign_role_to_user(actor, target_user_id, role_id, ...),
  which requires the ACTING user identity (actor_id) and a resolved role UUID.
"""

from __future__ import annotations

import re
import uuid
from typing import Optional, Tuple
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import (
    ConflictError,
    ResourceNotFoundError,
    ValidationError,
)
from app.core.logging import get_logger
from app.modules.access.models import ScopeType
from app.modules.access.service import AccessService, ActorContext
from app.modules.identity.repository import UserRepository
from app.modules.organization.models import Branch, Organization, OrganizationMembership, Warehouse
from app.modules.organization.repository import (
    BranchRepository,
    MembershipRepository,
    OrganizationRepository,
    WarehouseRepository,
)

logger = get_logger(__name__)


class OrganizationService:
    """Organization service handling domain logic and business invariants."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize the organization service."""
        self.session = session
        self.org_repo = OrganizationRepository(session)
        self.branch_repo = BranchRepository(session)
        self.warehouse_repo = WarehouseRepository(session)
        self.membership_repo = MembershipRepository(session)
        self.user_repo = UserRepository(session)
        self._access_service = AccessService(session)

    # ===== Membership & Access Checks =====

    async def user_has_access(self, user_id: UUID, organization_id: UUID) -> bool:
        """Check if a user is an active member of an organization."""
        membership = await self.membership_repo.get_by_user_and_org(
            user_id=user_id,
            organization_id=organization_id,
        )
        return membership is not None and getattr(membership, "is_active", True)

    # ===== Organization Management =====

    async def create_organization(
        self,
        name: str,
        created_by: UUID,
        slug: Optional[str] = None,
        description: Optional[str] = None,
        settings: Optional[dict] = None,
    ) -> Organization:
        """Create a new organization and bootstrap its default roles and primary owner assignment."""
        if slug is None:
            slug = self._generate_slug(name)

        existing = await self.org_repo.get_by_slug(slug)
        if existing:
            slug = f"{slug}-{str(uuid.uuid4())[:8]}"

        org = await self.org_repo.create(
            name=name,
            slug=slug,
            description=description,
            created_by=created_by,
            settings=settings,
        )

        # Domain rule: the creator becomes the organization's first active member link
        await self.membership_repo.create(
            user_id=created_by,
            organization_id=org.id,
        )

        # Bootstrap default tenant roles ('owner', 'admin', 'manager', 'member')
        # and assign 'owner' role to creator via privileged system execution
        await self._access_service.bootstrap_organization_roles_and_owner(
            organization_id=org.id,
            user_id=created_by,
        )

        # Domain Rule: Initialize default primary warehouse
        await self.warehouse_repo.create(
            organization_id=org.id,
            name="Main Warehouse",
            code="MAIN",
            is_default=True,
            type="physical",
        )

        logger.info(
            "organization_created",
            org_id=str(org.id),
            created_by=str(created_by),
        )
        return org

    async def get_organization(self, org_id: UUID) -> Organization:
        """Get an organization by ID."""
        return await self.org_repo.get_by_id_or_raise(org_id)

    async def get_organization_by_slug(self, slug: str) -> Organization:
        """Get an organization by slug."""
        return await self.org_repo.get_by_slug_or_raise(slug)

    async def get_user_organizations(self, user_id: UUID) -> list[Organization]:
        """Get all active organizations a user is a member of."""
        return await self.org_repo.get_active_by_user_id(user_id)

    async def update_organization(
        self,
        org_id: UUID,
        **kwargs,
    ) -> Organization:
        """Update an organization."""
        org = await self.org_repo.get_by_id_or_raise(org_id)
        return await self.org_repo.update(org, **kwargs)

    async def delete_organization(self, org_id: UUID) -> None:
        """Soft delete an organization."""
        org = await self.org_repo.get_by_id_or_raise(org_id)
        await self.org_repo.soft_delete(org)

    # ===== Branch Management =====

    async def create_branch(
        self,
        organization_id: UUID,
        **kwargs,
    ) -> Branch:
        """Create a new branch."""
        await self.org_repo.get_by_id_or_raise(organization_id)
        return await self.branch_repo.create(organization_id=organization_id, **kwargs)

    async def get_branch(self, branch_id: UUID, organization_id: UUID) -> Branch:
        """Get a branch by ID with tenant isolation check."""
        return await self.branch_repo.get_by_id_and_org_or_raise(branch_id, organization_id)

    async def get_organization_branches(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        include_inactive: bool = False,
    ) -> Tuple[list[Branch], int]:
        """Get all branches for an organization."""
        return await self.branch_repo.get_by_organization(
            organization_id, limit, offset, include_inactive=include_inactive
        )

    async def update_branch(
        self,
        branch_id: UUID,
        organization_id: UUID,
        **kwargs,
    ) -> Branch:
        """Update a branch enforcing tenant isolation."""
        branch = await self.branch_repo.get_by_id_and_org_or_raise(branch_id, organization_id)
        return await self.branch_repo.update(branch, **kwargs)

    # ===== Warehouse Management =====

    async def create_warehouse(
        self,
        organization_id: UUID,
        **kwargs,
    ) -> Warehouse:
        """Create a new warehouse."""
        await self.org_repo.get_by_id_or_raise(organization_id)
        return await self.warehouse_repo.create(
            organization_id=organization_id,
            **kwargs,
        )

    async def get_warehouse(self, warehouse_id: UUID, organization_id: UUID) -> Warehouse:
        """Get a warehouse by ID enforcing tenant isolation."""
        return await self.warehouse_repo.get_by_id_and_org_or_raise(warehouse_id, organization_id)

    async def get_organization_warehouses(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        include_inactive: bool = False,
    ) -> Tuple[list[Warehouse], int]:
        """Get all warehouses for an organization."""
        return await self.warehouse_repo.get_by_organization(
            organization_id, limit, offset, include_inactive=include_inactive
        )

    async def update_warehouse(
        self,
        warehouse_id: UUID,
        organization_id: UUID,
        **kwargs,
    ) -> Warehouse:
        """Update a warehouse enforcing tenant isolation."""
        warehouse = await self.warehouse_repo.get_by_id_and_org_or_raise(warehouse_id, organization_id)
        return await self.warehouse_repo.update(warehouse, **kwargs)

    # ===== Membership Management =====

    async def get_membership_role_code(self, actor: ActorContext, user_id: UUID) -> str | None:
        """Resolve a member's primary organization-scope role code for display."""
        assignments, _ = await self._access_service.list_assignments_for_user(
            actor=actor,
            user_id=user_id,
            active_only=True,
            limit=10,
            offset=0,
        )
        for assignment in assignments:
            if assignment.scope_type == ScopeType.ORGANIZATION:
                role, _ = await self._access_service.get_role_detail(actor, assignment.role_id)
                return role.code
        return None

    async def get_membership(self, membership_id: UUID, organization_id: UUID) -> OrganizationMembership:
        """Get a membership by ID, enforcing that it belongs to `organization_id`."""
        membership = await self.membership_repo.get_by_id_or_raise(membership_id)
        if membership.organization_id != organization_id:
            raise ResourceNotFoundError("Membership", str(membership_id))
        return membership

    async def resolve_role_id(self, actor: ActorContext, role_code: str) -> UUID:
        """Resolve a role code (e.g. 'member', 'owner') to the Role UUID required by AccessService."""
        roles, _ = await self._access_service.list_organization_roles(
            actor=actor,
            include_system_roles=False,
            active_only=True,
            limit=200,
            offset=0,
        )
        norm_code = role_code.strip().lower()
        for role in roles:
            if role.code == norm_code:
                return role.id
        raise ValidationError(f"Unknown role code '{role_code}' in this organization.")

    async def add_member(
        self,
        organization_id: UUID,
        member_user_id: UUID,
        role_id: UUID,
        actor_id: UUID,
    ) -> OrganizationMembership:
        """Add a member to an organization and assign them a role via AccessService."""
        await self.org_repo.get_by_id_or_raise(organization_id)

        target_user = await self.user_repo.get_by_id(member_user_id)
        if target_user is None:
            raise ResourceNotFoundError("User", str(member_user_id))

        existing = await self.membership_repo.get_by_user_and_org(
            member_user_id, organization_id
        )
        if existing:
            if existing.is_active:
                raise ConflictError("User is already a member of this organization")
            existing.accept_invitation()
            await self.session.flush()
            membership = existing
        else:
            membership = await self.membership_repo.create(
                user_id=member_user_id,
                organization_id=organization_id,
            )

        await self._access_service.assign_role_to_user(
            actor=ActorContext(actor_id=actor_id, organization_id=organization_id),
            target_user_id=member_user_id,
            role_id=role_id,
            scope_type=ScopeType.ORGANIZATION,
        )

        return membership

    async def remove_member(
        self,
        organization_id: UUID,
        member_user_id: UUID,
    ) -> None:
        """Deactivate a member's link to an organization."""
        await self.org_repo.get_by_id_or_raise(organization_id)

        membership = await self.membership_repo.get_by_user_and_org(
            member_user_id, organization_id
        )
        if membership is None:
            raise ResourceNotFoundError("Membership", str(member_user_id))

        await self.membership_repo.deactivate(membership)

    async def update_member_role(
        self,
        organization_id: UUID,
        member_user_id: UUID,
        new_role_id: UUID,
        actor_id: UUID,
    ) -> OrganizationMembership:
        """Update a member's assigned role via AccessService."""
        await self.org_repo.get_by_id_or_raise(organization_id)

        membership = await self.membership_repo.get_by_user_and_org(
            member_user_id, organization_id
        )
        if membership is None:
            raise ResourceNotFoundError("Membership", str(member_user_id))

        await self._access_service.assign_role_to_user(
            actor=ActorContext(actor_id=actor_id, organization_id=organization_id),
            target_user_id=member_user_id,
            role_id=new_role_id,
            scope_type=ScopeType.ORGANIZATION,
        )

        return membership

    # ===== Utilities =====

    def _generate_slug(self, name: str) -> str:
        """Generate a URL-friendly slug from a name."""
        slug = re.sub(r'[^a-zA-Z0-9-]', '', name.lower().replace(' ', '-'))
        return slug or "org"