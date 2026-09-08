from __future__ import annotations

from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest

from app.core.exceptions import ForbiddenError, ResourceNotFoundError
from app.modules.access.models import ScopeType
from app.modules.access.service import ActorContext
from app.modules.organization.service import OrganizationService


class FakeSession:
    async def flush(self) -> None:
        return None


class FakeOrganizationRepository:
    def __init__(self, organization_ids: set[UUID]) -> None:
        self.organization_ids = organization_ids

    async def get_by_id_or_raise(self, organization_id: UUID):
        if organization_id not in self.organization_ids:
            raise ResourceNotFoundError("Organization", str(organization_id))
        return SimpleNamespace(id=organization_id)


class FakeMembershipRepository:
    def __init__(self, memberships: dict[tuple[UUID, UUID], SimpleNamespace]) -> None:
        self.memberships = memberships
        self.deactivated = None

    async def get_by_user_and_org(self, user_id: UUID, organization_id: UUID):
        return self.memberships.get((user_id, organization_id))

    async def deactivate(self, membership) -> None:
        self.deactivated = membership
        membership.is_active = False

    async def get_by_organization(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        include_inactive: bool = False,
    ):
        memberships = [
            membership
            for membership in self.memberships.values()
            if membership.organization_id == organization_id
            and (include_inactive or membership.is_active)
        ]
        return memberships[offset : offset + limit], len(memberships)


class FakeUserRepository:
    def __init__(self, users_by_id: dict[UUID, SimpleNamespace]) -> None:
        self.users_by_id = users_by_id
        self.requested_user_ids: set[UUID] | None = None

    async def get_by_ids(self, user_ids: set[UUID]):
        self.requested_user_ids = user_ids
        return {user_id: self.users_by_id[user_id] for user_id in user_ids if user_id in self.users_by_id}


class FakeAccessService:
    def __init__(
        self,
        owner_user_ids: set[UUID] | None = None,
        owner_count: int = 0,
        role_code_by_id: dict[UUID, str] | None = None,
    ) -> None:
        self.owner_user_ids = owner_user_ids or set()
        self.owner_count = owner_count
        self.role_code_by_id = role_code_by_id or {}
        self.revoked_for: list[UUID] = []
        self.assigned: list[tuple[UUID, UUID, UUID]] = []
        self.requested_role_user_ids: set[UUID] | None = None

    async def user_has_organization_role_code(
        self,
        user_id: UUID,
        organization_id: UUID,
        role_code: str,
    ) -> bool:
        return role_code == "owner" and user_id in self.owner_user_ids

    async def count_effective_organization_role_holders(
        self,
        organization_id: UUID,
        role_code: str,
    ) -> int:
        return self.owner_count if role_code == "owner" else 0

    async def revoke_effective_organization_assignments_for_user(
        self,
        actor: ActorContext,
        target_user_id: UUID,
        exclude_role_ids: set[UUID] | None = None,
    ) -> int:
        self.revoked_for.append(target_user_id)
        return 1

    async def get_role_detail(self, actor: ActorContext, role_id: UUID):
        return SimpleNamespace(id=role_id, code=self.role_code_by_id[role_id]), []

    async def assign_role_to_user(
        self,
        actor: ActorContext,
        target_user_id: UUID,
        role_id: UUID,
        scope_type: ScopeType = ScopeType.ORGANIZATION,
    ):
        self.assigned.append((target_user_id, role_id, actor.actor_id))
        return SimpleNamespace(id=uuid4())

    async def get_effective_organization_role_codes_for_users(
        self,
        actor: ActorContext,
        user_ids: set[UUID],
    ) -> dict[UUID, str]:
        self.requested_role_user_ids = user_ids
        return {user_id: self.role_code_by_id[user_id] for user_id in user_ids if user_id in self.role_code_by_id}


def build_service() -> OrganizationService:
    return OrganizationService(FakeSession())  # type: ignore[arg-type]


@pytest.mark.asyncio
async def test_remove_member_rejects_last_owner() -> None:
    organization_id = uuid4()
    owner_id = uuid4()
    service = build_service()
    service.org_repo = FakeOrganizationRepository({organization_id})
    service.membership_repo = FakeMembershipRepository(
        {
            (owner_id, organization_id): SimpleNamespace(
                user_id=owner_id,
                organization_id=organization_id,
                is_active=True,
            )
        }
    )
    service._access_service = FakeAccessService(owner_user_ids={owner_id}, owner_count=1)

    with pytest.raises(ForbiddenError):
        await service.remove_member(
            organization_id=organization_id,
            member_user_id=owner_id,
            actor_id=uuid4(),
        )


