"""CRM module Pydantic schemas for request/response validation."""
from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any, Literal, Optional
from uuid import UUID

from pydantic import BaseModel, Field, field_validator, model_validator, EmailStr

from app.common.enums import (
    CustomerType,
    CustomerStatus,
    LeadStatus,
    LeadSource,
    OpportunityStage,
    CommunicationType,
    CommunicationDirection,
    ActivityType,
    ActivityStatus,
    PaymentTerms,
)

# Mirrors the DB check constraint ck_activities_priority_valid.
ActivityPriority = Literal["low", "medium", "high", "urgent"]


# ===== Customer Schemas =====

class CustomerCreateRequest(BaseModel):
    """Customer creation request schema."""

    customer_type: CustomerType = Field(CustomerType.BUSINESS, description="Customer type")
    company_name: Optional[str] = Field(None, max_length=255, description="Company name")
    display_name: str = Field(..., min_length=1, max_length=255, description="Display name")
    email: Optional[EmailStr] = Field(None, description="Primary email address")
    phone: Optional[str] = Field(None, max_length=50, description="Primary phone number")
    tax_id: Optional[str] = Field(None, max_length=50, description="Tax ID or VAT number")
    website: Optional[str] = Field(None, max_length=255, description="Website URL")
    industry: Optional[str] = Field(None, max_length=100, description="Industry sector")
    employee_count: Optional[int] = Field(None, ge=0, description="Number of employees")
    annual_revenue: Optional[Decimal] = Field(None, ge=0, description="Annual revenue")
    status: CustomerStatus = Field(CustomerStatus.ACTIVE, description="Customer status")
    payment_terms: Optional[PaymentTerms] = Field(None, description="Payment terms")
    credit_limit: Optional[Decimal] = Field(None, ge=0, description="Credit limit")
    address_line1: Optional[str] = Field(None, max_length=255, description="Street address")
    address_line2: Optional[str] = Field(None, max_length=255, description="Street address line 2")
    city: Optional[str] = Field(None, max_length=100, description="City")
    state: Optional[str] = Field(None, max_length=100, description="State or province")
    country: Optional[str] = Field(None, max_length=2, description="Country code")
    postal_code: Optional[str] = Field(None, max_length=20, description="Postal code")
    billing_address: Optional[dict[str, Any]] = Field(None, description="Billing address")
    shipping_address: Optional[dict[str, Any]] = Field(None, description="Shipping address")
    metadata_: Optional[dict[str, Any]] = Field(None, description="Additional metadata")

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: Optional[str]) -> Optional[str]:
        """Normalize email to lowercase."""
        if value:
            return value.lower().strip()
        return value

    @field_validator("display_name")
    @classmethod
    def validate_display_name(cls, value: str) -> str:
        """Validate display name."""
        return value.strip()


class CustomerUpdateRequest(BaseModel):
    """Customer update request schema."""

    customer_type: Optional[CustomerType] = Field(None, description="Customer type")
    company_name: Optional[str] = Field(None, max_length=255, description="Company name")
    display_name: Optional[str] = Field(None, min_length=1, max_length=255, description="Display name")
    email: Optional[EmailStr] = Field(None, description="Primary email address")
    phone: Optional[str] = Field(None, max_length=50, description="Primary phone number")
    tax_id: Optional[str] = Field(None, max_length=50, description="Tax ID or VAT number")
    website: Optional[str] = Field(None, max_length=255, description="Website URL")
    industry: Optional[str] = Field(None, max_length=100, description="Industry sector")
    employee_count: Optional[int] = Field(None, ge=0, description="Number of employees")
    annual_revenue: Optional[Decimal] = Field(None, ge=0, description="Annual revenue")
    status: Optional[CustomerStatus] = Field(None, description="Customer status")
    payment_terms: Optional[PaymentTerms] = Field(None, description="Payment terms")
    credit_limit: Optional[Decimal] = Field(None, ge=0, description="Credit limit")
    address_line1: Optional[str] = Field(None, max_length=255, description="Street address")
    address_line2: Optional[str] = Field(None, max_length=255, description="Street address line 2")
    city: Optional[str] = Field(None, max_length=100, description="City")
    state: Optional[str] = Field(None, max_length=100, description="State or province")
    country: Optional[str] = Field(None, max_length=2, description="Country code")
    postal_code: Optional[str] = Field(None, max_length=20, description="Postal code")
    billing_address: Optional[dict[str, Any]] = Field(None, description="Billing address")
    shipping_address: Optional[dict[str, Any]] = Field(None, description="Shipping address")
    metadata_: Optional[dict[str, Any]] = Field(None, description="Additional metadata")

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: Optional[str]) -> Optional[str]:
        """Normalize email to lowercase."""
        if value:
            return value.lower().strip()
        return value


