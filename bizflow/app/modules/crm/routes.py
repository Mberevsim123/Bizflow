"""CRM module HTTP routes.

Provides REST API endpoints for CRM management with tenant isolation
and canonical Access authorization.
"""
from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Annotated, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import (
    get_actor_context,
    get_current_organization_id,
    get_db,
    require_permission,
)
from app.common.pagination import PaginationParams
from app.common.responses import APIResponse
from app.core.logging import get_logger
from app.modules.access.service import ActorContext
from app.modules.crm.schemas import (
    ActivityCompleteRequest,
    ActivityCreateRequest,
    ActivityResponse,
    ActivityUpdateRequest,
    CommunicationCreateRequest,
    CommunicationResponse,
    CommunicationUpdateRequest,
    ContactCreateRequest,
    ContactResponse,
    ContactUpdateRequest,
    CustomerCreateRequest,
    CustomerDetailResponse,
    CustomerGroupAddRequest,
    CustomerGroupCreateRequest,
    CustomerGroupResponse,
    CustomerGroupUpdateRequest,
    CustomerResponse,
    CustomerSegmentCreateRequest,
    CustomerSegmentResponse,
    CustomerSegmentUpdateRequest,
    CustomerUpdateRequest,
    LeadCreateRequest,
    LeadResponse,
    LeadUpdateRequest,
    NoteCreateRequest,
    NoteResponse,
    NoteUpdateRequest,
    OpportunityCreateRequest,
    OpportunityLoseRequest,
    OpportunityResponse,
    OpportunityUpdateRequest,
    OpportunityWinRequest,
    SupplierCreateRequest,
    SupplierResponse,
    SupplierUpdateRequest,
)
from app.modules.crm.service import CRMService

logger = get_logger(__name__)

router = APIRouter(prefix="/crm", tags=["CRM"])


# ===== Customer Endpoints =====

