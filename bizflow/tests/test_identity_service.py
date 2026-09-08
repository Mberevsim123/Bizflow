from __future__ import annotations

from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest

from app.core.exceptions import UnauthorizedError, ValidationError
from app.core.security import create_access_token, create_refresh_token, hash_password
from app.modules.identity.service import IdentityService


class FakeSession:
    async def flush(self) -> None:
        return None


class FakeUserRepository:
    def __init__(self, users_by_id: dict[UUID, SimpleNamespace] | None = None) -> None:
        self.users_by_id = users_by_id or {}

    async def get_by_id(self, user_id: UUID):
        return self.users_by_id.get(user_id)

    async def get_by_id_or_raise(self, user_id: UUID):
        return self.users_by_id[user_id]

    async def get_by_identifier(self, identifier: str):
        for user in self.users_by_id.values():
            if identifier in {user.email, user.phone_number}:
                return user
        return None


class FakeUserSessionRepository:
    def __init__(self, session_by_refresh_id: dict[str, SimpleNamespace] | None = None) -> None:
        self.session_by_refresh_id = session_by_refresh_id or {}
        self.revoked: list[tuple[UUID, str]] = []
        self.revoked_all: list[tuple[UUID, str]] = []

    async def get_by_refresh_token_id(self, refresh_token_id: str):
        return self.session_by_refresh_id.get(refresh_token_id)

    async def revoke_by_id(self, session_id: UUID, reason: str = "User logout") -> bool:
        self.revoked.append((session_id, reason))
        return True

    async def revoke_all_by_user_id(
        self,
        user_id: UUID,
        exclude_session_ids: set[UUID] | None = None,
        reason: str = "Bulk user logout",
    ) -> int:
        self.revoked_all.append((user_id, reason))
        return 1


def build_service() -> IdentityService:
    return IdentityService(FakeSession())  # type: ignore[arg-type]


@pytest.mark.asyncio
async def test_refresh_tokens_rejects_refresh_token_hash_mismatch() -> None:
    user_id = uuid4()
    refresh_token_id = str(uuid4())
    refresh_token = create_refresh_token(subject=user_id, token_id=refresh_token_id)
    stored_session = SimpleNamespace(
        id=uuid4(),
        user_id=user_id,
        refresh_token_hash=hash_password("different-refresh-token"),
        is_valid=lambda: True,
    )
    session_repo = FakeUserSessionRepository({refresh_token_id: stored_session})
    service = build_service()
    service.session_repo = session_repo

    with pytest.raises(UnauthorizedError):
        await service.refresh_tokens(refresh_token)

    assert session_repo.revoked == [(stored_session.id, "Refresh token hash mismatch")]


@pytest.mark.asyncio
async def test_reset_password_with_token_changes_password_and_revokes_sessions() -> None:
    user_id = uuid4()
    user = SimpleNamespace(
        id=user_id,
        email="ada@example.com",
        phone_number=None,
        password_changed_to=None,
        can_login=lambda: True,
        change_password=lambda new_password: setattr(user, "password_changed_to", new_password),
    )
    service = build_service()
    service.user_repo = FakeUserRepository({user_id: user})
    session_repo = FakeUserSessionRepository()
    service.session_repo = session_repo
    token = create_access_token(subject=user_id, extra_claims={"type": "password_reset"})

    await service.reset_password_with_token(token, "N3wPassw0rd!")

    assert user.password_changed_to == "N3wPassw0rd!"
    assert session_repo.revoked_all == [(user_id, "Password reset - security invalidation")]


@pytest.mark.asyncio
async def test_create_password_reset_token_is_uniform_for_unknown_identifier() -> None:
    service = build_service()
    service.user_repo = FakeUserRepository()

    assert await service.create_password_reset_token("missing@example.com") is None


@pytest.mark.asyncio
async def test_refresh_tokens_rejects_non_refresh_token() -> None:
    service = build_service()
    token = create_access_token(subject=uuid4())

    with pytest.raises(UnauthorizedError):
        await service.refresh_tokens(token)


@pytest.mark.asyncio
async def test_refresh_tokens_uses_recorded_login_method_after_hash_match() -> None:
    user_id = uuid4()
    refresh_token_id = str(uuid4())
    refresh_token = create_refresh_token(subject=user_id, token_id=refresh_token_id)
    user = SimpleNamespace(
        id=user_id,
        email="ada@example.com",
        phone_number=None,
        can_login=lambda: True,
    )
    refreshed: dict[str, object] = {}

    def record_refresh(new_token_id, new_token_hash, new_expires_at) -> None:
        refreshed["token_id"] = new_token_id
        refreshed["token_hash"] = new_token_hash
        refreshed["expires_at"] = new_expires_at

    stored_session = SimpleNamespace(
        id=uuid4(),
        user_id=user_id,
        refresh_token_hash=hash_password(refresh_token),
        ip_address=None,
        user_agent=None,
        is_valid=lambda: True,
        refresh=record_refresh,
    )
    service = build_service()
    service.user_repo = FakeUserRepository({user_id: user})
    service.session_repo = FakeUserSessionRepository({refresh_token_id: stored_session})

    access_token, new_refresh_token = await service.refresh_tokens(refresh_token)

    assert access_token
    assert new_refresh_token
    assert refreshed["token_id"] != refresh_token_id
    assert refreshed["token_hash"]
    assert refreshed["expires_at"]


@pytest.mark.asyncio
async def test_register_user_enforces_password_policy_in_service_layer() -> None:
    service = build_service()
    service.user_repo = FakeUserRepository()

    with pytest.raises(ValidationError):
        await service.register_user(
            email="ada@example.com",
            password="weak",
        )


@pytest.mark.asyncio
async def test_reset_password_enforces_password_policy_before_changing_password() -> None:
    user_id = uuid4()
    user = SimpleNamespace(
        id=user_id,
        email="ada@example.com",
        phone_number=None,
        can_login=lambda: True,
        change_password=lambda new_password: setattr(user, "password_changed_to", new_password),
    )
    service = build_service()
    service.user_repo = FakeUserRepository({user_id: user})
    token = create_access_token(subject=user_id, extra_claims={"type": "password_reset"})

    with pytest.raises(ValidationError):
        await service.reset_password_with_token(token, "weak")

    assert not hasattr(user, "password_changed_to")
