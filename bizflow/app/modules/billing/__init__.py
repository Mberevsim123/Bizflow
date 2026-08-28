"""Billing module — SaaS subscriptions, plans, usage limits, and invoicing.

This module provides comprehensive billing management including:
- Subscription plans and tiers
- Subscription lifecycle management
- Usage-based billing
- Invoice generation
- Payment processing integration
- Usage limits and quotas
- Subscription analytics
"""

from app.modules.billing.models import (
    SubscriptionPlan,
    Subscription,
    SubscriptionUsage,
    BillingInvoice,
    BillingInvoiceItem,
    Payment,
    PlanFeature,
    SubscriptionStatus,
    BillingPeriod,
    InvoiceStatus,
    PaymentStatus,
    PaymentMethod,
)
from app.modules.billing.routes import router
from app.modules.billing.service import BillingService
from app.modules.billing.repository import (
    SubscriptionPlanRepository,
    SubscriptionRepository,
    SubscriptionUsageRepository,
    BillingInvoiceRepository,
    PaymentRepository,
)
from app.modules.billing.schemas import (
    SubscriptionPlanCreateRequest,
    SubscriptionPlanUpdateRequest,
    SubscriptionPlanResponse,
    SubscriptionPlanDetailResponse,
    PlanFeatureResponse,
    SubscriptionCreateRequest,
    SubscriptionUpdateRequest,
    SubscriptionResponse,
    SubscriptionDetailResponse,
    SubscriptionUsageResponse,
    SubscriptionUsageReportRequest,
    BillingInvoiceCreateRequest,
    BillingInvoiceResponse,
    BillingInvoiceDetailResponse,
    PaymentRequest,
    PaymentResponse,
    SubscriptionSummaryResponse,
    UsageLimitResponse,
)

__all__ = [
    # Models
    "SubscriptionPlan",
    "Subscription",
    "SubscriptionUsage",
    "BillingInvoice",
    "BillingInvoiceItem",
    "Payment",
    "PlanFeature",
    "SubscriptionStatus",
    "BillingPeriod",
    "InvoiceStatus",
    "PaymentStatus",
    "PaymentMethod",
    # Routes
    "router",
    # Services
    "BillingService",
    # Repositories
    "SubscriptionPlanRepository",
    "SubscriptionRepository",
    "SubscriptionUsageRepository",
    "BillingInvoiceRepository",
    "PaymentRepository",
    # Schemas
    "SubscriptionPlanCreateRequest",
    "SubscriptionPlanUpdateRequest",
    "SubscriptionPlanResponse",
    "SubscriptionPlanDetailResponse",
    "PlanFeatureResponse",
    "SubscriptionCreateRequest",
    "SubscriptionUpdateRequest",
    "SubscriptionResponse",
    "SubscriptionDetailResponse",
    "SubscriptionUsageResponse",
    "SubscriptionUsageReportRequest",
    "BillingInvoiceCreateRequest",
    "BillingInvoiceResponse",
    "BillingInvoiceDetailResponse",
    "PaymentRequest",
    "PaymentResponse",
    "SubscriptionSummaryResponse",
    "UsageLimitResponse",
]