class CustomerResponse(BaseModel):
    """Customer response schema."""

    id: UUID
    organization_id: UUID
    customer_type: CustomerType
    company_name: Optional[str]
    display_name: str
    email: Optional[str]
    phone: Optional[str]
    tax_id: Optional[str]
    website: Optional[str]
    industry: Optional[str]
    employee_count: Optional[int]
    annual_revenue: Optional[Decimal]
    status: CustomerStatus
    payment_terms: Optional[PaymentTerms]
    credit_limit: Optional[Decimal]
    credit_balance: Decimal
    address_line1: Optional[str]
    address_line2: Optional[str]
    city: Optional[str]
    state: Optional[str]
    country: Optional[str]
    postal_code: Optional[str]
    billing_address: Optional[dict[str, Any]]
    shipping_address: Optional[dict[str, Any]]
    # NOTE: the ORM attribute is `metadata_` (SQLAlchemy reserves
    # `metadata` on Base), so the field here must match that name or
    # from_attributes silently fails to populate it.
    metadata_: Optional[dict[str, Any]]
    created_at: datetime
    updated_at: datetime
    deleted_at: Optional[datetime]

    model_config = {"from_attributes": True}


class CustomerDetailResponse(CustomerResponse):
    """Detailed customer response with relationships."""

    contacts: list["ContactResponse"] = Field(default_factory=list)
    communications: list["CommunicationResponse"] = Field(default_factory=list)
    opportunities: list["OpportunityResponse"] = Field(default_factory=list)
    activities: list["ActivityResponse"] = Field(default_factory=list)
    notes: list["NoteResponse"] = Field(default_factory=list)
    groups: list["CustomerGroupResponse"] = Field(default_factory=list)
    primary_contact: Optional["ContactResponse"] = None


# ===== Supplier Schemas =====

class SupplierCreateRequest(BaseModel):
    """Supplier creation request schema."""

    company_name: str = Field(..., min_length=1, max_length=255, description="Company name")
    display_name: Optional[str] = Field(None, max_length=255, description="Display name")
    email: Optional[EmailStr] = Field(None, description="Primary email address")
    phone: Optional[str] = Field(None, max_length=50, description="Primary phone number")
    tax_id: Optional[str] = Field(None, max_length=50, description="Tax ID or VAT number")
    website: Optional[str] = Field(None, max_length=255, description="Website URL")
    industry: Optional[str] = Field(None, max_length=100, description="Industry sector")
    status: CustomerStatus = Field(CustomerStatus.ACTIVE, description="Supplier status")
    payment_terms: Optional[PaymentTerms] = Field(None, description="Payment terms")
    lead_time_days: Optional[int] = Field(None, ge=0, description="Typical lead time in days")
    address_line1: Optional[str] = Field(None, max_length=255, description="Street address")
    address_line2: Optional[str] = Field(None, max_length=255, description="Street address line 2")
    city: Optional[str] = Field(None, max_length=100, description="City")
    state: Optional[str] = Field(None, max_length=100, description="State or province")
    country: Optional[str] = Field(None, max_length=2, description="Country code")
    postal_code: Optional[str] = Field(None, max_length=20, description="Postal code")
    metadata_: Optional[dict[str, Any]] = Field(None, description="Additional metadata")

    @field_validator("company_name")
    @classmethod
    def validate_company_name(cls, value: str) -> str:
        """Validate company name."""
        return value.strip()

    @field_validator("display_name")
    @classmethod
    def validate_display_name(cls, value: Optional[str]) -> Optional[str]:
        """Validate display name."""
        if value:
            return value.strip()
        return value

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: Optional[str]) -> Optional[str]:
        """Normalize email to lowercase."""
        if value:
            return value.lower().strip()
        return value


