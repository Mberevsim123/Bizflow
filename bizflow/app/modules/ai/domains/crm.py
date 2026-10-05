"""CRM specialist tools for BizFlow AI."""
from __future__ import annotations

from decimal import Decimal  # noqa: TC003 - Pydantic resolves this at runtime.
from typing import TYPE_CHECKING, Any
from uuid import UUID  # noqa: TC003 - Pydantic resolves this at runtime.

from pydantic import BaseModel, ConfigDict, EmailStr, Field, model_validator
from pydantic import ValidationError as PydanticValidationError

from app.common.enums import CustomerStatus, CustomerType, OpportunityStage
from app.core.exceptions import ValidationError
from app.modules.ai.enums import ToolCategory, ToolRiskLevel
from app.modules.ai.tools.base import BaseBizFlowTool, ToolContext
from app.modules.ai.tools.registry import tool_registry
from app.modules.crm.service import CRMService

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession


DEFAULT_LIMIT = 10
MAX_LIMIT = 50


class CustomerSearchInput(BaseModel):
    """Schema for CRM customer search."""

    query: str | None = Field(None, min_length=1, max_length=255)
    status: CustomerStatus | None = None
    customer_type: CustomerType | None = None
    industry: str | None = Field(None, min_length=1, max_length=100)
    limit: int = Field(DEFAULT_LIMIT, ge=1, le=MAX_LIMIT)
    offset: int = Field(0, ge=0)

    model_config = ConfigDict(extra="forbid")


class CustomerDetailInput(BaseModel):
    """Schema for tenant customer detail inspection."""

    customer_id: UUID

    model_config = ConfigDict(extra="forbid")


class SupplierSearchInput(BaseModel):
    """Schema for supplier search."""

    query: str | None = Field(None, min_length=1, max_length=255)
    status: CustomerStatus | None = None
    industry: str | None = Field(None, min_length=1, max_length=100)
    limit: int = Field(DEFAULT_LIMIT, ge=1, le=MAX_LIMIT)
    offset: int = Field(0, ge=0)

    model_config = ConfigDict(extra="forbid")


class OpportunityListInput(BaseModel):
    """Schema for opportunity inspection."""

    stage: OpportunityStage | None = None
    customer_id: UUID | None = None
    assigned_to: UUID | None = None
    min_value: Decimal | None = Field(None, ge=0)
    max_value: Decimal | None = Field(None, ge=0)
    min_probability: int | None = Field(None, ge=0, le=100)
    max_probability: int | None = Field(None, ge=0, le=100)
    limit: int = Field(DEFAULT_LIMIT, ge=1, le=MAX_LIMIT)
    offset: int = Field(0, ge=0)

    model_config = ConfigDict(extra="forbid")


class CustomerCreatePlanInput(BaseModel):
    """Schema for preparing a customer creation request."""

    display_name: str | None = Field(None, min_length=1, max_length=255)
    name: str | None = Field(None, min_length=1, max_length=255)
    customer_type: CustomerType = CustomerType.BUSINESS
    email: EmailStr | None = None
    phone: str | None = Field(None, max_length=50)
    company_name: str | None = Field(None, max_length=255)
    industry: str | None = Field(None, max_length=100)
    website: str | None = Field(None, max_length=255)
    notes: str | None = Field(None, max_length=1000)

    model_config = ConfigDict(extra="forbid")

    @model_validator(mode="after")
    def validate_name(self) -> CustomerCreatePlanInput:
        if not self.display_name and not self.name:
            raise ValueError("display_name or name is required")
        return self


def _validate(schema: type[BaseModel], arguments: dict[str, Any]) -> BaseModel:
    try:
        return schema.model_validate(arguments)
    except PydanticValidationError as exc:
        raise ValidationError(f"Invalid CRM tool arguments: {exc}") from exc


def _model_schema(schema: type[BaseModel]) -> dict[str, Any]:
    return schema.model_json_schema()


def _decimal(value: Any) -> float | None:
    if value is None:
        return None
    return float(value)


