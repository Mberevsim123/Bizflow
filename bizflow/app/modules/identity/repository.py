"""Identity module repository layer.

Database operations for users, sessions, and authentication tokens.
Optimized for high-throughput ORM operation, set-based bulk state transitions,
and PostgreSQL functional index alignment.
"""
from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import exists, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.enums import AccountStatus, LoginMethod
from app.common.utils import utc_now
from app.core.exceptions import ResourceNotFoundError
from app.core.logging import get_logger
from app.modules.identity.models import User, UserSession, normalize_email, normalize_phone

logger = get_logger(__name__)


class UserRepository:
    """Repository for User database operations."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize the repository with an async database session."""
        self.session = session

    async def create(
        self,
        email: str | None = None,
        phone_number: str | None = None,
        password: str = "",
        full_name: str | None = None,
        is_superuser: bool = False,
    ) -> User:
        """Create a new user with normalized identifiers."""
        user = User.create(
            email=email,
            phone_number=phone_number,
            password=password,
            full_name=full_name,
            is_superuser=is_superuser,
        )
        self.session.add(user)
        await self.session.flush()
        logger.info(
            "user_created",
            user_id=str(user.id),
            email=user.email,
            phone_number=user.phone_number,
        )
        return user

    async def get_by_id(self, user_id: UUID, include_deleted: bool = False) -> User | None:
        """Get a user by primary key ID."""
        query = select(User).where(User.id == user_id)
        if not include_deleted:
            query = query.where(User.deleted_at.is_(None))
        result = await self.session.execute(query)
        return result.scalar_one_or_none()

    async def get_by_id_or_raise(self, user_id: UUID) -> User:
        """Get a user by ID or raise ResourceNotFoundError."""
        user = await self.get_by_id(user_id)
        if user is None:
            raise ResourceNotFoundError("User", str(user_id))
        return user

    async def get_by_ids(self, user_ids: set[UUID], include_deleted: bool = False) -> dict[UUID, User]:
        """Fetch users by IDs in one query, keyed by user ID."""
        if not user_ids:
            return {}

        query = select(User).where(User.id.in_(user_ids))
        if not include_deleted:
            query = query.where(User.deleted_at.is_(None))
        result = await self.session.execute(query)
        return {user.id: user for user in result.scalars().all()}

    async def get_by_email(self, email: str, include_deleted: bool = False) -> User | None:
        """Get a user by email, aligning with lower(email) functional index."""
        norm_email = normalize_email(email)
        if not norm_email:
            return None

        query = select(User).where(func.lower(User.email) == norm_email)
        if not include_deleted:
            query = query.where(User.deleted_at.is_(None))
        result = await self.session.execute(query)
        return result.scalar_one_or_none()

    async def get_by_phone(self, phone_number: str, include_deleted: bool = False) -> User | None:
        """Get a user by canonical E.164 phone number."""
        norm_phone = normalize_phone(phone_number)
        if not norm_phone:
            return None

        query = select(User).where(User.phone_number == norm_phone)
        if not include_deleted:
            query = query.where(User.deleted_at.is_(None))
        result = await self.session.execute(query)
        return result.scalar_one_or_none()

    async def get_by_identifier(
        self,
        identifier: str,
        include_deleted: bool = False,
    ) -> User | None:
        """Get a user by email or phone number automatically using set string lookup."""
        clean_identifier = identifier.strip()
        if "@" in clean_identifier:
            return await self.get_by_email(clean_identifier, include_deleted)
        return await self.get_by_phone(clean_identifier, include_deleted)

    async def get_by_email_or_raise(self, email: str) -> User:
        """Get a user by email or raise ResourceNotFoundError."""
        user = await self.get_by_email(email)
        if user is None:
            raise ResourceNotFoundError("User", email)
        return user

    async def update(self, user: User, **kwargs: Any) -> User:
        """Update a user using domain model routines to preserve verification invariants."""
        # Set comprehension to filter known updatable fields efficiently
        updatable_fields = {k: v for k, v in kwargs.items() if v is not None}

        if "password" in updatable_fields:
            user.change_password(updatable_fields.pop("password"))
        if "email" in updatable_fields:
            user.change_email(updatable_fields.pop("email"))
        if "phone_number" in updatable_fields:
            user.change_phone(updatable_fields.pop("phone_number"))

        # Apply remaining scalar field attributes safely
        for key, value in updatable_fields.items():
            if hasattr(user, key):
                setattr(user, key, value)

        await self.session.flush()
        logger.info("user_updated", user_id=str(user.id))
        return user

    async def soft_delete(self, user: User) -> None:
        """Soft delete a user and cascade revoke active sessions transactionally."""
        user.soft_delete()

        # Transactionally invalidate active sessions in single SQL bulk command
        now = utc_now()
        await self.session.execute(
            update(UserSession)
            .where(UserSession.user_id == user.id, UserSession.is_revoked.is_(False))
            .values(is_revoked=True, revoked_at=now, revoked_reason="User account soft-deleted")
        )
        await self.session.flush()
        logger.info("user_soft_deleted", user_id=str(user.id))

    async def exists_by_email(self, email: str) -> bool:
        """Check if an active user exists with email using an optimized EXISTS subquery."""
        norm_email = normalize_email(email)
        if not norm_email:
            return False

        stmt = select(
            exists().where(
                func.lower(User.email) == norm_email,
                User.deleted_at.is_(None),
            )
        )
        result = await self.session.execute(stmt)
        return bool(result.scalar())

    async def exists_by_phone(self, phone_number: str) -> bool:
        """Check if an active user exists with phone number using an optimized EXISTS subquery."""
        norm_phone = normalize_phone(phone_number)
        if not norm_phone:
            return False

        stmt = select(
            exists().where(
                User.phone_number == norm_phone,
                User.deleted_at.is_(None),
            )
        )
        result = await self.session.execute(stmt)
        return bool(result.scalar())

    async def get_active_users(self, limit: int = 100, offset: int = 0) -> list[User]:
        """Get paginated active users."""
        query = (
            select(User)
            .where(
                User.status == AccountStatus.ACTIVE,
                User.deleted_at.is_(None),
            )
            .offset(offset)
            .limit(limit)
        )
        result = await self.session.execute(query)
        return list(result.scalars().all())


