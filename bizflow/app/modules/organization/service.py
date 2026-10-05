"""Organization module business logic layer.

Coordinates organization, branch, warehouse, membership, identity, and Access
operations while keeping persistence inside repositories and authorization
truth inside Access.

Transaction policy
------------------
Repositories and this service may flush, but they do not commit. The request
or application Unit of Work owns the final commit/rollback. Operations that
translate database integrity errors use SAVEPOINTs (`begin_nested`) so a
friendly domain conflict can be raised without invalidating the surrounding
transaction.

Authorization ownership
-----------------------
OrganizationMembership answers WHO belongs to WHICH organization. Access owns
WHAT that membership may do. This service never stores or derives authority
from a membership role column; role facts and mutations go through
AccessService.
"""

from __future__ import annotations

import re
import uuid
from collections.abc import Awaitable, Callable
from typing import Any, TypeVar
from uuid import UUID

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import (
    ConflictError,
    ForbiddenError,
    ResourceNotFoundError,
    ValidationError,
)
from app.core.logging import get_logger
from app.modules.access.models import ScopeType
from app.modules.access.service import AccessService, ActorContext
from app.modules.identity.repository import UserRepository
from app.modules.organization.models import (
    Branch,
    Organization,
    OrganizationMembership,
    Warehouse,
    normalize_slug,
)
from app.modules.organization.repository import (
    BranchRepository,
    MembershipRepository,
    OrganizationRepository,
    WarehouseRepository,
)

logger = get_logger(__name__)

T = TypeVar("T")