class SupplierUpdateRequest(BaseModel):
    """Supplier update request schema."""

    company_name: Optional[str] = Field(None, min_length=1, max_length=255, description="Company name")
    display_name: Optional[str] = Field(None, max_length=255, description="Display name")
    email: Optional[EmailStr] = Field(None, description="Primary email address")
    phone: Optional[str] = Field(None, max_length=50, description="Primary phone number")
    tax_id: Optional[str] = Field(None, max_length=50, description="Tax ID or VAT number")
    website: Optional[str] = Field(None, max_length=255, description="Website URL")
    industry: Optional[str] = Field(None, max_length=100, description="Industry sector")
    status: Optional[CustomerStatus] = Field(None, description="Supplier status")
    payment_terms: Optional[PaymentTerms] = Field(None, description="Payment terms")
    lead_time_days: Optional[int] = Field(None, ge=0, description="Typical lead time in days")
    address_line1: Optional[str] = Field(None, max_length=255, description="Street address")
    address_line2: Optional[str] = Field(None, max_length=255, description="Street address line 2")
    city: Optional[str] = Field(None, max_length=100, description="City")
    state: Optional[str] = Field(None, max_length=100, description="State or province")
    country: Optional[str] = Field(None, max_length=2, description="Country code")
    postal_code: Optional[str] = Field(None, max_length=20, description="Postal code")
    metadata_: Optional[dict[str, Any]] = Field(None, description="Additional metadata")

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: Optional[str]) -> Optional[str]:
        """Normalize email to lowercase."""
        if value:
            return value.lower().strip()
        return value


class SupplierResponse(BaseModel):
    """Supplier response schema."""

    id: UUID
    organization_id: UUID
    company_name: str
    display_name: str
    email: Optional[str]
    phone: Optional[str]
    tax_id: Optional[str]
    website: Optional[str]
    industry: Optional[str]
    status: CustomerStatus
    payment_terms: Optional[PaymentTerms]
    lead_time_days: Optional[int]
    address_line1: Optional[str]
    address_line2: Optional[str]
    city: Optional[str]
    state: Optional[str]
    country: Optional[str]
    postal_code: Optional[str]
    # See note on CustomerResponse.metadata_ above — same reason here.
    metadata_: Optional[dict[str, Any]]
    created_at: datetime
    updated_at: datetime
    deleted_at: Optional[datetime]

    model_config = {"from_attributes": True}


# ===== Contact Schemas =====

class ContactCreateRequest(BaseModel):
    """Contact creation request schema."""

    customer_id: Optional[UUID] = Field(None, description="Associated customer ID")
    supplier_id: Optional[UUID] = Field(None, description="Associated supplier ID")
    first_name: str = Field(..., min_length=1, max_length=100, description="First name")
    last_name: str = Field(..., min_length=1, max_length=100, description="Last name")
    email: Optional[EmailStr] = Field(None, description="Email address")
    phone: Optional[str] = Field(None, max_length=50, description="Phone number")
    mobile: Optional[str] = Field(None, max_length=50, description="Mobile phone number")
    job_title: Optional[str] = Field(None, max_length=100, description="Job title")
    department: Optional[str] = Field(None, max_length=100, description="Department")
    is_primary: bool = Field(False, description="Whether this is the primary contact")
    is_active: bool = Field(True, description="Whether the contact is active")
    preferred_contact_method: Optional[str] = Field(None, max_length=20, description="Preferred contact method")
    notes: Optional[str] = Field(None, max_length=1000, description="Additional notes")
    metadata_: Optional[dict[str, Any]] = Field(None, description="Additional metadata")

    @model_validator(mode="after")
    def validate_parent(self) -> ContactCreateRequest:
        """Mirrors ck_contacts_exactly_one_parent: exactly one of
        customer_id / supplier_id, not zero and not both."""
        if bool(self.customer_id) == bool(self.supplier_id):
            raise ValueError("Exactly one of customer_id or supplier_id must be provided")
        return self


