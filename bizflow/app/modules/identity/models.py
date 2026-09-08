"""Identity module SQLAlchemy models.

Users, sessions, and authentication-related entities with phone number support.
"""
from datetime import datetime, timedelta
import re
from typing import TYPE_CHECKING
from uuid import UUID, uuid4

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Enum as SQLEnum,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.common.enums import AccountStatus, LoginMethod, PhoneVerificationStatus
from app.common.types import PrimaryKey
from app.common.utils import utc_now
from app.core.database import Base
from app.core.security import hash_password, verify_password

if TYPE_CHECKING:
    from app.modules.organization.models import OrganizationMembership


E164_REGEX = r"^\+[1-9]\d{6,14}$"


def validate_password_strength(password: str) -> str:
    """Validate BizFlow's baseline password policy."""
    if len(password) < 8:
        raise ValueError("Password must be at least 8 characters long")
    if not re.search(r"[A-Z]", password):
        raise ValueError("Password must contain at least one uppercase letter")
    if not re.search(r"[a-z]", password):
        raise ValueError("Password must contain at least one lowercase letter")
    if not re.search(r"[0-9]", password):
        raise ValueError("Password must contain at least one digit")
    if not re.search(r'[!@#$%^&*(),.?":{}|<>]', password):
        raise ValueError("Password must contain at least one special character")
    return password


def normalize_email(email: str | None) -> str | None:
    """Centralized email normalization."""
    if not email:
        return None
    cleaned = email.strip().lower()
    if not cleaned or "@" not in cleaned:
        raise ValueError("Invalid email address format")
    return cleaned


def normalize_phone(phone: str | None) -> str | None:
    """Centralized phone normalization and E.164 validation."""
    if not phone:
        return None
    cleaned = re.sub(r"[\s\-\(\)]", "", phone.strip())
    if not re.match(E164_REGEX, cleaned):
        raise ValueError("Phone number must be in valid E.164 format (e.g., +1234567890)")
    return cleaned


