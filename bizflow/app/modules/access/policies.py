"""BizFlow Access policy evaluation engine.

Stateless policy engine that evaluates candidate user role assignments against authorization requests.

Architectural Guarantees:
- Strict Tenant Isolation: Rejects any candidate assignment that fails tenant or user match.
- Exact-Match Security: Compares permissions using exact matching without wildcard expansion.
- Scope Hierarchy Support: Permits organization-level assignments to inherit down to targeted scopes.
- Zero Side-Effects: Operates purely in-memory on pre-fetched candidate assignment graphs.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from enum import Enum
from typing import Mapping, Sequence
from uuid import UUID

from app.core.logging import get_logger
from app.modules.access.models import RoleAssignment, ScopeType

logger = get_logger(__name__)

# Canonical permission code format: lower_snake_case dot-delimited segments,
# 3 or 4 total (module.resource.action[.qualifier]).
PERMISSION_CODE_REGEX = re.compile(r"^[a-z0-9_]+(\.[a-z0-9_]+){2,3}$")


class Decision(str, Enum):
    """Explicit deterministic evaluation outcomes."""

    ALLOW = "allow"
    DENY = "deny"


@dataclass(frozen=True, slots=True)
class TargetScope:
    """Describes the specific resource scope an authorization check targets.

    Ancestor resolution contract: this dataclass is domain-agnostic by
    design — AccessService and AccessPolicyEngine do not know that a
    Branch belongs to an Organization, or that a Warehouse belongs to a
    Branch. When a check targets a granular scope (e.g. WAREHOUSE) and the
    actor may hold a role assigned at an ancestor scope (e.g. BRANCH), the
    CALLING business-module service is responsible for resolving and
    populating `ancestors` before invoking AccessService. AccessService
    performs no ancestor lookups itself.
    """

    scope_type: ScopeType
    scope_id: UUID | None = None
    ancestors: Mapping[ScopeType, UUID] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.scope_type == ScopeType.ORGANIZATION:
            if self.scope_id is not None:
                raise ValueError("ORGANIZATION scope requires scope_id=None")
            if self.ancestors:
                raise ValueError("ORGANIZATION scope cannot have ancestors")
        else:
            if self.scope_id is None:
                raise ValueError(f"{self.scope_type.value} scope requires a non-null scope_id")


@dataclass(frozen=True, slots=True)
class AuthorizationRequest:
    """Encapsulates parameters required to evaluate an authorization decision."""

    user_id: UUID
    organization_id: UUID
    permission_code: str
    target_scope: TargetScope


@dataclass(frozen=True, slots=True)
class AuthorizationContext:
    user_id: UUID
    organization_id: UUID
    effective_assignments: Sequence[RoleAssignment]


class AccessPolicyEngine:
    """Stateless policy engine that evaluates candidate role assignments against a request."""

    @classmethod
    def evaluate(
        cls,
        request: AuthorizationRequest,
        candidate_assignments: Sequence[RoleAssignment],
    ) -> Decision:
        if not cls.validate_permission_code(request.permission_code):
            logger.warning(
                "authorization_denied_malformed_permission",
                permission_code=request.permission_code,
                user_id=str(request.user_id),
            )
            return Decision.DENY

        for assignment in candidate_assignments:
            if not cls._is_assignment_eligible(assignment, request):
                continue
            if not cls._matches_scope_hierarchy(assignment, request.target_scope):
                continue
            if cls._has_matching_permission(assignment, request.permission_code):
                logger.debug(
                    "authorization_granted",
                    user_id=str(request.user_id),
                    organization_id=str(request.organization_id),
                    permission=request.permission_code,
                    role_id=str(assignment.role_id),
                    scope_type=request.target_scope.scope_type.value,
                )
                return Decision.ALLOW

        logger.debug(
            "authorization_denied",
            user_id=str(request.user_id),
            organization_id=str(request.organization_id),
            permission=request.permission_code,
            scope_type=request.target_scope.scope_type.value,
        )
        return Decision.DENY

    @staticmethod
    def validate_permission_code(code: str) -> bool:
        if not code or not isinstance(code, str):
            return False
        return bool(PERMISSION_CODE_REGEX.match(code))

    @staticmethod
    def _is_assignment_eligible(
        assignment: RoleAssignment,
        request: AuthorizationRequest,
    ) -> bool:
        """Verifies explicit user, tenant, lifecycle, and active role invariants."""
        if assignment.user_id != request.user_id:
            return False
        if assignment.organization_id != request.organization_id:
            return False
        if not assignment.is_effective:
            return False
        if assignment.role is None or not assignment.role.is_active:
            return False

        return True

    @staticmethod
    def _matches_scope_hierarchy(
        assignment: RoleAssignment,
        target_scope: TargetScope,
    ) -> bool:
        if assignment.scope_type == ScopeType.ORGANIZATION:
            return True
        if (
            assignment.scope_type == target_scope.scope_type
            and assignment.scope_id == target_scope.scope_id
        ):
            return True
        if target_scope.ancestors and assignment.scope_type in target_scope.ancestors:
            return assignment.scope_id == target_scope.ancestors[assignment.scope_type]

        return False

    @staticmethod
    def _has_matching_permission(
        assignment: RoleAssignment,
        required_permission: str,
    ) -> bool:
        """Checks if any permission linked to the assigned role grants required_permission."""
        if not assignment.role or not assignment.role.role_permissions:
            return False
        for role_perm in assignment.role.role_permissions:
            if role_perm.permission is None:
                continue
            granted_code = role_perm.permission.code
            if AccessPolicyEngine.match_permission_pattern(granted_code, required_permission):
                return True
        return False

    @staticmethod
    def match_permission_pattern(granted_code: str, required_permission: str) -> bool:
        """Exact-match comparison between granted and requested permission codes."""
        return granted_code == required_permission


def can(
    request: AuthorizationRequest,
    context: AuthorizationContext | Sequence[RoleAssignment],
) -> bool:
    """Evaluates an authorization request against an AuthorizationContext or assignment list."""
    assignments = (
        context.effective_assignments
        if isinstance(context, AuthorizationContext)
        else context
    )
    return AccessPolicyEngine.evaluate(request, assignments) == Decision.ALLOW


def authorize(
    request: AuthorizationRequest,
    context: AuthorizationContext | Sequence[RoleAssignment],
) -> Decision:
    """Evaluates an authorization request and returns explicit Decision enum."""
    assignments = (
        context.effective_assignments
        if isinstance(context, AuthorizationContext)
        else context
    )
    return AccessPolicyEngine.evaluate(request, assignments)