class ContactUpdateRequest(BaseModel):
    """Contact update request schema."""

    first_name: Optional[str] = Field(None, min_length=1, max_length=100, description="First name")
    last_name: Optional[str] = Field(None, min_length=1, max_length=100, description="Last name")
    email: Optional[EmailStr] = Field(None, description="Email address")
    phone: Optional[str] = Field(None, max_length=50, description="Phone number")
    mobile: Optional[str] = Field(None, max_length=50, description="Mobile phone number")
    job_title: Optional[str] = Field(None, max_length=100, description="Job title")
    department: Optional[str] = Field(None, max_length=100, description="Department")
    is_primary: Optional[bool] = Field(None, description="Whether this is the primary contact")
    is_active: Optional[bool] = Field(None, description="Whether the contact is active")
    preferred_contact_method: Optional[str] = Field(None, max_length=20, description="Preferred contact method")
    notes: Optional[str] = Field(None, max_length=1000, description="Additional notes")
    metadata_: Optional[dict[str, Any]] = Field(None, description="Additional metadata")


class ContactResponse(BaseModel):
    """Contact response schema."""

    id: UUID
    organization_id: UUID
    customer_id: Optional[UUID]
    supplier_id: Optional[UUID]
    first_name: str
    last_name: str
    email: Optional[str]
    phone: Optional[str]
    mobile: Optional[str]
    job_title: Optional[str]
    department: Optional[str]
    is_primary: bool
    is_active: bool
    preferred_contact_method: Optional[str]
    notes: Optional[str]
    metadata_: Optional[dict[str, Any]]
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}

    @property
    def full_name(self) -> str:
        """Get the full name."""
        return f"{self.first_name} {self.last_name}"


# ===== Lead Schemas =====

class LeadCreateRequest(BaseModel):
    """Lead creation request schema."""

    assigned_to: Optional[UUID] = Field(None, description="User assigned to this lead")
    company_name: str = Field(..., min_length=1, max_length=255, description="Company name")
    contact_name: str = Field(..., min_length=1, max_length=255, description="Contact person name")
    email: Optional[EmailStr] = Field(None, description="Email address")
    phone: Optional[str] = Field(None, max_length=50, description="Phone number")
    source: LeadSource = Field(LeadSource.OTHER, description="Lead source")
    status: LeadStatus = Field(LeadStatus.NEW, description="Lead status")
    score: int = Field(0, ge=0, le=100, description="Lead score (0-100)")
    industry: Optional[str] = Field(None, max_length=100, description="Industry sector")
    company_size: Optional[str] = Field(None, max_length=50, description="Company size")
    notes: Optional[str] = Field(None, max_length=1000, description="Additional notes")
    metadata_: Optional[dict[str, Any]] = Field(None, description="Additional metadata")

    @field_validator("status")
    @classmethod
    def validate_status_not_converted(cls, value: LeadStatus) -> LeadStatus:
        """A lead can't be created already CONVERTED — that state also
        requires converted_customer_id/converted_at, which convert() sets;
        mirrors ck_leads_conversion_consistency."""
        if value == LeadStatus.CONVERTED:
            raise ValueError("A lead cannot be created with status CONVERTED; use the convert endpoint instead")
        return value