class User(Base):
    """User account model with phone number support."""

    __tablename__ = "users"

    MAX_OTP_ATTEMPTS: int = 5

    # Single-line field declarations
    id: Mapped[PrimaryKey] = mapped_column(primary_key=True, default=uuid4, doc="Unique user identifier")
    email: Mapped[str | None] = mapped_column(String(255), nullable=True, doc="User email address (optional, used for login if provided)")
    phone_number: Mapped[str | None] = mapped_column(String(20), nullable=True, doc="User phone number in canonical E.164 format")
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False, doc="Bcrypt or Argon2 hashed password")
    full_name: Mapped[str | None] = mapped_column(String(255), nullable=True, doc="User's full name")
    avatar_url: Mapped[str | None] = mapped_column(String(512), nullable=True, doc="URL to user's avatar image")
    status: Mapped[AccountStatus] = mapped_column(SQLEnum(AccountStatus, native_enum=False, length=50), default=AccountStatus.PENDING_VERIFICATION, nullable=False, doc="User account status")
    is_superuser: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, doc="Superuser privilege flag")
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, doc="Timestamp of last successful login")
    last_login_ip: Mapped[str | None] = mapped_column(String(45), nullable=True, doc="IP address of last login")
    email_verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, doc="Timestamp when email was verified")
    phone_verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, doc="Timestamp when phone was verified")
    phone_verification_status: Mapped[PhoneVerificationStatus] = mapped_column(SQLEnum(PhoneVerificationStatus, native_enum=False, length=50), default=PhoneVerificationStatus.UNVERIFIED, nullable=False, doc="Phone verification status")
    phone_verification_hash: Mapped[str | None] = mapped_column(String(255), nullable=True, doc="Hashed phone verification code")
    phone_verification_attempts: Mapped[int] = mapped_column(Integer, default=0, nullable=False, doc="Counter for failed OTP verification attempts")
    phone_verification_code_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, doc="Expiration timestamp for active phone OTP")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False, doc="Creation timestamp")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False, doc="Last update timestamp")
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, doc="Soft delete timestamp")

    # Relationships
    sessions: Mapped[list["UserSession"]] = relationship(back_populates="user", cascade="all, delete-orphan", lazy="selectin")
    memberships: Mapped[list["OrganizationMembership"]] = relationship(back_populates="user", foreign_keys="[OrganizationMembership.user_id]", cascade="all, delete-orphan", lazy="selectin")

    __table_args__ = (
        Index("uix_users_email_active", func.lower(email), unique=True, postgresql_where=text("deleted_at IS NULL")),
        Index("uix_users_phone_active", phone_number, unique=True, postgresql_where=text("deleted_at IS NULL")),
        Index("ix_users_status", status),
        Index("ix_users_phone_verification_status", phone_verification_status),

        # Database CHECK constraints aligned with Enum values
        CheckConstraint("email IS NOT NULL OR phone_number IS NOT NULL", name="ck_users_at_least_one_identifier"),
        CheckConstraint("phone_number IS NULL OR phone_number ~ '^\\+[1-9]\\d{6,14}$'", name="ck_users_phone_e164_format"),
        CheckConstraint(f"(deleted_at IS NULL AND status != '{AccountStatus.DEACTIVATED.value}') OR (deleted_at IS NOT NULL AND status = '{AccountStatus.DEACTIVATED.value}')", name="ck_users_deleted_status_sync"),
        CheckConstraint("email_verified_at IS NULL OR email IS NOT NULL", name="ck_users_email_verified_requires_email"),
        CheckConstraint("phone_verified_at IS NULL OR phone_number IS NOT NULL", name="ck_users_phone_verified_requires_phone"),
        CheckConstraint(f"(phone_verification_status = '{PhoneVerificationStatus.VERIFIED.value}' AND phone_verified_at IS NOT NULL) OR (phone_verification_status != '{PhoneVerificationStatus.VERIFIED.value}')", name="ck_users_phone_verified_status_sync"),
        CheckConstraint("phone_verification_attempts >= 0 AND phone_verification_attempts <= 5", name="ck_users_otp_attempts_range"),
        CheckConstraint(
            "(phone_verification_hash IS NULL AND phone_verification_code_expires_at IS NULL) OR "
            "(phone_verification_hash IS NOT NULL AND phone_verification_code_expires_at IS NOT NULL)",
            name="ck_users_otp_hash_expiry_sync",
        ),
    )

    @classmethod
    def create(
        cls,
        email: str | None = None,
        phone_number: str | None = None,
        password: str = "",
        full_name: str | None = None,
        is_superuser: bool = False,
    ) -> "User":
        norm_email = normalize_email(email)
        norm_phone = normalize_phone(phone_number)

        if not norm_email and not norm_phone:
            raise ValueError("At least one valid identifier (email or phone) must be provided")

        validate_password_strength(password)

        return cls(
            email=norm_email,
            phone_number=norm_phone,
            password_hash=hash_password(password),
            full_name=full_name.strip() if full_name else None,
            is_superuser=is_superuser,
            status=AccountStatus.PENDING_VERIFICATION,
        )

    def change_email(self, new_email: str) -> None:
        """Safely change email and immediately revoke email verification status."""
        norm_email = normalize_email(new_email)
        if not norm_email:
            raise ValueError("New email cannot be empty")
        self.email = norm_email
        self.email_verified_at = None
        self._sync_status()

    def change_phone(self, new_phone: str) -> None:
        """Safely change phone number, revoke phone verification, and clear OTP state."""
        norm_phone = normalize_phone(new_phone)
        if not norm_phone:
            raise ValueError("New phone number cannot be empty")
        self.phone_number = norm_phone
        self.phone_verified_at = None
        self.phone_verification_status = PhoneVerificationStatus.UNVERIFIED
        self.clear_otp_state()
        self._sync_status()

    def set_phone_verification_code(self, plain_code: str, expires_in_minutes: int = 10) -> None:
        """Hash the OTP, set expiration, and reset attempt counter."""
        if not plain_code or len(plain_code) < 4:
            raise ValueError("Verification code must be at least 4 digits")
        if self.is_deleted():
            raise ValueError("Cannot set verification code for deleted account")

        self.phone_verification_hash = hash_password(plain_code)
        self.phone_verification_attempts = 0
        self.phone_verification_code_expires_at = utc_now() + timedelta(minutes=expires_in_minutes)
        self.phone_verification_status = PhoneVerificationStatus.PENDING

    def verify_phone_code(self, plain_code: str) -> bool:
        """Verify an OTP code, increment attempt counter on failure, and mark phone verified on success."""
        if not self.phone_verification_hash or not self.phone_verification_code_expires_at:
            return False

        if utc_now() > self.phone_verification_code_expires_at:
            self.phone_verification_status = PhoneVerificationStatus.FAILED
            self.clear_otp_state()
            return False

        if self.phone_verification_attempts >= self.MAX_OTP_ATTEMPTS:
            self.phone_verification_status = PhoneVerificationStatus.FAILED
            self.clear_otp_state()
            return False

        if not verify_password(plain_code, self.phone_verification_hash):
            self.phone_verification_attempts += 1
            if self.phone_verification_attempts >= self.MAX_OTP_ATTEMPTS:
                self.phone_verification_status = PhoneVerificationStatus.FAILED
                self.clear_otp_state()
            return False

        # On success
        self.mark_phone_verified()
        return True

    def mark_email_verified(self) -> None:
        if not self.email:
            raise ValueError("Cannot mark email verified when no email is attached")
        self.email_verified_at = utc_now()
        self._sync_status()

    def mark_phone_verified(self) -> None:
        if not self.phone_number:
            raise ValueError("Cannot mark phone verified when no phone number is attached")
        self.phone_verified_at = utc_now()
        self.phone_verification_status = PhoneVerificationStatus.VERIFIED
        self.clear_otp_state()
        self._sync_status()

    def clear_otp_state(self) -> None:
        """Fully wipe OTP attributes."""
        self.phone_verification_hash = None
        self.phone_verification_attempts = 0
        self.phone_verification_code_expires_at = None

    def change_password(self, new_password: str) -> None:
        """Change user password."""
        validate_password_strength(new_password)
        self.password_hash = hash_password(new_password)

    def _sync_status(self) -> None:
        """Synchronize user account status with verification flags."""
        if self.deleted_at is not None:
            self.status = AccountStatus.DEACTIVATED
            return

        email_ok = (self.email is None) or (self.email_verified_at is not None)
        phone_ok = (self.phone_number is None) or (self.phone_verified_at is not None)

        if email_ok and phone_ok:
            self.status = AccountStatus.ACTIVE
        else:
            self.status = AccountStatus.PENDING_VERIFICATION

    def verify_password(self, plain_password: str) -> bool:
        if not self.password_hash or not self.can_login():
            return False
        return verify_password(plain_password, self.password_hash)

    def record_login(self, ip_address: str | None = None) -> None:
        if not self.can_login():
            raise ValueError("Deactivated or soft-deleted users cannot record logins")
        self.last_login_at = utc_now()
        if ip_address:
            self.last_login_ip = ip_address

    def is_active(self) -> bool:
        return self.status == AccountStatus.ACTIVE and self.deleted_at is None

    def is_deleted(self) -> bool:
        return self.deleted_at is not None

    def can_login(self) -> bool:
        return self.is_active() and not self.is_deleted()

    def get_primary_login_method(self) -> LoginMethod:
        """Get primary login method enum value."""
        if self.email and self.phone_number:
            return LoginMethod.EMAIL_OR_PHONE
        if self.email:
            return LoginMethod.EMAIL
        if self.phone_number:
            return LoginMethod.PHONE
        raise ValueError("User has no login identifier attached")

    def soft_delete(self) -> None:
        """Soft delete user account and mark deactivated."""
        self.deleted_at = utc_now()
        self.status = AccountStatus.DEACTIVATED
        self.clear_otp_state()

    def restore(self) -> None:
        """Restore a soft-deleted user account and recalculate status."""
        self.deleted_at = None
        self._sync_status()

    def __repr__(self) -> str:
        identifier = self.email or self.phone_number or "no-identifier"
        return f"<User(id={self.id}, identifier={identifier}, status={self.status.value})>"


