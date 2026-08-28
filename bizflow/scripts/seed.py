#!/usr/bin/env python3
"""Database seeding script.

Populates the database with initial test data for development.
"""
import asyncio

from app.core.database import get_db_context
from app.core.logging import configure_logging, get_logger
from app.core.security import hash_password
from app.modules.identity.models import User, AccountStatus, PhoneVerificationStatus
from app.modules.identity.repository import UserRepository

logger = get_logger(__name__)


async def seed_database() -> None:
    """Seed the database with test data."""
    configure_logging()
    logger.info("seed_start")

    async with get_db_context() as session:
        repo = UserRepository(session)

        # Check if we already have users
        existing_users = await repo.get_active_users(limit=1)
        if existing_users:
            logger.info("seed_skipped", message="Database already has users")
            return

        # Create test admin user with email
        admin = User(
            email="admin@bizflow.dev",
            phone_number="+1234567890",
            password_hash=hash_password("Admin123!"),
            full_name="System Administrator",
            status=AccountStatus.ACTIVE,
            is_superuser=True,
            phone_verification_status=PhoneVerificationStatus.VERIFIED,
            phone_verified_at=utc_now(),
        )
        session.add(admin)

        # Create test regular user with email
        user = User(
            email="user@bizflow.dev",
            phone_number="+1987654321",
            password_hash=hash_password("User123!"),
            full_name="Test User",
            status=AccountStatus.ACTIVE,
            is_superuser=False,
            phone_verification_status=PhoneVerificationStatus.VERIFIED,
            phone_verified_at=utc_now(),
        )
        session.add(user)

        # Create a user with phone only (no email)
        phone_user = User(
            email=None,
            phone_number="+1122334455",
            password_hash=hash_password("Phone123!"),
            full_name="Phone Only User",
            status=AccountStatus.ACTIVE,
            is_superuser=False,
            phone_verification_status=PhoneVerificationStatus.VERIFIED,
            phone_verified_at=utc_now(),
        )
        session.add(phone_user)

        # Create a pending verification user
        pending = User(
            email="pending@bizflow.dev",
            phone_number="+1555666777",
            password_hash=hash_password("Pending123!"),
            full_name="Pending User",
            status=AccountStatus.PENDING_VERIFICATION,
            is_superuser=False,
            phone_verification_status=PhoneVerificationStatus.PENDING,
        )
        session.add(pending)

        await session.flush()
        logger.info(
            "seed_complete",
            admin_id=str(admin.id),
            user_id=str(user.id),
            phone_user_id=str(phone_user.id),
            pending_id=str(pending.id),
        )


# Import needed
from app.common.utils import utc_now  # noqa: E402


if __name__ == "__main__":
    asyncio.run(seed_database())