class LeadUpdateRequest(BaseModel):
    """Lead update request schema."""

    assigned_to: Optional[UUID] = Field(None, description="User assigned to this lead")
    company_name: Optional[str] = Field(None, min_length=1, max_length=255, description="Company name")
    contact_name: Optional[str] = Field(None, min_length=1, max_length=255, description="Contact person name")
    email: Optional[EmailStr] = Field(None, description="Email address")
    phone: Optional[str] = Field(None, max_length=50, description="Phone number")
    source: Optional[LeadSource] = Field(None, description="Lead source")
    status: Optional[LeadStatus] = Field(None, description="Lead status")
    score: Optional[int] = Field(None, ge=0, le=100, description="Lead score (0-100)")
    industry: Optional[str] = Field(None, max_length=100, description="Industry sector")
    company_size: Optional[str] = Field(None, max_length=50, description="Company size")
    notes: Optional[str] = Field(None, max_length=1000, description="Additional notes")
    metadata_: Optional[dict[str, Any]] = Field(None, description="Additional metadata")

    @field_validator("status")
    @classmethod
    def validate_status_not_converted(cls, value: Optional[LeadStatus]) -> Optional[LeadStatus]:
        """Conversion must go through Lead.convert(); see LeadCreateRequest."""
        if value == LeadStatus.CONVERTED:
            raise ValueError("status cannot be set to CONVERTED directly; use the convert endpoint instead")
        return value


class LeadResponse(BaseModel):
    """Lead response schema."""

    id: UUID
    organization_id: UUID
    assigned_to: Optional[UUID]
    company_name: str
    contact_name: str
    email: Optional[str]
    phone: Optional[str]
    source: LeadSource
    status: LeadStatus
    score: int
    industry: Optional[str]
    company_size: Optional[str]
    notes: Optional[str]
    converted_at: Optional[datetime]
    converted_customer_id: Optional[UUID]
    metadata_: Optional[dict[str, Any]]
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class LeadConvertRequest(BaseModel):
    """Request to convert a lead into a customer, mirroring Lead.convert()."""

    customer_id: UUID = Field(..., description="Customer ID this lead is being converted into")


# ===== Opportunity Schemas =====

class OpportunityCreateRequest(BaseModel):
    """Opportunity creation request schema."""

    customer_id: Optional[UUID] = Field(None, description="Associated customer ID")
    assigned_to: Optional[UUID] = Field(None, description="User assigned to this opportunity")
    name: str = Field(..., min_length=1, max_length=255, description="Opportunity name")
    description: Optional[str] = Field(None, max_length=1000, description="Opportunity description")
    stage: OpportunityStage = Field(OpportunityStage.PROSPECTING, description="Pipeline stage")
    value: Optional[Decimal] = Field(None, ge=0, description="Opportunity value")
    probability: int = Field(0, ge=0, le=100, description="Probability of closing (0-100)")
    expected_close_date: Optional[datetime] = Field(None, description="Expected closing date")
    metadata_: Optional[dict[str, Any]] = Field(None, description="Additional metadata")


class OpportunityUpdateRequest(BaseModel):
    """Opportunity update request schema."""

    customer_id: Optional[UUID] = Field(None, description="Associated customer ID")
    assigned_to: Optional[UUID] = Field(None, description="User assigned to this opportunity")
    name: Optional[str] = Field(None, min_length=1, max_length=255, description="Opportunity name")
    description: Optional[str] = Field(None, max_length=1000, description="Opportunity description")
    stage: Optional[OpportunityStage] = Field(None, description="Pipeline stage")
    value: Optional[Decimal] = Field(None, ge=0, description="Opportunity value")
    probability: Optional[int] = Field(None, ge=0, le=100, description="Probability of closing (0-100)")
    expected_close_date: Optional[datetime] = Field(None, description="Expected closing date")
    loss_reason: Optional[str] = Field(None, max_length=255, description="Reason for loss")
    metadata_: Optional[dict[str, Any]] = Field(None, description="Additional metadata")


class OpportunityResponse(BaseModel):
    """Opportunity response schema."""

    id: UUID
    organization_id: UUID
    customer_id: Optional[UUID]
    assigned_to: Optional[UUID]
    name: str
    description: Optional[str]
    stage: OpportunityStage
    value: Optional[Decimal]
    probability: int
    expected_close_date: Optional[datetime]
    actual_close_date: Optional[datetime]
    won_at: Optional[datetime]
    lost_at: Optional[datetime]
    loss_reason: Optional[str]
    metadata_: Optional[dict[str, Any]]
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class OpportunityWinRequest(BaseModel):
    """Opportunity win request schema."""

    actual_close_date: Optional[datetime] = Field(None, description="Actual closing date")


