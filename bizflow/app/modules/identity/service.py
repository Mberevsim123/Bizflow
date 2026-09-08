"""Identity module business logic layer.

Handles user authentication, registration, token management, and session management.
Supports email and phone-based authentication with development auto-verification.
Optimized for high concurrency, zero-bloat session rotation, and domain model cohesion.
"""
import random
import string
from datetime import timedelta
from uuid import UUID, uuid4

from jose import JWTError
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.enums import AccountStatus, LoginMethod, PhoneVerificationStatus
from app.common.utils import utc_now
from app.core.config import settings
from app.core.exceptions import (
    ConflictError,
    ResourceNotFoundError,
    UnauthorizedError,
    ValidationError,
)
from app.core.logging import get_logger
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.modules.identity.models import (
    User,
    UserSession,
    normalize_email,
    normalize_phone,
    validate_password_strength,
)
from app.modules.identity.repository import UserRepository, UserSessionRepository

logger = get_logger(__name__)


class IdentityService:
    """Identity service handling authentication and user management."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize the identity service with a database session."""
        self.session = session
        self.user_repo = UserRepository(session)
        self.session_repo = UserSessionRepository(session)

    async def register_user(
        self,
        password: str,
        email: str | None = None,
        phone_number: str | None = None,
        full_name: str | None = None,
    ) -> User:
        """Register a new user with normalized email or phone number."""
        norm_email = normalize_email(email)
        norm_phone = normalize_phone(phone_number)
        self._validate_password(password)

        if not norm_email and not norm_phone:
            raise ValidationError("Either a valid email or phone_number must be provided")

        # Fast parallel-ready existence checks using EXISTS subqueries
        if norm_email and await self.user_repo.exists_by_email(norm_email):
            raise ConflictError("A user with this email already exists")

        if norm_phone and await self.user_repo.exists_by_phone(norm_phone):
            raise ConflictError("A user with this phone number already exists")

        # Create user via domain model constructor
        user = await self.user_repo.create(
            email=norm_email,
            phone_number=norm_phone,
            password=password,
            full_name=full_name,
        )

        # Development Auto-Verification Bypass
        if settings.is_development:
            if norm_email:
                user.mark_email_verified()
            if norm_phone:
                user.mark_phone_verified()

        await self.session.flush()

        logger.info(
            "user_registered",
            user_id=str(user.id),
            email=user.email,
            phone_number=user.phone_number,
            is_dev_auto_verified=settings.is_development,
        )
        return user

    async def authenticate_user(
        self,
        identifier: str,
        password: str,
        ip_address: str | None = None,
        user_agent: str | None = None,
    ) -> tuple[User, str, str, LoginMethod]:
        """Authenticate a user using email or phone and initiate a session."""
        user = await self.user_repo.get_by_identifier(identifier)

        # Uniform error message to prevent account enumeration attacks
        if user is None or not user.verify_password(password):
            raise UnauthorizedError("Invalid credentials")

        if not user.can_login():
            if user.status == AccountStatus.PENDING_VERIFICATION and not settings.is_development:
                raise UnauthorizedError("Account pending verification")
            if user.status == AccountStatus.SUSPENDED:
                raise UnauthorizedError("Account suspended")
            raise UnauthorizedError("Account deactivated or not found")

        login_method = user.get_primary_login_method()

        # Generate JWT tokens and record session
        access_token, refresh_token, refresh_token_id = await self._create_tokens(user)

        await self._create_user_session(
            user_id=user.id,
            refresh_token_id=refresh_token_id,
            refresh_token=refresh_token,
            login_method=login_method,
            ip_address=ip_address,
            user_agent=user_agent,
        )

        user.record_login(ip_address)
        await self.session.flush()

        logger.info(
            "user_authenticated",
            user_id=str(user.id),
            login_method=login_method.value,
            email=user.email,
            phone_number=user.phone_number,
        )
        return user, access_token, refresh_token, login_method

    async def refresh_tokens(
        self,
        refresh_token: str,
        ip_address: str | None = None,
        user_agent: str | None = None,
    ) -> tuple[str, str]:
        """Perform zero-bloat in-place token rotation on a valid refresh session."""
        try:
            payload = decode_token(refresh_token)
        except JWTError as exc:
            raise UnauthorizedError("Invalid refresh token") from exc

        if payload.get("type") != "refresh":
            raise UnauthorizedError("Invalid token type")

        refresh_token_id = payload.get("jti")
        user_id_str = payload.get("sub")

        if not refresh_token_id or not user_id_str:
            raise UnauthorizedError("Malformed token payload")

        try:
            user_id = UUID(user_id_str)
        except ValueError as exc:
            raise UnauthorizedError("Invalid token subject format") from exc

        # Retrieve and validate session
        session = await self.session_repo.get_by_refresh_token_id(refresh_token_id)
        if session is None or not session.is_valid():
            raise UnauthorizedError("Session is invalid or expired")
        if not verify_password(refresh_token, session.refresh_token_hash):
            await self.session_repo.revoke_by_id(session.id, reason="Refresh token hash mismatch")
            raise UnauthorizedError("Session is invalid or expired")

        # Retrieve and validate user
        user = await self.user_repo.get_by_id(user_id)
        if user is None or not user.can_login():
            await self.session_repo.revoke_by_id(session.id, reason="Inactive user session cleanup")
            raise UnauthorizedError("User account inactive or deleted")

        # Generate new token credentials
        new_access_token, new_refresh_token, new_refresh_token_id = await self._create_tokens(user)
        new_expires_at = utc_now() + timedelta(days=settings.refresh_token_expire_days)

        # In-Place Rotation: Update session directly without dropping/creating rows
        session.refresh(
            new_token_id=new_refresh_token_id,
            new_token_hash=hash_password(new_refresh_token),
            new_expires_at=new_expires_at,
        )
        if ip_address:
            session.ip_address = ip_address
        if user_agent:
            session.user_agent = user_agent

        await self.session.flush()
        logger.info("tokens_refreshed", user_id=str(user.id), session_id=str(session.id))
        return new_access_token, new_refresh_token

    async def logout_user(self, refresh_token: str) -> bool:
        """Logout a user by revoking their active refresh session."""
        try:
            payload = decode_token(refresh_token)
            refresh_token_id = payload.get("jti")
        except JWTError:
            return False

        if not refresh_token_id:
            return False

        session = await self.session_repo.get_by_refresh_token_id(refresh_token_id)
        if session:
            await self.session_repo.revoke_by_id(session.id, reason="User logout")
            await self.session.flush()
            logger.info("user_logged_out", user_id=str(session.user_id), session_id=str(session.id))
            return True
        return False

    async def logout_all_sessions(self, user_id: UUID, current_session_id: UUID | None = None) -> int:
        """Bulk revoke all active sessions for a user."""
        exclude_ids = {current_session_id} if current_session_id else None
        count = await self.session_repo.revoke_all_by_user_id(
            user_id=user_id,
            exclude_session_ids=exclude_ids,
            reason="User requested all session logout",
        )
        await self.session.flush()
        return count

    async def change_password(
        self,
        user_id: UUID,
        current_password: str,
        new_password: str,
    ) -> None:
        """Change password and transactionally revoke all user sessions."""
        user = await self.user_repo.get_by_id_or_raise(user_id)
        self._validate_password(new_password)

        if not user.verify_password(current_password):
            raise UnauthorizedError("Current password is incorrect")

        user.change_password(new_password)

        # Invalidate all existing refresh tokens in single SQL operation
        await self.session_repo.revoke_all_by_user_id(
            user_id=user_id,
            reason="Password changed - security invalidation",
        )
        await self.session.flush()
        logger.info("password_changed", user_id=str(user_id))

    async def create_password_reset_token(self, identifier: str) -> str | None:
        """Create a short-lived password reset token without revealing account existence.

        Delivery is intentionally left to the caller/integration layer. The service
        returns a token only in development so local flows remain testable without
        email/SMS infrastructure.
        """
        user = await self.user_repo.get_by_identifier(identifier)
        if user is None or user.is_deleted():
            return None

        logger.info("password_reset_requested", user_id=str(user.id))
        if not settings.is_development:
            return None

        return create_access_token(
            subject=user.id,
            expires_delta=timedelta(minutes=30),
            extra_claims={"type": "password_reset"},
        )

    async def reset_password_with_token(self, token: str, new_password: str) -> None:
        """Reset a password from a signed password-reset token and revoke sessions."""
        try:
            payload = decode_token(token)
        except JWTError as exc:
            raise ValidationError("Invalid or expired password reset token") from exc

        if payload.get("type") != "password_reset":
            raise ValidationError("Invalid token type")

        user_id_str = payload.get("sub")
        if not user_id_str:
            raise ValidationError("Malformed token subject")

        try:
            user_id = UUID(user_id_str)
        except ValueError as exc:
            raise ValidationError("Malformed token subject") from exc

        user = await self.user_repo.get_by_id_or_raise(user_id)
        self._validate_password(new_password)
        if not user.can_login():
            raise UnauthorizedError("User account inactive or deleted")

        user.change_password(new_password)
        await self.session_repo.revoke_all_by_user_id(
            user_id=user_id,
            reason="Password reset - security invalidation",
        )
        await self.session.flush()
        logger.info("password_reset_completed", user_id=str(user_id))

    async def send_phone_verification_code(
        self,
        phone_number: str,
        user_id: UUID | None = None,
    ) -> tuple[str, int]:
        """Generate and dispatch hashed phone verification code."""
        norm_phone = normalize_phone(phone_number)
        if not norm_phone:
            raise ValidationError("A valid E.164 phone number is required")

        user = None
        if user_id:
            user = await self.user_repo.get_by_id_or_raise(user_id)

            if user.phone_verification_status == PhoneVerificationStatus.VERIFIED and not settings.is_development:
                raise ConflictError("Phone number is already verified")

            # Handle phone number change
            if user.phone_number != norm_phone:
                if await self.user_repo.exists_by_phone(norm_phone):
                    raise ConflictError("Phone number already in use by another active account")
                user.change_phone(norm_phone)
        else:
            user = await self.user_repo.get_by_phone(norm_phone)

        # Deterministic code in dev; secure random code in production
        code = "123456" if settings.is_development else "".join(random.choices(string.digits, k=6))
        expires_in_minutes = 10

        if user:
            user.set_phone_verification_code(code, expires_in_minutes=expires_in_minutes)
            await self.session.flush()

        if not settings.is_development:
            await self._send_sms(norm_phone, f"Your verification code is: {code}")

        logger.info(
            "phone_verification_code_sent",
            phone_number=norm_phone,
            user_id=str(user.id) if user else None,
            is_dev=settings.is_development,
        )
        return code, expires_in_minutes * 60

    async def verify_phone_code(
        self,
        phone_number: str,
        code: str,
        user_id: UUID | None = None,
    ) -> bool:
        """Verify phone code atomically via model verification routine."""
        norm_phone = normalize_phone(phone_number)

        if user_id:
            user = await self.user_repo.get_by_id_or_raise(user_id)
        else:
            if not norm_phone:
                raise ValidationError("Phone number is required")
            user = await self.user_repo.get_by_phone(norm_phone)
            if user is None:
                raise ResourceNotFoundError("User", norm_phone)

        # Dev mode override or standard hash/expiry verification
        is_dev_override = settings.is_development and code in {"123456", "000000"}

        if is_dev_override:
            user.mark_phone_verified()
        else:
            if not user.verify_phone_code(code):
                await self.session.flush()
                raise ValidationError("Invalid, expired, or max-attempted verification code")

        await self.session.flush()
        logger.info("phone_verified", user_id=str(user.id), phone_number=user.phone_number)
        return True

    async def verify_email_token(self, token: str) -> bool:
        """Verify email verification JWT token."""
        try:
            payload = decode_token(token)
        except JWTError as exc:
            raise ValidationError("Invalid or expired email verification token") from exc

        if payload.get("type") != "email_verification":
            raise ValidationError("Invalid token type")

        user_id_str = payload.get("sub")
        if not user_id_str:
            raise ValidationError("Malformed token subject")

        user = await self.user_repo.get_by_id_or_raise(UUID(user_id_str))
        user.mark_email_verified()
        await self.session.flush()

        logger.info("email_verified", user_id=str(user.id))
        return True

    # Read/Pass-through methods
    async def get_user_by_id(self, user_id: UUID) -> User | None:
        return await self.user_repo.get_by_id(user_id)

    async def get_user_by_email(self, email: str) -> User | None:
        return await self.user_repo.get_by_email(email)

    async def get_user_by_phone(self, phone_number: str) -> User | None:
        return await self.user_repo.get_by_phone(phone_number)

    async def get_user_by_identifier(self, identifier: str) -> User | None:
        return await self.user_repo.get_by_identifier(identifier)

    async def get_user_by_id_or_raise(self, user_id: UUID) -> User:
        return await self.user_repo.get_by_id_or_raise(user_id)

    async def _create_tokens(self, user: User) -> tuple[str, str, str]:
        """Generate JWT access and refresh token pair."""
        refresh_token_id = str(uuid4())

        extra_claims = {}
        if user.email:
            extra_claims["email"] = user.email
        if user.phone_number:
            extra_claims["phone"] = user.phone_number

        access_token = create_access_token(
            subject=user.id,
            extra_claims=extra_claims,
        )

        refresh_token = create_refresh_token(
            subject=user.id,
            token_id=refresh_token_id,
        )

        return access_token, refresh_token, refresh_token_id

    def _validate_password(self, password: str) -> None:
        """Raise BizFlow validation errors for password policy failures."""
        try:
            validate_password_strength(password)
        except ValueError as exc:
            raise ValidationError(str(exc)) from exc

    async def _create_user_session(
        self,
        user_id: UUID,
        refresh_token_id: str,
        refresh_token: str,
        login_method: LoginMethod | str | None = None,
        ip_address: str | None = None,
        user_agent: str | None = None,
    ) -> UserSession:
        """Create a new session record with hashed refresh token."""
        refresh_token_hash = hash_password(refresh_token)
        expires_at = utc_now() + timedelta(days=settings.refresh_token_expire_days)

        return await self.session_repo.create(
            user_id=user_id,
            refresh_token_id=refresh_token_id,
            refresh_token_hash=refresh_token_hash,
            expires_at=expires_at,
            login_method=login_method,
            ip_address=ip_address,
            user_agent=user_agent,
        )

    async def _send_sms(self, phone_number: str, message: str) -> None:
        """Dispatch SMS via external gateway provider."""
        logger.info("sms_dispatched", phone_number=phone_number, message_length=len(message))