def _uuid(value: Any) -> str | None:
    return str(value) if value else None


def _enum_value(value: Any) -> Any:
    return getattr(value, "value", value)


def _iso(value: Any) -> str | None:
    return value.isoformat() if value else None


def _customer_summary(customer: Any) -> dict[str, Any]:
    return {
        "id": str(customer.id),
        "organization_id": _uuid(getattr(customer, "organization_id", None)),
        "display_name": getattr(customer, "display_name", None),
        "customer_type": _enum_value(getattr(customer, "customer_type", None)),
        "company_name": getattr(customer, "company_name", None),
        "email": getattr(customer, "email", None),
        "phone": getattr(customer, "phone", None),
        "industry": getattr(customer, "industry", None),
        "status": _enum_value(getattr(customer, "status", None)),
        "credit_limit": _decimal(getattr(customer, "credit_limit", None)),
        "credit_balance": _decimal(getattr(customer, "credit_balance", None)),
        "created_at": _iso(getattr(customer, "created_at", None)),
    }


def _supplier_summary(supplier: Any) -> dict[str, Any]:
    return {
        "id": str(supplier.id),
        "organization_id": str(supplier.organization_id),
        "display_name": getattr(supplier, "display_name", None),
        "company_name": getattr(supplier, "company_name", None),
        "email": getattr(supplier, "email", None),
        "phone": getattr(supplier, "phone", None),
        "industry": getattr(supplier, "industry", None),
        "status": _enum_value(getattr(supplier, "status", None)),
        "lead_time_days": getattr(supplier, "lead_time_days", None),
        "created_at": _iso(getattr(supplier, "created_at", None)),
    }


def _contact_summary(contact: Any) -> dict[str, Any]:
    return {
        "id": str(contact.id),
        "customer_id": _uuid(getattr(contact, "customer_id", None)),
        "supplier_id": _uuid(getattr(contact, "supplier_id", None)),
        "first_name": getattr(contact, "first_name", None),
        "last_name": getattr(contact, "last_name", None),
        "email": getattr(contact, "email", None),
        "phone": getattr(contact, "phone", None),
        "job_title": getattr(contact, "job_title", None),
        "is_primary": getattr(contact, "is_primary", None),
        "is_active": getattr(contact, "is_active", None),
    }


def _communication_summary(communication: Any) -> dict[str, Any]:
    return {
        "id": str(communication.id),
        "communication_type": _enum_value(
            getattr(communication, "communication_type", None)
        ),
        "direction": _enum_value(getattr(communication, "direction", None)),
        "subject": getattr(communication, "subject", None),
        "scheduled_at": _iso(getattr(communication, "scheduled_at", None)),
        "occurred_at": _iso(getattr(communication, "occurred_at", None)),
    }


def _opportunity_summary(opportunity: Any) -> dict[str, Any]:
    return {
        "id": str(opportunity.id),
        "organization_id": str(opportunity.organization_id),
        "customer_id": _uuid(getattr(opportunity, "customer_id", None)),
        "assigned_to": _uuid(getattr(opportunity, "assigned_to", None)),
        "name": getattr(opportunity, "name", None),
        "stage": _enum_value(getattr(opportunity, "stage", None)),
        "value": _decimal(getattr(opportunity, "value", None)),
        "probability": getattr(opportunity, "probability", None),
        "expected_close_date": _iso(getattr(opportunity, "expected_close_date", None)),
        "actual_close_date": _iso(getattr(opportunity, "actual_close_date", None)),
        "loss_reason": getattr(opportunity, "loss_reason", None),
    }


def _pipeline_analysis(summary: list[dict[str, Any]]) -> dict[str, Any]:
    total_value = sum(float(row.get("value") or 0) for row in summary)
    total_weighted = sum(
        float(row.get("value") or 0) * (int(row.get("probability") or 0) / 100)
        for row in summary
    )
    return {
        "stage_count": len(summary),
        "pipeline_value": round(total_value, 2),
        "weighted_pipeline_value": round(total_weighted, 2),
        "by_stage": summary,
        "grounding": {
            "source": "CRMService.get_pipeline_summary",
            "limitations": [
                "Pipeline values are aggregates returned by CRM repositories.",
                "No close likelihood is inferred beyond stored opportunity probabilities.",
            ],
        },
    }