class OpportunityLoseRequest(BaseModel):
    """Opportunity lose request schema."""

    loss_reason: str = Field(..., max_length=255, description="Reason for loss")
    actual_close_date: Optional[datetime] = Field(None, description="Actual closing date")


# ===== Communication Schemas =====

class CommunicationCreateRequest(BaseModel):
    """Communication creation request schema."""

    customer_id: Optional[UUID] = Field(None, description="Associated customer ID")
    supplier_id: Optional[UUID] = Field(None, description="Associated supplier ID")
    lead_id: Optional[UUID] = Field(None, description="Associated lead ID")
    opportunity_id: Optional[UUID] = Field(None, description="Associated opportunity ID")
    contact_id: Optional[UUID] = Field(None, description="Associated contact ID")
    communication_type: CommunicationType = Field(..., description="Type of communication")
    direction: CommunicationDirection = Field(CommunicationDirection.OUTBOUND, description="Communication direction")
    subject: Optional[str] = Field(None, max_length=255, description="Subject line")
    content: Optional[str] = Field(None, max_length=5000, description="Communication content")
    scheduled_at: Optional[datetime] = Field(None, description="Scheduled date/time")
    occurred_at: Optional[datetime] = Field(None, description="Actual occurrence date/time")
    duration: Optional[int] = Field(None, ge=0, description="Duration in minutes")
    metadata_: Optional[dict[str, Any]] = Field(None, description="Additional metadata")

    @model_validator(mode="after")
    def validate_exactly_one_parent(self) -> CommunicationCreateRequest:
        """Mirrors ck_communications_exactly_one_parent: a communication
        is logged against exactly one of customer/supplier/lead/opportunity.
        (contact_id is a separate, optional pointer to who was spoken to.)"""
        parents = [self.customer_id, self.supplier_id, self.lead_id, self.opportunity_id]
        if sum(1 for p in parents if p is not None) != 1:
            raise ValueError(
                "Exactly one of customer_id, supplier_id, lead_id, or opportunity_id must be provided"
            )
        return self


class CommunicationUpdateRequest(BaseModel):
    """Communication update request schema.

    Parent resource links are intentionally immutable through this endpoint.
    Re-parenting a CRM communication is an audit-sensitive action and should
    use a dedicated workflow if the business decides to support it.
    """

    communication_type: Optional[CommunicationType] = Field(None, description="Type of communication")
    direction: Optional[CommunicationDirection] = Field(None, description="Communication direction")
    subject: Optional[str] = Field(None, max_length=255, description="Subject line")
    content: Optional[str] = Field(None, max_length=5000, description="Communication content")
    scheduled_at: Optional[datetime] = Field(None, description="Scheduled date/time")
    occurred_at: Optional[datetime] = Field(None, description="Actual occurrence date/time")
    duration: Optional[int] = Field(None, ge=0, description="Duration in minutes")
    metadata_: Optional[dict[str, Any]] = Field(None, description="Additional metadata")


class CommunicationResponse(BaseModel):
    """Communication response schema."""

    id: UUID
    organization_id: UUID
    customer_id: Optional[UUID]
    supplier_id: Optional[UUID]
    lead_id: Optional[UUID]
    opportunity_id: Optional[UUID]
    contact_id: Optional[UUID]
    created_by: Optional[UUID]
    communication_type: CommunicationType
    direction: CommunicationDirection
    subject: Optional[str]
    content: Optional[str]
    scheduled_at: Optional[datetime]
    occurred_at: Optional[datetime]
    duration: Optional[int]
    metadata_: Optional[dict[str, Any]]
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


# ===== Activity Schemas =====

