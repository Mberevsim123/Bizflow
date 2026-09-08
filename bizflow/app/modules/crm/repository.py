from __future__ import annotations

from datetime import datetime, timedelta
from decimal import Decimal
from typing import Any, Optional, Sequence, Tuple
from uuid import UUID

from sqlalchemy import and_, case, delete as sa_delete, func, or_, select, update as sa_update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from sqlalchemy.sql import Select

from app.common.enums import (
    ActivityType,
    CommunicationDirection,
    CommunicationType,
    CustomerStatus,
    LeadStatus,
    OpportunityStage,
    ActivityStatus,
)
from app.common.utils import utc_now
from app.core.exceptions import ResourceNotFoundError
from app.core.logging import get_logger
from app.modules.crm.models import (
    Customer,
    Supplier,
    Contact,
    Lead,
    Opportunity,
    Communication,
    Activity,
    Note,
    CustomerGroup,
    CustomerSegment,
    CustomerGroupMembership,
)

logger = get_logger(__name__)

# Hard ceiling on page size regardless of what a caller requests, so a
# malformed or malicious `limit` can't force an unbounded table scan.
MAX_PAGE_SIZE = 200


async def _paginate(session: AsyncSession, stmt: Select, limit: int, offset: int) -> Tuple[list[Any], int]:
    """Execute ``stmt`` as a single page and return ``(rows, total_count)``.

    Uses a ``COUNT(*) OVER()`` window column so the page and the total
    count come back in one query instead of two. A window count can't be
    recovered from zero rows (e.g. the requested offset is past the end
    of the result set), so in that one case only, a plain ``COUNT(*)``
    fallback query is issued to still report an accurate total.
    """
    limit = min(max(limit, 1), MAX_PAGE_SIZE)
    offset = max(offset, 0)

    windowed_stmt = stmt.add_columns(func.count().over().label("_total_count")).offset(offset).limit(limit)
    result = await session.execute(windowed_stmt)
    rows = result.all()

    if rows:
        total = rows[0][-1]
        entities = [row[0] for row in rows]
        return entities, total

    # Empty page: fall back to an explicit count so pagination metadata
    # (e.g. "page 5 of N") stays correct even when the page itself is empty.
    count_stmt = select(func.count()).select_from(stmt.order_by(None).subquery())
    total = await session.scalar(count_stmt) or 0
    return [], total


def _apply_update(entity: Any, allowed_fields: frozenset[str], updates: dict[str, Any]) -> None:
    """Apply only whitelisted fields from ``updates`` onto ``entity``.

    Raises on any field outside the whitelist rather than silently
    ignoring it (the previous ``hasattr``-guarded loop would silently
    accept typos and could also trip ``lazy="raise"`` relationships).
    """
    unknown = set(updates) - allowed_fields
    if unknown:
        raise ValueError(f"Cannot update field(s) via update(): {', '.join(sorted(unknown))}")
    for field, value in updates.items():
        setattr(entity, field, value)


