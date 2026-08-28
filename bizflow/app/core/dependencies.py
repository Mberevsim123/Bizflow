"""FastAPI dependencies for authentication, authorization, tenant resolution, and request context.

Serves as the cross-module security and enforcement boundary for BizFlow APIs.
"""

from __future__ import annotations

from typing import Annotated, Any, Callable, Mapping
from uuid import UUID

from fastapi import Depends, Header, HTTPException, Path, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt.exceptions import InvalidTokenError
from pydantic import BaseModel, ConfigDict
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db_session
from app.core.exceptions import (
    BizFlowError,
    TenantIsolationError,
    UnauthorizedError,
    ValidationError,
    bizflow_error_to_http,
)
from app.core.logging import get_logger
from app.core.security import decode_token
from app.modules.access.models import ScopeType
from app.modules.access.policies import AuthorizationContext, TargetScope
from app.modules.access.service import AccessService, ActorContext

logger = get_logger(__name__)

# HTTP Bearer security scheme
security_bearer = HTTPBearer(auto_error=False)


# ===== Database Session Dependency =====


async def get_db(
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> AsyncSession:
    """Alias for get_db_session for clean dependency injection across routes.

    This is a bare pass-through — it does not commit or roll back
    anything itself. Transaction lifecycle (commit on clean exit,
    rollback on exception) is owned by get_db_session in app.core.database.
    AccessService (and every other module service) uses session.begin_nested()
    savepoints and never commits directly, ensuring atomic writes.
    """
    return session


# ===== Authentication Dependencies =====


async def get_current_user_id(
    credentials: Annotated[
        HTTPAuthorizationCredentials | None,
        Depends(security_bearer),
    ],
) -> UUID:
    """Extracts and validates the current user ID from the bearer JWT access token.

    Raises:
        HTTPException: 401 if token is missing, invalid, expired, or malformed.
    """
    if credentials is None:
        raise bizflow_error_to_http(
            UnauthorizedError("Authentication required: missing token")
        )

    token = credentials.credentials

    try:
        payload = decode_token(token)
    except InvalidTokenError as exc:
        logger.warning("token_decode_failed", error=str(exc))
        raise bizflow_error_to_http(
            UnauthorizedError("Invalid or expired token")
        ) from exc

    token_type = payload.get("type")
    if token_type != "access":
        raise bizflow_error_to_http(
            UnauthorizedError("Invalid token type: access token required")
        )

    user_id_str = payload.get("sub")
    if user_id_str is None:
        raise bizflow_error_to_http(
            UnauthorizedError("Invalid token: missing subject")
        )

    try:
        user_id = UUID(user_id_str)
    except ValueError as exc:
        raise bizflow_error_to_http(
            UnauthorizedError("Invalid token: malformed subject")
        ) from exc

    return user_id


async def get_current_user_id_optional(
    credentials: Annotated[
        HTTPAuthorizationCredentials | None,
        Depends(security_bearer),
    ],
) -> UUID | None:
    """Extracts the authenticated user ID if a valid token is provided, else returns None."""
    if credentials is None:
        return None

    try:
        return await get_current_user_id(credentials)
    except HTTPException:
        return None


# ===== Tenant Resolution Dependencies =====


async def get_current_organization_id(
    x_organization_id: Annotated[str | None, Header(alias="X-Organization-ID")] = None,
    organization_id_path: Annotated[str | None, Path(alias="organization_id")] = None,
    org_id_path: Annotated[str | None, Path(alias="org_id")] = None,
) -> UUID:
    """Resolves and validates tenant organization context from URL path parameters or HTTP headers.

    Anti-Conflict Rule:
    If both path parameter and X-Organization-ID header are present and disagree, access is denied.

    Raises:
        HTTPException: 400 for malformed UUIDs, 403 for conflicting tenant claims, or 400 if absent.
    """
    path_org_id = organization_id_path or org_id_path

    # Anti-conflict rule enforcement
    if (
        path_org_id
        and x_organization_id
        and path_org_id.strip().lower() != x_organization_id.strip().lower()
    ):
        raise bizflow_error_to_http(
            TenantIsolationError(
                "Conflicting tenant context: URL path organization_id does not match X-Organization-ID header."
            )
        )

    raw_org_id = path_org_id or x_organization_id
    if not raw_org_id:
        raise bizflow_error_to_http(
            TenantIsolationError("Organization context required. Provide 'X-Organization-ID' header or path parameter.")
        )

    try:
        return UUID(raw_org_id)
    except ValueError as exc:
        raise bizflow_error_to_http(
            ValidationError("Malformed organization ID context.")
        ) from exc


async def get_actor_context(
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
) -> ActorContext:
    """Builds an immutable ActorContext combining verified user and organization IDs."""
    return ActorContext(actor_id=user_id, organization_id=organization_id)


async def get_authorization_context(
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> AuthorizationContext:
    """Constructs and caches an AuthorizationContext for the actor via FastAPI dependency injection."""
    service = AccessService(session)
    try:
        return await service.build_authorization_context(actor)
    except BizFlowError as exc:
        raise bizflow_error_to_http(exc) from exc


# ===== Authoritative Permission Enforcement Dependency Factory =====


def require_permission(
    permission_code: str,
    scope_type: ScopeType = ScopeType.ORGANIZATION,
    scope_id_param_name: str | None = None,
    ancestor_scope_params: Mapping[ScopeType, str] | None = None,
) -> Callable[..., Any]:
    """Dependency factory enforcing canonical permission authorization via AccessService.

    Usage Examples:
        # Organization Scope Check
        @router.get(
            "/{organization_id}",
            dependencies=[Depends(require_permission("org.organization.read"))]
        )

        # Granular Branch Scope Check
        @router.get(
            "/branches/{branch_id}",
            dependencies=[
                Depends(
                    require_permission(
                        "org.branch.read",
                        scope_type=ScopeType.BRANCH,
                        scope_id_param_name="branch_id",
                    )
                )
            ],
        )
    """

    async def dependency(
        request: Request,
        actor: Annotated[ActorContext, Depends(get_actor_context)],
        auth_context: Annotated[AuthorizationContext, Depends(get_authorization_context)],
        session: Annotated[AsyncSession, Depends(get_db)],
    ) -> None:
        target_scope_id: UUID | None = None

        if scope_type != ScopeType.ORGANIZATION:
            if not scope_id_param_name:
                raise bizflow_error_to_http(
                    ValidationError(f"Scope type '{scope_type.value}' requires a path parameter name.")
                )

            raw_scope_id = request.path_params.get(scope_id_param_name)
            if not raw_scope_id:
                raise bizflow_error_to_http(
                    ValidationError(f"Path parameter '{scope_id_param_name}' not found for scope check.")
                )

            try:
                target_scope_id = UUID(str(raw_scope_id))
            except ValueError as exc:
                raise bizflow_error_to_http(
                    ValidationError(f"Invalid UUID path parameter '{scope_id_param_name}'.")
                ) from exc

        ancestors: dict[ScopeType, UUID] = {}
        if ancestor_scope_params:
            for ancestor_type, param_name in ancestor_scope_params.items():
                raw_ancestor_id = request.path_params.get(param_name)
                if not raw_ancestor_id:
                    raise bizflow_error_to_http(
                        ValidationError(f"Path parameter '{param_name}' not found for ancestor scope check.")
                    )
                try:
                    ancestors[ancestor_type] = UUID(str(raw_ancestor_id))
                except ValueError as exc:
                    raise bizflow_error_to_http(
                        ValidationError(f"Invalid UUID path parameter '{param_name}'.")
                    ) from exc

        target_scope = TargetScope(scope_type=scope_type, scope_id=target_scope_id, ancestors=ancestors)
        service = AccessService(session)

        try:
            await service.require_permission(
                actor=actor,
                permission_code=permission_code,
                target_scope=target_scope,
                context=auth_context,
            )
        except BizFlowError as exc:
            raise bizflow_error_to_http(exc) from exc

    return dependency


# ===== Request Audit Metadata Dependency =====


async def get_request_info(request: Request) -> dict:
    """Extracts request metadata context for audit logging."""
    return {
        "client_host": request.client.host if request.client else None,
        "method": request.method,
        "path": request.url.path,
        "user_agent": request.headers.get("user-agent"),
        "request_id": request.headers.get("x-request-id"),
    }


class AIRequestContext(BaseModel):
    """Validated context container enforcing explicit multi-tenant parameters for AI operations."""

    organization_id: UUID
    user_id: UUID

    model_config = ConfigDict(frozen=True)


async def get_ai_request_context(
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
) -> AIRequestContext:
    """Combines verified user and organization IDs into a thread-safe AI context."""
    return AIRequestContext(organization_id=organization_id, user_id=user_id)