class ActivityCreateRequest(BaseModel):
    """Activity creation request schema."""

    customer_id: Optional[UUID] = Field(None, description="Associated customer ID")
    lead_id: Optional[UUID] = Field(None, description="Associated lead ID")
    opportunity_id: Optional[UUID] = Field(None, description="Associated opportunity ID")
    assigned_to: Optional[UUID] = Field(None, description="User assigned to this activity")
    activity_type: ActivityType = Field(..., description="Type of activity")
    subject: str = Field(..., min_length=1, max_length=255, description="Activity subject")
    description: Optional[str] = Field(None, max_length=1000, description="Activity description")
    status: ActivityStatus = Field(ActivityStatus.PENDING, description="Activity status")
    priority: ActivityPriority = Field("medium", description="Priority level (low, medium, high, urgent)")
    due_date: Optional[datetime] = Field(None, description="Due date")
    metadata_: Optional[dict[str, Any]] = Field(None, description="Additional metadata")

    @model_validator(mode="after")
    def validate_exactly_one_parent(self) -> ActivityCreateRequest:
        """Mirrors ck_activities_exactly_one_parent: an activity is tied
        to exactly one of customer/lead/opportunity."""
        parents = [self.customer_id, self.lead_id, self.opportunity_id]
        if sum(1 for p in parents if p is not None) != 1:
            raise ValueError("Exactly one of customer_id, lead_id, or opportunity_id must be provided")
        return self


class ActivityUpdateRequest(BaseModel):
    """Activity update request schema."""

    assigned_to: Optional[UUID] = Field(None, description="User assigned to this activity")
    subject: Optional[str] = Field(None, min_length=1, max_length=255, description="Activity subject")
    description: Optional[str] = Field(None, max_length=1000, description="Activity description")
    status: Optional[ActivityStatus] = Field(None, description="Activity status")
    priority: Optional[ActivityPriority] = Field(None, description="Priority level (low, medium, high, urgent)")
    due_date: Optional[datetime] = Field(None, description="Due date")
    metadata_: Optional[dict[str, Any]] = Field(None, description="Additional metadata")


class ActivityResponse(BaseModel):
    """Activity response schema."""

    id: UUID
    organization_id: UUID
    customer_id: Optional[UUID]
    lead_id: Optional[UUID]
    opportunity_id: Optional[UUID]
    assigned_to: Optional[UUID]
    created_by: Optional[UUID]
    activity_type: ActivityType
    subject: str
    description: Optional[str]
    status: ActivityStatus
    priority: str
    due_date: Optional[datetime]
    completed_at: Optional[datetime]
    metadata_: Optional[dict[str, Any]]
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ActivityCompleteRequest(BaseModel):
    """Activity completion request schema."""

    completed_at: Optional[datetime] = Field(None, description="Completion timestamp")


# ===== Note Schemas =====

class NoteCreateRequest(BaseModel):
    """Note creation request schema."""

    customer_id: Optional[UUID] = Field(None, description="Associated customer ID")
    lead_id: Optional[UUID] = Field(None, description="Associated lead ID")
    opportunity_id: Optional[UUID] = Field(None, description="Associated opportunity ID")
    contact_id: Optional[UUID] = Field(None, description="Associated contact ID")
    title: Optional[str] = Field(None, max_length=255, description="Note title")
    content: str = Field(..., min_length=1, max_length=5000, description="Note content")
    is_private: bool = Field(False, description="Whether the note is private")
    pinned: bool = Field(False, description="Whether the note is pinned")
    metadata_: Optional[dict[str, Any]] = Field(None, description="Additional metadata")

    @model_validator(mode="after")
    def validate_exactly_one_parent(self) -> NoteCreateRequest:
        """Mirrors ck_notes_exactly_one_parent: a note is attached to
        exactly one of customer/lead/opportunity/contact."""
        parents = [self.customer_id, self.lead_id, self.opportunity_id, self.contact_id]
        if sum(1 for p in parents if p is not None) != 1:
            raise ValueError(
                "Exactly one of customer_id, lead_id, opportunity_id, or contact_id must be provided"
            )
        return self