class CustomerRepository:
    """Repository for Customer database operations."""

    _UPDATABLE_FIELDS = frozenset({
        "customer_type", "company_name", "display_name", "email", "phone", "tax_id",
        "website", "industry", "employee_count", "annual_revenue", "status",
        "payment_terms", "credit_limit", "credit_balance", "address_line1",
        "address_line2", "city", "state", "country", "postal_code",
        "billing_address", "shipping_address", "metadata_",
    })

    def __init__(self, session: AsyncSession) -> None:
        """Initialize repository with database session."""
        self._session = session

    async def create(self, **kwargs: Any) -> Customer:
        """Create a new customer."""
        customer = Customer.create(**kwargs)
        self._session.add(customer)
        await self._session.flush()
        logger.info("customer_created", customer_id=str(customer.id))
        return customer

    async def get_by_id(
        self,
        customer_id: UUID,
        organization_id: Optional[UUID] = None,
        include_deleted: bool = False,
    ) -> Optional[Customer]:
        """Get a customer by ID."""
        stmt = select(Customer).where(Customer.id == customer_id)
        if organization_id:
            stmt = stmt.where(Customer.organization_id == organization_id)
        if not include_deleted:
            stmt = stmt.where(Customer.deleted_at.is_(None))
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_id_or_raise(
        self,
        customer_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> Customer:
        """Get a customer by ID or raise ResourceNotFoundError."""
        customer = await self.get_by_id(customer_id, organization_id)
        if customer is None:
            raise ResourceNotFoundError("Customer", str(customer_id))
        return customer

    async def get_by_email(self, organization_id: UUID, email: str) -> Optional[Customer]:
        """Get a customer by email (matches only active customers, mirroring the
        partial-unique index that only enforces uniqueness among non-deleted rows)."""
        stmt = select(Customer).where(
            Customer.organization_id == organization_id,
            Customer.email == email,
            Customer.deleted_at.is_(None),
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_organization(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        status: Optional[CustomerStatus] = None,
        customer_type: Optional[str] = None,
        industry: Optional[str] = None,
        search: Optional[str] = None,
        include_deleted: bool = False,
    ) -> Tuple[list[Customer], int]:
        """Get customers for an organization with filters.

        Deliberately does NOT eager-load ``contacts``/``groups`` here:
        ``CustomerResponse`` (the shape this powers) never serializes
        either relationship, so loading them on every row of every list
        page would be pure wasted I/O at list scale. The detail route
        loads them explicitly, only for the one customer it needs.
        """
        conditions = [Customer.organization_id == organization_id]
        if not include_deleted:
            conditions.append(Customer.deleted_at.is_(None))
        if status:
            conditions.append(Customer.status == status)
        if customer_type:
            conditions.append(Customer.customer_type == customer_type)
        if industry:
            conditions.append(Customer.industry == industry)
        if search:
            search_term = f"%{search}%"
            conditions.append(
                or_(
                    Customer.display_name.ilike(search_term),
                    Customer.company_name.ilike(search_term),
                    Customer.email.ilike(search_term),
                )
            )

        stmt = (
            select(Customer)
            .where(and_(*conditions))
            .order_by(Customer.display_name)
        )
        return await _paginate(self._session, stmt, limit, offset)

    async def count_matching(self, organization_id: UUID, criteria: dict[str, Any]) -> int:
        """Count active customers matching a set of simple criteria.

        Backs ``CustomerSegment`` membership counts. Kept on
        ``CustomerRepository`` (rather than the segment repository)
        since it's fundamentally a Customer-table query; the segment
        repository composes it. A single ``SELECT COUNT(*)`` — customer
        rows are never pulled into the app process, so cost scales with
        matching rows in the database, not with anything in Python.

        Supported ``criteria`` shape::

            {
                "status": "ACTIVE",
                "customer_type": "BUSINESS",
                "industry": "Retail",
                "country": "NG",
                "annual_revenue": {"min": 100000, "max": 5000000},
                "employee_count": {"min": 10},
                "credit_balance": {"max": 0},
            }

        Unrecognized keys are ignored rather than raised: criteria is
        user-authored JSON, and one typo shouldn't fail every count —
        it instead shows up as the count looking broader than expected.
        """
        equality_fields: dict[str, Any] = {
            "status": Customer.status,
            "customer_type": Customer.customer_type,
            "industry": Customer.industry,
            "country": Customer.country,
        }
        range_fields: dict[str, Any] = {
            "annual_revenue": Customer.annual_revenue,
            "employee_count": Customer.employee_count,
            "credit_balance": Customer.credit_balance,
        }

        conditions = [Customer.organization_id == organization_id, Customer.deleted_at.is_(None)]
        for key, column in equality_fields.items():
            value = criteria.get(key)
            if value is not None:
                conditions.append(column == value)
        for key, column in range_fields.items():
            value = criteria.get(key)
            if isinstance(value, dict):
                if value.get("min") is not None:
                    conditions.append(column >= value["min"])
                if value.get("max") is not None:
                    conditions.append(column <= value["max"])

        stmt = select(func.count()).select_from(Customer).where(and_(*conditions))
        return await self._session.scalar(stmt) or 0

    async def update(self, customer: Customer, **kwargs: Any) -> Customer:
        """Update a customer. Only fields in ``_UPDATABLE_FIELDS`` may be set."""
        _apply_update(customer, self._UPDATABLE_FIELDS, kwargs)
        await self._session.flush()
        logger.info("customer_updated", customer_id=str(customer.id))
        return customer

    async def soft_delete(self, customer: Customer) -> None:
        """Soft delete a customer."""
        customer.soft_delete()
        await self._session.flush()
        logger.info("customer_deleted", customer_id=str(customer.id))


class SupplierRepository:
    """Repository for Supplier database operations."""

    _UPDATABLE_FIELDS = frozenset({
        "company_name", "display_name", "email", "phone", "tax_id", "website",
        "industry", "status", "payment_terms", "lead_time_days", "address_line1",
        "address_line2", "city", "state", "country", "postal_code", "metadata_",
    })

    def __init__(self, session: AsyncSession) -> None:
        """Initialize repository with database session."""
        self._session = session

    async def create(self, **kwargs: Any) -> Supplier:
        """Create a new supplier."""
        supplier = Supplier.create(**kwargs)
        self._session.add(supplier)
        await self._session.flush()
        logger.info("supplier_created", supplier_id=str(supplier.id))
        return supplier

    async def get_by_id(
        self,
        supplier_id: UUID,
        organization_id: Optional[UUID] = None,
        include_deleted: bool = False,
    ) -> Optional[Supplier]:
        """Get a supplier by ID."""
        stmt = select(Supplier).where(Supplier.id == supplier_id)
        if organization_id:
            stmt = stmt.where(Supplier.organization_id == organization_id)
        if not include_deleted:
            stmt = stmt.where(Supplier.deleted_at.is_(None))
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_id_or_raise(
        self,
        supplier_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> Supplier:
        """Get a supplier by ID or raise ResourceNotFoundError."""
        supplier = await self.get_by_id(supplier_id, organization_id)
        if supplier is None:
            raise ResourceNotFoundError("Supplier", str(supplier_id))
        return supplier

    async def get_by_email(self, organization_id: UUID, email: str) -> Optional[Supplier]:
        """Get a supplier by email (active suppliers only, see Customer.get_by_email)."""
        stmt = select(Supplier).where(
            Supplier.organization_id == organization_id,
            Supplier.email == email,
            Supplier.deleted_at.is_(None),
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_organization(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        status: Optional[CustomerStatus] = None,
        industry: Optional[str] = None,
        search: Optional[str] = None,
        include_deleted: bool = False,
    ) -> Tuple[list[Supplier], int]:
        """Get suppliers for an organization with filters."""
        conditions = [Supplier.organization_id == organization_id]
        if not include_deleted:
            conditions.append(Supplier.deleted_at.is_(None))
        if status:
            conditions.append(Supplier.status == status)
        if industry:
            conditions.append(Supplier.industry == industry)
        if search:
            search_term = f"%{search}%"
            conditions.append(
                or_(
                    Supplier.display_name.ilike(search_term),
                    Supplier.company_name.ilike(search_term),
                    Supplier.email.ilike(search_term),
                )
            )

        stmt = (
            select(Supplier)
            .where(and_(*conditions))
            .order_by(Supplier.company_name)
        )
        return await _paginate(self._session, stmt, limit, offset)

    async def update(self, supplier: Supplier, **kwargs: Any) -> Supplier:
        """Update a supplier. Only fields in ``_UPDATABLE_FIELDS`` may be set."""
        _apply_update(supplier, self._UPDATABLE_FIELDS, kwargs)
        await self._session.flush()
        logger.info("supplier_updated", supplier_id=str(supplier.id))
        return supplier

    async def soft_delete(self, supplier: Supplier) -> None:
        """Soft delete a supplier."""
        supplier.soft_delete()
        await self._session.flush()
        logger.info("supplier_deleted", supplier_id=str(supplier.id))


class ContactRepository:
    """Repository for Contact database operations."""

    # `is_primary` is deliberately excluded: flipping it to True through a
    # blind update() could violate the one-primary-per-parent partial
    # unique index. Use `set_as_primary()` instead, which atomically
    # unsets any existing primary first.
    _UPDATABLE_FIELDS = frozenset({
        "first_name", "last_name", "email", "phone", "mobile", "job_title",
        "department", "is_active", "preferred_contact_method", "notes", "metadata_",
    })

    def __init__(self, session: AsyncSession) -> None:
        """Initialize repository with database session."""
        self._session = session

    async def create(self, **kwargs: Any) -> Contact:
        """Create a new contact."""
        contact = Contact.create(**kwargs)
        self._session.add(contact)
        await self._session.flush()
        logger.info("contact_created", contact_id=str(contact.id))
        return contact

    async def get_by_id(
        self,
        contact_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> Optional[Contact]:
        """Get a contact by ID."""
        stmt = select(Contact).where(Contact.id == contact_id)
        if organization_id:
            stmt = stmt.where(Contact.organization_id == organization_id)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_id_or_raise(
        self,
        contact_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> Contact:
        """Get a contact by ID or raise ResourceNotFoundError."""
        contact = await self.get_by_id(contact_id, organization_id)
        if contact is None:
            raise ResourceNotFoundError("Contact", str(contact_id))
        return contact

    async def get_by_organization(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        customer_id: Optional[UUID] = None,
        supplier_id: Optional[UUID] = None,
        is_active: Optional[bool] = None,
        search: Optional[str] = None,
    ) -> Tuple[list[Contact], int]:
        """Get contacts across an organization (customer- and supplier-side), paginated."""
        conditions = [Contact.organization_id == organization_id]
        if customer_id is not None:
            conditions.append(Contact.customer_id == customer_id)
        if supplier_id is not None:
            conditions.append(Contact.supplier_id == supplier_id)
        if is_active is not None:
            conditions.append(Contact.is_active.is_(is_active))
        if search:
            search_term = f"%{search}%"
            conditions.append(
                or_(
                    Contact.first_name.ilike(search_term),
                    Contact.last_name.ilike(search_term),
                    Contact.email.ilike(search_term),
                )
            )

        stmt = (
            select(Contact)
            .where(and_(*conditions))
            .order_by(Contact.last_name, Contact.first_name)
        )
        return await _paginate(self._session, stmt, limit, offset)

    async def get_by_customer(
        self,
        customer_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> list[Contact]:
        """Get all active contacts for a customer."""
        stmt = select(Contact).where(
            Contact.customer_id == customer_id,
            Contact.is_active.is_(True),
        ).order_by(Contact.is_primary.desc(), Contact.first_name)
        if organization_id:
            stmt = stmt.where(Contact.organization_id == organization_id)
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def get_by_supplier(
        self,
        supplier_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> list[Contact]:
        """Get all active contacts for a supplier."""
        stmt = select(Contact).where(
            Contact.supplier_id == supplier_id,
            Contact.is_active.is_(True),
        ).order_by(Contact.is_primary.desc(), Contact.first_name)
        if organization_id:
            stmt = stmt.where(Contact.organization_id == organization_id)
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def get_primary(
        self,
        customer_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> Optional[Contact]:
        """Get the primary contact for a customer."""
        stmt = select(Contact).where(
            Contact.customer_id == customer_id,
            Contact.is_primary.is_(True),
            Contact.is_active.is_(True),
        )
        if organization_id:
            stmt = stmt.where(Contact.organization_id == organization_id)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def set_as_primary(self, contact: Contact) -> Contact:
        """Atomically make ``contact`` the sole primary contact for its parent.

        Required because of the partial unique index enforcing at most one
        primary contact per customer/supplier: this issues a single bulk
        UPDATE to unset any existing primary before flipping this one on,
        so the two writes can never leave two primaries visible at once.
        """
        if contact.customer_id is not None:
            unset_stmt = (
                sa_update(Contact)
                .where(Contact.customer_id == contact.customer_id, Contact.id != contact.id)
                .values(is_primary=False)
            )
        elif contact.supplier_id is not None:
            unset_stmt = (
                sa_update(Contact)
                .where(Contact.supplier_id == contact.supplier_id, Contact.id != contact.id)
                .values(is_primary=False)
            )
        else:
            raise ValueError("Contact must have a customer_id or supplier_id to have a primary")

        await self._session.execute(unset_stmt)
        contact.is_primary = True
        await self._session.flush()
        logger.info("contact_set_primary", contact_id=str(contact.id))
        return contact

    async def update(self, contact: Contact, **kwargs: Any) -> Contact:
        """Update a contact. Only fields in ``_UPDATABLE_FIELDS`` may be set."""
        _apply_update(contact, self._UPDATABLE_FIELDS, kwargs)
        await self._session.flush()
        logger.info("contact_updated", contact_id=str(contact.id))
        return contact

    async def delete(self, contact: Contact) -> None:
        """Delete a contact."""
        await self._session.delete(contact)
        await self._session.flush()
        logger.info("contact_deleted", contact_id=str(contact.id))


class LeadRepository:
    """Repository for Lead database operations."""

    # `converted_at` / `converted_customer_id` are deliberately excluded:
    # they're paired by the `ck_leads_conversion_consistency` constraint and
    # must go through `convert()`, not a partial field-by-field update.
    _UPDATABLE_FIELDS = frozenset({
        "assigned_to", "company_name", "contact_name", "email", "phone",
        "source", "status", "score", "industry", "company_size", "notes", "metadata_",
    })

    def __init__(self, session: AsyncSession) -> None:
        """Initialize repository with database session."""
        self._session = session

    async def create(self, **kwargs: Any) -> Lead:
        """Create a new lead."""
        lead = Lead.create(**kwargs)
        self._session.add(lead)
        await self._session.flush()
        logger.info("lead_created", lead_id=str(lead.id))
        return lead

    async def get_by_id(
        self,
        lead_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> Optional[Lead]:
        """Get a lead by ID."""
        stmt = select(Lead).where(Lead.id == lead_id)
        if organization_id:
            stmt = stmt.where(Lead.organization_id == organization_id)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_id_or_raise(
        self,
        lead_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> Lead:
        """Get a lead by ID or raise ResourceNotFoundError."""
        lead = await self.get_by_id(lead_id, organization_id)
        if lead is None:
            raise ResourceNotFoundError("Lead", str(lead_id))
        return lead

    async def get_by_email(self, organization_id: UUID, email: str) -> Optional[Lead]:
        """Get a lead by email."""
        stmt = select(Lead).where(
            Lead.organization_id == organization_id,
            Lead.email == email,
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_organization(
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
        """Get leads for an organization with filters."""
        conditions = [Lead.organization_id == organization_id]

        if status:
            conditions.append(Lead.status == status)
        if source:
            conditions.append(Lead.source == source)
        if assigned_to:
            conditions.append(Lead.assigned_to == assigned_to)
        if min_score is not None:
            conditions.append(Lead.score >= min_score)
        if max_score is not None:
            conditions.append(Lead.score <= max_score)
        if search:
            search_term = f"%{search}%"
            conditions.append(
                or_(
                    Lead.company_name.ilike(search_term),
                    Lead.contact_name.ilike(search_term),
                    Lead.email.ilike(search_term),
                )
            )

        stmt = (
            select(Lead)
            .where(and_(*conditions))
            .options(selectinload(Lead.assigned_to_user), selectinload(Lead.converted_customer))
            .order_by(Lead.score.desc(), Lead.created_at.desc())
        )
        return await _paginate(self._session, stmt, limit, offset)

    async def get_by_assigned_to(
        self,
        organization_id: UUID,
        assigned_to: UUID,
        limit: int = 100,
        offset: int = 0,
    ) -> Tuple[list[Lead], int]:
        """Get leads assigned to a user within an organization.

        NOTE: previously this called ``get_by_organization(organization_id=None, ...)``,
        which built an ``organization_id IS NULL`` predicate and silently
        matched zero rows for every caller. ``organization_id`` is now
        required so the filter is actually scoped correctly.
        """
        return await self.get_by_organization(
            organization_id=organization_id,
            assigned_to=assigned_to,
            limit=limit,
            offset=offset,
        )

    async def update(self, lead: Lead, **kwargs: Any) -> Lead:
        """Update a lead. Only fields in ``_UPDATABLE_FIELDS`` may be set."""
        _apply_update(lead, self._UPDATABLE_FIELDS, kwargs)
        await self._session.flush()
        logger.info("lead_updated", lead_id=str(lead.id))
        return lead

    async def delete(self, lead: Lead) -> None:
        """Delete a lead."""
        await self._session.delete(lead)
        await self._session.flush()
        logger.info("lead_deleted", lead_id=str(lead.id))


class OpportunityRepository:
    """Repository for Opportunity database operations."""

    # `won_at` / `lost_at` are excluded: they're set atomically alongside
    # `stage`, `probability`, and `actual_close_date` by `win()` / `lose()`.
    _UPDATABLE_FIELDS = frozenset({
        "customer_id", "assigned_to", "name", "description", "stage", "value",
        "probability", "expected_close_date", "actual_close_date", "loss_reason", "metadata_",
    })

    def __init__(self, session: AsyncSession) -> None:
        """Initialize repository with database session."""
        self._session = session

    async def create(self, **kwargs: Any) -> Opportunity:
        """Create a new opportunity."""
        opportunity = Opportunity.create(**kwargs)
        self._session.add(opportunity)
        await self._session.flush()
        logger.info("opportunity_created", opportunity_id=str(opportunity.id))
        return opportunity

    async def get_by_id(
        self,
        opportunity_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> Optional[Opportunity]:
        """Get an opportunity by ID."""
        stmt = select(Opportunity).where(Opportunity.id == opportunity_id)
        if organization_id:
            stmt = stmt.where(Opportunity.organization_id == organization_id)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_id_or_raise(
        self,
        opportunity_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> Opportunity:
        """Get an opportunity by ID or raise ResourceNotFoundError."""
        opportunity = await self.get_by_id(opportunity_id, organization_id)
        if opportunity is None:
            raise ResourceNotFoundError("Opportunity", str(opportunity_id))
        return opportunity

    async def get_by_customer(
        self,
        customer_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> list[Opportunity]:
        """Get all opportunities for a customer."""
        stmt = select(Opportunity).where(
            Opportunity.customer_id == customer_id,
        ).order_by(Opportunity.created_at.desc())
        if organization_id:
            stmt = stmt.where(Opportunity.organization_id == organization_id)
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def get_by_organization(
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
        """Get opportunities for an organization with filters."""
        conditions = [Opportunity.organization_id == organization_id]

        if stage:
            conditions.append(Opportunity.stage == stage)
        if assigned_to:
            conditions.append(Opportunity.assigned_to == assigned_to)
        if customer_id:
            conditions.append(Opportunity.customer_id == customer_id)
        if min_value is not None:
            conditions.append(Opportunity.value >= min_value)
        if max_value is not None:
            conditions.append(Opportunity.value <= max_value)
        if min_probability is not None:
            conditions.append(Opportunity.probability >= min_probability)
        if max_probability is not None:
            conditions.append(Opportunity.probability <= max_probability)

        stmt = (
            select(Opportunity)
            .where(and_(*conditions))
            .options(selectinload(Opportunity.customer), selectinload(Opportunity.assigned_to_user))
            .order_by(Opportunity.expected_close_date, Opportunity.value.desc())
        )
        return await _paginate(self._session, stmt, limit, offset)

    async def get_pipeline_summary(self, organization_id: UUID) -> list[dict[str, Any]]:
        """Get pipeline summary by stage (open opportunities only)."""
        stmt = (
            select(
                Opportunity.stage,
                func.count().label("count"),
                func.sum(Opportunity.value).label("total_value"),
                func.avg(Opportunity.probability).label("avg_probability"),
            )
            .where(
                Opportunity.organization_id == organization_id,
                Opportunity.stage.not_in([
                    OpportunityStage.CLOSED_WON,
                    OpportunityStage.CLOSED_LOST,
                ]),
            )
            .group_by(Opportunity.stage)
        )
        result = await self._session.execute(stmt)
        return [
            {
                "stage": stage,
                "count": count,
                "total_value": total_value or 0,
                "avg_probability": avg_probability or 0,
            }
            for stage, count, total_value, avg_probability in result.all()
        ]

    async def update(self, opportunity: Opportunity, **kwargs: Any) -> Opportunity:
        """Update an opportunity. Only fields in ``_UPDATABLE_FIELDS`` may be set."""
        _apply_update(opportunity, self._UPDATABLE_FIELDS, kwargs)
        await self._session.flush()
        logger.info("opportunity_updated", opportunity_id=str(opportunity.id))
        return opportunity

    async def delete(self, opportunity: Opportunity) -> None:
        """Delete an opportunity."""
        await self._session.delete(opportunity)
        await self._session.flush()
        logger.info("opportunity_deleted", opportunity_id=str(opportunity.id))


class CommunicationRepository:
    """Repository for Communication database operations."""

    _UPDATABLE_FIELDS = frozenset({
        "communication_type", "direction", "subject", "content",
        "scheduled_at", "occurred_at", "duration", "metadata_",
    })

    def __init__(self, session: AsyncSession) -> None:
        """Initialize repository with database session."""
        self._session = session

    async def create(self, **kwargs: Any) -> Communication:
        """Create a new communication."""
        communication = Communication.create(**kwargs)
        self._session.add(communication)
        await self._session.flush()
        logger.info("communication_created", communication_id=str(communication.id))
        return communication

    async def get_by_id(
        self,
        communication_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> Optional[Communication]:
        """Get a communication by ID."""
        stmt = select(Communication).where(Communication.id == communication_id)
        if organization_id:
            stmt = stmt.where(Communication.organization_id == organization_id)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_id_or_raise(
        self,
        communication_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> Communication:
        """Get a communication by ID or raise ResourceNotFoundError."""
        communication = await self.get_by_id(communication_id, organization_id)
        if communication is None:
            raise ResourceNotFoundError("Communication", str(communication_id))
        return communication

    async def get_by_customer(
        self,
        customer_id: UUID,
        organization_id: Optional[UUID] = None,
        limit: int = 50,
    ) -> list[Communication]:
        """Get communications for a customer."""
        stmt = select(Communication).where(
            Communication.customer_id == customer_id,
        ).order_by(Communication.occurred_at.desc()).limit(limit)
        if organization_id:
            stmt = stmt.where(Communication.organization_id == organization_id)
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def get_by_supplier(
        self,
        supplier_id: UUID,
        organization_id: Optional[UUID] = None,
        limit: int = 50,
    ) -> list[Communication]:
        """Get communications for a supplier."""
        stmt = select(Communication).where(
            Communication.supplier_id == supplier_id,
        ).order_by(Communication.occurred_at.desc()).limit(limit)
        if organization_id:
            stmt = stmt.where(Communication.organization_id == organization_id)
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def get_by_lead(
        self,
        lead_id: UUID,
        organization_id: Optional[UUID] = None,
        limit: int = 50,
    ) -> list[Communication]:
        """Get communications for a lead."""
        stmt = select(Communication).where(
            Communication.lead_id == lead_id,
        ).order_by(Communication.occurred_at.desc()).limit(limit)
        if organization_id:
            stmt = stmt.where(Communication.organization_id == organization_id)
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def get_by_opportunity(
        self,
        opportunity_id: UUID,
        organization_id: Optional[UUID] = None,
        limit: int = 50,
    ) -> list[Communication]:
        """Get communications for an opportunity."""
        stmt = select(Communication).where(
            Communication.opportunity_id == opportunity_id,
        ).order_by(Communication.occurred_at.desc()).limit(limit)
        if organization_id:
            stmt = stmt.where(Communication.organization_id == organization_id)
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def get_by_organization(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        communication_type: Optional[CommunicationType] = None,
        direction: Optional[CommunicationDirection] = None,
        customer_id: Optional[UUID] = None,
        supplier_id: Optional[UUID] = None,
        lead_id: Optional[UUID] = None,
        opportunity_id: Optional[UUID] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
    ) -> Tuple[list[Communication], int]:
        """Get communications for an organization with filters."""
        conditions = [Communication.organization_id == organization_id]

        if communication_type:
            conditions.append(Communication.communication_type == communication_type)
        if direction:
            conditions.append(Communication.direction == direction)
        if customer_id:
            conditions.append(Communication.customer_id == customer_id)
        if supplier_id:
            conditions.append(Communication.supplier_id == supplier_id)
        if lead_id:
            conditions.append(Communication.lead_id == lead_id)
        if opportunity_id:
            conditions.append(Communication.opportunity_id == opportunity_id)
        if start_date:
            conditions.append(Communication.occurred_at >= start_date)
        if end_date:
            conditions.append(Communication.occurred_at <= end_date)

        stmt = (
            select(Communication)
            .where(and_(*conditions))
            .options(selectinload(Communication.customer), selectinload(Communication.created_by_user))
            .order_by(Communication.occurred_at.desc())
        )
        return await _paginate(self._session, stmt, limit, offset)

    async def update(self, communication: Communication, **kwargs: Any) -> Communication:
        """Update a communication. Only fields in ``_UPDATABLE_FIELDS`` may be set."""
        _apply_update(communication, self._UPDATABLE_FIELDS, kwargs)
        await self._session.flush()
        logger.info("communication_updated", communication_id=str(communication.id))
        return communication

    async def delete(self, communication: Communication) -> None:
        """Delete a communication."""
        await self._session.delete(communication)
        await self._session.flush()
        logger.info("communication_deleted", communication_id=str(communication.id))


class ActivityRepository:
    """Repository for Activity database operations."""

    # `completed_at` is excluded: it's set alongside `status` by `complete()`.
    _UPDATABLE_FIELDS = frozenset({
        "assigned_to", "activity_type", "subject", "description", "status",
        "priority", "due_date", "metadata_",
    })

    # Explicit urgency rank for ORDER BY: `priority` is a free-text column
    # ('low'/'medium'/'high'/'urgent'), and sorting it alphabetically would
    # put "high" ahead of "urgent" — the opposite of what anyone means by
    # "most urgent first". This CASE expression is evaluated in SQL, so it
    # costs nothing extra client-side and still lets the DB use the
    # `ix_activities_org_status_due_date` index for the leading `due_date` sort.
    _PRIORITY_RANK = case(
        (Activity.priority == "urgent", 0),
        (Activity.priority == "high", 1),
        (Activity.priority == "medium", 2),
        (Activity.priority == "low", 3),
        else_=4,
    )

    def __init__(self, session: AsyncSession) -> None:
        """Initialize repository with database session."""
        self._session = session

    async def create(self, **kwargs: Any) -> Activity:
        """Create a new activity."""
        activity = Activity.create(**kwargs)
        self._session.add(activity)
        await self._session.flush()
        logger.info("activity_created", activity_id=str(activity.id))
        return activity

    async def get_by_id(
        self,
        activity_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> Optional[Activity]:
        """Get an activity by ID."""
        stmt = select(Activity).where(Activity.id == activity_id)
        if organization_id:
            stmt = stmt.where(Activity.organization_id == organization_id)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_id_or_raise(
        self,
        activity_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> Activity:
        """Get an activity by ID or raise ResourceNotFoundError."""
        activity = await self.get_by_id(activity_id, organization_id)
        if activity is None:
            raise ResourceNotFoundError("Activity", str(activity_id))
        return activity

    async def get_by_lead(
        self,
        lead_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> list[Activity]:
        """Get all activities for a lead."""
        stmt = select(Activity).where(Activity.lead_id == lead_id).order_by(Activity.due_date)
        if organization_id:
            stmt = stmt.where(Activity.organization_id == organization_id)
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def get_by_opportunity(
        self,
        opportunity_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> list[Activity]:
        """Get all activities for an opportunity."""
        stmt = select(Activity).where(Activity.opportunity_id == opportunity_id).order_by(Activity.due_date)
        if organization_id:
            stmt = stmt.where(Activity.organization_id == organization_id)
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def get_by_organization(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        status: Optional[ActivityStatus] = None,
        activity_type: Optional[ActivityType] = None,
        assigned_to: Optional[UUID] = None,
        customer_id: Optional[UUID] = None,
        lead_id: Optional[UUID] = None,
        opportunity_id: Optional[UUID] = None,
        due_date_start: Optional[datetime] = None,
        due_date_end: Optional[datetime] = None,
    ) -> Tuple[list[Activity], int]:
        """Get activities for an organization with filters."""
        conditions = [Activity.organization_id == organization_id]

        if status:
            conditions.append(Activity.status == status)
        if activity_type:
            conditions.append(Activity.activity_type == activity_type)
        if assigned_to:
            conditions.append(Activity.assigned_to == assigned_to)
        if customer_id:
            conditions.append(Activity.customer_id == customer_id)
        if lead_id:
            conditions.append(Activity.lead_id == lead_id)
        if opportunity_id:
            conditions.append(Activity.opportunity_id == opportunity_id)
        if due_date_start:
            conditions.append(Activity.due_date >= due_date_start)
        if due_date_end:
            conditions.append(Activity.due_date <= due_date_end)

        stmt = (
            select(Activity)
            .where(and_(*conditions))
            .options(
                selectinload(Activity.customer),
                selectinload(Activity.assigned_to_user),
                selectinload(Activity.created_by_user),
            )
            # Matches the ix_activities_org_status_due_date composite index
            # on due_date; priority is then ranked by real urgency, not
            # alphabetically (see _PRIORITY_RANK).
            .order_by(Activity.due_date, self._PRIORITY_RANK)
        )
        return await _paginate(self._session, stmt, limit, offset)

    async def get_upcoming(self, user_id: UUID, days: int = 7) -> list[Activity]:
        """Get a user's pending activities due within the next `days` days."""
        now = utc_now()
        cutoff = now + timedelta(days=days)

        stmt = select(Activity).where(
            Activity.assigned_to == user_id,
            Activity.status == ActivityStatus.PENDING,
            Activity.due_date >= now,
            Activity.due_date <= cutoff,
        ).order_by(Activity.due_date)
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def update(self, activity: Activity, **kwargs: Any) -> Activity:
        """Update an activity. Only fields in ``_UPDATABLE_FIELDS`` may be set."""
        _apply_update(activity, self._UPDATABLE_FIELDS, kwargs)
        await self._session.flush()
        logger.info("activity_updated", activity_id=str(activity.id))
        return activity

    async def delete(self, activity: Activity) -> None:
        """Delete an activity."""
        await self._session.delete(activity)
        await self._session.flush()
        logger.info("activity_deleted", activity_id=str(activity.id))


class NoteRepository:
    """Repository for Note database operations."""

    _UPDATABLE_FIELDS = frozenset({"title", "content", "is_private", "pinned", "metadata_"})

    def __init__(self, session: AsyncSession) -> None:
        """Initialize repository with database session."""
        self._session = session

    async def create(self, **kwargs: Any) -> Note:
        """Create a new note."""
        note = Note.create(**kwargs)
        self._session.add(note)
        await self._session.flush()
        logger.info("note_created", note_id=str(note.id))
        return note

    async def get_by_id(
        self,
        note_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> Optional[Note]:
        """Get a note by ID."""
        stmt = select(Note).where(Note.id == note_id)
        if organization_id:
            stmt = stmt.where(Note.organization_id == organization_id)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_id_or_raise(
        self,
        note_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> Note:
        """Get a note by ID or raise ResourceNotFoundError."""
        note = await self.get_by_id(note_id, organization_id)
        if note is None:
            raise ResourceNotFoundError("Note", str(note_id))
        return note

    async def get_by_organization(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        customer_id: Optional[UUID] = None,
        lead_id: Optional[UUID] = None,
        opportunity_id: Optional[UUID] = None,
        contact_id: Optional[UUID] = None,
        pinned: Optional[bool] = None,
        actor_id: Optional[UUID] = None,
        include_all_private: bool = False,
    ) -> Tuple[list[Note], int]:
        """Get notes for an organization with filters.

        Private-note visibility is enforced here, in the WHERE clause,
        rather than by fetching a full page and discarding rows the
        caller can't see — that alternative silently shrinks the
        requested page size after the fact once a thread has more than
        a few private notes. Pass ``include_all_private=True`` only for
        privileged/admin views that intentionally bypass the invariant.
        """
        conditions = [Note.organization_id == organization_id]
        if customer_id is not None:
            conditions.append(Note.customer_id == customer_id)
        if lead_id is not None:
            conditions.append(Note.lead_id == lead_id)
        if opportunity_id is not None:
            conditions.append(Note.opportunity_id == opportunity_id)
        if contact_id is not None:
            conditions.append(Note.contact_id == contact_id)
        if pinned is not None:
            conditions.append(Note.pinned == pinned)

        if not include_all_private:
            if actor_id is not None:
                conditions.append(or_(Note.is_private.is_(False), Note.created_by == actor_id))
            else:
                conditions.append(Note.is_private.is_(False))

        stmt = (
            select(Note)
            .where(and_(*conditions))
            .order_by(Note.pinned.desc(), Note.created_at.desc())
        )
        return await _paginate(self._session, stmt, limit, offset)

    async def get_by_customer(
        self,
        customer_id: UUID,
        organization_id: Optional[UUID] = None,
        include_private: bool = False,
        limit: int = 50,
    ) -> list[Note]:
        """Get notes for a customer."""
        conditions = [Note.customer_id == customer_id]
        if organization_id:
            conditions.append(Note.organization_id == organization_id)
        if not include_private:
            conditions.append(Note.is_private.is_(False))

        stmt = select(Note).where(and_(*conditions)).order_by(
            Note.pinned.desc(),
            Note.created_at.desc(),
        ).limit(limit)
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def get_by_lead(
        self,
        lead_id: UUID,
        organization_id: Optional[UUID] = None,
        include_private: bool = False,
        limit: int = 50,
    ) -> list[Note]:
        """Get notes for a lead."""
        conditions = [Note.lead_id == lead_id]
        if organization_id:
            conditions.append(Note.organization_id == organization_id)
        if not include_private:
            conditions.append(Note.is_private.is_(False))
        stmt = select(Note).where(and_(*conditions)).order_by(
            Note.pinned.desc(), Note.created_at.desc()
        ).limit(limit)
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def get_by_opportunity(
        self,
        opportunity_id: UUID,
        organization_id: Optional[UUID] = None,
        include_private: bool = False,
        limit: int = 50,
    ) -> list[Note]:
        """Get notes for an opportunity."""
        conditions = [Note.opportunity_id == opportunity_id]
        if organization_id:
            conditions.append(Note.organization_id == organization_id)
        if not include_private:
            conditions.append(Note.is_private.is_(False))
        stmt = select(Note).where(and_(*conditions)).order_by(
            Note.pinned.desc(), Note.created_at.desc()
        ).limit(limit)
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def get_by_contact(
        self,
        contact_id: UUID,
        organization_id: Optional[UUID] = None,
        include_private: bool = False,
        limit: int = 50,
    ) -> list[Note]:
        """Get notes for a contact."""
        conditions = [Note.contact_id == contact_id]
        if organization_id:
            conditions.append(Note.organization_id == organization_id)
        if not include_private:
            conditions.append(Note.is_private.is_(False))
        stmt = select(Note).where(and_(*conditions)).order_by(
            Note.pinned.desc(), Note.created_at.desc()
        ).limit(limit)
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def update(self, note: Note, **kwargs: Any) -> Note:
        """Update a note. Only fields in ``_UPDATABLE_FIELDS`` may be set."""
        _apply_update(note, self._UPDATABLE_FIELDS, kwargs)
        await self._session.flush()
        logger.info("note_updated", note_id=str(note.id))
        return note

    async def delete(self, note: Note) -> None:
        """Delete a note."""
        await self._session.delete(note)
        await self._session.flush()
        logger.info("note_deleted", note_id=str(note.id))


class CustomerGroupRepository:
    """Repository for CustomerGroup database operations."""

    _UPDATABLE_FIELDS = frozenset({"name", "description", "is_active", "metadata_"})

    def __init__(self, session: AsyncSession) -> None:
        """Initialize repository with database session."""
        self._session = session

    async def create(self, **kwargs: Any) -> CustomerGroup:
        """Create a new customer group."""
        group = CustomerGroup.create(**kwargs)
        self._session.add(group)
        await self._session.flush()
        logger.info("customer_group_created", group_id=str(group.id))
        return group

    async def get_by_id(
        self,
        group_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> Optional[CustomerGroup]:
        """Get a group by ID."""
        stmt = select(CustomerGroup).where(CustomerGroup.id == group_id)
        if organization_id:
            stmt = stmt.where(CustomerGroup.organization_id == organization_id)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_id_or_raise(
        self,
        group_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> CustomerGroup:
        """Get a group by ID or raise ResourceNotFoundError."""
        group = await self.get_by_id(group_id, organization_id)
        if group is None:
            raise ResourceNotFoundError("CustomerGroup", str(group_id))
        return group

    async def get_by_name(self, organization_id: UUID, name: str) -> Optional[CustomerGroup]:
        """Get a group by its (org-unique) name.

        Backs the uniqueness check in ``CRMService.create_group`` with a
        single indexed row lookup, instead of paging through up to
        ``MAX_PAGE_SIZE`` groups and comparing names in Python.
        """
        stmt = select(CustomerGroup).where(
            CustomerGroup.organization_id == organization_id,
            CustomerGroup.name == name,
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_organization(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        include_inactive: bool = False,
    ) -> Tuple[list[CustomerGroup], int]:
        """Get groups for an organization."""
        conditions = [CustomerGroup.organization_id == organization_id]
        if not include_inactive:
            conditions.append(CustomerGroup.is_active.is_(True))

        stmt = select(CustomerGroup).where(and_(*conditions)).order_by(CustomerGroup.name)
        return await _paginate(self._session, stmt, limit, offset)

    async def get_customers(
        self,
        group_id: UUID,
        organization_id: Optional[UUID] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> Tuple[list[Customer], int]:
        """Get customers in a group, paginated.

        Previously unbounded — a large group would have loaded every
        member row (and every mapped Customer column) into memory in
        one shot. Now goes through the same window-function pagination
        as every other list query in this module.
        """
        stmt = (
            select(Customer)
            .join(CustomerGroupMembership, CustomerGroupMembership.customer_id == Customer.id)
            .where(CustomerGroupMembership.group_id == group_id)
            .order_by(Customer.display_name)
        )
        if organization_id:
            stmt = stmt.where(Customer.organization_id == organization_id)
        return await _paginate(self._session, stmt, limit, offset)

    async def get_customer_count(self, group_id: UUID) -> int:
        """Count members of a single group."""
        counts = await self.get_customer_counts([group_id])
        return counts.get(group_id, 0)

    async def get_customer_counts(self, group_ids: Sequence[UUID]) -> dict[UUID, int]:
        """Batch member counts for multiple groups in a single query.

        Backs ``CustomerGroupResponse.customer_count`` on list endpoints:
        counting each group separately would be an N+1 query per page.
        One ``GROUP BY`` query returns counts for every requested group,
        and any group with zero members (absent from the grouped result)
        is filled in as 0.
        """
        if not group_ids:
            return {}
        stmt = (
            select(CustomerGroupMembership.group_id, func.count())
            .where(CustomerGroupMembership.group_id.in_(group_ids))
            .group_by(CustomerGroupMembership.group_id)
        )
        result = await self._session.execute(stmt)
        counts = {group_id: count for group_id, count in result.all()}
        return {group_id: counts.get(group_id, 0) for group_id in group_ids}

    async def add_customers(self, group_id: UUID, customer_ids: Sequence[UUID]) -> int:
        """Add customers to a group in a single bulk upsert.

        Uses ``INSERT ... ON CONFLICT DO NOTHING`` against the composite
        primary key instead of a per-customer SELECT-then-INSERT loop, so
        adding N customers costs one round trip instead of up to 2N.
        """
        unique_ids = {customer_id for customer_id in customer_ids}
        if not unique_ids:
            return 0

        values = [{"group_id": group_id, "customer_id": customer_id} for customer_id in unique_ids]
        stmt = pg_insert(CustomerGroupMembership).values(values)
        stmt = stmt.on_conflict_do_nothing(index_elements=["customer_id", "group_id"])
        result = await self._session.execute(stmt)
        await self._session.flush()
        logger.info("customers_added_to_group", group_id=str(group_id), added=result.rowcount)
        return result.rowcount or 0

    async def remove_customers(self, group_id: UUID, customer_ids: Sequence[UUID]) -> int:
        """Remove customers from a group in a single bulk delete."""
        if not customer_ids:
            return 0

        stmt = sa_delete(CustomerGroupMembership).where(
            CustomerGroupMembership.group_id == group_id,
            CustomerGroupMembership.customer_id.in_(customer_ids),
        )
        result = await self._session.execute(stmt)
        await self._session.flush()
        logger.info("customers_removed_from_group", group_id=str(group_id), removed=result.rowcount)
        return result.rowcount or 0

    async def update(self, group: CustomerGroup, **kwargs: Any) -> CustomerGroup:
        """Update a group. Only fields in ``_UPDATABLE_FIELDS`` may be set."""
        _apply_update(group, self._UPDATABLE_FIELDS, kwargs)
        await self._session.flush()
        logger.info("customer_group_updated", group_id=str(group.id))
        return group

    async def delete(self, group: CustomerGroup) -> None:
        """Delete a group."""
        await self._session.delete(group)
        await self._session.flush()
        logger.info("customer_group_deleted", group_id=str(group.id))


class CustomerSegmentRepository:
    """Repository for CustomerSegment database operations."""

    _UPDATABLE_FIELDS = frozenset({"name", "description", "criteria", "is_active", "metadata_"})

    def __init__(self, session: AsyncSession) -> None:
        """Initialize repository with database session."""
        self._session = session
        self._customer_repo = CustomerRepository(session)

    async def create(self, **kwargs: Any) -> CustomerSegment:
        """Create a new customer segment."""
        segment = CustomerSegment.create(**kwargs)
        self._session.add(segment)
        await self._session.flush()
        logger.info("customer_segment_created", segment_id=str(segment.id))
        return segment

    async def get_by_id(
        self,
        segment_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> Optional[CustomerSegment]:
        """Get a segment by ID."""
        stmt = select(CustomerSegment).where(CustomerSegment.id == segment_id)
        if organization_id:
            stmt = stmt.where(CustomerSegment.organization_id == organization_id)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_id_or_raise(
        self,
        segment_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> CustomerSegment:
        """Get a segment by ID or raise ResourceNotFoundError."""
        segment = await self.get_by_id(segment_id, organization_id)
        if segment is None:
            raise ResourceNotFoundError("CustomerSegment", str(segment_id))
        return segment

    async def get_by_name(self, organization_id: UUID, name: str) -> Optional[CustomerSegment]:
        """Get a segment by its (org-unique) name — single indexed lookup,
        used for the create-time uniqueness check (see CustomerGroupRepository.get_by_name)."""
        stmt = select(CustomerSegment).where(
            CustomerSegment.organization_id == organization_id,
            CustomerSegment.name == name,
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_organization(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        include_inactive: bool = False,
    ) -> Tuple[list[CustomerSegment], int]:
        """Get segments for an organization."""
        conditions = [CustomerSegment.organization_id == organization_id]
        if not include_inactive:
            conditions.append(CustomerSegment.is_active.is_(True))

        stmt = select(CustomerSegment).where(and_(*conditions)).order_by(CustomerSegment.name)
        return await _paginate(self._session, stmt, limit, offset)

    async def count_matching_customers(self, organization_id: UUID, criteria: dict[str, Any]) -> int:
        """Count customers matching a segment's ``criteria`` JSON.

        Delegates to ``CustomerRepository.count_matching`` (see there for
        the supported criteria shape) — a single ``COUNT(*)`` query, so
        cost tracks matching rows in the database, never the size of the
        segment's own criteria dict or anything held in Python.
        """
        return await self._customer_repo.count_matching(organization_id, criteria)

    async def get_customer_counts(
        self,
        organization_id: UUID,
        segments: Sequence[CustomerSegment],
    ) -> dict[UUID, int]:
        """Count matching customers per segment.

        Unlike ``CustomerGroupRepository.get_customer_counts``, this can't
        collapse into a single query: each segment's ``criteria`` produces
        a different WHERE clause, so this issues one COUNT(*) per segment.
        Still cheap — each count is evaluated entirely in the database,
        and organizations are expected to have tens of segments, not
        thousands, per page (``MAX_PAGE_SIZE`` caps it at 200 regardless).
        """
        return {
            segment.id: await self.count_matching_customers(organization_id, segment.criteria)
            for segment in segments
        }

    async def update(self, segment: CustomerSegment, **kwargs: Any) -> CustomerSegment:
        """Update a segment. Only fields in ``_UPDATABLE_FIELDS`` may be set."""
        _apply_update(segment, self._UPDATABLE_FIELDS, kwargs)
        await self._session.flush()
        logger.info("customer_segment_updated", segment_id=str(segment.id))
        return segment

    async def delete(self, segment: CustomerSegment) -> None:
        """Delete a segment."""
        await self._session.delete(segment)
        await self._session.flush()
        logger.info("customer_segment_deleted", segment_id=str(segment.id))