class OrganizationService:
    """Coordinate organization-domain use cases and cross-entity invariants."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.org_repo = OrganizationRepository(session)
        self.branch_repo = BranchRepository(session)
        self.warehouse_repo = WarehouseRepository(session)
        self.membership_repo = MembershipRepository(session)
        self.user_repo = UserRepository(session)
        self._access_service = AccessService(session)

    # ------------------------------------------------------------------
    # Membership / tenant checks
    # ------------------------------------------------------------------

    async def has_active_membership(self, user_id: UUID, organization_id: UUID) -> bool:
        """Return whether `user_id` currently has an active tenant membership."""
        return (
            await self.membership_repo.get_by_user_and_org(
                user_id=user_id,
                organization_id=organization_id,
            )
            is not None
        )

    async def user_has_access(self, user_id: UUID, organization_id: UUID) -> bool:
        """Backward-compatible alias for active membership, not authorization.

        Prefer :meth:`has_active_membership`. Permission checks belong to
        AccessService and route permission dependencies.
        """
        return await self.has_active_membership(user_id, organization_id)

    # ------------------------------------------------------------------
    # Organization management
    # ------------------------------------------------------------------

    async def create_organization(
        self,
        name: str,
        created_by: UUID,
        slug: str | None = None,
        description: str | None = None,
        settings: dict | None = None,
    ) -> Organization:
        """Create a complete organization aggregate.

        The caller's surrounding transaction makes organization creation,
        creator membership, Access bootstrap, owner assignment, and default
        warehouse creation atomic as one business use case.
        """
        creator = await self.user_repo.get_by_id(created_by)
        if creator is None:
            raise ResourceNotFoundError("User", str(created_by))

        candidate_slug = normalize_slug(slug) if slug is not None else self._generate_slug(name)
        if await self.org_repo.exists_by_slug(candidate_slug):
            candidate_slug = self._slug_with_suffix(candidate_slug)

        async def create_org() -> Organization:
            return await self.org_repo.create(
                name=name,
                slug=candidate_slug,
                description=description,
                created_by=created_by,
                settings=settings,
            )

        org = await self._integrity_guard(
            create_org,
            conflict_message="An organization with this slug already exists",
            event="organization_create_conflict",
        )

        await self._integrity_guard(
            lambda: self.membership_repo.create(
                user_id=created_by,
                organization_id=org.id,
            ),
            conflict_message="Organization creator already has an active membership",
            event="organization_creator_membership_conflict",
        )

        await self._access_service.bootstrap_organization_roles_and_owner(
            organization_id=org.id,
            user_id=created_by,
        )

        await self._integrity_guard(
            lambda: self.warehouse_repo.create(
                organization_id=org.id,
                name="Main Warehouse",
                code="MAIN",
                is_default=True,
                type="physical",
            ),
            conflict_message="Could not initialize the organization's default warehouse",
            event="organization_default_warehouse_conflict",
        )

        logger.info(
            "organization_created",
            org_id=str(org.id),
            created_by=str(created_by),
        )
        return org

    async def get_organization(self, org_id: UUID) -> Organization:
        """Load an organization by ID for an already-authorized caller."""
        return await self.org_repo.get_by_id_or_raise(org_id)

    async def get_organization_detail(
        self,
        organization_id: UUID,
        actor: ActorContext,
        limit: int = 100,
        offset: int = 0,
    ) -> tuple[Organization, list[OrganizationMembership], list[Branch], list[Warehouse]]:
        """Load the active tenant aggregate without crossing actor boundaries."""
        self._assert_actor_tenant(actor, organization_id)
        org = await self.org_repo.get_by_id_or_raise(organization_id)
        memberships, _ = await self.membership_repo.get_by_organization(
            organization_id=organization_id,
            limit=limit,
            offset=offset,
        )
        branches, _ = await self.branch_repo.get_by_organization(
            organization_id=organization_id,
            limit=limit,
            offset=offset,
        )
        warehouses, _ = await self.warehouse_repo.get_by_organization(
            organization_id=organization_id,
            limit=limit,
            offset=offset,
        )
        return org, memberships, branches, warehouses

    async def get_organization_by_slug(self, slug: str) -> Organization:
        """Load an organization by normalized slug for an authorized/internal caller."""
        return await self.org_repo.get_by_slug_or_raise(slug)

    async def get_user_organizations(self, user_id: UUID) -> list[Organization]:
        """Return active organizations for a specific user."""
        return await self.org_repo.get_active_by_user_id(user_id)

    async def get_visible_organizations_for_actor(self, actor: ActorContext) -> list[Organization]:
        """Return organizations discoverable from the actor's current tenant session."""
        if not await self.has_active_membership(actor.actor_id, actor.organization_id):
            raise ForbiddenError("Actor is not an active member of the current organization.")

        active_org = await self.org_repo.get_by_id_or_raise(actor.organization_id)
        can_switch = await self._access_service.check_permission(
            actor=actor,
            permission_code="org.organization.switch",
        )
        if not can_switch:
            return [active_org]

        return await self.org_repo.get_active_by_user_and_business_scope(
            user_id=actor.actor_id,
            business_scope_id=active_org.business_scope_id,
        )

    async def update_organization(self, org_id: UUID, **changes: Any) -> Organization:
        """Update mutable organization fields for an already-authorized caller."""
        org = await self.org_repo.get_by_id_or_raise(org_id)

        slug = changes.get("slug")
        if slug is not None:
            existing = await self.org_repo.get_by_slug(slug)
            if existing is not None and existing.id != org.id:
                raise ConflictError("An organization with this slug already exists")

        return await self._integrity_guard(
            lambda: self.org_repo.update(org, **changes),
            conflict_message="Organization update conflicts with an existing record",
            event="organization_update_conflict",
        )

    async def delete_organization(self, org_id: UUID) -> None:
        """Soft-delete an organization for an already-authorized caller."""
        org = await self.org_repo.get_by_id_or_raise(org_id)
        await self.org_repo.soft_delete(org)

    # ------------------------------------------------------------------
    # Branch management
    # ------------------------------------------------------------------

    async def create_branch(self, organization_id: UUID, **data: Any) -> Branch:
        """Create a tenant branch while preserving HQ state invariants."""
        await self.org_repo.get_by_id_or_raise(organization_id)
        self._validate_required_key(data, "code", entity="branch")
        self._validate_required_key(data, "name", entity="branch")

        if data.get("is_headquarters") is True and data.get("is_active", True) is False:
            raise ValidationError("An inactive branch cannot be the organization headquarters.")

        if await self.branch_repo.exists_by_code(organization_id, data["code"]):
            raise ConflictError("A branch with this code already exists in this organization")

        return await self._integrity_guard(
            lambda: self.branch_repo.create(organization_id=organization_id, **data),
            conflict_message="A branch with this code already exists in this organization",
            event="branch_create_conflict",
        )

    async def get_branch(self, branch_id: UUID, organization_id: UUID) -> Branch:
        """Load a branch while enforcing tenant isolation in SQL."""
        return await self.branch_repo.get_by_id_and_org_or_raise(branch_id, organization_id)

    async def get_organization_branches(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        include_inactive: bool = False,
    ) -> tuple[list[Branch], int]:
        return await self.branch_repo.get_by_organization(
            organization_id,
            limit,
            offset,
            include_inactive=include_inactive,
        )

    async def update_branch(
        self,
        branch_id: UUID,
        organization_id: UUID,
        **changes: Any,
    ) -> Branch:
        """Update a branch with tenant, uniqueness, and lifecycle invariants."""
        branch = await self.branch_repo.get_by_id_and_org_or_raise(branch_id, organization_id)

        new_code = changes.get("code")
        if new_code is not None:
            existing = await self.branch_repo.get_by_code(organization_id, new_code)
            if existing is not None and existing.id != branch.id:
                raise ConflictError("A branch with this code already exists in this organization")

        if changes.get("is_active") is False:
            changes["is_headquarters"] = False
        elif changes.get("is_headquarters") is True and not branch.is_active and "is_active" not in changes:
            raise ValidationError("Activate the branch before making it headquarters.")

        return await self._integrity_guard(
            lambda: self.branch_repo.update(branch, **changes),
            conflict_message="Branch update conflicts with an existing tenant record",
            event="branch_update_conflict",
        )

    async def set_branch_headquarters(self, branch_id: UUID, organization_id: UUID) -> Branch:
        """Promote an active branch to the tenant's single headquarters."""
        branch = await self.branch_repo.get_by_id_and_org_or_raise(branch_id, organization_id)
        if not branch.is_active:
            raise ValidationError("An inactive branch cannot be headquarters.")
        return await self.branch_repo.set_headquarters_atomic(branch)

    async def delete_branch(self, branch_id: UUID, organization_id: UUID) -> None:
        """Deactivate a branch and detach its warehouses without deleting history."""
        branch = await self.branch_repo.get_by_id_and_org_or_raise(branch_id, organization_id)
        await self.branch_repo.soft_delete(branch)

    # ------------------------------------------------------------------
    # Warehouse management
    # ------------------------------------------------------------------

    async def create_warehouse(self, organization_id: UUID, **data: Any) -> Warehouse:
        """Create a tenant warehouse with branch and default-state validation."""
        await self.org_repo.get_by_id_or_raise(organization_id)
        self._validate_required_key(data, "code", entity="warehouse")
        self._validate_required_key(data, "name", entity="warehouse")

        if data.get("is_default") is True and data.get("is_active", True) is False:
            raise ValidationError("An inactive warehouse cannot be the default warehouse.")

        branch_id = data.get("branch_id")
        if branch_id is not None:
            await self._require_active_branch(branch_id, organization_id)

        if await self.warehouse_repo.exists_by_code(organization_id, data["code"]):
            raise ConflictError("A warehouse with this code already exists in this organization")

        return await self._integrity_guard(
            lambda: self.warehouse_repo.create(organization_id=organization_id, **data),
            conflict_message="A warehouse with this code already exists in this organization",
            event="warehouse_create_conflict",
        )

    async def get_warehouse(self, warehouse_id: UUID, organization_id: UUID) -> Warehouse:
        """Load a warehouse while enforcing tenant isolation in SQL."""
        return await self.warehouse_repo.get_by_id_and_org_or_raise(warehouse_id, organization_id)

    async def get_organization_warehouses(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        include_inactive: bool = False,
    ) -> tuple[list[Warehouse], int]:
        return await self.warehouse_repo.get_by_organization(
            organization_id,
            limit,
            offset,
            include_inactive=include_inactive,
        )

    async def update_warehouse(
        self,
        warehouse_id: UUID,
        organization_id: UUID,
        **changes: Any,
    ) -> Warehouse:
        """Update a warehouse with tenant, branch, and singleton invariants."""
        warehouse = await self.warehouse_repo.get_by_id_and_org_or_raise(
            warehouse_id,
            organization_id,
        )

        new_code = changes.get("code")
        if new_code is not None:
            existing = await self.warehouse_repo.get_by_code(organization_id, new_code)
            if existing is not None and existing.id != warehouse.id:
                raise ConflictError("A warehouse with this code already exists in this organization")

        if "branch_id" in changes and changes["branch_id"] is not None:
            await self._require_active_branch(changes["branch_id"], organization_id)

        if changes.get("is_active") is False:
            changes["is_default"] = False
        elif changes.get("is_default") is True and not warehouse.is_active and "is_active" not in changes:
            raise ValidationError("Activate the warehouse before making it the default warehouse.")

        return await self._integrity_guard(
            lambda: self.warehouse_repo.update(warehouse, **changes),
            conflict_message="Warehouse update conflicts with an existing tenant record",
            event="warehouse_update_conflict",
        )

    async def set_default_warehouse(self, warehouse_id: UUID, organization_id: UUID) -> Warehouse:
        """Promote an active warehouse to the tenant's single default warehouse."""
        warehouse = await self.warehouse_repo.get_by_id_and_org_or_raise(
            warehouse_id,
            organization_id,
        )
        if not warehouse.is_active:
            raise ValidationError("An inactive warehouse cannot be the default warehouse.")
        return await self.warehouse_repo.set_default_atomic(warehouse)

    async def delete_warehouse(self, warehouse_id: UUID, organization_id: UUID) -> None:
        """Deactivate a warehouse while preserving historical records."""
        warehouse = await self.warehouse_repo.get_by_id_and_org_or_raise(
            warehouse_id,
            organization_id,
        )
        await self.warehouse_repo.soft_delete(warehouse)

    # ------------------------------------------------------------------
    # Membership management
    # ------------------------------------------------------------------

    async def get_membership_role_code(self, actor: ActorContext, user_id: UUID) -> str | None:
        """Resolve the user's effective organization role code without N+1 lookups."""
        role_codes = await self._access_service.get_effective_organization_role_codes_for_users(
            actor=actor,
            user_ids={user_id},
        )
        return role_codes.get(user_id)

    async def get_memberships_with_users(
        self,
        organization_id: UUID,
        actor: ActorContext,
        limit: int = 100,
        offset: int = 0,
        include_inactive: bool = False,
    ) -> tuple[list[tuple[OrganizationMembership, str | None, object | None]], int]:
        """Return memberships enriched in bulk with user and Access role data."""
        self._assert_actor_tenant(actor, organization_id)
        memberships, total = await self.membership_repo.get_by_organization(
            organization_id=organization_id,
            limit=limit,
            offset=offset,
            include_inactive=include_inactive,
        )
        if not memberships:
            return [], total

        user_ids = {membership.user_id for membership in memberships}
        users_by_id = await self.user_repo.get_by_ids(user_ids)
        role_codes_by_user_id = (
            await self._access_service.get_effective_organization_role_codes_for_users(
                actor=actor,
                user_ids=user_ids,
            )
        )
        enriched = [
            (
                membership,
                role_codes_by_user_id.get(membership.user_id),
                users_by_id.get(membership.user_id),
            )
            for membership in memberships
        ]
        return enriched, total

    async def get_membership(
        self,
        membership_id: UUID,
        organization_id: UUID,
    ) -> OrganizationMembership:
        """Load a membership with the tenant predicate enforced in SQL."""
        return await self.membership_repo.get_by_id_and_org_or_raise(
            membership_id,
            organization_id,
        )

    async def resolve_role_id(self, actor: ActorContext, role_code: str) -> UUID:
        """Resolve an active organization role code through Access."""
        normalized = role_code.strip().lower()
        if not normalized:
            raise ValidationError("Role code cannot be empty.")

        roles, _ = await self._access_service.list_organization_roles(
            actor=actor,
            include_system_roles=False,
            active_only=True,
            limit=200,
            offset=0,
        )
        for role in roles:
            if role.code == normalized:
                return role.id
        raise ValidationError(f"Unknown role code '{role_code}' in this organization.")

    async def add_member(
        self,
        organization_id: UUID,
        member_user_id: UUID,
        role_id: UUID,
        actor_id: UUID,
    ) -> OrganizationMembership:
        """Create a new active membership and assign an Access-owned role.

        Inactive memberships are historical records. Re-adding a former member
        creates a new active membership instead of mutating history.
        """
        await self.org_repo.get_by_id_or_raise(organization_id)
        actor = ActorContext(actor_id=actor_id, organization_id=organization_id)

        target_user = await self.user_repo.get_by_id(member_user_id)
        if target_user is None:
            raise ResourceNotFoundError("User", str(member_user_id))

        if await self.membership_repo.exists_active(member_user_id, organization_id):
            raise ConflictError("User is already a member of this organization")

        membership = await self._integrity_guard(
            lambda: self.membership_repo.create(
                user_id=member_user_id,
                organization_id=organization_id,
            ),
            conflict_message="User is already a member of this organization",
            event="membership_create_conflict",
        )

        await self._access_service.assign_role_to_user(
            actor=actor,
            target_user_id=member_user_id,
            role_id=role_id,
            scope_type=ScopeType.ORGANIZATION,
        )
        return membership

    async def invite_member(
        self,
        organization_id: UUID,
        email: str | None,
        phone_number: str | None,
        role_code: str,
        actor: ActorContext,
    ) -> tuple[OrganizationMembership | None, object | None]:
        """Resolve an existing user by one identifier and add them to the tenant.

        If no user exists yet, no fake membership is created because membership
        requires a user ID. External invitation persistence/delivery belongs to
        a dedicated invitation workflow/entity.
        """
        self._assert_actor_tenant(actor, organization_id)
        self._validate_invitation_identifier(email=email, phone_number=phone_number)

        target_user = None
        if email is not None:
            target_user = await self.user_repo.get_by_email(email.strip().lower())
        elif phone_number is not None:
            target_user = await self.user_repo.get_by_phone(phone_number.strip())

        if target_user is None:
            logger.info(
                "organization_invitation_requires_external_invite",
                org_id=str(organization_id),
                identifier_type="email" if email is not None else "phone",
            )
            return None, None

        role_id = await self.resolve_role_id(actor, role_code)
        membership = await self.add_member(
            organization_id=organization_id,
            member_user_id=target_user.id,
            role_id=role_id,
            actor_id=actor.actor_id,
        )
        return membership, target_user

    async def remove_member(
        self,
        organization_id: UUID,
        member_user_id: UUID,
        actor_id: UUID,
    ) -> None:
        """Revoke tenant Access assignments and deactivate membership atomically."""
        actor = ActorContext(actor_id=actor_id, organization_id=organization_id)
        membership = await self.membership_repo.get_by_user_and_org(
            member_user_id,
            organization_id,
        )
        if membership is None:
            raise ResourceNotFoundError("Membership", str(member_user_id))

        # Serialize last-owner decisions on one tenant row so two concurrent
        # demotions/removals cannot both observe the same owner count.
        await self.org_repo.lock_by_id(organization_id)
        await self._ensure_member_can_lose_owner_role(
            organization_id=organization_id,
            member_user_id=member_user_id,
        )

        await self._access_service.revoke_effective_organization_assignments_for_user(
            actor=actor,
            target_user_id=member_user_id,
        )
        await self.membership_repo.deactivate(membership)

    async def update_member_role(
        self,
        organization_id: UUID,
        member_user_id: UUID,
        new_role_id: UUID,
        actor_id: UUID,
    ) -> OrganizationMembership:
        """Replace a member's organization role while preserving last-owner safety."""
        actor = ActorContext(actor_id=actor_id, organization_id=organization_id)
        membership = await self.membership_repo.get_by_user_and_org(
            member_user_id,
            organization_id,
        )
        if membership is None:
            raise ResourceNotFoundError("Membership", str(member_user_id))

        new_role_code = await self._get_role_code_for_assignment(actor, new_role_id)
        if new_role_code != "owner":
            await self.org_repo.lock_by_id(organization_id)
            await self._ensure_member_can_lose_owner_role(
                organization_id=organization_id,
                member_user_id=member_user_id,
            )

        await self._access_service.revoke_effective_organization_assignments_for_user(
            actor=actor,
            target_user_id=member_user_id,
            exclude_role_ids={new_role_id},
        )
        await self._access_service.assign_role_to_user(
            actor=actor,
            target_user_id=member_user_id,
            role_id=new_role_id,
            scope_type=ScopeType.ORGANIZATION,
        )
        return membership

    async def _get_role_code_for_assignment(self, actor: ActorContext, role_id: UUID) -> str:
        """Resolve role truth through Access rather than Organization tables."""
        role, _ = await self._access_service.get_role_detail(actor, role_id)
        return role.code

    async def _ensure_member_can_lose_owner_role(
        self,
        organization_id: UUID,
        member_user_id: UUID,
    ) -> None:
        """Reject a transition that would leave the tenant without an owner.

        Caller must hold the organization row lock before invoking this method
        for a mutating owner transition.
        """
        is_owner = await self._access_service.user_has_organization_role_code(
            user_id=member_user_id,
            organization_id=organization_id,
            role_code="owner",
        )
        if not is_owner:
            return

        owner_count = await self._access_service.count_effective_organization_role_holders(
            organization_id=organization_id,
            role_code="owner",
        )
        if owner_count <= 1:
            raise ForbiddenError("Cannot remove or demote the last organization owner.")

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    async def _integrity_guard(
        self,
        operation: Callable[[], Awaitable[T]],
        *,
        conflict_message: str,
        event: str,
    ) -> T:
        """Translate database integrity races without poisoning outer transaction.

        A nested transaction creates a SAVEPOINT. If `flush()` raises an
        IntegrityError, only that SAVEPOINT is rolled back; the request-level
        transaction remains usable long enough to raise a clean domain error.
        """
        try:
            async with self.session.begin_nested():
                return await operation()
        except IntegrityError as exc:
            logger.warning(event)
            raise ConflictError(conflict_message) from exc

    async def _require_active_branch(self, branch_id: UUID, organization_id: UUID) -> Branch:
        branch = await self.branch_repo.get_by_id_and_org_or_raise(branch_id, organization_id)
        if not branch.is_active:
            raise ValidationError("Warehouse cannot be assigned to an inactive branch.")
        return branch

    @staticmethod
    def _assert_actor_tenant(actor: ActorContext, organization_id: UUID) -> None:
        if actor.organization_id != organization_id:
            # Deliberately conceal cross-tenant existence.
            raise ResourceNotFoundError("Organization", str(organization_id))

    @staticmethod
    def _validate_required_key(data: dict[str, Any], key: str, *, entity: str) -> None:
        if key not in data or data[key] is None:
            raise ValidationError(f"{entity.capitalize()} {key} is required.")

    @staticmethod
    def _validate_invitation_identifier(
        *,
        email: str | None,
        phone_number: str | None,
    ) -> None:
        has_email = bool(email and email.strip())
        has_phone = bool(phone_number and phone_number.strip())
        if has_email == has_phone:
            raise ValidationError("Provide exactly one of email or phone_number.")

    @staticmethod
    def _generate_slug(name: str) -> str:
        """Generate a canonical slug candidate from an organization name."""
        if not isinstance(name, str) or not name.strip():
            raise ValidationError("Organization name cannot be empty.")
        candidate = re.sub(r"[^a-z0-9]+", "-", name.strip().lower()).strip("-") or "org"
        return normalize_slug(candidate)

    @staticmethod
    def _slug_with_suffix(slug: str) -> str:
        """Append a collision-resistant short suffix while preserving slug rules."""
        base = normalize_slug(slug)
        return normalize_slug(f"{base}-{uuid.uuid4().hex[:8]}")