class SearchCustomersTool(BaseBizFlowTool):
    """Search tenant customer records."""

    name = "search_customers"
    description = "Searches tenant CRM customers by name, email, phone, company, or filters."
    category = ToolCategory.READ
    risk_level = ToolRiskLevel.LOW
    requires_confirmation = False
    required_permission = "crm.customer.read"

    def get_parameters_schema(self) -> dict[str, Any]:
        return _model_schema(CustomerSearchInput)

    async def execute(
        self,
        db: AsyncSession,
        ctx: ToolContext,
        arguments: dict[str, Any],
    ) -> dict[str, Any]:
        params = _validate(CustomerSearchInput, arguments)
        customers, total = await CRMService(db).get_customers(
            organization_id=ctx.organization_id,
            search=params.query,
            status=params.status,
            customer_type=params.customer_type.value if params.customer_type else None,
            industry=params.industry,
            limit=params.limit,
            offset=params.offset,
        )
        return {
            "query": params.query,
            "total": total,
            "count": len(customers),
            "limit": params.limit,
            "offset": params.offset,
            "customers": [_customer_summary(customer) for customer in customers],
            "grounding": {"source": "CRMService.get_customers"},
        }


class GetCustomerRelationshipSummaryTool(BaseBizFlowTool):
    """Inspect a customer plus related CRM activity."""

    name = "get_customer_relationship_summary"
    description = "Retrieves one customer with contacts, communications, and opportunities."
    category = ToolCategory.READ
    risk_level = ToolRiskLevel.LOW
    requires_confirmation = False
    required_permission = "crm.customer.read"

    def get_parameters_schema(self) -> dict[str, Any]:
        return _model_schema(CustomerDetailInput)

    async def execute(
        self,
        db: AsyncSession,
        ctx: ToolContext,
        arguments: dict[str, Any],
    ) -> dict[str, Any]:
        params = _validate(CustomerDetailInput, arguments)
        customer, contacts, communications, opportunities = (
            await CRMService(db).get_customer_detail(
                customer_id=params.customer_id,
                organization_id=ctx.organization_id,
            )
        )
        return {
            "customer": _customer_summary(customer),
            "contacts": [_contact_summary(contact) for contact in contacts],
            "communications": [
                _communication_summary(communication)
                for communication in communications
            ],
            "opportunities": [
                _opportunity_summary(opportunity) for opportunity in opportunities
            ],
            "grounding": {
                "source": "CRMService.get_customer_detail",
                "limitations": ["Communications are limited by the CRM detail service page size."],
            },
        }


class SearchSuppliersTool(BaseBizFlowTool):
    """Search tenant supplier records."""

    name = "search_suppliers"
    description = "Searches tenant CRM suppliers by name, email, phone, company, or filters."
    category = ToolCategory.READ
    risk_level = ToolRiskLevel.LOW
    requires_confirmation = False
    required_permission = "crm.supplier.read"

    def get_parameters_schema(self) -> dict[str, Any]:
        return _model_schema(SupplierSearchInput)

    async def execute(
        self,
        db: AsyncSession,
        ctx: ToolContext,
        arguments: dict[str, Any],
    ) -> dict[str, Any]:
        params = _validate(SupplierSearchInput, arguments)
        suppliers, total = await CRMService(db).get_suppliers(
            organization_id=ctx.organization_id,
            search=params.query,
            status=params.status,
            industry=params.industry,
            limit=params.limit,
            offset=params.offset,
        )
        return {
            "query": params.query,
            "total": total,
            "count": len(suppliers),
            "limit": params.limit,
            "offset": params.offset,
            "suppliers": [_supplier_summary(supplier) for supplier in suppliers],
            "grounding": {"source": "CRMService.get_suppliers"},
        }