class UserSession(Base):
    """User session model for refresh token tracking and session management."""

    __tablename__ = "user_sessions"

    # Single-line field declarations
    id: Mapped[PrimaryKey] = mapped_column(primary_key=True, default=uuid4, doc="Unique session identifier")
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, doc="Associated user ID")
    refresh_token_id: Mapped[str] = mapped_column(String(36), unique=True, nullable=False, doc="JWT refresh token ID (jti)")
    refresh_token_hash: Mapped[str] = mapped_column(String(255), nullable=False, doc="Hashed refresh token for validation")
    login_method: Mapped[LoginMethod | None] = mapped_column(SQLEnum(LoginMethod, native_enum=False, length=50), nullable=True, doc="Method used for login")
    ip_address: Mapped[str | None] = mapped_column(String(45), nullable=True, doc="IP address of the session")
    user_agent: Mapped[str | None] = mapped_column(Text, nullable=True, doc="User agent string")
    is_revoked: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, doc="Revocation flag")
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, doc="Timestamp when revoked")
    revoked_reason: Mapped[str | None] = mapped_column(String(255), nullable=True, doc="Reason for session revocation")
    last_used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, doc="Timestamp of last refresh usage")
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, doc="Session expiration timestamp")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False, doc="Creation timestamp")

    # Relationships
    user: Mapped["User"] = relationship(back_populates="sessions")

    __table_args__ = (
        Index("ix_user_sessions_user_id", user_id),
        Index("ix_user_sessions_validity", user_id, is_revoked, expires_at),
        CheckConstraint("expires_at > created_at", name="ck_user_sessions_expires_after_created"),
        CheckConstraint("(is_revoked = FALSE AND revoked_at IS NULL) OR (is_revoked = TRUE AND revoked_at IS NOT NULL)", name="ck_user_sessions_revoked_sync"),
    )

    @classmethod
    def create(
        cls,
        user_id: UUID,
        refresh_token_id: str,
        refresh_token_hash: str,
        expires_at: datetime,
        login_method: LoginMethod | str | None = None,
        ip_address: str | None = None,
        user_agent: str | None = None,
    ) -> "UserSession":
        if expires_at <= utc_now():
            raise ValueError("Session expiration time must be in the future")

        parsed_method = LoginMethod(login_method) if isinstance(login_method, str) else login_method

        return cls(
            user_id=user_id,
            refresh_token_id=refresh_token_id,
            refresh_token_hash=refresh_token_hash,
            expires_at=expires_at,
            login_method=parsed_method,
            ip_address=ip_address,
            user_agent=user_agent,
            is_revoked=False,
        )

    def refresh(self, new_token_id: str, new_token_hash: str, new_expires_at: datetime) -> None:
        """Rotate token on session refresh."""
        if not self.is_valid():
            raise ValueError("Cannot refresh an expired or revoked session")
        if new_expires_at <= utc_now():
            raise ValueError("New expiration time must be in the future")

        self.refresh_token_id = new_token_id
        self.refresh_token_hash = new_token_hash
        self.expires_at = new_expires_at
        self.last_used_at = utc_now()

    def revoke(self, reason: str = "User logout") -> None:
        """Revoke session with reason."""
        if not self.is_revoked:
            self.is_revoked = True
            self.revoked_at = utc_now()
            self.revoked_reason = reason

    def is_expired(self) -> bool:
        return utc_now() >= self.expires_at

    def is_valid(self) -> bool:
        return not self.is_revoked and not self.is_expired()

    def __repr__(self) -> str:
        return f"<UserSession(id={self.id}, user_id={self.user_id}, revoked={self.is_revoked})>"
