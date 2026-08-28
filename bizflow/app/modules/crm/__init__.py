"""CRM module — customers, suppliers, contacts, leads, and opportunities.

This module provides comprehensive customer relationship management including:
- Customer and supplier management
- Contact person management
- Lead tracking and qualification
- Opportunity management with pipeline stages
- Communication history tracking
- Customer segmentation and grouping
- Activity and task management
"""

from app.modules.crm.models import (
    Customer,
    Supplier,
    Contact,
    Lead,
    Opportunity,
    Communication,
    CustomerGroup,
    Activity,
    Note,
    CustomerSegment,
)
from app.modules.crm.routes import router
from app.modules.crm.service import CRMService
from app.modules.crm.repository import (
    CustomerRepository,
    SupplierRepository,
    ContactRepository,
    LeadRepository,
    OpportunityRepository,
    CommunicationRepository,
    CustomerGroupRepository,
    ActivityRepository,
    NoteRepository,
    CustomerSegmentRepository,
)
from app.modules.crm.schemas import (
    CustomerCreateRequest,
    CustomerUpdateRequest,
    CustomerResponse,
    CustomerDetailResponse,
    SupplierCreateRequest,
    SupplierUpdateRequest,
    SupplierResponse,
    ContactCreateRequest,
    ContactUpdateRequest,
    ContactResponse,
    LeadCreateRequest,
    LeadUpdateRequest,
    LeadResponse,
    OpportunityCreateRequest,
    OpportunityUpdateRequest,
    OpportunityResponse,
    CommunicationCreateRequest,
    CommunicationResponse,
    ActivityCreateRequest,
    ActivityResponse,
    NoteCreateRequest,
    NoteResponse,
    CustomerGroupCreateRequest,
    CustomerGroupResponse,
    CustomerSegmentCreateRequest,
    CustomerSegmentResponse,
)

__all__ = [
    # Models
    "Customer",
    "Supplier",
    "Contact",
    "Lead",
    "Opportunity",
    "Communication",
    "CustomerGroup",
    "Activity",
    "Note",
    "CustomerSegment",
    # Routes
    "router",
    # Services
    "CRMService",
    # Repositories
    "CustomerRepository",
    "SupplierRepository",
    "ContactRepository",
    "LeadRepository",
    "OpportunityRepository",
    "CommunicationRepository",
    "CustomerGroupRepository",
    "ActivityRepository",
    "NoteRepository",
    "CustomerSegmentRepository",
    # Schemas
    "CustomerCreateRequest",
    "CustomerUpdateRequest",
    "CustomerResponse",
    "CustomerDetailResponse",
    "SupplierCreateRequest",
    "SupplierUpdateRequest",
    "SupplierResponse",
    "ContactCreateRequest",
    "ContactUpdateRequest",
    "ContactResponse",
    "LeadCreateRequest",
    "LeadUpdateRequest",
    "LeadResponse",
    "OpportunityCreateRequest",
    "OpportunityUpdateRequest",
    "OpportunityResponse",
    "CommunicationCreateRequest",
    "CommunicationResponse",
    "ActivityCreateRequest",
    "ActivityResponse",
    "NoteCreateRequest",
    "NoteResponse",
    "CustomerGroupCreateRequest",
    "CustomerGroupResponse",
    "CustomerSegmentCreateRequest",
    "CustomerSegmentResponse",
]