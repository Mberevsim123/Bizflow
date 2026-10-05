"""Access module authoritative business logic and security enforcement layer.

Orchestrates the canonical authorization pipeline:
Authenticated User -> Resolved Tenant Membership -> Actor Authority -> Tenant Isolation ->
Role Governance -> Validated Permission -> Scope Ownership -> Lifecycle -> Policy Evaluation.

Architectural Guarantees:
- Authoritative Security Boundary: Service enforces actor authorization (e.g. 'access.role.create')
  for every administrative mutation, rather than relying solely on API route guards.
- Actor Context Binding: Accepts an explicit ActorContext containing the authenticated actor_id
  and verified organization_id.
- Privileged Bootstrapping: Dedicated, system-level owner/role bootstrap eliminates cyclic initialization
  deadlocks when creating new organizations.
- System Role Isolation: System roles cannot be assigned directly to organization members;
  tenant authorization operates exclusively through organization-scoped roles.
- Scope Ownership Validation: Supports dynamic validation of granular scope targets (Branch,
  Warehouse, Team, Resource) against their owning business modules.
- Interface Alignment: Perfectly mirrors `policies.py` and `permissions.py` interfaces.
- Atomic Savepoints, Not Transaction Boundaries: Methods use `session.begin_nested()` for
  atomic multi-entity writes within a single call.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Awaitable, Callable, Sequence
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.utils import utc_now
from app.core.exceptions import (
    ConflictError,
    ForbiddenError,
    TenantIsolationError,
    ValidationError,
)
from app.core.logging import get_logger
from app.modules.access.models import Permission, Role, RoleAssignment, RoleType, ScopeType
from app.modules.access.permissions import PermissionRegistry, RoleTemplate
from app.modules.access.policies import (
    AccessPolicyEngine,
    AuthorizationContext,
    AuthorizationRequest,
    Decision,
    TargetScope,
)
from app.modules.access.repository import (
    PermissionRepository,
    RoleAssignmentRepository,
    RoleRepository,
)
from app.modules.organization.repository import MembershipRepository

logger = get_logger(__name__)

# Type alias for dynamic scope ownership validation callbacks from business modules
ScopeValidatorCallback = Callable[[ScopeType, UUID, UUID], Awaitable[bool]]

ORGANIZATION_OWNER_ROLE_CODE = "owner"


@dataclass(frozen=True, slots=True)
class ActorContext:
    """Encapsulates the authenticated actor executing an Access service operation."""

    actor_id: UUID
    organization_id: UUID


class AccessService:
    """Authoritative service governing roles, assignments, permissions, and policy evaluation."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.permission_repo = PermissionRepository(session)
        self.role_repo = RoleRepository(session)
        self.assignment_repo = RoleAssignmentRepository(session)
        self.membership_repo = MembershipRepository(session)

    # ===== Platform Permission Synchronization =====

    async def bootstrap_permissions(self) -> tuple[int, int]:
        """Trusted initialization path for seeding the permission catalog."""
        created_count, updated_count = await self._upsert_registry_permissions()
        logger.info(
            "permissions_bootstrapped",
            created=created_count,
            updated=updated_count,
        )
        return created_count, updated_count

    async def sync_managed_organization_role_templates(self) -> int:
        """Synchronize existing managed organization roles with current role templates.

        Permission bootstrapping upserts the permission catalog, but organizations
        created before a new managed permission exists still have managed roles
        mapped to the old template. This keeps default roles aligned with the
        canonical templates while leaving custom tenant roles untouched.
        """
        db_permissions = await self.permission_repo.get_all_permissions()
        perm_map = {permission.code: permission for permission in db_permissions}
        templates = RoleTemplate.get_organization_roles()
        synced_count = 0

        async with self.session.begin_nested():
            for role_code, permission_codes in templates.items():
                stmt = select(Role).where(
                    Role.code == role_code,
                    Role.role_type == RoleType.ORGANIZATION,
                    Role.organization_id.is_not(None),
                    Role.is_managed == True,  # noqa: E712
                )
                result = await self.session.execute(stmt)
                roles = list(result.scalars().all())
                permission_ids = [
                    perm_map[code].id
                    for code in permission_codes
                    if code in perm_map
                ]

                for role in roles:
                    await self.role_repo.sync_permissions(role.id, permission_ids)
                    synced_count += 1

        logger.info("managed_organization_role_templates_synced", roles=synced_count)
        return synced_count

    async def sync_permissions_from_registry(self, actor: ActorContext) -> tuple[int, int]:
        """Runtime re-synchronization of in-memory PermissionRegistry definitions into the database."""
        await self._require_actor_permission(
            actor=actor,
            required_permission="access.permission.manage",
        )
        created_count, updated_count = await self._upsert_registry_permissions()
        logger.info(
            "permissions_synced_from_registry",
            actor_id=str(actor.actor_id),
            created=created_count,
            updated=updated_count,
        )
        return created_count, updated_count

    async def _upsert_registry_permissions(self) -> tuple[int, int]:
        """Shared upsert logic for bootstrap_permissions() and sync_permissions_from_registry()."""
        registry_permissions = PermissionRegistry.get_all()
        created_count = 0
        updated_count = 0

        async with self.session.begin_nested():
            for code, defn in registry_permissions.items():
                existing = await self.permission_repo.get_by_code(code)
                if existing:
                    if (
                        existing.module != defn.module
                        or existing.resource != defn.resource
                        or existing.action != defn.action
                    ):
                        raise ValidationError(
                            f"Canonical field mismatch for permission '{code}'. "
                            "Permission code, module, resource, and action are immutable."
                        )

                    updated = False
                    if existing.description != defn.description:
                        existing.description = defn.description
                        updated = True
                    if existing.is_managed != defn.is_managed:
                        existing.is_managed = defn.is_managed
                        updated = True
                    if updated:
                        await self.permission_repo.save(existing)
                        updated_count += 1
                else:
                    perm = Permission(
                        code=defn.code,
                        module=defn.module,
                        resource=defn.resource,
                        action=defn.action,
                        description=defn.description,
                        is_managed=defn.is_managed,
                    )
                    await self.permission_repo.save(perm)
                    created_count += 1

        return created_count, updated_count

    async def list_permissions(
        self,
        actor: ActorContext,
        module: str | None = None,
        resource: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> tuple[list[Permission], int]:
        """Lists platform capability definitions."""
        await self._verify_active_membership(actor)
        return await self.permission_repo.list_all(
            module=module,
            resource=resource,
            limit=limit,
            offset=offset,
        )

    # ===== Tenant Bootstrap =====

    async def bootstrap_organization_roles_and_owner(
        self,
        organization_id: UUID,
        user_id: UUID,
    ) -> RoleAssignment:
        """Privileged system initialization path for seeding organization roles and granting owner authority.

        Bypasses standard runtime actor checks to solve the initial organization owner chicken-and-egg deadlock.
        Seeds standard operating profile roles ('owner', 'admin', 'manager', 'member') for the organization
        and assigns the 'owner' role to user_id.
        """
        membership = await self.membership_repo.get_by_user_and_org(
            user_id=user_id,
            organization_id=organization_id,
        )
        if membership is None or not membership.is_active:
            raise ForbiddenError(
                "Cannot bootstrap an owner role assignment for a user without "
                "an active membership in this organization."
            )

        # 1. Ensure permissions exist in DB
        db_permissions = await self.permission_repo.get_all_permissions()
        if not db_permissions:
            await self._upsert_registry_permissions()
            db_permissions = await self.permission_repo.get_all_permissions()

        perm_map = {p.code: p for p in db_permissions}
        templates = RoleTemplate.get_organization_roles()

        owner_role_instance: Role | None = None

        async with self.session.begin_nested():
            for code, codes in templates.items():
                existing_role = await self.role_repo.get_by_code(code, organization_id=organization_id)
                if existing_role is None:
                    role_name = code.capitalize() if code != "owner" else "Organization Owner"
                    role = Role(
                        organization_id=organization_id,
                        code=code,
                        name=role_name,
                        description=f"Standard system-seeded '{code}' role.",
                        role_type=RoleType.ORGANIZATION,
                        is_managed=True,
                        is_active=True,
                    )
                    await self.role_repo.save(role)

                    valid_perms = [perm_map[c].id for c in codes if c in perm_map]
                    if valid_perms:
                        await self.role_repo.bulk_create_role_permissions(
                            role_id=role.id,
                            permission_ids=valid_perms,
                        )
                    if code == ORGANIZATION_OWNER_ROLE_CODE:
                        owner_role_instance = role
                elif code == ORGANIZATION_OWNER_ROLE_CODE:
                    owner_role_instance = existing_role

            if owner_role_instance is None:
                raise ConflictError("Failed to resolve or create owner role during organization bootstrap.")

            # Check if assignment already exists
            existing_assignment = await self.assignment_repo.get_active_assignment(
                user_id=user_id,
                role_id=owner_role_instance.id,
                organization_id=organization_id,
                scope_type=ScopeType.ORGANIZATION,
            )

            if existing_assignment:
                return existing_assignment

            assignment = RoleAssignment(
                user_id=user_id,
                role_id=owner_role_instance.id,
                organization_id=organization_id,
                scope_type=ScopeType.ORGANIZATION,
                scope_id=None,
                is_system_bootstrap=True,
                granted_by=user_id,
                expires_at=None,
                is_active=True,
            )
            await self.assignment_repo.save(assignment)

        logger.info(
            "organization_roles_and_owner_bootstrapped",
            organization_id=str(organization_id),
            user_id=str(user_id),
            owner_role_id=str(owner_role_instance.id),
        )
        return assignment

    async def bootstrap_organization_owner(
        self,
        organization_id: UUID,
        user_id: UUID,
        owner_role_code: str = ORGANIZATION_OWNER_ROLE_CODE,
    ) -> RoleAssignment:
        """Alias wrapper maintaining backward compatibility for bootstrap initialization."""
        return await self.bootstrap_organization_roles_and_owner(
            organization_id=organization_id,
            user_id=user_id,
        )

    # ===== Role Management =====

    async def create_organization_role(
        self,
        actor: ActorContext,
        code: str,
        name: str,
        description: str | None = None,
        permission_codes: Sequence[str] | None = None,
    ) -> Role:
        """Creates a custom, tenant-owned role within an organization."""
        await self._require_actor_permission(
            actor=actor,
            required_permission="access.role.create",
        )

        norm_code = code.strip().lower()

        existing = await self.role_repo.get_by_code(norm_code, organization_id=actor.organization_id)
        if existing:
            raise ConflictError(f"Role with code '{norm_code}' already exists in this organization.")

        permissions_to_map: list[Permission] = []
        if permission_codes:
            permissions_to_map = await self._resolve_permission_codes(permission_codes)

        async with self.session.begin_nested():
            role = Role(
                organization_id=actor.organization_id,
                code=norm_code,
                name=name.strip(),
                description=description,
                role_type=RoleType.ORGANIZATION,
                is_managed=False,
                is_active=True,
            )
            await self.role_repo.save(role)

            if permissions_to_map:
                await self.role_repo.sync_permissions(
                    role_id=role.id,
                    permission_ids=[p.id for p in permissions_to_map],
                )

        logger.info(
            "organization_role_created",
            role_id=str(role.id),
            organization_id=str(actor.organization_id),
            actor_id=str(actor.actor_id),
            code=norm_code,
        )
        return role

    async def update_organization_role(
        self,
        actor: ActorContext,
        role_id: UUID,
        name: str | None = None,
        description: str | None = None,
        is_active: bool | None = None,
        permission_codes: Sequence[str] | None = None,
    ) -> Role:
        """Updates an existing custom organization role."""
        await self._require_actor_permission(
            actor=actor,
            required_permission="access.role.update",
        )

        role = await self.role_repo.get_by_id_or_raise(role_id)

        if role.organization_id != actor.organization_id:
            raise TenantIsolationError("Role does not belong to the specified organization.")

        if role.is_managed or role.role_type == RoleType.SYSTEM:
            raise ForbiddenError("Platform-managed or system roles cannot be modified.")

        async with self.session.begin_nested():
            if name is not None:
                role.name = name.strip()
            if description is not None:
                role.description = description
            if is_active is not None:
                role.is_active = is_active

            await self.role_repo.save(role)

            if permission_codes is not None:
                perms = await self._resolve_permission_codes(permission_codes)
                await self.role_repo.sync_permissions(
                    role_id=role.id,
                    permission_ids=[p.id for p in perms],
                )

        logger.info("organization_role_updated", role_id=str(role_id), organization_id=str(actor.organization_id))
        return role

    async def _resolve_permission_codes(self, permission_codes: Sequence[str]) -> list[Permission]:
        """Validate permission codes against registry and resolve matching database rows."""
        valid_codes, invalid_codes = PermissionRegistry.validate_codes(permission_codes)
        if invalid_codes:
            raise ValidationError(f"Invalid permission codes provided: {sorted(list(invalid_codes))}")

        permissions = await self.permission_repo.get_by_codes(sorted(valid_codes))
        found_codes = {permission.code for permission in permissions}
        missing_codes = sorted(valid_codes - found_codes)
        if missing_codes:
            raise ValidationError(
                "Permission catalog is missing registered permissions. "
                f"Run permission bootstrap before assigning: {missing_codes}"
            )
        return permissions

    async def delete_organization_role(self, actor: ActorContext, role_id: UUID) -> None:
        """Deletes a custom organization role."""
        await self._require_actor_permission(
            actor=actor,
            required_permission="access.role.delete",
        )

        role = await self.role_repo.get_by_id_or_raise(role_id)

        if role.organization_id != actor.organization_id:
            raise TenantIsolationError("Role does not belong to the specified organization.")

        if role.is_managed or role.role_type == RoleType.SYSTEM:
            raise ForbiddenError("Platform-managed or system roles cannot be deleted.")

        await self.role_repo.delete(role)
        logger.info("organization_role_deleted", role_id=str(role_id), organization_id=str(actor.organization_id))

    async def list_organization_roles(
        self,
        actor: ActorContext,
        include_system_roles: bool = True,
        active_only: bool = True,
        limit: int = 100,
        offset: int = 0,
    ) -> tuple[list[Role], int]:
        """Lists roles accessible within the actor's tenant context."""
        await self._verify_active_membership(actor)
        return await self.role_repo.list_by_organization(
            organization_id=actor.organization_id,
            include_system_roles=include_system_roles,
            active_only=active_only,
            limit=limit,
            offset=offset,
        )

    # ===== Role Assignment Management =====

    async def assign_role_to_user(
        self,
        actor: ActorContext,
        target_user_id: UUID,
        role_id: UUID,
        scope_type: ScopeType = ScopeType.ORGANIZATION,
        scope_id: UUID | None = None,
        expires_at: datetime | None = None,
        scope_validator: ScopeValidatorCallback | None = None,
    ) -> RoleAssignment:
        """Assigns a role to a user within the actor's tenant context."""
        await self._require_actor_permission(
            actor=actor,
            required_permission="access.role.assign",
        )

        target_membership = await self.membership_repo.get_by_user_and_org(
            user_id=target_user_id,
            organization_id=actor.organization_id,
        )
        if target_membership is None or not target_membership.is_active:
            raise ForbiddenError("Target user is not an active member of this organization.")

        role = await self.role_repo.get_by_id_or_raise(role_id)
        if not role.is_active:
            raise ValidationError("Cannot assign an inactive role.")

        if role.role_type == RoleType.SYSTEM:
            raise ForbiddenError(
                "System roles are platform definitions and cannot be directly assigned to tenant users. "
                "Assign an organization-scoped role instead."
            )

        if role.organization_id != actor.organization_id:
            raise TenantIsolationError("Role belongs to a different organization.")

        if scope_type == ScopeType.ORGANIZATION and scope_id is not None:
            raise ValidationError("ORGANIZATION scope requires scope_id to be None.")
        if scope_type != ScopeType.ORGANIZATION and scope_id is None:
            raise ValidationError(f"{scope_type.value.upper()} scope requires a non-null scope_id.")

        if expires_at is not None and expires_at <= utc_now():
            raise ValidationError("Assignment expiration timestamp must be in the future.")

        existing_assignment = await self.assignment_repo.get_active_assignment(
            user_id=target_user_id,
            role_id=role_id,
            organization_id=actor.organization_id,
            scope_type=scope_type,
            scope_id=scope_id,
        )
        if existing_assignment is not None:
            return existing_assignment

        if scope_type != ScopeType.ORGANIZATION and scope_id is not None and scope_validator is not None:
            is_valid_scope = await scope_validator(scope_type, scope_id, actor.organization_id)
            if not is_valid_scope:
                raise ValidationError(
                    f"Resource '{scope_id}' of type '{scope_type.value}' does not belong to this organization."
                )

        assignment = RoleAssignment(
            user_id=target_user_id,
            role_id=role_id,
            organization_id=actor.organization_id,
            scope_type=scope_type,
            scope_id=scope_id,
            granted_by=actor.actor_id,
            expires_at=expires_at,
            is_active=True,
        )
        await self.assignment_repo.save(assignment)

        logger.info(
            "role_assigned_to_user",
            assignment_id=str(assignment.id),
            actor_id=str(actor.actor_id),
            target_user_id=str(target_user_id),
            organization_id=str(actor.organization_id),
            role_id=str(role_id),
        )
        return assignment

    async def user_has_organization_role_code(
        self,
        user_id: UUID,
        organization_id: UUID,
        role_code: str,
    ) -> bool:
        """Return whether a user effectively holds an organization-scoped role code."""
        return await self.assignment_repo.user_has_effective_organization_role(
            user_id=user_id,
            organization_id=organization_id,
            role_code=role_code,
        )

    async def count_effective_organization_role_holders(
        self,
        organization_id: UUID,
        role_code: str,
    ) -> int:
        """Count effective holders of an organization-scoped role code."""
        return await self.assignment_repo.count_effective_organization_role_holders(
            organization_id=organization_id,
            role_code=role_code,
        )

    async def get_effective_organization_role_codes_for_users(
        self,
        actor: ActorContext,
        user_ids: set[UUID],
    ) -> dict[UUID, str]:
        """Return primary organization role codes for users in the actor's tenant."""
        await self._verify_active_membership(actor)
        return await self.assignment_repo.get_effective_organization_role_codes_for_users(
            user_ids=user_ids,
            organization_id=actor.organization_id,
        )

    async def revoke_effective_organization_assignments_for_user(
        self,
        actor: ActorContext,
        target_user_id: UUID,
        exclude_role_ids: set[UUID] | None = None,
    ) -> int:
        """Revoke effective organization-scope assignments for a member."""
        await self._require_actor_permission(
            actor=actor,
            required_permission="access.role.assign",
        )

        return await self.assignment_repo.revoke_effective_organization_assignments_for_user(
            user_id=target_user_id,
            organization_id=actor.organization_id,
            revoked_by=actor.actor_id,
            exclude_role_ids=exclude_role_ids,
        )

    async def get_role_detail(
        self,
        actor: ActorContext,
        role_id: UUID,
    ) -> tuple[Role, list[Permission]]:
        """Retrieves a role and its resolved permissions, enforcing tenant isolation."""
        await self._verify_active_membership(actor)

        role = await self.role_repo.get_by_id_or_raise(role_id, load_permissions=True)

        if role.organization_id is not None and role.organization_id != actor.organization_id:
            raise TenantIsolationError("Role does not belong to the actor's organization.")

        permissions = await self.role_repo.get_permissions_for_role(role_id)
        return role, permissions

    async def list_assignments_for_user(
        self,
        actor: ActorContext,
        user_id: UUID,
        active_only: bool = True,
        limit: int = 100,
        offset: int = 0,
    ) -> tuple[list[RoleAssignment], int]:
        """Lists role assignments for a user, scoped to the actor's organization."""
        await self._verify_active_membership(actor)
        return await self.assignment_repo.get_assignments_for_user(
            user_id=user_id,
            organization_id=actor.organization_id,
            active_only=active_only,
            limit=limit,
            offset=offset,
        )

    async def revoke_role_assignment(
        self,
        actor: ActorContext,
        assignment_id: UUID,
    ) -> RoleAssignment:
        """Revokes a user's role assignment."""
        await self._require_actor_permission(
            actor=actor,
            required_permission="access.role.assign",
        )

        assignment = await self.assignment_repo.get_by_id_or_raise(assignment_id)

        if assignment.organization_id != actor.organization_id:
            raise TenantIsolationError("Assignment does not belong to the actor's organization.")

        if not assignment.is_effective:
            raise ConflictError(
                "Role assignment is already revoked, inactive, or expired.",
            )

        return await self.assignment_repo.revoke(
            assignment_id=assignment_id,
            revoked_by=actor.actor_id,
        )

    # ===== Authorization Evaluation & Context Construction =====

    async def build_authorization_context(
        self,
        actor: ActorContext,
    ) -> AuthorizationContext:
        """Builds a request-cached AuthorizationContext for multi-check lifecycles."""
        membership = await self.membership_repo.get_by_user_and_org(
            user_id=actor.actor_id,
            organization_id=actor.organization_id,
        )
        if membership is None or not membership.is_active:
            return AuthorizationContext(
                user_id=actor.actor_id,
                organization_id=actor.organization_id,
                effective_assignments=[],
            )

        assignments = await self.assignment_repo.get_effective_assignments(
            user_id=actor.actor_id,
            organization_id=actor.organization_id,
        )

        return AuthorizationContext(
            user_id=actor.actor_id,
            organization_id=actor.organization_id,
            effective_assignments=assignments,
        )

    async def check_permission(
        self,
        actor: ActorContext,
        permission_code: str,
        target_scope: TargetScope | None = None,
        context: AuthorizationContext | None = None,
    ) -> bool:
        """Evaluates whether an actor is authorized for a permission capability."""
        if not AccessPolicyEngine.validate_permission_code(permission_code):
            logger.warning("invalid_permission_code_check", permission_code=permission_code)
            return False

        if context is not None:
            if context.user_id != actor.actor_id or context.organization_id != actor.organization_id:
                raise TenantIsolationError("AuthorizationContext does not match actor context.")
            auth_context = context
        else:
            auth_context = await self.build_authorization_context(actor)

        resolved_scope = target_scope or TargetScope(scope_type=ScopeType.ORGANIZATION)

        auth_request = AuthorizationRequest(
            user_id=actor.actor_id,
            organization_id=actor.organization_id,
            permission_code=permission_code,
            target_scope=resolved_scope,
        )

        decision = AccessPolicyEngine.evaluate(
            request=auth_request,
            candidate_assignments=auth_context.effective_assignments,
        )
        if decision == Decision.ALLOW:
            return True

        return await self.assignment_repo.user_has_effective_organization_role(
            user_id=actor.actor_id,
            organization_id=actor.organization_id,
            role_code=ORGANIZATION_OWNER_ROLE_CODE,
        )

    async def require_permission(
        self,
        actor: ActorContext,
        permission_code: str,
        target_scope: TargetScope | None = None,
        context: AuthorizationContext | None = None,
    ) -> None:
        """Requires a permission capability, raising ForbiddenError if authorization is denied."""
        allowed = await self.check_permission(
            actor=actor,
            permission_code=permission_code,
            target_scope=target_scope,
            context=context,
        )
        if not allowed:
            raise ForbiddenError(
                f"Missing required permission capability: '{permission_code}'.",
                details={
                    "permission_code": permission_code,
                    "organization_id": str(actor.organization_id),
                },
            )

    # ===== Internal Authority Verification Helpers =====

    async def _verify_active_membership(self, actor: ActorContext) -> None:
        """Verifies that the actor has an active membership in actor.organization_id."""
        membership = await self.membership_repo.get_by_user_and_org(
            user_id=actor.actor_id,
            organization_id=actor.organization_id,
        )
        if membership is None or not membership.is_active:
            raise ForbiddenError(f"Actor is not an active member of organization '{actor.organization_id}'.")

    async def _require_actor_permission(self, actor: ActorContext, required_permission: str) -> None:
        """Internal enforcement helper verifying the actor holds required_permission."""
        await self._verify_active_membership(actor)

        allowed = await self.check_permission(actor=actor, permission_code=required_permission)
        if not allowed:
            raise ForbiddenError(
                f"Actor lacks administrative permission '{required_permission}' in organization.",
                details={
                    "actor_id": str(actor.actor_id),
                    "organization_id": str(actor.organization_id),
                    "required_permission": required_permission,
                },
            )