class NoteUpdateRequest(BaseModel):
    """Note update request schema."""

    title: Optional[str] = Field(None, max_length=255, description="Note title")
    content: Optional[str] = Field(None, min_length=1, max_length=5000, description="Note content")
    is_private: Optional[bool] = Field(None, description="Whether the note is private")
    pinned: Optional[bool] = Field(None, description="Whether the note is pinned")
    metadata_: Optional[dict[str, Any]] = Field(None, description="Additional metadata")


class NoteResponse(BaseModel):
    """Note response schema."""

    id: UUID
    organization_id: UUID
    customer_id: Optional[UUID]
    lead_id: Optional[UUID]
    opportunity_id: Optional[UUID]
    contact_id: Optional[UUID]
    created_by: Optional[UUID]
    title: Optional[str]
    content: str
    is_private: bool
    pinned: bool
    metadata_: Optional[dict[str, Any]]
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


# ===== Customer Group Schemas =====

class CustomerGroupCreateRequest(BaseModel):
    """Customer group creation request schema."""

    name: str = Field(..., min_length=1, max_length=100, description="Group name")
    description: Optional[str] = Field(None, max_length=500, description="Group description")
    is_active: bool = Field(True, description="Whether the group is active")
    metadata_: Optional[dict[str, Any]] = Field(None, description="Additional metadata")


class CustomerGroupUpdateRequest(BaseModel):
    """Customer group update request schema."""

    name: Optional[str] = Field(None, min_length=1, max_length=100, description="Group name")
    description: Optional[str] = Field(None, max_length=500, description="Group description")
    is_active: Optional[bool] = Field(None, description="Whether the group is active")
    metadata_: Optional[dict[str, Any]] = Field(None, description="Additional metadata")


class CustomerGroupResponse(BaseModel):
    """Customer group response schema."""

    id: UUID
    organization_id: UUID
    name: str
    description: Optional[str]
    is_active: bool
    metadata_: Optional[dict[str, Any]]
    created_at: datetime
    updated_at: datetime
    # Not a model column — computed/annotated by the service layer
    # (e.g. via a query count) when building the response.
    customer_count: Optional[int] = None

    model_config = {"from_attributes": True}


class CustomerGroupAddRequest(BaseModel):
    """Request to add customers to a group."""

    customer_ids: list[UUID] = Field(..., min_length=1, description="Customer IDs to add")


# ===== Customer Segment Schemas =====

class CustomerSegmentCreateRequest(BaseModel):
    """Customer segment creation request schema."""

    name: str = Field(..., min_length=1, max_length=100, description="Segment name")
    description: Optional[str] = Field(None, max_length=500, description="Segment description")
    criteria: dict[str, Any] = Field(..., description="JSON criteria for dynamic segmentation")
    is_active: bool = Field(True, description="Whether the segment is active")
    metadata_: Optional[dict[str, Any]] = Field(None, description="Additional metadata")


class CustomerSegmentUpdateRequest(BaseModel):
    """Customer segment update request schema."""

    name: Optional[str] = Field(None, min_length=1, max_length=100, description="Segment name")
    description: Optional[str] = Field(None, max_length=500, description="Segment description")
    criteria: Optional[dict[str, Any]] = Field(None, description="JSON criteria for dynamic segmentation")
    is_active: Optional[bool] = Field(None, description="Whether the segment is active")
    metadata_: Optional[dict[str, Any]] = Field(None, description="Additional metadata")


class CustomerSegmentResponse(BaseModel):
    """Customer segment response schema."""

    id: UUID
    organization_id: UUID
    name: str
    description: Optional[str]
    criteria: dict[str, Any]
    is_active: bool
    metadata_: Optional[dict[str, Any]]
    created_at: datetime
    updated_at: datetime
    # Not a model column — same as CustomerGroupResponse.customer_count.
    customer_count: Optional[int] = None

    model_config = {"from_attributes": True}


# Forward references for nested schemas
CustomerDetailResponse.model_rebuild()