@pytest.mark.asyncio
async def test_remove_member_revokes_effective_assignments_before_deactivation() -> None:
    organization_id = uuid4()
    member_id = uuid4()
    membership = SimpleNamespace(
        user_id=member_id,
        organization_id=organization_id,
        is_active=True,
    )
    access_service = FakeAccessService()
    membership_repo = FakeMembershipRepository({(member_id, organization_id): membership})
    service = build_service()
    service.org_repo = FakeOrganizationRepository({organization_id})
    service.membership_repo = membership_repo
    service._access_service = access_service

    await service.remove_member(
        organization_id=organization_id,
        member_user_id=member_id,
        actor_id=uuid4(),
    )

    assert access_service.revoked_for == [member_id]
    assert membership_repo.deactivated is membership
    assert membership.is_active is False


@pytest.mark.asyncio
async def test_update_member_role_rejects_last_owner_demotion() -> None:
    organization_id = uuid4()
    owner_id = uuid4()
    member_role_id = uuid4()
    service = build_service()
    service.org_repo = FakeOrganizationRepository({organization_id})
    service.membership_repo = FakeMembershipRepository(
        {
            (owner_id, organization_id): SimpleNamespace(
                user_id=owner_id,
                organization_id=organization_id,
                is_active=True,
            )
        }
    )
    service._access_service = FakeAccessService(
        owner_user_ids={owner_id},
        owner_count=1,
        role_code_by_id={member_role_id: "member"},
    )

    with pytest.raises(ForbiddenError):
        await service.update_member_role(
            organization_id=organization_id,
            member_user_id=owner_id,
            new_role_id=member_role_id,
            actor_id=uuid4(),
        )


@pytest.mark.asyncio
async def test_update_member_role_replaces_existing_assignments_then_assigns_new_role() -> None:
    organization_id = uuid4()
    member_id = uuid4()
    manager_role_id = uuid4()
    actor_id = uuid4()
    access_service = FakeAccessService(role_code_by_id={manager_role_id: "manager"})
    service = build_service()
    service.org_repo = FakeOrganizationRepository({organization_id})
    service.membership_repo = FakeMembershipRepository(
        {
            (member_id, organization_id): SimpleNamespace(
                user_id=member_id,
                organization_id=organization_id,
                is_active=True,
            )
        }
    )
    service._access_service = access_service

    await service.update_member_role(
        organization_id=organization_id,
        member_user_id=member_id,
        new_role_id=manager_role_id,
        actor_id=actor_id,
    )

    assert access_service.revoked_for == [member_id]
    assert access_service.assigned == [(member_id, manager_role_id, actor_id)]


@pytest.mark.asyncio
async def test_get_memberships_with_users_batches_user_and_role_enrichment() -> None:
    organization_id = uuid4()
    actor_id = uuid4()
    user_a = uuid4()
    user_b = uuid4()
    memberships = {
        (user_a, organization_id): SimpleNamespace(
            user_id=user_a,
            organization_id=organization_id,
            is_active=True,
        ),
        (user_b, organization_id): SimpleNamespace(
            user_id=user_b,
            organization_id=organization_id,
            is_active=True,
        ),
    }
    user_repo = FakeUserRepository(
        {
            user_a: SimpleNamespace(id=user_a, email="a@example.com"),
            user_b: SimpleNamespace(id=user_b, email="b@example.com"),
        }
    )
    access_service = FakeAccessService(role_code_by_id={user_a: "owner", user_b: "member"})
    service = build_service()
    service.membership_repo = FakeMembershipRepository(memberships)
    service.user_repo = user_repo
    service._access_service = access_service

    enriched, total = await service.get_memberships_with_users(
        organization_id=organization_id,
        actor=ActorContext(actor_id=actor_id, organization_id=organization_id),
    )

    assert total == 2
    assert len(enriched) == 2
    assert user_repo.requested_user_ids == {user_a, user_b}
    assert access_service.requested_role_user_ids == {user_a, user_b}
    assert {role_code for _, role_code, _ in enriched} == {"owner", "member"}
