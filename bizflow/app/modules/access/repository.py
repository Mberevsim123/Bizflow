"""Access module repository layer.

Database persistence and retrieval for permissions, roles, role-permission
mappings, and role assignments. Deliberately decoupled from authorization decisions,
policy evaluation, or organization membership management.

Architectural Guarantees:
- Pure Data Access: Answers "What authorization data exists in storage?"
- Strict Tenant Isolation: Filters by organization_id across tenant-scoped resources.
- N+1 Prevention: Uses `selectinload` for role-permission graph retrievals.
- Non-Canonical Membership: Does NOT query or manage organization membership.
- Lifecycle & Scope Candidates: Fetches candidate active/unexpired assignments across
  organizational and targeted scopes for policy layer evaluation.
"""

from __future__ import annotations

from typing import Sequence
from uuid import UUID

from sqlalchemy import and_, delete, exists, func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.common.utils import utc_now
from app.core.exceptions import ResourceNotFoundError
from app.core.logging import get_logger
from app.modules.access.models import Permission, Role, RoleAssignment, RolePermission, ScopeType

logger = get_logger(__name__)


class PermissionRepository:
    """Repository for Permission entity persistence and queries."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_id(self, permission_id: UUID) -> Permission | None:
        """Fetch a permission by primary key ID."""
        stmt = select(Permission).where(Permission.id == permission_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_id_or_raise(self, permission_id: UUID) -> Permission:
        """Fetch a permission by ID or raise ResourceNotFoundError if absent."""
        permission = await self.get_by_id(permission_id)
        if permission is None:
            raise ResourceNotFoundError("Permission", str(permission_id))
        return permission

    async def get_by_code(self, code: str) -> Permission | None:
        """Fetch a permission by its unique canonical code (e.g., 'org.organization.read')."""
        stmt = select(Permission).where(Permission.code == code)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_code_or_raise(self, code: str) -> Permission:
        """Fetch a permission by code or raise ResourceNotFoundError if absent."""
        permission = await self.get_by_code(code)
        if permission is None:
            raise ResourceNotFoundError("Permission", code)
        return permission

    async def get_by_codes(self, codes: Sequence[str]) -> list[Permission]:
        """Fetch multiple permissions by their canonical codes in a single batch query."""
        if not codes:
            return []
        stmt = (
            select(Permission)
            .where(Permission.code.in_(codes))
            .order_by(Permission.module, Permission.resource, Permission.action)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_all_permissions(self) -> list[Permission]:
        """Fetch all platform permissions in the database (used primarily during tenant bootstrapping)."""
        stmt = select(Permission).order_by(Permission.module, Permission.resource, Permission.action)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def list_all(
        self,
        module: str | None = None,
        resource: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> tuple[list[Permission], int]:
        """List permissions with pagination, deterministic sorting, and optional filters."""
        stmt = select(Permission)
        count_stmt = select(func.count()).select_from(Permission)

        if module:
            stmt = stmt.where(Permission.module == module)
            count_stmt = count_stmt.where(Permission.module == module)
        if resource:
            stmt = stmt.where(Permission.resource == resource)
            count_stmt = count_stmt.where(Permission.resource == resource)

        total_res = await self.session.execute(count_stmt)
        total = total_res.scalar() or 0

        stmt = (
            stmt.order_by(Permission.module, Permission.resource, Permission.action)
            .offset(offset)
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all()), total

    async def save(self, permission: Permission) -> Permission:
        """Persist a new or updated permission entity."""
        self.session.add(permission)
        await self.session.flush()
        return permission


class RoleRepository:
    """Repository for Role entity and Role-Permission mapping persistence."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_id(self, role_id: UUID, load_permissions: bool = False) -> Role | None:
        """Fetch role by primary key ID with optional preloading of permission graph."""
        stmt = select(Role).where(Role.id == role_id)
        if load_permissions:
            stmt = stmt.options(
                selectinload(Role.role_permissions).selectinload(RolePermission.permission)
            )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_id_or_raise(self, role_id: UUID, load_permissions: bool = False) -> Role:
        """Fetch role by ID or raise ResourceNotFoundError if absent."""
        role = await self.get_by_id(role_id, load_permissions=load_permissions)
        if role is None:
            raise ResourceNotFoundError("Role", str(role_id))
        return role

    async def get_by_code(self, code: str, organization_id: UUID | None) -> Role | None:
        """Fetch role by code scoped to an organization (or platform system role if organization_id is None)."""
        stmt = select(Role).where(Role.code == code)
        if organization_id is None:
            stmt = stmt.where(Role.organization_id.is_(None))
        else:
            stmt = stmt.where(Role.organization_id == organization_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_code_or_raise(self, code: str, organization_id: UUID | None) -> Role:
        """Fetch role by code or raise ResourceNotFoundError if absent."""
        role = await self.get_by_code(code, organization_id=organization_id)
        if role is None:
            scope_str = str(organization_id) if organization_id else "SYSTEM"
            raise ResourceNotFoundError("Role", f"{code} ({scope_str})")
        return role

    async def list_by_organization(
        self,
        organization_id: UUID,
        include_system_roles: bool = True,
        active_only: bool = True,
        limit: int = 100,
        offset: int = 0,
    ) -> tuple[list[Role], int]:
        """List roles for an organization (and optionally global system roles) with pagination."""
        stmt = select(Role)
        count_stmt = select(func.count()).select_from(Role)

        if include_system_roles:
            org_filter = or_(Role.organization_id == organization_id, Role.organization_id.is_(None))
        else:
            org_filter = Role.organization_id == organization_id

        stmt = stmt.where(org_filter)
        count_stmt = count_stmt.where(org_filter)

        if active_only:
            stmt = stmt.where(Role.is_active == True)  # noqa: E712
            count_stmt = count_stmt.where(Role.is_active == True)  # noqa: E712

        total_res = await self.session.execute(count_stmt)
        total = total_res.scalar() or 0

        stmt = stmt.order_by(Role.name, Role.created_at).offset(offset).limit(limit)
        result = await self.session.execute(stmt)
        return list(result.scalars().all()), total

    async def save(self, role: Role) -> Role:
        """Persist a new or modified role."""
        self.session.add(role)
        await self.session.flush()
        return role

    async def delete(self, role: Role) -> None:
        """Delete a role instance from the database."""
        await self.session.delete(role)
        await self.session.flush()

    # --- Role-Permission Mapping Persistence ---

    async def sync_permissions(self, role_id: UUID, permission_ids: Sequence[UUID]) -> None:
        """Atomically overwrite permission mappings for a role."""
        del_stmt = delete(RolePermission).where(RolePermission.role_id == role_id)
        await self.session.execute(del_stmt)

        if permission_ids:
            unique_ids = set(permission_ids)
            mappings = [
                RolePermission(role_id=role_id, permission_id=perm_id)
                for perm_id in unique_ids
            ]
            self.session.add_all(mappings)

        await self.session.flush()

    async def bulk_create_role_permissions(
        self, role_id: UUID, permission_ids: Sequence[UUID]
    ) -> None:
        """Bulk append role permission mappings (optimized for tenant bootstrapping)."""
        if not permission_ids:
            return
        unique_ids = set(permission_ids)
        mappings = [
            RolePermission(role_id=role_id, permission_id=perm_id)
            for perm_id in unique_ids
        ]
        self.session.add_all(mappings)
        await self.session.flush()

    async def get_permissions_for_role(self, role_id: UUID) -> list[Permission]:
        """Fetch all permission records linked to a specific role."""
        stmt = (
            select(Permission)
            .join(RolePermission, RolePermission.permission_id == Permission.id)
            .where(RolePermission.role_id == role_id)
            .order_by(Permission.module, Permission.resource, Permission.action)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())


class RoleAssignmentRepository:
    """Repository for user role assignments and effective authorization candidate queries."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_id(
        self, assignment_id: UUID, load_role_graph: bool = False
    ) -> RoleAssignment | None:
        """Fetch a role assignment record by primary key ID."""
        stmt = select(RoleAssignment).where(RoleAssignment.id == assignment_id)
        if load_role_graph:
            stmt = stmt.options(
                selectinload(RoleAssignment.role)
                .selectinload(Role.role_permissions)
                .selectinload(RolePermission.permission)
            )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_id_or_raise(
        self, assignment_id: UUID, load_role_graph: bool = False
    ) -> RoleAssignment:
        """Fetch a role assignment by ID or raise ResourceNotFoundError if absent."""
        assignment = await self.get_by_id(assignment_id, load_role_graph=load_role_graph)
        if assignment is None:
            raise ResourceNotFoundError("RoleAssignment", str(assignment_id))
        return assignment

    async def get_active_assignment(
        self,
        user_id: UUID,
        role_id: UUID,
        organization_id: UUID,
        scope_type: ScopeType = ScopeType.ORGANIZATION,
        scope_id: UUID | None = None,
    ) -> RoleAssignment | None:
        """Fetch an active assignment matching exact user, role, org, and scope parameters."""
        stmt = select(RoleAssignment).where(
            RoleAssignment.user_id == user_id,
            RoleAssignment.role_id == role_id,
            RoleAssignment.organization_id == organization_id,
            RoleAssignment.scope_type == scope_type,
            RoleAssignment.is_effective,
        )
        if scope_id is None:
            stmt = stmt.where(RoleAssignment.scope_id.is_(None))
        else:
            stmt = stmt.where(RoleAssignment.scope_id == scope_id)

        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def save(self, assignment: RoleAssignment) -> RoleAssignment:
        """Persist a role assignment."""
        self.session.add(assignment)
        await self.session.flush()
        return assignment

    async def get_effective_assignments(
        self,
        user_id: UUID,
        organization_id: UUID,
        target_scope_type: ScopeType | None = None,
        target_scope_id: UUID | None = None,
    ) -> list[RoleAssignment]:
        """Fetch active, unexpired, and non-revoked assignments for a user in an organization.

        To support scope inheritance, if target_scope_type and target_scope_id are supplied,
        this method queries candidate assignments across:
        1. Organization-wide scope (scope_type == ORGANIZATION, scope_id IS NULL).
        2. Target-specific scope (scope_type == target_scope_type, scope_id == target_scope_id).

        Downstream policy layers evaluate the candidate list against resource constraints.
        """
        stmt = (
            select(RoleAssignment)
            .options(
                selectinload(RoleAssignment.role)
                .selectinload(Role.role_permissions)
                .selectinload(RolePermission.permission)
            )
            .where(
                RoleAssignment.user_id == user_id,
                RoleAssignment.organization_id == organization_id,
                RoleAssignment.is_effective,  # Calls the SQL hybrid property expression
            )
        )

        if target_scope_type and target_scope_type != ScopeType.ORGANIZATION:
            stmt = stmt.where(
                or_(
                    and_(
                        RoleAssignment.scope_type == ScopeType.ORGANIZATION,
                        RoleAssignment.scope_id.is_(None),
                    ),
                    and_(
                        RoleAssignment.scope_type == target_scope_type,
                        RoleAssignment.scope_id == target_scope_id,
                    ),
                )
            )
        elif target_scope_type == ScopeType.ORGANIZATION:
            stmt = stmt.where(
                RoleAssignment.scope_type == ScopeType.ORGANIZATION,
                RoleAssignment.scope_id.is_(None),
            )

        stmt = stmt.order_by(RoleAssignment.created_at.desc())
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_assignments_for_user(
        self,
        user_id: UUID,
        organization_id: UUID | None = None,
        active_only: bool = True,
        limit: int = 100,
        offset: int = 0,
    ) -> tuple[list[RoleAssignment], int]:
        """Fetch user role assignments with optional tenant filtering, lifecycle filters, and pagination."""
        stmt = select(RoleAssignment).where(RoleAssignment.user_id == user_id)
        count_stmt = select(func.count()).select_from(RoleAssignment).where(RoleAssignment.user_id == user_id)

        if organization_id:
            stmt = stmt.where(RoleAssignment.organization_id == organization_id)
            count_stmt = count_stmt.where(RoleAssignment.organization_id == organization_id)

        if active_only:
            stmt = stmt.where(RoleAssignment.is_effective)
            count_stmt = count_stmt.where(RoleAssignment.is_effective)

        total_res = await self.session.execute(count_stmt)
        total = total_res.scalar() or 0

        stmt = (
            stmt.options(
                selectinload(RoleAssignment.role)
                .selectinload(Role.role_permissions)
                .selectinload(RolePermission.permission)
            )
            .order_by(RoleAssignment.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all()), total

    async def count_effective_organization_role_holders(
        self,
        organization_id: UUID,
        role_code: str,
    ) -> int:
        """Count distinct active users holding an organization-scoped role code."""
        stmt = (
            select(func.count(func.distinct(RoleAssignment.user_id)))
            .select_from(RoleAssignment)
            .join(Role, Role.id == RoleAssignment.role_id)
            .where(
                RoleAssignment.organization_id == organization_id,
                RoleAssignment.scope_type == ScopeType.ORGANIZATION,
                RoleAssignment.scope_id.is_(None),
                RoleAssignment.is_effective,
                Role.organization_id == organization_id,
                Role.code == role_code.strip().lower(),
                Role.is_active.is_(True),
            )
        )
        result = await self.session.execute(stmt)
        return int(result.scalar() or 0)

    async def user_has_effective_organization_role(
        self,
        user_id: UUID,
        organization_id: UUID,
        role_code: str,
    ) -> bool:
        """Check whether a user currently holds an organization-scoped role code."""
        stmt = (
            select(
                exists().where(
                    RoleAssignment.user_id == user_id,
                    RoleAssignment.organization_id == organization_id,
                    RoleAssignment.scope_type == ScopeType.ORGANIZATION,
                    RoleAssignment.scope_id.is_(None),
                    RoleAssignment.is_effective,
                    Role.id == RoleAssignment.role_id,
                    Role.organization_id == organization_id,
                    Role.code == role_code.strip().lower(),
                    Role.is_active.is_(True),
                )
            )
        )
        result = await self.session.execute(stmt)
        return bool(result.scalar())

    async def get_effective_organization_role_codes_for_users(
        self,
        user_ids: set[UUID],
        organization_id: UUID,
    ) -> dict[UUID, str]:
        """Fetch each user's primary effective organization role code in one query."""
        if not user_ids:
            return {}

        stmt = (
            select(RoleAssignment.user_id, Role.code)
            .join(Role, Role.id == RoleAssignment.role_id)
            .where(
                RoleAssignment.user_id.in_(user_ids),
                RoleAssignment.organization_id == organization_id,
                RoleAssignment.scope_type == ScopeType.ORGANIZATION,
                RoleAssignment.scope_id.is_(None),
                RoleAssignment.is_effective,
                Role.organization_id == organization_id,
                Role.is_active.is_(True),
            )
            .order_by(RoleAssignment.created_at.desc())
        )
        result = await self.session.execute(stmt)

        role_codes: dict[UUID, str] = {}
        for user_id, role_code in result.all():
            role_codes.setdefault(user_id, role_code)
        return role_codes

    async def revoke_effective_organization_assignments_for_user(
        self,
        user_id: UUID,
        organization_id: UUID,
        revoked_by: UUID,
        exclude_role_ids: set[UUID] | None = None,
    ) -> int:
        """Bulk revoke effective organization-scope assignments for a user."""
        now = utc_now()
        stmt = (
            update(RoleAssignment)
            .where(
                RoleAssignment.user_id == user_id,
                RoleAssignment.organization_id == organization_id,
                RoleAssignment.scope_type == ScopeType.ORGANIZATION,
                RoleAssignment.scope_id.is_(None),
                RoleAssignment.is_effective,
            )
            .values(
                is_active=False,
                revoked_at=now,
                revoked_by=revoked_by,
                updated_at=now,
            )
        )
        if exclude_role_ids:
            stmt = stmt.where(RoleAssignment.role_id.not_in(exclude_role_ids))

        result = await self.session.execute(stmt)
        await self.session.flush()
        count = result.rowcount
        logger.info(
            "organization_role_assignments_bulk_revoked",
            user_id=str(user_id),
            organization_id=str(organization_id),
            revoked_by=str(revoked_by),
            count=count,
        )
        return count

    async def revoke(self, assignment_id: UUID, revoked_by: UUID) -> RoleAssignment:
        """Perform lifecycle state transition marking an assignment as inactive and revoked."""
        assignment = await self.get_by_id_or_raise(assignment_id)

        now = utc_now()
        assignment.is_active = False
        assignment.revoked_at = now
        assignment.revoked_by = revoked_by
        assignment.updated_at = now

        await self.session.flush()
        logger.info(
            "role_assignment_revoked",
            assignment_id=str(assignment_id),
            revoked_by=str(revoked_by),
        )
        return assignment