@router.post(
    "/customers",
    status_code=status.HTTP_201_CREATED,
    response_model=APIResponse[CustomerResponse],
    summary="Create a customer",
    dependencies=[Depends(require_permission("crm.customer.create"))],
)
async def create_customer(
    request_data: CustomerCreateRequest,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[CustomerResponse]:
    """Create a new customer."""
    service = CRMService(session)

    customer = await service.create_customer(
        organization_id=organization_id,
        actor_id=actor.actor_id,
        display_name=request_data.display_name,
        customer_type=request_data.customer_type,
        company_name=request_data.company_name,
        email=request_data.email,
        phone=request_data.phone,
        tax_id=request_data.tax_id,
        website=request_data.website,
        industry=request_data.industry,
        employee_count=request_data.employee_count,
        annual_revenue=request_data.annual_revenue,
        status=request_data.status,
        payment_terms=request_data.payment_terms,
        credit_limit=request_data.credit_limit,
        address_line1=request_data.address_line1,
        address_line2=request_data.address_line2,
        city=request_data.city,
        state=request_data.state,
        country=request_data.country,
        postal_code=request_data.postal_code,
        billing_address=request_data.billing_address,
        shipping_address=request_data.shipping_address,
        metadata_=request_data.metadata_,
    )

    return APIResponse(
        data=CustomerResponse.model_validate(customer),
        message="Customer created successfully",
    )


@router.get(
    "/customers",
    response_model=APIResponse[dict],
    summary="List customers",
    dependencies=[Depends(require_permission("crm.customer.read"))],
)
async def get_customers(
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    pagination: Annotated[PaginationParams, Depends()],
    customer_status: Optional[str] = Query(None, description="Filter by status", alias="status"),
    customer_type: Optional[str] = Query(None, description="Filter by customer type"),
    industry: Optional[str] = Query(None, description="Filter by industry"),
    search: Optional[str] = Query(None, description="Search by name or email"),
    session: AsyncSession = Depends(get_db),
) -> APIResponse[dict]:
    """List customers with filters."""
    service = CRMService(session)

    customers, total = await service.get_customers(
        organization_id=organization_id,
        limit=pagination.limit,
        offset=pagination.offset,
        status=customer_status,
        customer_type=customer_type,
        industry=industry,
        search=search,
    )

    response_items = [CustomerResponse.model_validate(c) for c in customers]

    return APIResponse(
        data={
            "items": response_items,
            "total": total,
            "page": pagination.page,
            "page_size": pagination.page_size,
            "pages": (total + pagination.page_size - 1) // pagination.page_size if total > 0 else 1,
        },
        message="Customers retrieved",
    )


@router.get(
    "/customers/{customer_id}",
    response_model=APIResponse[CustomerDetailResponse],
    summary="Get customer details",
    dependencies=[Depends(require_permission("crm.customer.read"))],
)
async def get_customer(
    customer_id: UUID,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[CustomerDetailResponse]:
    """Get customer details with relationships."""
    service = CRMService(session)

    customer, contacts, communications, opportunities = await service.get_customer_detail(
        customer_id,
        organization_id,
    )

    response = CustomerDetailResponse.model_validate(customer)
    response.contacts = [ContactResponse.model_validate(c) for c in contacts]
    response.communications = [CommunicationResponse.model_validate(c) for c in communications]
    response.opportunities = [OpportunityResponse.model_validate(o) for o in opportunities]

    return APIResponse(
        data=response,
        message="Customer retrieved",
    )


@router.patch(
    "/customers/{customer_id}",
    response_model=APIResponse[CustomerResponse],
    summary="Update a customer",
    dependencies=[Depends(require_permission("crm.customer.update"))],
)
async def update_customer(
    customer_id: UUID,
    request_data: CustomerUpdateRequest,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[CustomerResponse]:
    """Update a customer."""
    service = CRMService(session)

    customer = await service.update_customer(
        organization_id=organization_id,
        customer_id=customer_id,
        **request_data.model_dump(exclude_unset=True),
    )

    return APIResponse(
        data=CustomerResponse.model_validate(customer),
        message="Customer updated successfully",
    )


@router.delete(
    "/customers/{customer_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_model=None,
    summary="Delete a customer",
    dependencies=[Depends(require_permission("crm.customer.delete"))],
)
async def delete_customer(
    customer_id: UUID,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> None:
    """Soft delete a customer."""
    service = CRMService(session)
    await service.delete_customer(customer_id, organization_id)


# ===== Supplier Endpoints =====

@router.post(
    "/suppliers",
    status_code=status.HTTP_201_CREATED,
    response_model=APIResponse[SupplierResponse],
    summary="Create a supplier",
    dependencies=[Depends(require_permission("crm.supplier.create"))],
)
async def create_supplier(
    request_data: SupplierCreateRequest,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[SupplierResponse]:
    """Create a new supplier."""
    service = CRMService(session)

    supplier = await service.create_supplier(
        organization_id=organization_id,
        actor_id=actor.actor_id,
        company_name=request_data.company_name,
        display_name=request_data.display_name,
        email=request_data.email,
        phone=request_data.phone,
        tax_id=request_data.tax_id,
        website=request_data.website,
        industry=request_data.industry,
        status=request_data.status,
        payment_terms=request_data.payment_terms,
        lead_time_days=request_data.lead_time_days,
        address_line1=request_data.address_line1,
        address_line2=request_data.address_line2,
        city=request_data.city,
        state=request_data.state,
        country=request_data.country,
        postal_code=request_data.postal_code,
        metadata_=request_data.metadata_,
    )

    return APIResponse(
        data=SupplierResponse.model_validate(supplier),
        message="Supplier created successfully",
    )


@router.get(
    "/suppliers",
    response_model=APIResponse[dict],
    summary="List suppliers",
    dependencies=[Depends(require_permission("crm.supplier.read"))],
)
async def get_suppliers(
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    pagination: Annotated[PaginationParams, Depends()],
    supplier_status: Optional[str] = Query(None, description="Filter by status", alias="status"),
    industry: Optional[str] = Query(None, description="Filter by industry"),
    search: Optional[str] = Query(None, description="Search by name or email"),
    session: AsyncSession = Depends(get_db),
) -> APIResponse[dict]:
    """List suppliers with filters."""
    service = CRMService(session)

    suppliers, total = await service.get_suppliers(
        organization_id=organization_id,
        limit=pagination.limit,
        offset=pagination.offset,
        status=supplier_status,
        industry=industry,
        search=search,
    )

    response_items = [SupplierResponse.model_validate(s) for s in suppliers]

    return APIResponse(
        data={
            "items": response_items,
            "total": total,
            "page": pagination.page,
            "page_size": pagination.page_size,
            "pages": (total + pagination.page_size - 1) // pagination.page_size if total > 0 else 1,
        },
        message="Suppliers retrieved",
    )


@router.get(
    "/suppliers/{supplier_id}",
    response_model=APIResponse[SupplierResponse],
    summary="Get supplier details",
    dependencies=[Depends(require_permission("crm.supplier.read"))],
)
async def get_supplier(
    supplier_id: UUID,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[SupplierResponse]:
    """Get a single supplier by ID."""
    service = CRMService(session)

    supplier = await service.get_supplier(supplier_id, organization_id)

    return APIResponse(
        data=SupplierResponse.model_validate(supplier),
        message="Supplier retrieved",
    )


@router.patch(
    "/suppliers/{supplier_id}",
    response_model=APIResponse[SupplierResponse],
    summary="Update a supplier",
    dependencies=[Depends(require_permission("crm.supplier.update"))],
)
async def update_supplier(
    supplier_id: UUID,
    request_data: SupplierUpdateRequest,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[SupplierResponse]:
    """Update a supplier."""
    service = CRMService(session)

    supplier = await service.update_supplier(
        organization_id=organization_id,
        supplier_id=supplier_id,
        **request_data.model_dump(exclude_unset=True),
    )

    return APIResponse(
        data=SupplierResponse.model_validate(supplier),
        message="Supplier updated successfully",
    )


@router.delete(
    "/suppliers/{supplier_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_model=None,
    summary="Delete a supplier",
    dependencies=[Depends(require_permission("crm.supplier.delete"))],
)
async def delete_supplier(
    supplier_id: UUID,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> None:
    """Soft delete a supplier."""
    service = CRMService(session)
    await service.delete_supplier(supplier_id, organization_id)


# ===== Contact Endpoints =====

@router.post(
    "/contacts",
    status_code=status.HTTP_201_CREATED,
    response_model=APIResponse[ContactResponse],
    summary="Create a contact",
    dependencies=[Depends(require_permission("crm.contact.create"))],
)
async def create_contact(
    request_data: ContactCreateRequest,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[ContactResponse]:
    """Create a new contact."""
    service = CRMService(session)

    contact = await service.create_contact(
        organization_id=organization_id,
        actor_id=actor.actor_id,
        first_name=request_data.first_name,
        last_name=request_data.last_name,
        customer_id=request_data.customer_id,
        supplier_id=request_data.supplier_id,
        email=request_data.email,
        phone=request_data.phone,
        mobile=request_data.mobile,
        job_title=request_data.job_title,
        department=request_data.department,
        is_primary=request_data.is_primary,
        is_active=request_data.is_active,
        preferred_contact_method=request_data.preferred_contact_method,
        notes=request_data.notes,
        metadata_=request_data.metadata_,
    )

    return APIResponse(
        data=ContactResponse.model_validate(contact),
        message="Contact created successfully",
    )


@router.get(
    "/contacts",
    response_model=APIResponse[dict],
    summary="List contacts",
    dependencies=[Depends(require_permission("crm.contact.read"))],
)
async def get_contacts(
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    pagination: Annotated[PaginationParams, Depends()],
    customer_id: Optional[UUID] = Query(None, description="Filter by customer"),
    supplier_id: Optional[UUID] = Query(None, description="Filter by supplier"),
    is_active: Optional[bool] = Query(None, description="Filter by active status"),
    search: Optional[str] = Query(None, description="Search by name or email"),
    session: AsyncSession = Depends(get_db),
) -> APIResponse[dict]:
    """List contacts with filters."""
    service = CRMService(session)

    contacts, total = await service.get_contacts(
        organization_id=organization_id,
        limit=pagination.limit,
        offset=pagination.offset,
        customer_id=customer_id,
        supplier_id=supplier_id,
        is_active=is_active,
        search=search,
    )

    response_items = [ContactResponse.model_validate(c) for c in contacts]

    return APIResponse(
        data={
            "items": response_items,
            "total": total,
            "page": pagination.page,
            "page_size": pagination.page_size,
            "pages": (total + pagination.page_size - 1) // pagination.page_size if total > 0 else 1,
        },
        message="Contacts retrieved",
    )


@router.get(
    "/contacts/{contact_id}",
    response_model=APIResponse[ContactResponse],
    summary="Get contact details",
    dependencies=[Depends(require_permission("crm.contact.read"))],
)
async def get_contact(
    contact_id: UUID,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[ContactResponse]:
    """Get a single contact by ID."""
    service = CRMService(session)

    contact = await service.get_contact(contact_id, organization_id)

    return APIResponse(
        data=ContactResponse.model_validate(contact),
        message="Contact retrieved",
    )


@router.patch(
    "/contacts/{contact_id}",
    response_model=APIResponse[ContactResponse],
    summary="Update a contact",
    dependencies=[Depends(require_permission("crm.contact.update"))],
)
async def update_contact(
    contact_id: UUID,
    request_data: ContactUpdateRequest,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[ContactResponse]:
    """Update a contact."""
    service = CRMService(session)

    contact = await service.update_contact(
        organization_id=organization_id,
        contact_id=contact_id,
        **request_data.model_dump(exclude_unset=True),
    )

    return APIResponse(
        data=ContactResponse.model_validate(contact),
        message="Contact updated successfully",
    )


@router.delete(
    "/contacts/{contact_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_model=None,
    summary="Delete a contact",
    dependencies=[Depends(require_permission("crm.contact.delete"))],
)
async def delete_contact(
    contact_id: UUID,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> None:
    """Delete a contact."""
    service = CRMService(session)
    await service.delete_contact(contact_id, organization_id)


# ===== Lead Endpoints =====

@router.post(
    "/leads",
    status_code=status.HTTP_201_CREATED,
    response_model=APIResponse[LeadResponse],
    summary="Create a lead",
    dependencies=[Depends(require_permission("crm.lead.create"))],
)
async def create_lead(
    request_data: LeadCreateRequest,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[LeadResponse]:
    """Create a new lead."""
    service = CRMService(session)

    lead = await service.create_lead(
        organization_id=organization_id,
        actor_id=actor.actor_id,
        company_name=request_data.company_name,
        contact_name=request_data.contact_name,
        assigned_to=request_data.assigned_to,
        email=request_data.email,
        phone=request_data.phone,
        source=request_data.source,
        status=request_data.status,
        score=request_data.score,
        industry=request_data.industry,
        company_size=request_data.company_size,
        notes=request_data.notes,
        metadata_=request_data.metadata_,
    )

    return APIResponse(
        data=LeadResponse.model_validate(lead),
        message="Lead created successfully",
    )


@router.get(
    "/leads",
    response_model=APIResponse[dict],
    summary="List leads",
    dependencies=[Depends(require_permission("crm.lead.read"))],
)
async def get_leads(
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    pagination: Annotated[PaginationParams, Depends()],
    lead_status: Optional[str] = Query(None, description="Filter by status", alias="status"),
    source: Optional[str] = Query(None, description="Filter by source"),
    assigned_to: Optional[UUID] = Query(None, description="Filter by assigned user"),
    search: Optional[str] = Query(None, description="Search by company or contact"),
    min_score: Optional[int] = Query(None, description="Minimum score"),
    max_score: Optional[int] = Query(None, description="Maximum score"),
    session: AsyncSession = Depends(get_db),
) -> APIResponse[dict]:
    """List leads with filters."""
    service = CRMService(session)

    leads, total = await service.get_leads(
        organization_id=organization_id,
        limit=pagination.limit,
        offset=pagination.offset,
        status=lead_status,
        source=source,
        assigned_to=assigned_to,
        search=search,
        min_score=min_score,
        max_score=max_score,
    )

    response_items = [LeadResponse.model_validate(l) for l in leads]

    return APIResponse(
        data={
            "items": response_items,
            "total": total,
            "page": pagination.page,
            "page_size": pagination.page_size,
            "pages": (total + pagination.page_size - 1) // pagination.page_size if total > 0 else 1,
        },
        message="Leads retrieved",
    )


@router.get(
    "/leads/{lead_id}",
    response_model=APIResponse[LeadResponse],
    summary="Get lead details",
    dependencies=[Depends(require_permission("crm.lead.read"))],
)
async def get_lead(
    lead_id: UUID,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[LeadResponse]:
    """Get a single lead by ID."""
    service = CRMService(session)

    lead = await service.get_lead(lead_id, organization_id)

    return APIResponse(
        data=LeadResponse.model_validate(lead),
        message="Lead retrieved",
    )


@router.patch(
    "/leads/{lead_id}",
    response_model=APIResponse[LeadResponse],
    summary="Update a lead",
    dependencies=[Depends(require_permission("crm.lead.update"))],
)
async def update_lead(
    lead_id: UUID,
    request_data: LeadUpdateRequest,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[LeadResponse]:
    """Update a lead."""
    service = CRMService(session)

    lead = await service.update_lead(
        organization_id=organization_id,
        lead_id=lead_id,
        **request_data.model_dump(exclude_unset=True),
    )

    return APIResponse(
        data=LeadResponse.model_validate(lead),
        message="Lead updated successfully",
    )


@router.post(
    "/leads/{lead_id}/convert",
    status_code=status.HTTP_200_OK,
    response_model=APIResponse[dict],
    summary="Convert lead to customer",
    dependencies=[Depends(require_permission("crm.lead.convert"))],
)
async def convert_lead(
    lead_id: UUID,
    # Conversion creates a new Customer from (typically lead-derived,
    # user-editable) data, then links it via Lead.convert(). Reuses
    # CustomerCreateRequest rather than an unvalidated dict so the new
    # customer is subject to the exact same validation as POST /customers.
    customer_data: CustomerCreateRequest,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[dict]:
    """Convert a lead to a customer."""
    service = CRMService(session)

    lead, customer = await service.convert_lead(
        organization_id=organization_id,
        lead_id=lead_id,
        customer_data=customer_data.model_dump(exclude_unset=True),
        actor_id=actor.actor_id,
    )

    return APIResponse(
        data={
            "lead": LeadResponse.model_validate(lead),
            "customer": CustomerResponse.model_validate(customer),
        },
        message="Lead converted successfully",
    )


@router.delete(
    "/leads/{lead_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_model=None,
    summary="Delete a lead",
    dependencies=[Depends(require_permission("crm.lead.delete"))],
)
async def delete_lead(
    lead_id: UUID,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> None:
    """Delete a lead."""
    service = CRMService(session)
    await service.delete_lead(lead_id, organization_id)


# ===== Opportunity Endpoints =====

@router.post(
    "/opportunities",
    status_code=status.HTTP_201_CREATED,
    response_model=APIResponse[OpportunityResponse],
    summary="Create an opportunity",
    dependencies=[Depends(require_permission("crm.opportunity.create"))],
)
async def create_opportunity(
    request_data: OpportunityCreateRequest,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[OpportunityResponse]:
    """Create a new opportunity."""
    service = CRMService(session)

    opportunity = await service.create_opportunity(
        organization_id=organization_id,
        actor_id=actor.actor_id,
        name=request_data.name,
        customer_id=request_data.customer_id,
        assigned_to=request_data.assigned_to,
        description=request_data.description,
        stage=request_data.stage,
        value=request_data.value,
        probability=request_data.probability,
        expected_close_date=request_data.expected_close_date,
        metadata_=request_data.metadata_,
    )

    return APIResponse(
        data=OpportunityResponse.model_validate(opportunity),
        message="Opportunity created successfully",
    )


@router.get(
    "/opportunities",
    response_model=APIResponse[dict],
    summary="List opportunities",
    dependencies=[Depends(require_permission("crm.opportunity.read"))],
)
async def get_opportunities(
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    pagination: Annotated[PaginationParams, Depends()],
    stage: Optional[str] = Query(None, description="Filter by stage"),
    assigned_to: Optional[UUID] = Query(None, description="Filter by assigned user"),
    customer_id: Optional[UUID] = Query(None, description="Filter by customer"),
    min_value: Optional[Decimal] = Query(None, description="Minimum value"),
    max_value: Optional[Decimal] = Query(None, description="Maximum value"),
    min_probability: Optional[int] = Query(None, description="Minimum probability"),
    max_probability: Optional[int] = Query(None, description="Maximum probability"),
    session: AsyncSession = Depends(get_db),
) -> APIResponse[dict]:
    """List opportunities with filters."""
    service = CRMService(session)

    opportunities, total = await service.get_opportunities(
        organization_id=organization_id,
        limit=pagination.limit,
        offset=pagination.offset,
        stage=stage,
        assigned_to=assigned_to,
        customer_id=customer_id,
        min_value=min_value,
        max_value=max_value,
        min_probability=min_probability,
        max_probability=max_probability,
    )

    response_items = [OpportunityResponse.model_validate(o) for o in opportunities]

    return APIResponse(
        data={
            "items": response_items,
            "total": total,
            "page": pagination.page,
            "page_size": pagination.page_size,
            "pages": (total + pagination.page_size - 1) // pagination.page_size if total > 0 else 1,
        },
        message="Opportunities retrieved",
    )


@router.get(
    "/opportunities/{opportunity_id}",
    response_model=APIResponse[OpportunityResponse],
    summary="Get opportunity details",
    dependencies=[Depends(require_permission("crm.opportunity.read"))],
)
async def get_opportunity(
    opportunity_id: UUID,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[OpportunityResponse]:
    """Get a single opportunity by ID."""
    service = CRMService(session)

    opportunity = await service.get_opportunity(opportunity_id, organization_id)

    return APIResponse(
        data=OpportunityResponse.model_validate(opportunity),
        message="Opportunity retrieved",
    )


@router.patch(
    "/opportunities/{opportunity_id}",
    response_model=APIResponse[OpportunityResponse],
    summary="Update an opportunity",
    dependencies=[Depends(require_permission("crm.opportunity.update"))],
)
async def update_opportunity(
    opportunity_id: UUID,
    request_data: OpportunityUpdateRequest,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[OpportunityResponse]:
    """Update an opportunity."""
    service = CRMService(session)

    opportunity = await service.update_opportunity(
        organization_id=organization_id,
        opportunity_id=opportunity_id,
        **request_data.model_dump(exclude_unset=True),
    )

    return APIResponse(
        data=OpportunityResponse.model_validate(opportunity),
        message="Opportunity updated successfully",
    )


@router.post(
    "/opportunities/{opportunity_id}/win",
    status_code=status.HTTP_200_OK,
    response_model=APIResponse[OpportunityResponse],
    summary="Mark opportunity as won",
    dependencies=[Depends(require_permission("crm.opportunity.win"))],
)
async def win_opportunity(
    opportunity_id: UUID,
    request_data: OpportunityWinRequest,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[OpportunityResponse]:
    """Mark an opportunity as won."""
    service = CRMService(session)

    opportunity = await service.win_opportunity(
        organization_id=organization_id,
        opportunity_id=opportunity_id,
        actor_id=actor.actor_id,
        actual_close_date=request_data.actual_close_date,
    )

    return APIResponse(
        data=OpportunityResponse.model_validate(opportunity),
        message="Opportunity marked as won",
    )


@router.post(
    "/opportunities/{opportunity_id}/lose",
    status_code=status.HTTP_200_OK,
    response_model=APIResponse[OpportunityResponse],
    summary="Mark opportunity as lost",
    dependencies=[Depends(require_permission("crm.opportunity.lose"))],
)
async def lose_opportunity(
    opportunity_id: UUID,
    request_data: OpportunityLoseRequest,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[OpportunityResponse]:
    """Mark an opportunity as lost."""
    service = CRMService(session)

    opportunity = await service.lose_opportunity(
        organization_id=organization_id,
        opportunity_id=opportunity_id,
        actor_id=actor.actor_id,
        loss_reason=request_data.loss_reason,
        actual_close_date=request_data.actual_close_date,
    )

    return APIResponse(
        data=OpportunityResponse.model_validate(opportunity),
        message="Opportunity marked as lost",
    )


@router.delete(
    "/opportunities/{opportunity_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_model=None,
    summary="Delete an opportunity",
    dependencies=[Depends(require_permission("crm.opportunity.delete"))],
)
async def delete_opportunity(
    opportunity_id: UUID,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> None:
    """Delete an opportunity."""
    service = CRMService(session)
    await service.delete_opportunity(opportunity_id, organization_id)


# ===== Communication Endpoints =====

@router.post(
    "/communications",
    status_code=status.HTTP_201_CREATED,
    response_model=APIResponse[CommunicationResponse],
    summary="Create a communication",
    dependencies=[Depends(require_permission("crm.communication.create"))],
)
async def create_communication(
    request_data: CommunicationCreateRequest,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[CommunicationResponse]:
    """Create a new communication."""
    service = CRMService(session)

    communication = await service.create_communication(
        organization_id=organization_id,
        communication_type=request_data.communication_type,
        created_by=actor.actor_id,
        customer_id=request_data.customer_id,
        supplier_id=request_data.supplier_id,
        lead_id=request_data.lead_id,
        opportunity_id=request_data.opportunity_id,
        contact_id=request_data.contact_id,
        direction=request_data.direction,
        subject=request_data.subject,
        content=request_data.content,
        scheduled_at=request_data.scheduled_at,
        occurred_at=request_data.occurred_at,
        duration=request_data.duration,
        metadata_=request_data.metadata_,
    )

    return APIResponse(
        data=CommunicationResponse.model_validate(communication),
        message="Communication created successfully",
    )


@router.get(
    "/communications",
    response_model=APIResponse[dict],
    summary="List communications",
    dependencies=[Depends(require_permission("crm.communication.read"))],
)
async def get_communications(
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    pagination: Annotated[PaginationParams, Depends()],
    customer_id: Optional[UUID] = Query(None, description="Filter by customer"),
    supplier_id: Optional[UUID] = Query(None, description="Filter by supplier"),
    lead_id: Optional[UUID] = Query(None, description="Filter by lead"),
    opportunity_id: Optional[UUID] = Query(None, description="Filter by opportunity"),
    communication_type: Optional[str] = Query(None, description="Filter by communication type"),
    direction: Optional[str] = Query(None, description="Filter by direction"),
    session: AsyncSession = Depends(get_db),
) -> APIResponse[dict]:
    """List communications with filters."""
    service = CRMService(session)

    communications, total = await service.get_communications(
        organization_id=organization_id,
        limit=pagination.limit,
        offset=pagination.offset,
        customer_id=customer_id,
        supplier_id=supplier_id,
        lead_id=lead_id,
        opportunity_id=opportunity_id,
        communication_type=communication_type,
        direction=direction,
    )

    response_items = [CommunicationResponse.model_validate(c) for c in communications]

    return APIResponse(
        data={
            "items": response_items,
            "total": total,
            "page": pagination.page,
            "page_size": pagination.page_size,
            "pages": (total + pagination.page_size - 1) // pagination.page_size if total > 0 else 1,
        },
        message="Communications retrieved",
    )


@router.get(
    "/communications/{communication_id}",
    response_model=APIResponse[CommunicationResponse],
    summary="Get communication details",
    dependencies=[Depends(require_permission("crm.communication.read"))],
)
async def get_communication(
    communication_id: UUID,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[CommunicationResponse]:
    """Get a single communication by ID."""
    service = CRMService(session)

    communication = await service.get_communication(communication_id, organization_id)

    return APIResponse(
        data=CommunicationResponse.model_validate(communication),
        message="Communication retrieved",
    )


@router.patch(
    "/communications/{communication_id}",
    response_model=APIResponse[CommunicationResponse],
    summary="Update a communication",
    dependencies=[Depends(require_permission("crm.communication.update"))],
)
async def update_communication(
    communication_id: UUID,
    request_data: CommunicationUpdateRequest,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[CommunicationResponse]:
    """Update a single communication."""
    service = CRMService(session)

    communication = await service.update_communication(
        communication_id=communication_id,
        organization_id=organization_id,
        **request_data.model_dump(exclude_unset=True),
    )

    return APIResponse(
        data=CommunicationResponse.model_validate(communication),
        message="Communication updated successfully",
    )


@router.delete(
    "/communications/{communication_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_model=None,
    summary="Delete a communication",
    dependencies=[Depends(require_permission("crm.communication.delete"))],
)
async def delete_communication(
    communication_id: UUID,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> None:
    """Delete a single communication."""
    service = CRMService(session)
    await service.delete_communication(communication_id, organization_id)


# ===== Activity Endpoints =====

@router.post(
    "/activities",
    status_code=status.HTTP_201_CREATED,
    response_model=APIResponse[ActivityResponse],
    summary="Create an activity",
    dependencies=[Depends(require_permission("crm.activity.create"))],
)
async def create_activity(
    request_data: ActivityCreateRequest,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[ActivityResponse]:
    """Create a new activity."""
    service = CRMService(session)

    activity = await service.create_activity(
        organization_id=organization_id,
        activity_type=request_data.activity_type,
        subject=request_data.subject,
        created_by=actor.actor_id,
        customer_id=request_data.customer_id,
        lead_id=request_data.lead_id,
        opportunity_id=request_data.opportunity_id,
        assigned_to=request_data.assigned_to,
        description=request_data.description,
        status=request_data.status,
        priority=request_data.priority,
        due_date=request_data.due_date,
        metadata_=request_data.metadata_,
    )

    return APIResponse(
        data=ActivityResponse.model_validate(activity),
        message="Activity created successfully",
    )


@router.get(
    "/activities",
    response_model=APIResponse[dict],
    summary="List activities",
    dependencies=[Depends(require_permission("crm.activity.read"))],
)
async def get_activities(
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    pagination: Annotated[PaginationParams, Depends()],
    activity_status: Optional[str] = Query(None, description="Filter by status", alias="status"),
    activity_type: Optional[str] = Query(None, description="Filter by activity type"),
    assigned_to: Optional[UUID] = Query(None, description="Filter by assigned user"),
    customer_id: Optional[UUID] = Query(None, description="Filter by customer"),
    due_date_start: Optional[datetime] = Query(None, description="Due date start"),
    due_date_end: Optional[datetime] = Query(None, description="Due date end"),
    session: AsyncSession = Depends(get_db),
) -> APIResponse[dict]:
    """List activities with filters."""
    service = CRMService(session)

    activities, total = await service.get_activities(
        organization_id=organization_id,
        limit=pagination.limit,
        offset=pagination.offset,
        status=activity_status,
        activity_type=activity_type,
        assigned_to=assigned_to,
        customer_id=customer_id,
        due_date_start=due_date_start,
        due_date_end=due_date_end,
    )

    response_items = [ActivityResponse.model_validate(a) for a in activities]

    return APIResponse(
        data={
            "items": response_items,
            "total": total,
            "page": pagination.page,
            "page_size": pagination.page_size,
            "pages": (total + pagination.page_size - 1) // pagination.page_size if total > 0 else 1,
        },
        message="Activities retrieved",
    )


@router.get(
    "/activities/{activity_id}",
    response_model=APIResponse[ActivityResponse],
    summary="Get activity details",
    dependencies=[Depends(require_permission("crm.activity.read"))],
)
async def get_activity(
    activity_id: UUID,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[ActivityResponse]:
    """Get a single activity by ID."""
    service = CRMService(session)

    activity = await service.get_activity(activity_id, organization_id)

    return APIResponse(
        data=ActivityResponse.model_validate(activity),
        message="Activity retrieved",
    )


@router.patch(
    "/activities/{activity_id}",
    response_model=APIResponse[ActivityResponse],
    summary="Update an activity",
    dependencies=[Depends(require_permission("crm.activity.update"))],
)
async def update_activity(
    activity_id: UUID,
    request_data: ActivityUpdateRequest,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[ActivityResponse]:
    """Update an activity."""
    service = CRMService(session)

    activity = await service.update_activity(
        organization_id=organization_id,
        activity_id=activity_id,
        **request_data.model_dump(exclude_unset=True),
    )

    return APIResponse(
        data=ActivityResponse.model_validate(activity),
        message="Activity updated successfully",
    )


@router.post(
    "/activities/{activity_id}/complete",
    status_code=status.HTTP_200_OK,
    response_model=APIResponse[ActivityResponse],
    summary="Complete an activity",
    dependencies=[Depends(require_permission("crm.activity.complete"))],
)
async def complete_activity(
    activity_id: UUID,
    request_data: ActivityCompleteRequest,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[ActivityResponse]:
    """Complete an activity."""
    service = CRMService(session)

    activity = await service.complete_activity(
        organization_id=organization_id,
        activity_id=activity_id,
        actor_id=actor.actor_id,
        completed_at=request_data.completed_at,
    )

    return APIResponse(
        data=ActivityResponse.model_validate(activity),
        message="Activity completed successfully",
    )


@router.delete(
    "/activities/{activity_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_model=None,
    summary="Delete an activity",
    dependencies=[Depends(require_permission("crm.activity.delete"))],
)
async def delete_activity(
    activity_id: UUID,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> None:
    """Delete an activity."""
    service = CRMService(session)
    await service.delete_activity(activity_id, organization_id)


# ===== Note Endpoints =====

@router.post(
    "/notes",
    status_code=status.HTTP_201_CREATED,
    response_model=APIResponse[NoteResponse],
    summary="Create a note",
    dependencies=[Depends(require_permission("crm.note.create"))],
)
async def create_note(
    request_data: NoteCreateRequest,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[NoteResponse]:
    """Create a new note."""
    service = CRMService(session)

    note = await service.create_note(
        organization_id=organization_id,
        content=request_data.content,
        created_by=actor.actor_id,
        customer_id=request_data.customer_id,
        lead_id=request_data.lead_id,
        opportunity_id=request_data.opportunity_id,
        contact_id=request_data.contact_id,
        title=request_data.title,
        is_private=request_data.is_private,
        pinned=request_data.pinned,
        metadata_=request_data.metadata_,
    )

    return APIResponse(
        data=NoteResponse.model_validate(note),
        message="Note created successfully",
    )


@router.get(
    "/notes",
    response_model=APIResponse[dict],
    summary="List notes",
    dependencies=[Depends(require_permission("crm.note.read"))],
)
async def get_notes(
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    pagination: Annotated[PaginationParams, Depends()],
    customer_id: Optional[UUID] = Query(None, description="Filter by customer"),
    lead_id: Optional[UUID] = Query(None, description="Filter by lead"),
    opportunity_id: Optional[UUID] = Query(None, description="Filter by opportunity"),
    contact_id: Optional[UUID] = Query(None, description="Filter by contact"),
    pinned: Optional[bool] = Query(None, description="Filter by pinned status"),
    session: AsyncSession = Depends(get_db),
) -> APIResponse[dict]:
    """List notes with filters.

    Private notes are only visible to their creator; ``actor`` is passed
    through so that filtering happens in the database query itself.
    """
    service = CRMService(session)

    notes, total = await service.get_notes(
        organization_id=organization_id,
        actor_id=actor.actor_id,
        limit=pagination.limit,
        offset=pagination.offset,
        customer_id=customer_id,
        lead_id=lead_id,
        opportunity_id=opportunity_id,
        contact_id=contact_id,
        pinned=pinned,
    )

    response_items = [NoteResponse.model_validate(n) for n in notes]

    return APIResponse(
        data={
            "items": response_items,
            "total": total,
            "page": pagination.page,
            "page_size": pagination.page_size,
            "pages": (total + pagination.page_size - 1) // pagination.page_size if total > 0 else 1,
        },
        message="Notes retrieved",
    )


@router.get(
    "/notes/{note_id}",
    response_model=APIResponse[NoteResponse],
    summary="Get note details",
    dependencies=[Depends(require_permission("crm.note.read"))],
)
async def get_note(
    note_id: UUID,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[NoteResponse]:
    """Get a single note by ID. Raises if the note is private and the
    caller isn't its creator (see CRMService.get_note)."""
    service = CRMService(session)

    note = await service.get_note(organization_id, note_id, actor.actor_id)

    return APIResponse(
        data=NoteResponse.model_validate(note),
        message="Note retrieved",
    )


@router.patch(
    "/notes/{note_id}",
    response_model=APIResponse[NoteResponse],
    summary="Update a note",
    dependencies=[Depends(require_permission("crm.note.update"))],
)
async def update_note(
    note_id: UUID,
    request_data: NoteUpdateRequest,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[NoteResponse]:
    """Update a note."""
    service = CRMService(session)

    note = await service.update_note(
        organization_id=organization_id,
        note_id=note_id,
        actor_id=actor.actor_id,
        **request_data.model_dump(exclude_unset=True),
    )

    return APIResponse(
        data=NoteResponse.model_validate(note),
        message="Note updated successfully",
    )


@router.delete(
    "/notes/{note_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_model=None,
    summary="Delete a note",
    dependencies=[Depends(require_permission("crm.note.delete"))],
)
async def delete_note(
    note_id: UUID,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> None:
    """Delete a note."""
    service = CRMService(session)
    await service.delete_note(note_id, organization_id, actor.actor_id)


# ===== Customer Group Endpoints =====

@router.post(
    "/groups",
    status_code=status.HTTP_201_CREATED,
    response_model=APIResponse[CustomerGroupResponse],
    summary="Create a customer group",
    dependencies=[Depends(require_permission("crm.group.create"))],
)
async def create_group(
    request_data: CustomerGroupCreateRequest,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[CustomerGroupResponse]:
    """Create a new customer group."""
    service = CRMService(session)

    group = await service.create_group(
        organization_id=organization_id,
        actor_id=actor.actor_id,
        name=request_data.name,
        description=request_data.description,
        is_active=request_data.is_active,
        metadata_=request_data.metadata_,
    )

    return APIResponse(
        data=CustomerGroupResponse.model_validate(group),
        message="Customer group created successfully",
    )


@router.get(
    "/groups",
    response_model=APIResponse[dict],
    summary="List customer groups",
    dependencies=[Depends(require_permission("crm.group.read"))],
)
async def get_groups(
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    pagination: Annotated[PaginationParams, Depends()],
    include_inactive: bool = Query(False, description="Include inactive groups"),
    session: AsyncSession = Depends(get_db),
) -> APIResponse[dict]:
    """List customer groups."""
    service = CRMService(session)

    groups, total = await service.get_groups(
        organization_id=organization_id,
        limit=pagination.limit,
        offset=pagination.offset,
        include_inactive=include_inactive,
    )

    response_items = [CustomerGroupResponse.model_validate(g) for g in groups]

    return APIResponse(
        data={
            "items": response_items,
            "total": total,
            "page": pagination.page,
            "page_size": pagination.page_size,
            "pages": (total + pagination.page_size - 1) // pagination.page_size if total > 0 else 1,
        },
        message="Customer groups retrieved",
    )


@router.get(
    "/groups/{group_id}",
    response_model=APIResponse[CustomerGroupResponse],
    summary="Get customer group details",
    dependencies=[Depends(require_permission("crm.group.read"))],
)
async def get_group(
    group_id: UUID,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[CustomerGroupResponse]:
    """Get a single customer group by ID."""
    service = CRMService(session)

    group = await service.get_group(group_id, organization_id)

    return APIResponse(
        data=CustomerGroupResponse.model_validate(group),
        message="Customer group retrieved",
    )


@router.patch(
    "/groups/{group_id}",
    response_model=APIResponse[CustomerGroupResponse],
    summary="Update a customer group",
    dependencies=[Depends(require_permission("crm.group.update"))],
)
async def update_group(
    group_id: UUID,
    request_data: CustomerGroupUpdateRequest,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[CustomerGroupResponse]:
    """Update a customer group."""
    service = CRMService(session)

    group = await service.update_group(
        organization_id=organization_id,
        group_id=group_id,
        **request_data.model_dump(exclude_unset=True),
    )

    return APIResponse(
        data=CustomerGroupResponse.model_validate(group),
        message="Customer group updated successfully",
    )


@router.delete(
    "/groups/{group_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_model=None,
    summary="Delete a customer group",
    dependencies=[Depends(require_permission("crm.group.delete"))],
)
async def delete_group(
    group_id: UUID,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> None:
    """Delete a customer group."""
    service = CRMService(session)
    await service.delete_group(group_id, organization_id)


@router.post(
    "/groups/{group_id}/customers",
    status_code=status.HTTP_200_OK,
    response_model=APIResponse[dict],
    summary="Add customers to group",
    dependencies=[Depends(require_permission("crm.group.update"))],
)
async def add_customers_to_group(
    group_id: UUID,
    request_data: CustomerGroupAddRequest,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[dict]:
    """Add customers to a group."""
    service = CRMService(session)

    count = await service.add_customers_to_group(
        organization_id=organization_id,
        group_id=group_id,
        customer_ids=request_data.customer_ids,
    )

    return APIResponse(
        data={"added_count": count},
        message=f"{count} customers added to group",
    )


@router.delete(
    "/groups/{group_id}/customers",
    status_code=status.HTTP_200_OK,
    response_model=APIResponse[dict],
    summary="Remove customers from group",
    dependencies=[Depends(require_permission("crm.group.update"))],
)
async def remove_customers_from_group(
    group_id: UUID,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    customer_ids: list[UUID] = Query(..., description="Customer IDs to remove"),
    session: AsyncSession = Depends(get_db),
) -> APIResponse[dict]:
    """Remove customers from a group."""
    service = CRMService(session)

    count = await service.remove_customers_from_group(
        organization_id=organization_id,
        group_id=group_id,
        customer_ids=customer_ids,
    )

    return APIResponse(
        data={"removed_count": count},
        message=f"{count} customers removed from group",
    )


# ===== Customer Segment Endpoints =====

@router.post(
    "/segments",
    status_code=status.HTTP_201_CREATED,
    response_model=APIResponse[CustomerSegmentResponse],
    summary="Create a customer segment",
    dependencies=[Depends(require_permission("crm.segment.create"))],
)
async def create_segment(
    request_data: CustomerSegmentCreateRequest,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[CustomerSegmentResponse]:
    """Create a new customer segment."""
    service = CRMService(session)

    segment = await service.create_segment(
        organization_id=organization_id,
        actor_id=actor.actor_id,
        name=request_data.name,
        description=request_data.description,
        criteria=request_data.criteria,
        is_active=request_data.is_active,
        metadata_=request_data.metadata_,
    )

    return APIResponse(
        data=CustomerSegmentResponse.model_validate(segment),
        message="Customer segment created successfully",
    )


@router.get(
    "/segments",
    response_model=APIResponse[dict],
    summary="List customer segments",
    dependencies=[Depends(require_permission("crm.segment.read"))],
)
async def get_segments(
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    pagination: Annotated[PaginationParams, Depends()],
    include_inactive: bool = Query(False, description="Include inactive segments"),
    session: AsyncSession = Depends(get_db),
) -> APIResponse[dict]:
    """List customer segments."""
    service = CRMService(session)

    segments, total = await service.get_segments(
        organization_id=organization_id,
        limit=pagination.limit,
        offset=pagination.offset,
        include_inactive=include_inactive,
    )

    response_items = [CustomerSegmentResponse.model_validate(s) for s in segments]

    return APIResponse(
        data={
            "items": response_items,
            "total": total,
            "page": pagination.page,
            "page_size": pagination.page_size,
            "pages": (total + pagination.page_size - 1) // pagination.page_size if total > 0 else 1,
        },
        message="Customer segments retrieved",
    )


@router.get(
    "/segments/{segment_id}",
    response_model=APIResponse[CustomerSegmentResponse],
    summary="Get customer segment details",
    dependencies=[Depends(require_permission("crm.segment.read"))],
)
async def get_segment(
    segment_id: UUID,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[CustomerSegmentResponse]:
    """Get a single customer segment by ID."""
    service = CRMService(session)

    segment = await service.get_segment(segment_id, organization_id)

    return APIResponse(
        data=CustomerSegmentResponse.model_validate(segment),
        message="Customer segment retrieved",
    )


@router.patch(
    "/segments/{segment_id}",
    response_model=APIResponse[CustomerSegmentResponse],
    summary="Update a customer segment",
    dependencies=[Depends(require_permission("crm.segment.update"))],
)
async def update_segment(
    segment_id: UUID,
    request_data: CustomerSegmentUpdateRequest,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[CustomerSegmentResponse]:
    """Update a customer segment."""
    service = CRMService(session)

    segment = await service.update_segment(
        organization_id=organization_id,
        segment_id=segment_id,
        **request_data.model_dump(exclude_unset=True),
    )

    return APIResponse(
        data=CustomerSegmentResponse.model_validate(segment),
        message="Customer segment updated successfully",
    )


@router.delete(
    "/segments/{segment_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_model=None,
    summary="Delete a customer segment",
    dependencies=[Depends(require_permission("crm.segment.delete"))],
)
async def delete_segment(
    segment_id: UUID,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> None:
    """Delete a customer segment."""
    service = CRMService(session)
    await service.delete_segment(segment_id, organization_id)


# ===== Pipeline Summary =====

@router.get(
    "/pipeline/summary",
    response_model=APIResponse[list[dict]],
    summary="Get pipeline summary",
    dependencies=[Depends(require_permission("crm.pipeline.read"))],
)
async def get_pipeline_summary(
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[list[dict]]:
    """Get pipeline summary by stage."""
    service = CRMService(session)

    summary = await service.get_pipeline_summary(
        organization_id=organization_id,
    )

    return APIResponse(
        data=summary,
        message="Pipeline summary retrieved",
    )
