from __future__ import annotations

from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest

from app.core.exceptions import ForbiddenError, ResourceNotFoundError, ValidationError
from app.modules.crm.service import CRMService


class FakeSession:
    async def flush(self) -> None:
        return None


class FakeUserRepository:
    def __init__(self, users: set[UUID] | None = None) -> None:
        self.users = users or set()

    async def get_by_id(self, user_id: UUID):
        if user_id in self.users:
            return SimpleNamespace(id=user_id)
        return None


class FakeMembershipRepository:
    def __init__(self, memberships: set[tuple[UUID, UUID]] | None = None) -> None:
        self.memberships = memberships or set()

    async def get_by_user_and_org(self, user_id: UUID, organization_id: UUID):
        if (user_id, organization_id) in self.memberships:
            return SimpleNamespace(user_id=user_id, organization_id=organization_id)
        return None


class FakeCustomerRepository:
    def __init__(self, customers: dict[UUID, SimpleNamespace]) -> None:
        self.customers = customers

    async def get_by_id_or_raise(self, customer_id: UUID, organization_id: UUID | None = None):
        customer = self.customers.get(customer_id)
        if customer is None or (organization_id and customer.organization_id != organization_id):
            raise ResourceNotFoundError("Customer", str(customer_id))
        return customer

    async def get_by_email(self, organization_id: UUID, email: str):
        return None

    async def update(self, customer, **kwargs):
        for key, value in kwargs.items():
            setattr(customer, key, value)
        return customer


class FakeContactRepository:
    def __init__(self) -> None:
        self.created = []
        self.primary_contact = None

    async def create(self, **kwargs):
        contact = SimpleNamespace(id=uuid4(), **kwargs)
        self.created.append(contact)
        return contact

    async def set_as_primary(self, contact):
        self.primary_contact = contact
        contact.is_primary = True
        return contact

    async def update(self, contact, **kwargs):
        if "is_primary" in kwargs:
            raise AssertionError("is_primary must use set_as_primary")
        for key, value in kwargs.items():
            setattr(contact, key, value)
        return contact


class FakeGroupRepository:
    def __init__(self, groups: dict[UUID, SimpleNamespace]) -> None:
        self.groups = groups
        self.added: tuple[UUID, list[UUID]] | None = None

    async def get_by_id_or_raise(self, group_id: UUID, organization_id: UUID | None = None):
        group = self.groups.get(group_id)
        if group is None or (organization_id and group.organization_id != organization_id):
            raise ResourceNotFoundError("CustomerGroup", str(group_id))
        return group

    async def add_customers(self, group_id: UUID, customer_ids: list[UUID]):
        self.added = (group_id, customer_ids)
        return len(customer_ids)


class FakeNoteRepository:
    def __init__(self, notes: dict[UUID, SimpleNamespace]) -> None:
        self.notes = notes
        self.deleted = None

    async def get_by_id_or_raise(self, note_id: UUID, organization_id: UUID | None = None):
        note = self.notes.get(note_id)
        if note is None or (organization_id and note.organization_id != organization_id):
            raise ResourceNotFoundError("Note", str(note_id))
        return note

    async def delete(self, note) -> None:
        self.deleted = note


class FakeCommunicationRepository:
    def __init__(self, communications: dict[UUID, SimpleNamespace]) -> None:
        self.communications = communications
        self.deleted = None

    async def get_by_id_or_raise(self, communication_id: UUID, organization_id: UUID | None = None):
        communication = self.communications.get(communication_id)
        if communication is None or (organization_id and communication.organization_id != organization_id):
            raise ResourceNotFoundError("Communication", str(communication_id))
        return communication

    async def update(self, communication, **kwargs):
        for key, value in kwargs.items():
            setattr(communication, key, value)
        return communication

    async def delete(self, communication) -> None:
        self.deleted = communication


def build_service() -> CRMService:
    return CRMService(FakeSession())  # type: ignore[arg-type]


