"""Sales module — orders, quotations, invoices, and sales workflows.

This module provides comprehensive sales management including:
- Sales quotations and order conversion
- Sales order processing with fulfillment
- Invoice generation and management
- Discount and tax calculations
- Order status tracking
- Multi-currency support
"""

from app.modules.sales.models import (
    SalesOrder,
    SalesOrderItem,
    SalesQuotation,
    SalesQuotationItem,
    Invoice,
    InvoiceItem,
    OrderFulfillment,
    FulfillmentItem,
    SalesOrderStatus,
    FulfillmentStatus,
)
from app.modules.sales.routes import router
from app.modules.sales.service import SalesService
from app.modules.sales.repository import (
    SalesOrderRepository,
    SalesQuotationRepository,
    InvoiceRepository,
    OrderFulfillmentRepository,
)
from app.modules.sales.schemas import (
    SalesOrderCreateRequest,
    SalesOrderUpdateRequest,
    SalesOrderResponse,
    SalesOrderDetailResponse,
    SalesQuotationCreateRequest,
    SalesQuotationUpdateRequest,
    SalesQuotationResponse,
    SalesQuotationConvertRequest,
    InvoiceCreateRequest,
    InvoiceUpdateRequest,
    InvoiceResponse,
    InvoiceDetailResponse,
    OrderFulfillmentCreateRequest,
    OrderFulfillmentResponse,
    SalesOrderStatusUpdateRequest,
)

__all__ = [
    # Models
    "SalesOrder",
    "SalesOrderItem",
    "SalesQuotation",
    "SalesQuotationItem",
    "Invoice",
    "InvoiceItem",
    "OrderFulfillment",
    "FulfillmentItem",
    "SalesOrderStatus",
    "FulfillmentStatus",
    # Routes
    "router",
    # Services
    "SalesService",
    # Repositories
    "SalesOrderRepository",
    "SalesQuotationRepository",
    "InvoiceRepository",
    "OrderFulfillmentRepository",
    # Schemas
    "SalesOrderCreateRequest",
    "SalesOrderUpdateRequest",
    "SalesOrderResponse",
    "SalesOrderDetailResponse",
    "SalesQuotationCreateRequest",
    "SalesQuotationUpdateRequest",
    "SalesQuotationResponse",
    "SalesQuotationConvertRequest",
    "InvoiceCreateRequest",
    "InvoiceUpdateRequest",
    "InvoiceResponse",
    "InvoiceDetailResponse",
    "OrderFulfillmentCreateRequest",
    "OrderFulfillmentResponse",
    "SalesOrderStatusUpdateRequest",
]