"""Security utilities: password hashing, JWT tokens, and encryption.

All security-sensitive operations are centralized here.

Security stack:
- Argon2id password hashing via pwdlib
- PyJWT for JWT encoding/decoding
- Pydantic SecretStr for secret management
"""

from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import UUID

import jwt
from jwt.exceptions import InvalidTokenError
from pwdlib import PasswordHash

from app.core.config import settings


# ---------------------------------------------------------------------------
# Password hashing
# ---------------------------------------------------------------------------
#
# PasswordHash.recommended() uses Argon2id with secure recommended defaults.
#
# This intentionally replaces passlib/bcrypt for the new BizFlow
# authentication implementation.
#
password_hash = PasswordHash.recommended()


def verify_password(
    plain_password: str,
    hashed_password: str,
) -> bool:
    """Verify a plain-text password against a stored password hash.

    Args:
        plain_password: The password supplied by the user.
        hashed_password: The previously stored password hash.

    Returns:
        True if the password matches, otherwise False.
    """
    return password_hash.verify(plain_password, hashed_password)


def hash_password(password: str) -> str:
    """Hash a plain-text password using Argon2id.

    Args:
        password: The plain-text password.

    Returns:
        A secure password hash suitable for database storage.
    """
    return password_hash.hash(password)


# ---------------------------------------------------------------------------
# JWT helpers
# ---------------------------------------------------------------------------


def _get_secret_key() -> str:
    """Return the application JWT signing secret.

    Returns:
        The JWT signing secret.

    Raises:
        ValueError: If the configured secret is empty.
    """
    secret = settings.app_secret_key.get_secret_value()

    if not secret:
        raise ValueError("Application secret key is not configured.")

    return secret


def _get_algorithm() -> str:
    """Return the configured JWT signing algorithm."""
    return settings.algorithm


def create_access_token(
    subject: str | UUID,
    expires_delta: timedelta | None = None,
    extra_claims: dict[str, Any] | None = None,
) -> str:
    """Create a signed JWT access token.

    Args:
        subject: Token subject, normally the authenticated user's ID.
        expires_delta: Optional custom token lifetime.
        extra_claims: Additional application claims.

    Returns:
        Encoded JWT access token.
    """
    now = datetime.now(timezone.utc)

    if expires_delta is None:
        expires_delta = timedelta(
            minutes=settings.access_token_expire_minutes
        )

    expire = now + expires_delta

    payload: dict[str, Any] = {
        "sub": str(subject),
        "exp": expire,
        "iat": now,
        "type": "access",
    }

    if extra_claims:
        payload.update(extra_claims)

    return jwt.encode(
        payload,
        _get_secret_key(),
        algorithm=_get_algorithm(),
    )


def create_refresh_token(
    subject: str | UUID,
    token_id: str | UUID,
    expires_delta: timedelta | None = None,
) -> str:
    """Create a signed JWT refresh token.

    Args:
        subject: Token subject, normally the authenticated user's ID.
        token_id: Unique JWT ID used for refresh-token revocation.
        expires_delta: Optional custom token lifetime.

    Returns:
        Encoded JWT refresh token.
    """
    now = datetime.now(timezone.utc)

    if expires_delta is None:
        expires_delta = timedelta(
            days=settings.refresh_token_expire_days
        )

    expire = now + expires_delta

    payload: dict[str, Any] = {
        "sub": str(subject),
        "jti": str(token_id),
        "exp": expire,
        "iat": now,
        "type": "refresh",
    }

    return jwt.encode(
        payload,
        _get_secret_key(),
        algorithm=_get_algorithm(),
    )


def decode_token(token: str) -> dict[str, Any]:
    """Decode and validate a JWT token.

    Validation includes:

    - Signature verification
    - Algorithm verification
    - Expiration verification
    - Required claims

    Args:
        token: Encoded JWT token.

    Returns:
        Validated JWT payload.

    Raises:
        InvalidTokenError:
            If the token is malformed, expired, incorrectly signed,
            or otherwise invalid.
    """
    payload = jwt.decode(
        token,
        _get_secret_key(),
        algorithms=[_get_algorithm()],
        options={
            "require": [
                "sub",
                "exp",
                "iat",
                "type",
            ],
        },
    )

    if not isinstance(payload, dict):
        raise InvalidTokenError("Invalid JWT payload.")

    return payload


def get_token_subject(token: str) -> str:
    """Extract and validate the subject from a JWT.

    The token is fully decoded and validated before the subject is
    returned.

    Args:
        token: Encoded JWT token.

    Returns:
        The token subject.

    Raises:
        InvalidTokenError:
            If the token is invalid or does not contain a valid subject.
    """
    payload = decode_token(token)

    subject = payload.get("sub")

    if not subject:
        raise InvalidTokenError("JWT subject is missing.")

    return str(subject)


def get_token_type(token: str) -> str:
    """Return the validated JWT token type.

    Args:
        token: Encoded JWT token.

    Returns:
        ``access`` or ``refresh`` depending on the token.

    Raises:
        InvalidTokenError:
            If the token type is missing or unsupported.
    """
    payload = decode_token(token)

    token_type = payload.get("type")

    if token_type not in {"access", "refresh"}:
        raise InvalidTokenError("Invalid JWT token type.")

    return str(token_type)


def get_refresh_token_id(token: str) -> str:
    """Extract the JTI from a validated refresh token.

    Args:
        token: Encoded refresh token.

    Returns:
        The unique refresh-token ID.

    Raises:
        InvalidTokenError:
            If the token is not a valid refresh token or lacks JTI.
    """
    payload = decode_token(token)

    if payload.get("type") != "refresh":
        raise InvalidTokenError("Token is not a refresh token.")

    token_id = payload.get("jti")

    if not token_id:
        raise InvalidTokenError("Refresh token JTI is missing.")

    return str(token_id)