@pytest.mark.asyncio
async def test_update_customer_is_tenant_scoped() -> None:
    organization_id = uuid4()
    other_org_id = uuid4()
    customer_id = uuid4()
    service = build_service()
    service._customer_repo = FakeCustomerRepository(
        {
            customer_id: SimpleNamespace(
                id=customer_id,
                organization_id=other_org_id,
                email="a@example.com",
            )
        }
    )

    with pytest.raises(ResourceNotFoundError):
        await service.update_customer(
            organization_id=organization_id,
            customer_id=customer_id,
            display_name="New Name",
        )


@pytest.mark.asyncio
async def test_create_contact_uses_atomic_primary_path() -> None:
    organization_id = uuid4()
    customer_id = uuid4()
    service = build_service()
    service._customer_repo = FakeCustomerRepository(
        {customer_id: SimpleNamespace(id=customer_id, organization_id=organization_id)}
    )
    contact_repo = FakeContactRepository()
    service._contact_repo = contact_repo

    contact = await service.create_contact(
        organization_id=organization_id,
        first_name="Ada",
        last_name="Lovelace",
        customer_id=customer_id,
        is_primary=True,
    )

    assert contact_repo.primary_contact is contact
    assert contact.is_primary is True


@pytest.mark.asyncio
async def test_create_lead_requires_assignee_membership() -> None:
    organization_id = uuid4()
    user_id = uuid4()
    service = build_service()
    service._user_repo = FakeUserRepository({user_id})
    service._membership_repo = FakeMembershipRepository()

    with pytest.raises(ValidationError, match="Assigned user"):
        await service.create_lead(
            organization_id=organization_id,
            company_name="Acme",
            contact_name="Buyer",
            assigned_to=user_id,
        )


@pytest.mark.asyncio
async def test_add_customers_to_group_rejects_cross_tenant_customer() -> None:
    organization_id = uuid4()
    group_id = uuid4()
    customer_id = uuid4()
    service = build_service()
    service._group_repo = FakeGroupRepository(
        {group_id: SimpleNamespace(id=group_id, organization_id=organization_id)}
    )
    service._customer_repo = FakeCustomerRepository(
        {customer_id: SimpleNamespace(id=customer_id, organization_id=uuid4())}
    )

    with pytest.raises(ResourceNotFoundError):
        await service.add_customers_to_group(
            organization_id=organization_id,
            group_id=group_id,
            customer_ids=[customer_id],
        )


@pytest.mark.asyncio
async def test_delete_private_note_requires_creator() -> None:
    organization_id = uuid4()
    note_id = uuid4()
    service = build_service()
    note_repo = FakeNoteRepository(
        {
            note_id: SimpleNamespace(
                id=note_id,
                organization_id=organization_id,
                is_private=True,
                created_by=uuid4(),
            )
        }
    )
    service._note_repo = note_repo

    with pytest.raises(ForbiddenError):
        await service.delete_note(
            note_id=note_id,
            organization_id=organization_id,
            actor_id=uuid4(),
        )

    assert note_repo.deleted is None


@pytest.mark.asyncio
async def test_update_communication_is_tenant_scoped_and_mutates_allowed_fields() -> None:
    organization_id = uuid4()
    communication_id = uuid4()
    service = build_service()
    service._communication_repo = FakeCommunicationRepository(
        {
            communication_id: SimpleNamespace(
                id=communication_id,
                organization_id=organization_id,
                subject="Initial",
            )
        }
    )

    communication = await service.update_communication(
        communication_id=communication_id,
        organization_id=organization_id,
        subject="Follow-up",
        duration=15,
    )

    assert communication.subject == "Follow-up"
    assert communication.duration == 15


@pytest.mark.asyncio
async def test_delete_communication_rejects_cross_tenant_record() -> None:
    organization_id = uuid4()
    communication_id = uuid4()
    communication_repo = FakeCommunicationRepository(
        {
            communication_id: SimpleNamespace(
                id=communication_id,
                organization_id=uuid4(),
            )
        }
    )
    service = build_service()
    service._communication_repo = communication_repo

    with pytest.raises(ResourceNotFoundError):
        await service.delete_communication(
            communication_id=communication_id,
            organization_id=organization_id,
        )

    assert communication_repo.deleted is None