class UserSessionRepository:
    """Repository for UserSession database operations."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize the repository with an async database session."""
        self.session = session

    async def create(
        self,
        user_id: UUID,
        refresh_token_id: str,
        refresh_token_hash: str,
        expires_at: datetime,
        login_method: LoginMethod | str | None = None,
        ip_address: str | None = None,
        user_agent: str | None = None,
    ) -> UserSession:
        """Create a new user session."""
        session = UserSession.create(
            user_id=user_id,
            refresh_token_id=refresh_token_id,
            refresh_token_hash=refresh_token_hash,
            expires_at=expires_at,
            login_method=login_method,
            ip_address=ip_address,
            user_agent=user_agent,
        )
        self.session.add(session)
        await self.session.flush()
        logger.info("user_session_created", session_id=str(session.id), user_id=str(user_id))
        return session

    async def get_by_refresh_token_id(self, refresh_token_id: str) -> UserSession | None:
        """Get a session by refresh token ID (jti)."""
        query = select(UserSession).where(UserSession.refresh_token_id == refresh_token_id)
        result = await self.session.execute(query)
        return result.scalar_one_or_none()

    async def get_by_refresh_token_id_or_raise(self, refresh_token_id: str) -> UserSession:
        """Get a session by refresh token ID or raise ResourceNotFoundError."""
        session = await self.get_by_refresh_token_id(refresh_token_id)
        if session is None:
            raise ResourceNotFoundError("Session", refresh_token_id)
        return session

    async def get_active_by_user_id(self, user_id: UUID) -> set[UserSession]:
        """Get set of all active non-expired sessions for a user."""
        query = select(UserSession).where(
            UserSession.user_id == user_id,
            UserSession.is_revoked.is_(False),
            UserSession.expires_at > utc_now(),
        )
        result = await self.session.execute(query)
        # Set comprehension for efficient deduplicated lookup
        return set(result.scalars().all())

    async def revoke_by_id(self, session_id: UUID, reason: str = "User logout") -> bool:
        """Revoke a session by ID directly in the database."""
        now = utc_now()
        stmt = (
            update(UserSession)
            .where(UserSession.id == session_id, UserSession.is_revoked.is_(False))
            .values(is_revoked=True, revoked_at=now, revoked_reason=reason)
        )
        result = await self.session.execute(stmt)
        await self.session.flush()
        revoked = result.rowcount > 0
        if revoked:
            logger.info("user_session_revoked", session_id=str(session_id))
        return revoked

    async def revoke_by_ids(self, session_ids: set[UUID], reason: str = "Bulk revocation") -> int:
        """Bulk revoke a set of session IDs using set operations."""
        if not session_ids:
            return 0

        now = utc_now()
        stmt = (
            update(UserSession)
            .where(UserSession.id.in_(session_ids), UserSession.is_revoked.is_(False))
            .values(is_revoked=True, revoked_at=now, revoked_reason=reason)
        )
        result = await self.session.execute(stmt)
        await self.session.flush()
        count = result.rowcount
        logger.info("user_sessions_bulk_revoked", count=count)
        return count

    async def revoke_all_by_user_id(
        self,
        user_id: UUID,
        exclude_session_ids: set[UUID] | None = None,
        reason: str = "Bulk user logout",
    ) -> int:
        """Revoke all sessions for a user in a single bulk operation."""
        now = utc_now()
        stmt = update(UserSession).where(
            UserSession.user_id == user_id,
            UserSession.is_revoked.is_(False),
        )

        if exclude_session_ids:
            stmt = stmt.where(UserSession.id.not_in(exclude_session_ids))

        stmt = stmt.values(is_revoked=True, revoked_at=now, revoked_reason=reason)
        result = await self.session.execute(stmt)
        await self.session.flush()
        count = result.rowcount
        logger.info("all_user_sessions_revoked", user_id=str(user_id), count=count)
        return count

    async def cleanup_expired(self) -> int:
        """Clean up expired sessions directly in SQL without loading objects into memory."""
        now = utc_now()
        stmt = (
            update(UserSession)
            .where(UserSession.expires_at < now, UserSession.is_revoked.is_(False))
            .values(is_revoked=True, revoked_at=now, revoked_reason="Session expired cleanup")
        )
        result = await self.session.execute(stmt)
        await self.session.flush()
        count = result.rowcount
        logger.info("expired_sessions_cleaned", count=count)
        return count
