"""Organization module repository layer.

Database operations for organizations, branches, warehouses, and memberships.
Optimized for multi-tenant isolation, functional index alignment, and atomic state updates.

Membership role ownership: OrganizationMembership records WHO belongs to
WHICH organization — it is not the authority on WHAT role or permissions
that membership carries. Role assignment, role changes, and role-based
invariants (e.g. "an organization must always retain at least one
owner") belong to the Access module, which is the single authorization
authority per the Identity -> Organization -> Access architecture.
This repository must not read or write a role column, and must not
encode role-based business rules — doing so would duplicate RBAC logic
outside Access and re-create the exact drift that caused this crash
(the model's `create()` factory no longer accepts `role`, but this file
was still passing it).
"""
from typing import Any
from uuid import UUID

from sqlalchemy import exists, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.enums import OrganizationStatus
from app.core.exceptions import ConflictError, ResourceNotFoundError
from app.core.logging import get_logger
from app.modules.organization.models import (
    Branch,
    Organization,
    OrganizationMembership,
    Warehouse,
    normalize_code,
    normalize_slug,
)

logger = get_logger(__name__)


class OrganizationRepository:
    """Repository for Organization database operations."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize repository with an async database session."""
        self.session = session

    async def create(
        self,
        name: str,
        slug: str,
        description: str | None = None,
        created_by: UUID | None = None,
        settings: dict | None = None,
    ) -> Organization:
        """Create a new organization with slug normalization."""
        org = Organization.create(
            name=name,
            slug=slug,
            description=description,
            created_by=created_by,
            settings=settings,
        )
        self.session.add(org)
        await self.session.flush()
        logger.info("organization_created", org_id=str(org.id), name=org.name, slug=org.slug)
        return org

    async def get_by_id(self, org_id: UUID, include_deleted: bool = False) -> Organization | None:
        """Get organization by primary key ID."""
        stmt = select(Organization).where(Organization.id == org_id)
        if not include_deleted:
            stmt = stmt.where(Organization.deleted_at.is_(None))
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_id_or_raise(self, org_id: UUID) -> Organization:
        """Get organization by ID or raise ResourceNotFoundError."""
        org = await self.get_by_id(org_id)
        if org is None:
            raise ResourceNotFoundError("Organization", str(org_id))
        return org

    async def get_by_slug(self, slug: str, include_deleted: bool = False) -> Organization | None:
        """Get organization by slug using lower(slug) functional index."""
        norm_slug = normalize_slug(slug)
        stmt = select(Organization).where(func.lower(Organization.slug) == norm_slug)
        if not include_deleted:
            stmt = stmt.where(Organization.deleted_at.is_(None))
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_slug_or_raise(self, slug: str) -> Organization:
        """Get organization by slug or raise ResourceNotFoundError."""
        org = await self.get_by_slug(slug)
        if org is None:
            raise ResourceNotFoundError("Organization", slug)
        return org

    async def exists_by_slug(self, slug: str) -> bool:
        """Fast boolean existence check against lower(slug) active functional index."""
        norm_slug = normalize_slug(slug)
        stmt = select(
            exists().where(
                func.lower(Organization.slug) == norm_slug,
                Organization.deleted_at.is_(None),
            )
        )
        result = await self.session.execute(stmt)
        return bool(result.scalar())

    async def get_all(
        self,
        limit: int = 100,
        offset: int = 0,
        status: OrganizationStatus | None = None,
    ) -> tuple[list[Organization], int]:
        """Get paginated organizations and total count."""
        base_where = [Organization.deleted_at.is_(None)]
        if status:
            base_where.append(Organization.status == status)

        count_stmt = select(func.count()).select_from(Organization).where(*base_where)
        total = (await self.session.execute(count_stmt)).scalar() or 0

        query_stmt = (
            select(Organization)
            .where(*base_where)
            .order_by(Organization.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        result = await self.session.execute(query_stmt)
        return list(result.scalars().all()), total

    async def update(self, org: Organization, **kwargs: Any) -> Organization:
        """Update organization attributes using normalized setter routines."""
        updatable = {k: v for k, v in kwargs.items() if v is not None}

        if "slug" in updatable:
            org.slug = normalize_slug(updatable.pop("slug"))
        if "name" in updatable:
            org.name = updatable.pop("name").strip()

        for key, value in updatable.items():
            if hasattr(org, key):
                setattr(org, key, value)

        await self.session.flush()
        logger.info("organization_updated", org_id=str(org.id))
        return org

    async def soft_delete(self, org: Organization) -> None:
        """Soft delete an organization and deactivate all active memberships."""
        org.soft_delete()

        stmt = (
            update(OrganizationMembership)
            .where(
                OrganizationMembership.organization_id == org.id,
                OrganizationMembership.is_active.is_(True),
            )
            .values(is_active=False)
        )
        await self.session.execute(stmt)
        await self.session.flush()
        logger.info("organization_soft_deleted", org_id=str(org.id))

    async def get_active_by_user_id(self, user_id: UUID) -> list[Organization]:
        """Get list of all active organizations a user belongs to."""
        stmt = (
            select(Organization)
            .join(OrganizationMembership, OrganizationMembership.organization_id == Organization.id)
            .where(
                OrganizationMembership.user_id == user_id,
                OrganizationMembership.is_active.is_(True),
                Organization.deleted_at.is_(None),
                Organization.status == OrganizationStatus.ACTIVE,
            )
            .distinct()
            .order_by(Organization.name.asc())
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())


class BranchRepository:
    """Repository for Branch database operations."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize repository with an async database session."""
        self.session = session

    async def create(
        self,
        organization_id: UUID,
        name: str,
        code: str,
        is_headquarters: bool = False,
        **kwargs: Any,
    ) -> Branch:
        """Create a new branch for an organization."""
        if is_headquarters:
            await self._clear_existing_hq(organization_id)

        branch = Branch.create(
            organization_id=organization_id,
            name=name,
            code=code,
            is_headquarters=is_headquarters,
            **kwargs,
        )
        self.session.add(branch)
        await self.session.flush()
        logger.info("branch_created", branch_id=str(branch.id), org_id=str(organization_id), code=branch.code)
        return branch

    async def get_by_id_and_org(self, branch_id: UUID, organization_id: UUID) -> Branch | None:
        """Get a branch enforcing tenant isolation boundaries."""
        stmt = select(Branch).where(Branch.id == branch_id, Branch.organization_id == organization_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_id_and_org_or_raise(self, branch_id: UUID, organization_id: UUID) -> Branch:
        """Get branch enforcing tenant boundary or raise ResourceNotFoundError."""
        branch = await self.get_by_id_and_org(branch_id, organization_id)
        if branch is None:
            raise ResourceNotFoundError("Branch", str(branch_id))
        return branch

    async def get_by_code(self, organization_id: UUID, code: str) -> Branch | None:
        """Get branch by upper(code) index within an organization."""
        norm_code = normalize_code(code)
        stmt = select(Branch).where(
            Branch.organization_id == organization_id,
            func.upper(Branch.code) == norm_code,
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def exists_by_code(self, organization_id: UUID, code: str) -> bool:
        """Fast boolean existence check for branch code within a tenant."""
        norm_code = normalize_code(code)
        stmt = select(
            exists().where(
                Branch.organization_id == organization_id,
                func.upper(Branch.code) == norm_code,
            )
        )
        result = await self.session.execute(stmt)
        return bool(result.scalar())

    async def set_headquarters_atomic(self, branch: Branch) -> Branch:
        """Promote a branch to tenant Headquarters, clearing any previous HQ in one atomic SQL query."""
        await self._clear_existing_hq(branch.organization_id)
        branch.set_headquarters(True)
        await self.session.flush()
        logger.info("branch_promoted_to_hq", branch_id=str(branch.id), org_id=str(branch.organization_id))
        return branch

    async def _clear_existing_hq(self, organization_id: UUID) -> None:
        """Bulk unset HQ flag for all active branches in the organization."""
        stmt = (
            update(Branch)
            .where(
                Branch.organization_id == organization_id,
                Branch.is_headquarters.is_(True),
            )
            .values(is_headquarters=False)
        )
        await self.session.execute(stmt)

    async def get_by_organization(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        include_inactive: bool = False,
    ) -> tuple[list[Branch], int]:
        """Get tenant branches with pagination."""
        base_where = [Branch.organization_id == organization_id]
        if not include_inactive:
            base_where.append(Branch.is_active.is_(True))

        count_stmt = select(func.count()).select_from(Branch).where(*base_where)
        total = (await self.session.execute(count_stmt)).scalar() or 0

        query_stmt = (
            select(Branch)
            .where(*base_where)
            .order_by(Branch.is_headquarters.desc(), Branch.name.asc())
            .offset(offset)
            .limit(limit)
        )
        result = await self.session.execute(query_stmt)
        return list(result.scalars().all()), total

    async def update(self, branch: Branch, **kwargs: Any) -> Branch:
        """Update branch attributes with tenant safety."""
        updatable = {k: v for k, v in kwargs.items() if v is not None}

        if "is_headquarters" in updatable and updatable["is_headquarters"]:
            await self._clear_existing_hq(branch.organization_id)

        if "code" in updatable:
            branch.code = normalize_code(updatable.pop("code"))

        for key, value in updatable.items():
            if hasattr(branch, key):
                setattr(branch, key, value)

        await self.session.flush()
        logger.info("branch_updated", branch_id=str(branch.id))
        return branch

    async def soft_delete(self, branch: Branch) -> None:
        """Deactivate a branch and set associated warehouses branch_id to NULL."""
        branch.is_active = False
        branch.is_headquarters = False

        stmt = (
            update(Warehouse)
            .where(
                Warehouse.branch_id == branch.id,
                Warehouse.organization_id == branch.organization_id,
            )
            .values(branch_id=None)
        )
        await self.session.execute(stmt)
        await self.session.flush()
        logger.info("branch_deactivated", branch_id=str(branch.id))


class WarehouseRepository:
    """Repository for Warehouse database operations."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize repository with an async database session."""
        self.session = session

    async def create(
        self,
        organization_id: UUID,
        name: str,
        code: str,
        branch_id: UUID | None = None,
        is_default: bool = False,
        **kwargs: Any,
    ) -> Warehouse:
        """Create a new warehouse enforcing tenant branch ownership."""
        if branch_id:
            await self._verify_branch_belongs_to_org(branch_id, organization_id)

        if is_default:
            await self._clear_existing_default(organization_id)

        warehouse = Warehouse.create(
            organization_id=organization_id,
            name=name,
            code=code,
            branch_id=branch_id,
            is_default=is_default,
            **kwargs,
        )
        self.session.add(warehouse)
        await self.session.flush()
        logger.info("warehouse_created", warehouse_id=str(warehouse.id), org_id=str(organization_id), code=warehouse.code)
        return warehouse

    async def get_by_id_and_org(self, warehouse_id: UUID, organization_id: UUID) -> Warehouse | None:
        """Get warehouse enforcing tenant boundary."""
        stmt = select(Warehouse).where(
            Warehouse.id == warehouse_id,
            Warehouse.organization_id == organization_id,
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_id_and_org_or_raise(self, warehouse_id: UUID, organization_id: UUID) -> Warehouse:
        """Get warehouse enforcing tenant boundary or raise ResourceNotFoundError."""
        wh = await self.get_by_id_and_org(warehouse_id, organization_id)
        if wh is None:
            raise ResourceNotFoundError("Warehouse", str(warehouse_id))
        return wh

    async def get_by_code(self, organization_id: UUID, code: str) -> Warehouse | None:
        """Get warehouse by upper(code) within an organization."""
        norm_code = normalize_code(code)
        stmt = select(Warehouse).where(
            Warehouse.organization_id == organization_id,
            func.upper(Warehouse.code) == norm_code,
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def exists_by_code(self, organization_id: UUID, code: str) -> bool:
        """Fast boolean check for warehouse code within an organization."""
        norm_code = normalize_code(code)
        stmt = select(
            exists().where(
                Warehouse.organization_id == organization_id,
                func.upper(Warehouse.code) == norm_code,
            )
        )
        result = await self.session.execute(stmt)
        return bool(result.scalar())

    async def set_default_atomic(self, warehouse: Warehouse) -> Warehouse:
        """Promote a warehouse to tenant Default in one atomic SQL operation."""
        await self._clear_existing_default(warehouse.organization_id)
        warehouse.set_default(True)
        await self.session.flush()
        logger.info("warehouse_promoted_to_default", warehouse_id=str(warehouse.id), org_id=str(warehouse.organization_id))
        return warehouse

    async def _clear_existing_default(self, organization_id: UUID) -> None:
        """Bulk unset default flag for all active warehouses in the organization."""
        stmt = (
            update(Warehouse)
            .where(
                Warehouse.organization_id == organization_id,
                Warehouse.is_default.is_(True),
            )
            .values(is_default=False)
        )
        await self.session.execute(stmt)

    async def _verify_branch_belongs_to_org(self, branch_id: UUID, organization_id: UUID) -> None:
        """Verify that branch_id belongs to organization_id."""
        stmt = select(
            exists().where(
                Branch.id == branch_id,
                Branch.organization_id == organization_id,
            )
        )
        result = await self.session.execute(stmt)
        if not bool(result.scalar()):
            raise ConflictError("Target branch does not belong to this organization")

    async def get_by_organization(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        include_inactive: bool = False,
    ) -> tuple[list[Warehouse], int]:
        """Get tenant warehouses with pagination."""
        base_where = [Warehouse.organization_id == organization_id]
        if not include_inactive:
            base_where.append(Warehouse.is_active.is_(True))

        count_stmt = select(func.count()).select_from(Warehouse).where(*base_where)
        total = (await self.session.execute(count_stmt)).scalar() or 0

        query_stmt = (
            select(Warehouse)
            .where(*base_where)
            .order_by(Warehouse.is_default.desc(), Warehouse.name.asc())
            .offset(offset)
            .limit(limit)
        )
        result = await self.session.execute(query_stmt)
        return list(result.scalars().all()), total

    async def get_by_branch(self, branch_id: UUID, organization_id: UUID) -> list[Warehouse]:
        """Get all active warehouses belonging to a specific branch within an organization."""
        stmt = (
            select(Warehouse)
            .where(
                Warehouse.branch_id == branch_id,
                Warehouse.organization_id == organization_id,
                Warehouse.is_active.is_(True),
            )
            .order_by(Warehouse.is_default.desc(), Warehouse.name.asc())
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def update(self, warehouse: Warehouse, **kwargs: Any) -> Warehouse:
        """Update warehouse attributes with tenant safety."""
        updatable = {k: v for k, v in kwargs.items() if v is not None}

        if "branch_id" in updatable and updatable["branch_id"]:
            await self._verify_branch_belongs_to_org(updatable["branch_id"], warehouse.organization_id)

        if "is_default" in updatable and updatable["is_default"]:
            await self._clear_existing_default(warehouse.organization_id)

        if "code" in updatable:
            warehouse.code = normalize_code(updatable.pop("code"))

        for key, value in updatable.items():
            if hasattr(warehouse, key):
                setattr(warehouse, key, value)

        await self.session.flush()
        logger.info("warehouse_updated", warehouse_id=str(warehouse.id))
        return warehouse

    async def soft_delete(self, warehouse: Warehouse) -> None:
        """Deactivate a warehouse."""
        warehouse.is_active = False
        warehouse.is_default = False
        await self.session.flush()
        logger.info("warehouse_deactivated", warehouse_id=str(warehouse.id))


class MembershipRepository:
    """Repository for OrganizationMembership database operations.

    A membership record answers one question only: is this user
    currently (or ever was) linked to this organization? It does NOT
    answer what role or permissions that link carries — that's Access's
    job, resolved from the actor + organization pair via AccessService,
    not read off this row.
    """

    def __init__(self, session: AsyncSession) -> None:
        """Initialize repository with an async database session."""
        self.session = session

    async def create(
        self,
        user_id: UUID,
        organization_id: UUID,
        invited_by: UUID | None = None,
    ) -> OrganizationMembership:
        """Create a new membership or invitation record.

        Does not accept or store a role — role assignment happens
        separately through Access (e.g. AccessService.assign_role at
        ORGANIZATION scope) once the membership link exists. Keeping
        those two steps distinct is what the architecture requires:
        Organization owns the link, Access owns what it grants.
        """
        if await self.exists_active(user_id, organization_id):
            raise ConflictError("User already has an active membership in this organization")

        membership = OrganizationMembership.create(
            user_id=user_id,
            organization_id=organization_id,
            invited_by=invited_by,
        )
        self.session.add(membership)
        await self.session.flush()
        logger.info(
            "membership_created",
            membership_id=str(membership.id),
            user_id=str(user_id),
            org_id=str(organization_id),
        )
        return membership

    async def get_by_id(self, membership_id: UUID) -> OrganizationMembership | None:
        """Get membership by primary key ID."""
        stmt = select(OrganizationMembership).where(OrganizationMembership.id == membership_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_id_or_raise(self, membership_id: UUID) -> OrganizationMembership:
        """Get membership by ID or raise ResourceNotFoundError."""
        m = await self.get_by_id(membership_id)
        if m is None:
            raise ResourceNotFoundError("Membership", str(membership_id))
        return m

    async def get_by_user_and_org(self, user_id: UUID, organization_id: UUID) -> OrganizationMembership | None:
        """Get active membership for a user in an organization."""
        stmt = select(OrganizationMembership).where(
            OrganizationMembership.user_id == user_id,
            OrganizationMembership.organization_id == organization_id,
            OrganizationMembership.is_active.is_(True),
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_user_and_organization(self, user_id: UUID, organization_id: UUID) -> OrganizationMembership | None:
        """Alias for `get_by_user_and_org`.

        AccessService (app.modules.access.service) calls membership_repo
        under this exact name on every permission check
        (_verify_active_membership, assign_role_to_user,
        build_authorization_context). Without this alias every
        require_permission(...) dependency raises AttributeError the
        first time it runs — this is not cosmetic.

        Kept as a thin alias rather than renaming get_by_user_and_org
        outright, since OrganizationService (this module's own service
        layer) already calls the original name in several places and
        renaming it would just move the breakage instead of fixing it.
        If you'd rather standardize on one name, do it as a deliberate
        follow-up that updates both call sites together, not as a side
        effect of this fix.
        """
        return await self.get_by_user_and_org(user_id, organization_id)

    async def exists_active(self, user_id: UUID, organization_id: UUID) -> bool:
        """Fast boolean check for active membership."""
        stmt = select(
            exists().where(
                OrganizationMembership.user_id == user_id,
                OrganizationMembership.organization_id == organization_id,
                OrganizationMembership.is_active.is_(True),
            )
        )
        result = await self.session.execute(stmt)
        return bool(result.scalar())

    async def deactivate(self, membership: OrganizationMembership) -> None:
        """Deactivate a membership.

        The previous "don't deactivate the sole remaining owner" guard
        lived here, keyed off a `role` column this table no longer has.
        That invariant is real, but it's role-based, so it belongs in
        Access (which can see whether this is the organization's last
        holder of an owner-equivalent role) — not in this repository.
        See the audit note below for what needs to move where.
        """
        membership.deactivate()
        await self.session.flush()
        logger.info("membership_deactivated", membership_id=str(membership.id))

    async def get_by_organization(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        include_inactive: bool = False,
    ) -> tuple[list[OrganizationMembership], int]:
        """Get tenant memberships with pagination."""
        base_where = [OrganizationMembership.organization_id == organization_id]
        if not include_inactive:
            base_where.append(OrganizationMembership.is_active.is_(True))

        count_stmt = select(func.count()).select_from(OrganizationMembership).where(*base_where)
        total = (await self.session.execute(count_stmt)).scalar() or 0

        query_stmt = (
            select(OrganizationMembership)
            .where(*base_where)
            .order_by(OrganizationMembership.created_at.asc())
            .offset(offset)
            .limit(limit)
        )
        result = await self.session.execute(query_stmt)
        return list(result.scalars().all()), total

    async def bulk_deactivate_by_ids(self, membership_ids: set[UUID], organization_id: UUID) -> int:
        """Bulk deactivate memberships by IDs within a specific organization.

        No longer excludes "owner" memberships here — this repository
        can't see role at all now. If bulk deactivation needs to protect
        the organization's last owner, that check belongs in Access
        (or in the calling service, driven by a role lookup from
        Access), evaluated before this method is called.
        """
        if not membership_ids:
            return 0

        stmt = (
            update(OrganizationMembership)
            .where(
                OrganizationMembership.id.in_(membership_ids),
                OrganizationMembership.organization_id == organization_id,
                OrganizationMembership.is_active.is_(True),
            )
            .values(is_active=False)
        )
        result = await self.session.execute(stmt)
        await self.session.flush()
        count = result.rowcount
        logger.info("memberships_bulk_deactivated", count=count, org_id=str(organization_id))
        return count