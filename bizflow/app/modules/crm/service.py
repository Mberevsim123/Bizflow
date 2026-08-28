"""CRM module business logic layer.

Implements CRM domain operations with proper transaction management,
tenant isolation, and domain invariant validation.
"""
from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any, Optional, Tuple
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.common.enums import (
    ActivityStatus,
    CommunicationDirection,
    CommunicationType,
    CustomerStatus,
    CustomerType,
    LeadStatus,
    OpportunityStage,
)
from app.core.exceptions import (
    ConflictError,
    ForbiddenError,
    ResourceNotFoundError,
    ValidationError,
)
from app.core.logging import get_logger
from app.modules.crm.models import (
    Activity,
    Communication,
    Contact,
    Customer,
    CustomerGroup,
    CustomerSegment,
    Lead,
    Note,
    Opportunity,
    Supplier,
)
from app.modules.crm.repository import (
    ActivityRepository,
    CommunicationRepository,
    ContactRepository,
    CustomerGroupRepository,
    CustomerRepository,
    CustomerSegmentRepository,
    LeadRepository,
    NoteRepository,
    OpportunityRepository,
    SupplierRepository,
)
from app.modules.identity.repository import UserRepository

logger = get_logger(__name__)


class CRMService:
    """CRM service handling domain logic and business invariants."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize CRM service."""
        self._session = session
        self._customer_repo = CustomerRepository(session)
        self._supplier_repo = SupplierRepository(session)
        self._contact_repo = ContactRepository(session)
        self._lead_repo = LeadRepository(session)
        self._opportunity_repo = OpportunityRepository(session)
        self._communication_repo = CommunicationRepository(session)
        self._activity_repo = ActivityRepository(session)
        self._note_repo = NoteRepository(session)
        self._group_repo = CustomerGroupRepository(session)
        self._segment_repo = CustomerSegmentRepository(session)
        self._user_repo = UserRepository(session)

    # ===== Customer Operations =====

    async def create_customer(
        self,
        organization_id: UUID,
        display_name: str,
        actor_id: Optional[UUID] = None,
        **kwargs: Any,
    ) -> Customer:
        """Create a new customer."""
        # Check email uniqueness if provided
        if kwargs.get("email"):
            existing = await self._customer_repo.get_by_email(
                organization_id,
                kwargs["email"],
            )
            if existing:
                raise ConflictError(f"Customer with email '{kwargs['email']}' already exists")

        customer = await self._customer_repo.create(
            organization_id=organization_id,
            display_name=display_name,
            **kwargs,
        )

        logger.info("customer_created", customer_id=str(customer.id), actor_id=str(actor_id) if actor_id else None)
        return customer

    async def get_customer(self, customer_id: UUID) -> Customer:
        """Get a customer by ID."""
        return await self._customer_repo.get_by_id_or_raise(customer_id)

    async def get_customers(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        status: Optional[CustomerStatus] = None,
        customer_type: Optional[str] = None,
        industry: Optional[str] = None,
        search: Optional[str] = None,
    ) -> Tuple[list[Customer], int]:
        """Get customers with filters."""
        return await self._customer_repo.get_by_organization(
            organization_id=organization_id,
            limit=limit,
            offset=offset,
            status=status,
            customer_type=customer_type,
            industry=industry,
            search=search,
        )

    async def update_customer(
        self,
        customer_id: UUID,
        **kwargs: Any,
    ) -> Customer:
        """Update a customer."""
        customer = await self._customer_repo.get_by_id_or_raise(customer_id)

        # Check email uniqueness if changing
        if kwargs.get("email"):
            existing = await self._customer_repo.get_by_email(
                customer.organization_id,
                kwargs["email"],
            )
            if existing and existing.id != customer_id:
                raise ConflictError(f"Customer with email '{kwargs['email']}' already exists")

        return await self._customer_repo.update(customer, **kwargs)

    async def delete_customer(self, customer_id: UUID) -> None:
        """Soft delete a customer."""
        customer = await self._customer_repo.get_by_id_or_raise(customer_id)
        await self._customer_repo.soft_delete(customer)

    # ===== Supplier Operations =====

    async def create_supplier(
        self,
        organization_id: UUID,
        company_name: str,
        actor_id: Optional[UUID] = None,
        **kwargs: Any,
    ) -> Supplier:
        """Create a new supplier."""
        # Check email uniqueness if provided
        if kwargs.get("email"):
            existing = await self._supplier_repo.get_by_email(
                organization_id,
                kwargs["email"],
            )
            if existing:
                raise ConflictError(f"Supplier with email '{kwargs['email']}' already exists")

        supplier = await self._supplier_repo.create(
            organization_id=organization_id,
            company_name=company_name,
            **kwargs,
        )

        logger.info("supplier_created", supplier_id=str(supplier.id), actor_id=str(actor_id) if actor_id else None)
        return supplier

    async def get_supplier(self, supplier_id: UUID) -> Supplier:
        """Get a supplier by ID."""
        return await self._supplier_repo.get_by_id_or_raise(supplier_id)

    async def get_suppliers(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        status: Optional[CustomerStatus] = None,
        industry: Optional[str] = None,
        search: Optional[str] = None,
    ) -> Tuple[list[Supplier], int]:
        """Get suppliers with filters."""
        return await self._supplier_repo.get_by_organization(
            organization_id=organization_id,
            limit=limit,
            offset=offset,
            status=status,
            industry=industry,
            search=search,
        )

    async def update_supplier(
        self,
        supplier_id: UUID,
        **kwargs: Any,
    ) -> Supplier:
        """Update a supplier."""
        supplier = await self._supplier_repo.get_by_id_or_raise(supplier_id)

        # Check email uniqueness if changing
        if kwargs.get("email"):
            existing = await self._supplier_repo.get_by_email(
                supplier.organization_id,
                kwargs["email"],
            )
            if existing and existing.id != supplier_id:
                raise ConflictError(f"Supplier with email '{kwargs['email']}' already exists")

        return await self._supplier_repo.update(supplier, **kwargs)

    async def delete_supplier(self, supplier_id: UUID) -> None:
        """Soft delete a supplier."""
        supplier = await self._supplier_repo.get_by_id_or_raise(supplier_id)
        await self._supplier_repo.soft_delete(supplier)

    # ===== Contact Operations =====

    async def create_contact(
        self,
        organization_id: UUID,
        first_name: str,
        last_name: str,
        actor_id: Optional[UUID] = None,
        **kwargs: Any,
    ) -> Contact:
        """Create a new contact."""
        # Validate parent entities if provided
        customer_id = kwargs.get("customer_id")
        supplier_id = kwargs.get("supplier_id")

        if customer_id:
            await self._customer_repo.get_by_id_or_raise(customer_id)
        if supplier_id:
            await self._supplier_repo.get_by_id_or_raise(supplier_id)

        # If this is primary, clear other primary contacts
        if kwargs.get("is_primary") and customer_id:
            existing = await self._contact_repo.get_primary(customer_id)
            if existing:
                await self._contact_repo.update(existing, is_primary=False)

        contact = await self._contact_repo.create(
            organization_id=organization_id,
            first_name=first_name,
            last_name=last_name,
            **kwargs,
        )

        logger.info("contact_created", contact_id=str(contact.id), actor_id=str(actor_id) if actor_id else None)
        return contact

    async def get_contact(self, contact_id: UUID) -> Contact:
        """Get a contact by ID."""
        return await self._contact_repo.get_by_id_or_raise(contact_id)

    async def get_contacts(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        customer_id: Optional[UUID] = None,
        supplier_id: Optional[UUID] = None,
        is_active: Optional[bool] = None,
        search: Optional[str] = None,
    ) -> Tuple[list[Contact], int]:
        """Get contacts with filters."""
        return await self._contact_repo.get_by_organization(
            organization_id=organization_id,
            limit=limit,
            offset=offset,
            customer_id=customer_id,
            supplier_id=supplier_id,
            is_active=is_active,
            search=search,
        )

    async def update_contact(
        self,
        contact_id: UUID,
        **kwargs: Any,
    ) -> Contact:
        """Update a contact."""
        contact = await self._contact_repo.get_by_id_or_raise(contact_id)

        # If setting as primary for a customer, clear other primary contacts
        if kwargs.get("is_primary") and contact.customer_id:
            existing = await self._contact_repo.get_primary(contact.customer_id)
            if existing and existing.id != contact_id:
                await self._contact_repo.update(existing, is_primary=False)

        return await self._contact_repo.update(contact, **kwargs)

    async def delete_contact(self, contact_id: UUID) -> None:
        """Delete a contact."""
        contact = await self._contact_repo.get_by_id_or_raise(contact_id)
        await self._contact_repo.delete(contact)

    # ===== Lead Operations =====

    async def create_lead(
        self,
        organization_id: UUID,
        company_name: str,
        contact_name: str,
        actor_id: Optional[UUID] = None,
        **kwargs: Any,
    ) -> Lead:
        """Create a new lead."""
        # Check email uniqueness
        if kwargs.get("email"):
            existing = await self._lead_repo.get_by_email(
                organization_id,
                kwargs["email"],
            )
            if existing:
                raise ConflictError(f"Lead with email '{kwargs['email']}' already exists")

        # Validate assigned user if provided
        if kwargs.get("assigned_to"):
            user = await self._user_repo.get_by_id(kwargs["assigned_to"])
            if not user:
                raise ResourceNotFoundError("User", str(kwargs["assigned_to"]))

        lead = await self._lead_repo.create(
            organization_id=organization_id,
            company_name=company_name,
            contact_name=contact_name,
            **kwargs,
        )

        logger.info("lead_created", lead_id=str(lead.id), actor_id=str(actor_id) if actor_id else None)
        return lead

    async def get_lead(self, lead_id: UUID) -> Lead:
        """Get a lead by ID."""
        return await self._lead_repo.get_by_id_or_raise(lead_id)

    async def get_leads(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        status: Optional[LeadStatus] = None,
        source: Optional[str] = None,
        assigned_to: Optional[UUID] = None,
        search: Optional[str] = None,
        min_score: Optional[int] = None,
        max_score: Optional[int] = None,
    ) -> Tuple[list[Lead], int]:
        """Get leads with filters."""
        return await self._lead_repo.get_by_organization(
            organization_id=organization_id,
            limit=limit,
            offset=offset,
            status=status,
            source=source,
            assigned_to=assigned_to,
            search=search,
            min_score=min_score,
            max_score=max_score,
        )

    async def update_lead(
        self,
        lead_id: UUID,
        **kwargs: Any,
    ) -> Lead:
        """Update a lead."""
        lead = await self._lead_repo.get_by_id_or_raise(lead_id)

        # Validate assigned user if provided
        if kwargs.get("assigned_to"):
            user = await self._user_repo.get_by_id(kwargs["assigned_to"])
            if not user:
                raise ResourceNotFoundError("User", str(kwargs["assigned_to"]))

        # Defense in depth: LeadUpdateRequest already rejects status=CONVERTED
        # at the schema layer (conversion must go through convert_lead(), which
        # is the only path that satisfies ck_leads_conversion_consistency). This
        # keeps the service safe even if a future caller bypasses that schema.
        if kwargs.get("status") == LeadStatus.CONVERTED:
            customer_id = kwargs.get("converted_customer_id")
            if not customer_id:
                raise ValidationError("Customer ID required for conversion")
            customer = await self._customer_repo.get_by_id(customer_id)
            if not customer:
                raise ResourceNotFoundError("Customer", str(customer_id))

        return await self._lead_repo.update(lead, **kwargs)

    async def convert_lead(
        self,
        lead_id: UUID,
        customer_data: dict[str, Any],
        actor_id: Optional[UUID] = None,
    ) -> Tuple[Lead, Customer]:
        """Convert a lead to a customer."""
        lead = await self._lead_repo.get_by_id_or_raise(lead_id)

        if lead.status == LeadStatus.CONVERTED:
            raise ConflictError("Lead already converted")

        # Create customer from lead data. `customer_data` is a dumped
        # CustomerCreateRequest, so its metadata key is `metadata_` (the
        # model attribute name) — passing a `metadata=` kwarg through to
        # Customer.create()/the declarative constructor would silently
        # set an unmapped instance attribute instead of the metadata_
        # column, and the value would never reach the database.
        customer = await self._customer_repo.create(
            organization_id=lead.organization_id,
            display_name=customer_data.get("display_name") or lead.company_name,
            customer_type=customer_data.get("customer_type", CustomerType.BUSINESS),
            company_name=lead.company_name,
            email=lead.email,
            phone=lead.phone,
            industry=lead.industry,
            status=CustomerStatus.ACTIVE,
            metadata_=customer_data.get("metadata_"),
        )

        # Update lead state
        lead.convert(customer.id)
        await self._session.flush()

        logger.info(
            "lead_converted",
            lead_id=str(lead.id),
            customer_id=str(customer.id),
            actor_id=str(actor_id) if actor_id else None,
        )

        return lead, customer

    async def delete_lead(self, lead_id: UUID) -> None:
        """Delete a lead."""
        lead = await self._lead_repo.get_by_id_or_raise(lead_id)
        await self._lead_repo.delete(lead)

    # ===== Opportunity Operations =====

    async def create_opportunity(
        self,
        organization_id: UUID,
        name: str,
        actor_id: Optional[UUID] = None,
        **kwargs: Any,
    ) -> Opportunity:
        """Create a new opportunity."""
        # Validate customer if provided
        if kwargs.get("customer_id"):
            await self._customer_repo.get_by_id_or_raise(kwargs["customer_id"])

        # Validate assigned user if provided
        if kwargs.get("assigned_to"):
            user = await self._user_repo.get_by_id(kwargs["assigned_to"])
            if not user:
                raise ResourceNotFoundError("User", str(kwargs["assigned_to"]))

        opportunity = await self._opportunity_repo.create(
            organization_id=organization_id,
            name=name,
            **kwargs,
        )

        logger.info("opportunity_created", opportunity_id=str(opportunity.id), actor_id=str(actor_id) if actor_id else None)
        return opportunity

    async def get_opportunity(self, opportunity_id: UUID) -> Opportunity:
        """Get an opportunity by ID."""
        return await self._opportunity_repo.get_by_id_or_raise(opportunity_id)

    async def get_opportunities(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        stage: Optional[OpportunityStage] = None,
        assigned_to: Optional[UUID] = None,
        customer_id: Optional[UUID] = None,
        min_value: Optional[Decimal] = None,
        max_value: Optional[Decimal] = None,
        min_probability: Optional[int] = None,
        max_probability: Optional[int] = None,
    ) -> Tuple[list[Opportunity], int]:
        """Get opportunities with filters."""
        return await self._opportunity_repo.get_by_organization(
            organization_id=organization_id,
            limit=limit,
            offset=offset,
            stage=stage,
            assigned_to=assigned_to,
            customer_id=customer_id,
            min_value=min_value,
            max_value=max_value,
            min_probability=min_probability,
            max_probability=max_probability,
        )

    async def update_opportunity(
        self,
        opportunity_id: UUID,
        **kwargs: Any,
    ) -> Opportunity:
        """Update an opportunity."""
        opportunity = await self._opportunity_repo.get_by_id_or_raise(opportunity_id)

        # Validate customer if provided
        if kwargs.get("customer_id"):
            await self._customer_repo.get_by_id_or_raise(kwargs["customer_id"])

        # Validate assigned user if provided
        if kwargs.get("assigned_to"):
            user = await self._user_repo.get_by_id(kwargs["assigned_to"])
            if not user:
                raise ResourceNotFoundError("User", str(kwargs["assigned_to"]))

        # Validate stage transition. Guards mirror win_opportunity() /
        # lose_opportunity() so a PATCH that re-sends an already-closed
        # stage can't silently re-fire won_at/lost_at.
        requested_stage = kwargs.get("stage")
        if requested_stage == OpportunityStage.CLOSED_WON:
            if opportunity.stage == OpportunityStage.CLOSED_WON:
                raise ConflictError("Opportunity already won")
            opportunity.win()
            kwargs.pop("stage")
        elif requested_stage == OpportunityStage.CLOSED_LOST:
            if opportunity.stage == OpportunityStage.CLOSED_LOST:
                raise ConflictError("Opportunity already lost")
            loss_reason = kwargs.pop("loss_reason", "Not specified")
            opportunity.lose(loss_reason)
            kwargs.pop("stage")

        return await self._opportunity_repo.update(opportunity, **kwargs)

    async def win_opportunity(
        self,
        opportunity_id: UUID,
        actual_close_date: Optional[datetime] = None,
        actor_id: Optional[UUID] = None,
    ) -> Opportunity:
        """Mark an opportunity as won."""
        opportunity = await self._opportunity_repo.get_by_id_or_raise(opportunity_id)

        if opportunity.stage == OpportunityStage.CLOSED_WON:
            raise ConflictError("Opportunity already won")

        opportunity.win()
        if actual_close_date:
            opportunity.actual_close_date = actual_close_date
        await self._session.flush()

        logger.info("opportunity_won", opportunity_id=str(opportunity.id), actor_id=str(actor_id) if actor_id else None)
        return opportunity

    async def lose_opportunity(
        self,
        opportunity_id: UUID,
        loss_reason: str,
        actual_close_date: Optional[datetime] = None,
        actor_id: Optional[UUID] = None,
    ) -> Opportunity:
        """Mark an opportunity as lost."""
        opportunity = await self._opportunity_repo.get_by_id_or_raise(opportunity_id)

        if opportunity.stage == OpportunityStage.CLOSED_LOST:
            raise ConflictError("Opportunity already lost")

        opportunity.lose(loss_reason)
        if actual_close_date:
            opportunity.actual_close_date = actual_close_date
        await self._session.flush()

        logger.info("opportunity_lost", opportunity_id=str(opportunity.id), actor_id=str(actor_id) if actor_id else None)
        return opportunity

    async def delete_opportunity(self, opportunity_id: UUID) -> None:
        """Delete an opportunity."""
        opportunity = await self._opportunity_repo.get_by_id_or_raise(opportunity_id)
        await self._opportunity_repo.delete(opportunity)

    # ===== Communication Operations =====

    async def create_communication(
        self,
        organization_id: UUID,
        communication_type: CommunicationType,
        created_by: UUID,
        **kwargs: Any,
    ) -> Communication:
        """Create a new communication."""
        # Validate related entities
        if kwargs.get("customer_id"):
            await self._customer_repo.get_by_id_or_raise(kwargs["customer_id"])
        if kwargs.get("supplier_id"):
            await self._supplier_repo.get_by_id_or_raise(kwargs["supplier_id"])
        if kwargs.get("lead_id"):
            await self._lead_repo.get_by_id_or_raise(kwargs["lead_id"])
        if kwargs.get("opportunity_id"):
            await self._opportunity_repo.get_by_id_or_raise(kwargs["opportunity_id"])
        if kwargs.get("contact_id"):
            await self._contact_repo.get_by_id_or_raise(kwargs["contact_id"])

        communication = await self._communication_repo.create(
            organization_id=organization_id,
            communication_type=communication_type,
            created_by=created_by,
            **kwargs,
        )

        logger.info("communication_created", communication_id=str(communication.id), created_by=str(created_by))
        return communication

    async def get_communication(self, communication_id: UUID) -> Communication:
        """Get a communication by ID."""
        return await self._communication_repo.get_by_id_or_raise(communication_id)

    async def get_communications(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        customer_id: Optional[UUID] = None,
        supplier_id: Optional[UUID] = None,
        lead_id: Optional[UUID] = None,
        opportunity_id: Optional[UUID] = None,
        communication_type: Optional[CommunicationType] = None,
        direction: Optional[CommunicationDirection] = None,
    ) -> Tuple[list[Communication], int]:
        """Get communications with filters."""
        return await self._communication_repo.get_by_organization(
            organization_id=organization_id,
            limit=limit,
            offset=offset,
            communication_type=communication_type,
            direction=direction,
            customer_id=customer_id,
            supplier_id=supplier_id,
            lead_id=lead_id,
            opportunity_id=opportunity_id,
        )

    # ===== Activity Operations =====

    async def create_activity(
        self,
        organization_id: UUID,
        activity_type: str,
        subject: str,
        created_by: UUID,
        **kwargs: Any,
    ) -> Activity:
        """Create a new activity."""
        # Validate related entities
        if kwargs.get("customer_id"):
            await self._customer_repo.get_by_id_or_raise(kwargs["customer_id"])
        if kwargs.get("lead_id"):
            await self._lead_repo.get_by_id_or_raise(kwargs["lead_id"])
        if kwargs.get("opportunity_id"):
            await self._opportunity_repo.get_by_id_or_raise(kwargs["opportunity_id"])

        # Validate assigned user if provided
        if kwargs.get("assigned_to"):
            user = await self._user_repo.get_by_id(kwargs["assigned_to"])
            if not user:
                raise ResourceNotFoundError("User", str(kwargs["assigned_to"]))

        activity = await self._activity_repo.create(
            organization_id=organization_id,
            activity_type=activity_type,
            subject=subject,
            created_by=created_by,
            **kwargs,
        )

        logger.info("activity_created", activity_id=str(activity.id), created_by=str(created_by))
        return activity

    async def get_activity(self, activity_id: UUID) -> Activity:
        """Get an activity by ID."""
        return await self._activity_repo.get_by_id_or_raise(activity_id)

    async def get_activities(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        status: Optional[ActivityStatus] = None,
        activity_type: Optional[str] = None,
        assigned_to: Optional[UUID] = None,
        customer_id: Optional[UUID] = None,
        lead_id: Optional[UUID] = None,
        opportunity_id: Optional[UUID] = None,
        due_date_start: Optional[datetime] = None,
        due_date_end: Optional[datetime] = None,
    ) -> Tuple[list[Activity], int]:
        """Get activities with filters."""
        return await self._activity_repo.get_by_organization(
            organization_id=organization_id,
            limit=limit,
            offset=offset,
            status=status,
            activity_type=activity_type,
            assigned_to=assigned_to,
            customer_id=customer_id,
            lead_id=lead_id,
            opportunity_id=opportunity_id,
            due_date_start=due_date_start,
            due_date_end=due_date_end,
        )

    async def update_activity(
        self,
        activity_id: UUID,
        **kwargs: Any,
    ) -> Activity:
        """Update an activity."""
        activity = await self._activity_repo.get_by_id_or_raise(activity_id)

        # If completing, transition state
        if kwargs.get("status") == ActivityStatus.COMPLETED:
            activity.complete()
            kwargs.pop("status")

        return await self._activity_repo.update(activity, **kwargs)

    async def complete_activity(
        self,
        activity_id: UUID,
        actor_id: Optional[UUID] = None,
        completed_at: Optional[datetime] = None,
    ) -> Activity:
        """Complete an activity."""
        activity = await self._activity_repo.get_by_id_or_raise(activity_id)

        if activity.status == ActivityStatus.COMPLETED:
            raise ConflictError("Activity already completed")

        activity.complete()
        if completed_at:
            activity.completed_at = completed_at
        await self._session.flush()

        logger.info("activity_completed", activity_id=str(activity.id), actor_id=str(actor_id) if actor_id else None)
        return activity

    async def delete_activity(self, activity_id: UUID) -> None:
        """Delete an activity."""
        activity = await self._activity_repo.get_by_id_or_raise(activity_id)
        await self._activity_repo.delete(activity)

    # ===== Note Operations =====

    async def create_note(
        self,
        organization_id: UUID,
        content: str,
        created_by: UUID,
        **kwargs: Any,
    ) -> Note:
        """Create a new note."""
        # Validate related entities
        if kwargs.get("customer_id"):
            await self._customer_repo.get_by_id_or_raise(kwargs["customer_id"])
        if kwargs.get("lead_id"):
            await self._lead_repo.get_by_id_or_raise(kwargs["lead_id"])
        if kwargs.get("opportunity_id"):
            await self._opportunity_repo.get_by_id_or_raise(kwargs["opportunity_id"])
        if kwargs.get("contact_id"):
            await self._contact_repo.get_by_id_or_raise(kwargs["contact_id"])

        note = await self._note_repo.create(
            organization_id=organization_id,
            content=content,
            created_by=created_by,
            **kwargs,
        )

        logger.info("note_created", note_id=str(note.id), created_by=str(created_by))
        return note

    async def get_note(self, note_id: UUID, actor_id: UUID) -> Note:
        """Get a note by ID and check private visibility invariant."""
        note = await self._note_repo.get_by_id_or_raise(note_id)

        # Domain Invariant: Private notes are strictly accessible only by creator
        if note.is_private and note.created_by != actor_id:
            raise ForbiddenError("You don't have access to this note")

        return note

    async def get_notes(
        self,
        organization_id: UUID,
        actor_id: UUID,
        limit: int = 100,
        offset: int = 0,
        customer_id: Optional[UUID] = None,
        lead_id: Optional[UUID] = None,
        opportunity_id: Optional[UUID] = None,
        contact_id: Optional[UUID] = None,
        pinned: Optional[bool] = None,
    ) -> Tuple[list[Note], int]:
        """Get notes with filters.

        Private-note visibility is enforced in the repository query
        itself (only the creator sees their own private notes) rather
        than by fetching a page and filtering afterward — see
        NoteRepository.get_by_organization for why that matters at scale.
        """
        return await self._note_repo.get_by_organization(
            organization_id=organization_id,
            limit=limit,
            offset=offset,
            customer_id=customer_id,
            lead_id=lead_id,
            opportunity_id=opportunity_id,
            contact_id=contact_id,
            pinned=pinned,
            actor_id=actor_id,
        )

    async def update_note(
        self,
        note_id: UUID,
        actor_id: UUID,
        **kwargs: Any,
    ) -> Note:
        """Update a note and verify creator ownership for private notes."""
        note = await self._note_repo.get_by_id_or_raise(note_id)

        # Domain Invariant: Only creator can modify private notes
        if note.is_private and note.created_by != actor_id:
            raise ForbiddenError("You don't have permission to update this note")

        return await self._note_repo.update(note, **kwargs)

    async def delete_note(self, note_id: UUID) -> None:
        """Delete a note."""
        note = await self._note_repo.get_by_id_or_raise(note_id)
        await self._note_repo.delete(note)

    # ===== Customer Group Operations =====

    async def create_group(
        self,
        organization_id: UUID,
        name: str,
        actor_id: Optional[UUID] = None,
        **kwargs: Any,
    ) -> CustomerGroup:
        """Create a new customer group."""
        # Check name uniqueness with a single indexed lookup rather than
        # paging through (up to MAX_PAGE_SIZE) groups and comparing names
        # in Python — that older approach also missed collisions beyond
        # the first page.
        existing = await self._group_repo.get_by_name(organization_id, name)
        if existing:
            raise ConflictError(f"Group with name '{name}' already exists")

        group = await self._group_repo.create(
            organization_id=organization_id,
            name=name,
            **kwargs,
        )

        logger.info("customer_group_created", group_id=str(group.id), actor_id=str(actor_id) if actor_id else None)
        return group

    async def get_group(self, group_id: UUID) -> CustomerGroup:
        """Get a customer group by ID, with its member count attached."""
        group = await self._group_repo.get_by_id_or_raise(group_id)
        # `customer_count` isn't a mapped column (see CustomerGroupResponse);
        # attaching it as a plain instance attribute lets model_validate()
        # pick it up via from_attributes without a separate DTO.
        group.customer_count = await self._group_repo.get_customer_count(group_id)
        return group

    async def get_groups(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        include_inactive: bool = False,
    ) -> Tuple[list[CustomerGroup], int]:
        """Get customer groups, each annotated with its member count.

        Counts are fetched for the whole page in one batched query
        (see CustomerGroupRepository.get_customer_counts) rather than
        once per group, so listing N groups costs 2 queries total, not
        N + 1.
        """
        groups, total = await self._group_repo.get_by_organization(
            organization_id=organization_id,
            limit=limit,
            offset=offset,
            include_inactive=include_inactive,
        )
        counts = await self._group_repo.get_customer_counts([g.id for g in groups])
        for group in groups:
            group.customer_count = counts.get(group.id, 0)
        return groups, total

    async def update_group(
        self,
        group_id: UUID,
        **kwargs: Any,
    ) -> CustomerGroup:
        """Update a customer group."""
        group = await self._group_repo.get_by_id_or_raise(group_id)

        # Check name uniqueness if changing
        if kwargs.get("name"):
            existing = await self._group_repo.get_by_name(group.organization_id, kwargs["name"])
            if existing and existing.id != group_id:
                raise ConflictError(f"Group with name '{kwargs['name']}' already exists")

        return await self._group_repo.update(group, **kwargs)

    async def delete_group(self, group_id: UUID) -> None:
        """Delete a customer group."""
        group = await self._group_repo.get_by_id_or_raise(group_id)
        await self._group_repo.delete(group)

    async def add_customers_to_group(
        self,
        group_id: UUID,
        customer_ids: list[UUID],
    ) -> int:
        """Add customers to a group."""
        group = await self._group_repo.get_by_id_or_raise(group_id)

        # Validate all customers exist
        for customer_id in customer_ids:
            await self._customer_repo.get_by_id_or_raise(customer_id)

        return await self._group_repo.add_customers(group.id, customer_ids)

    async def remove_customers_from_group(
        self,
        group_id: UUID,
        customer_ids: list[UUID],
    ) -> int:
        """Remove customers from a group."""
        group = await self._group_repo.get_by_id_or_raise(group_id)
        return await self._group_repo.remove_customers(group.id, customer_ids)

    # ===== Customer Segment Operations =====

    async def create_segment(
        self,
        organization_id: UUID,
        name: str,
        actor_id: Optional[UUID] = None,
        **kwargs: Any,
    ) -> CustomerSegment:
        """Create a new customer segment."""
        existing = await self._segment_repo.get_by_name(organization_id, name)
        if existing:
            raise ConflictError(f"Segment with name '{name}' already exists")

        segment = await self._segment_repo.create(
            organization_id=organization_id,
            name=name,
            **kwargs,
        )
        segment.customer_count = await self._segment_repo.count_matching_customers(
            organization_id, segment.criteria,
        )

        logger.info("customer_segment_created", segment_id=str(segment.id), actor_id=str(actor_id) if actor_id else None)
        return segment

    async def get_segment(self, segment_id: UUID) -> CustomerSegment:
        """Get a customer segment by ID, with its matching-customer count attached."""
        segment = await self._segment_repo.get_by_id_or_raise(segment_id)
        segment.customer_count = await self._segment_repo.count_matching_customers(
            segment.organization_id, segment.criteria,
        )
        return segment

    async def get_segments(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        include_inactive: bool = False,
    ) -> Tuple[list[CustomerSegment], int]:
        """Get customer segments, each annotated with its matching-customer count."""
        segments, total = await self._segment_repo.get_by_organization(
            organization_id=organization_id,
            limit=limit,
            offset=offset,
            include_inactive=include_inactive,
        )
        counts = await self._segment_repo.get_customer_counts(organization_id, segments)
        for segment in segments:
            segment.customer_count = counts.get(segment.id, 0)
        return segments, total

    async def update_segment(
        self,
        segment_id: UUID,
        **kwargs: Any,
    ) -> CustomerSegment:
        """Update a customer segment."""
        segment = await self._segment_repo.get_by_id_or_raise(segment_id)

        if kwargs.get("name"):
            existing = await self._segment_repo.get_by_name(segment.organization_id, kwargs["name"])
            if existing and existing.id != segment_id:
                raise ConflictError(f"Segment with name '{kwargs['name']}' already exists")

        updated = await self._segment_repo.update(segment, **kwargs)
        updated.customer_count = await self._segment_repo.count_matching_customers(
            updated.organization_id, updated.criteria,
        )
        return updated

    async def delete_segment(self, segment_id: UUID) -> None:
        """Delete a customer segment."""
        segment = await self._segment_repo.get_by_id_or_raise(segment_id)
        await self._segment_repo.delete(segment)

    # ===== Pipeline Summary =====

    async def get_pipeline_summary(
        self,
        organization_id: UUID,
    ) -> list[dict[str, Any]]:
        """Get pipeline summary by stage."""
        return await self._opportunity_repo.get_pipeline_summary(organization_id)