class ListOpportunitiesTool(BaseBizFlowTool):
    """List tenant opportunities for pipeline inspection."""

    name = "list_crm_opportunities"
    description = "Lists tenant CRM opportunities with stage, customer, owner, value, and probability filters."
    category = ToolCategory.READ
    risk_level = ToolRiskLevel.LOW
    requires_confirmation = False
    required_permission = "crm.opportunity.read"

    def get_parameters_schema(self) -> dict[str, Any]:
        return _model_schema(OpportunityListInput)

    async def execute(
        self,
        db: AsyncSession,
        ctx: ToolContext,
        arguments: dict[str, Any],
    ) -> dict[str, Any]:
        params = _validate(OpportunityListInput, arguments)
        opportunities, total = await CRMService(db).get_opportunities(
            organization_id=ctx.organization_id,
            stage=params.stage,
            customer_id=params.customer_id,
            assigned_to=params.assigned_to,
            min_value=params.min_value,
            max_value=params.max_value,
            min_probability=params.min_probability,
            max_probability=params.max_probability,
            limit=params.limit,
            offset=params.offset,
        )
        return {
            "total": total,
            "count": len(opportunities),
            "limit": params.limit,
            "offset": params.offset,
            "opportunities": [
                _opportunity_summary(opportunity) for opportunity in opportunities
            ],
            "grounding": {"source": "CRMService.get_opportunities"},
        }


class AnalyzePipelineTool(BaseBizFlowTool):
    """Analyze the stored opportunity pipeline summary."""

    name = "analyze_crm_pipeline"
    description = "Returns grounded pipeline totals by stored opportunity stage."
    category = ToolCategory.READ
    risk_level = ToolRiskLevel.LOW
    requires_confirmation = False
    required_permission = "crm.opportunity.read"

    def get_parameters_schema(self) -> dict[str, Any]:
        return {"type": "object", "properties": {}, "additionalProperties": False}

    async def execute(
        self,
        db: AsyncSession,
        ctx: ToolContext,
        arguments: dict[str, Any],
    ) -> dict[str, Any]:
        _ = arguments
        summary = await CRMService(db).get_pipeline_summary(
            organization_id=ctx.organization_id
        )
        return {"analysis": _pipeline_analysis(summary)}


class PrepareCustomerCreateTool(BaseBizFlowTool):
    """Prepare customer creation without mutating CRM records."""

    name = "prepare_customer_create"
    description = "Validates and prepares a CRM customer creation payload without saving it."
    category = ToolCategory.CRM
    risk_level = ToolRiskLevel.MEDIUM
    requires_confirmation = True
    required_permission = "crm.customer.create"

    def get_parameters_schema(self) -> dict[str, Any]:
        return _model_schema(CustomerCreatePlanInput)

    async def execute(
        self,
        db: AsyncSession,
        ctx: ToolContext,
        arguments: dict[str, Any],
    ) -> dict[str, Any]:
        del db
        params = _validate(CustomerCreatePlanInput, arguments)
        payload = params.model_dump(mode="json", exclude_none=True)
        if "display_name" not in payload and "name" in payload:
            payload["display_name"] = payload.pop("name")
        else:
            payload.pop("name", None)
        return {
            "prepared": True,
            "requires_confirmation": True,
            "operation": "crm.customer.create",
            "organization_id": str(ctx.organization_id),
            "payload": payload,
            "grounding": {
                "source": "CustomerCreatePlanInput validation",
                "limitations": [
                    "No customer record has been created.",
                ],
            },
        }


tool_registry.register(SearchCustomersTool())
tool_registry.register(GetCustomerRelationshipSummaryTool())
tool_registry.register(SearchSuppliersTool())
tool_registry.register(ListOpportunitiesTool())
tool_registry.register(AnalyzePipelineTool())
tool_registry.register(PrepareCustomerCreateTool())
