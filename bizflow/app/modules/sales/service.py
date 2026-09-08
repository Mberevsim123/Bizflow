"""Sales module business logic layer.

Implements sales domain operations with proper transaction management,
inventory integration, and financial calculations.
"""
from __future__ import annotations

from decimal import Decimal
from typing import Any, Optional, Tuple
from uuid import UUID, uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from app.common.enums import FulfillmentStatus, InvoiceStatus, SalesOrderStatus, SalesQuotationStatus
from app.common.utils import utc_now
from app.core.exceptions import (
    ConflictError,
    InsufficientInventoryError,
    ResourceNotFoundError,
    ValidationError,
)
from app.core.logging import get_logger
from app.modules.catalog.repository import ProductRepository, ProductVariantRepository
from app.modules.crm.repository import CustomerRepository
from app.modules.inventory.repository import StockBalanceRepository
from app.modules.inventory.service import InventoryService
from app.modules.organization.repository import WarehouseRepository
from app.modules.sales.models import (
    FulfillmentItem,
    Invoice,
    InvoiceItem,
    OrderFulfillment,
    SalesOrder,
    SalesOrderItem,
    SalesQuotation,
    SalesQuotationItem,
)
from app.modules.sales.repository import (
    InvoiceRepository,
    OrderFulfillmentRepository,
    SalesOrderRepository,
    SalesQuotationRepository,
)

logger = get_logger(__name__)


class SalesService:
    """Sales service handling domain logic and business invariants."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize sales service."""
        self._session = session
        self._quotation_repo = SalesQuotationRepository(session)
        self._order_repo = SalesOrderRepository(session)
        self._invoice_repo = InvoiceRepository(session)
        self._fulfillment_repo = OrderFulfillmentRepository(session)
        self._customer_repo = CustomerRepository(session)
        self._product_repo = ProductRepository(session)
        self._variant_repo = ProductVariantRepository(session)
        self._warehouse_repo = WarehouseRepository(session)
        self._stock_balance_repo = StockBalanceRepository(session)
        self._inventory_service = InventoryService(session)

    # ===== Number Generation =====

    def _generate_quotation_number(self, organization_id: UUID) -> str:
        """Generate a unique quotation number."""
        return f"QT-{utc_now().strftime('%Y%m%d')}-{uuid4().hex[:8].upper()}"

    def _generate_order_number(self, organization_id: UUID) -> str:
        """Generate a unique order number."""
        return f"SO-{utc_now().strftime('%Y%m%d')}-{uuid4().hex[:8].upper()}"

    def _generate_invoice_number(self, organization_id: UUID) -> str:
        """Generate a unique invoice number."""
        return f"INV-{utc_now().strftime('%Y%m%d')}-{uuid4().hex[:8].upper()}"

    def _generate_fulfillment_number(self, organization_id: UUID) -> str:
        """Generate a unique fulfillment number."""
        return f"FUL-{utc_now().strftime('%Y%m%d')}-{uuid4().hex[:8].upper()}"

    # ===== Quotation Operations =====

    async def create_quotation(
        self,
        organization_id: UUID,
        customer_id: UUID,
        items: list[dict[str, Any]],
        actor_id: Optional[UUID] = None,
        **kwargs: Any,
    ) -> SalesQuotation:
        """Create a new sales quotation."""
        await self._customer_repo.get_by_id_or_raise(customer_id, organization_id)
        self._validate_unique_item_lines(items)
        for item in items:
            await self._validate_catalog_item(
                organization_id=organization_id,
                product_id=item["product_id"],
                variant_id=item.get("variant_id"),
            )

        # Generate quotation number
        quotation_number = self._generate_quotation_number(organization_id)

        # Create quotation
        quotation = await self._quotation_repo.create(
            organization_id=organization_id,
            customer_id=customer_id,
            quotation_number=quotation_number,
            created_by=actor_id,
            **kwargs,
        )

        # Create items
        for item_data in items:
            item = SalesQuotationItem.create(
                quotation_id=quotation.id,
                product_id=item_data["product_id"],
                variant_id=item_data.get("variant_id"),
                quantity=item_data["quantity"],
                unit_price=item_data["unit_price"],
                discount_type=item_data.get("discount_type"),
                discount_value=item_data.get("discount_value"),
                tax_rate=item_data.get("tax_rate"),
                metadata_=item_data.get("metadata_"),
            )
            item.calculate_totals()
            self._session.add(item)

        # Calculate totals
        quotation.calculate_totals()
        await self._session.flush()

        logger.info(
            "sales_quotation_created",
            quotation_id=str(quotation.id),
            customer_id=str(customer_id),
            actor_id=str(actor_id) if actor_id else None,
        )

        return quotation

    async def get_quotation(self, quotation_id: UUID, organization_id: UUID) -> SalesQuotation:
        """Get a quotation by ID within tenant boundaries."""
        return await self._quotation_repo.get_by_id_or_raise(quotation_id, organization_id)

    async def get_quotations(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        **filters: Any,
    ) -> Tuple[list[SalesQuotation], int]:
        """Get quotations with filters."""
        return await self._quotation_repo.get_by_organization(
            organization_id=organization_id,
            limit=limit,
            offset=offset,
            **filters,
        )

    async def convert_quotation_to_order(
        self,
        quotation_id: UUID,
        organization_id: UUID,
        actor_id: Optional[UUID] = None,
        **order_data: Any,
    ) -> Tuple[SalesQuotation, SalesOrder]:
        """Convert a quotation to a sales order."""
        quotation = await self._quotation_repo.get_by_id_or_raise(quotation_id, organization_id)

        if quotation.status in [SalesQuotationStatus.CONVERTED, SalesQuotationStatus.CANCELLED]:
            raise ConflictError(f"Quotation cannot be converted (status: {quotation.status})")

        if quotation.is_expired():
            raise ValidationError("Quotation has expired")

        # Generate order number
        order_number = self._generate_order_number(quotation.organization_id)

        # Create order from quotation
        order = await self._order_repo.create(
            organization_id=quotation.organization_id,
            customer_id=quotation.customer_id,
            order_number=order_number,
            created_by=actor_id,
            currency=quotation.currency,
            exchange_rate=quotation.exchange_rate,
            notes=order_data.get("notes", quotation.notes),
            shipping_address=order_data.get("shipping_address"),
            billing_address=order_data.get("billing_address"),
            shipping_method=order_data.get("shipping_method"),
            status=SalesOrderStatus.CONFIRMED,
        )

        # Copy items from quotation to order
        for q_item in quotation.items:
            order_item = SalesOrderItem.create(
                order_id=order.id,
                product_id=q_item.product_id,
                variant_id=q_item.variant_id,
                quantity=q_item.quantity,
                unit_price=q_item.unit_price,
                discount_type=q_item.discount_type,
                discount_value=q_item.discount_value,
                tax_rate=q_item.tax_rate,
                metadata_=q_item.metadata_,
            )
            order_item.calculate_totals()
            self._session.add(order_item)

        # Calculate order totals
        order.calculate_totals()
        await self._session.flush()

        # Update quotation state
        quotation.convert(order.id)
        await self._session.flush()

        logger.info(
            "quotation_converted_to_order",
            quotation_id=str(quotation.id),
            order_id=str(order.id),
            actor_id=str(actor_id) if actor_id else None,
        )

        return quotation, order

    # ===== Order Operations =====

    async def create_order(
        self,
        organization_id: UUID,
        customer_id: UUID,
        items: list[dict[str, Any]],
        actor_id: Optional[UUID] = None,
        **kwargs: Any,
    ) -> SalesOrder:
        """Create a new sales order."""
        await self._customer_repo.get_by_id_or_raise(customer_id, organization_id)
        self._validate_unique_item_lines(items)
        for item in items:
            await self._validate_catalog_item(
                organization_id=organization_id,
                product_id=item["product_id"],
                variant_id=item.get("variant_id"),
            )

        # Generate order number
        order_number = self._generate_order_number(organization_id)

        # Create order
        order = await self._order_repo.create(
            organization_id=organization_id,
            customer_id=customer_id,
            order_number=order_number,
            created_by=actor_id,
            **kwargs,
        )

        # Create items
        for item_data in items:
            item = SalesOrderItem.create(
                order_id=order.id,
                product_id=item_data["product_id"],
                variant_id=item_data.get("variant_id"),
                quantity=item_data["quantity"],
                unit_price=item_data["unit_price"],
                discount_type=item_data.get("discount_type"),
                discount_value=item_data.get("discount_value"),
                tax_rate=item_data.get("tax_rate"),
                metadata_=item_data.get("metadata_"),
            )
            item.calculate_totals()
            self._session.add(item)

        # Calculate totals
        order.calculate_totals()
        await self._session.flush()

        logger.info(
            "sales_order_created",
            order_id=str(order.id),
            customer_id=str(customer_id),
            actor_id=str(actor_id) if actor_id else None,
        )

        return order

    async def get_order(self, order_id: UUID, organization_id: UUID) -> SalesOrder:
        """Get an order by ID within tenant boundaries."""
        return await self._order_repo.get_by_id_or_raise(order_id, organization_id)

    async def get_orders(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        **filters: Any,
    ) -> Tuple[list[SalesOrder], int]:
        """Get orders with filters."""
        return await self._order_repo.get_by_organization(
            organization_id=organization_id,
            limit=limit,
            offset=offset,
            **filters,
        )

    async def update_order_status(
        self,
        order_id: UUID,
        organization_id: UUID,
        status: SalesOrderStatus,
        actor_id: Optional[UUID] = None,
        **kwargs: Any,
    ) -> SalesOrder:
        """Update order status."""
        order = await self._order_repo.get_by_id_or_raise(order_id, organization_id)

        # Validate status transition
        allowed_transitions = {
            SalesOrderStatus.DRAFT: [SalesOrderStatus.PENDING, SalesOrderStatus.CONFIRMED],
            SalesOrderStatus.PENDING: [SalesOrderStatus.CONFIRMED, SalesOrderStatus.CANCELLED],
            SalesOrderStatus.CONFIRMED: [SalesOrderStatus.PROCESSING, SalesOrderStatus.CANCELLED],
            SalesOrderStatus.PROCESSING: [
                SalesOrderStatus.PARTIALLY_SHIPPED,
                SalesOrderStatus.SHIPPED,
                SalesOrderStatus.CANCELLED,
            ],
            SalesOrderStatus.PARTIALLY_SHIPPED: [
                SalesOrderStatus.SHIPPED,
                SalesOrderStatus.CANCELLED,
            ],
            SalesOrderStatus.SHIPPED: [SalesOrderStatus.DELIVERED, SalesOrderStatus.PARTIALLY_INVOICED],
            SalesOrderStatus.DELIVERED: [SalesOrderStatus.INVOICED],
        }

        if status not in allowed_transitions.get(order.status, []):
            raise ValidationError(
                f"Invalid status transition from {order.status} to {status}"
            )

        order.status = status
        await self._session.flush()

        logger.info(
            "sales_order_status_updated",
            order_id=str(order.id),
            actor_id=str(actor_id) if actor_id else None,
            status=status,
        )

        return order

    # ===== Invoice Operations =====

    async def create_invoice_from_order(
        self,
        order_id: UUID,
        organization_id: UUID,
        actor_id: Optional[UUID] = None,
        **kwargs: Any,
    ) -> Invoice:
        """Create an invoice from a sales order."""
        order = await self._order_repo.get_by_id_or_raise(order_id, organization_id)

        if order.status == SalesOrderStatus.CANCELLED:
            raise ValidationError("Cannot invoice a cancelled order")

        invoiceable_items = [item for item in order.items if item.remaining_to_invoice() > 0]
        if not invoiceable_items:
            raise ValidationError("Order has no remaining quantity to invoice")

        # Generate invoice number
        invoice_number = self._generate_invoice_number(order.organization_id)

        # Create invoice
        invoice = await self._invoice_repo.create(
            organization_id=order.organization_id,
            customer_id=order.customer_id,
            order_id=order.id,
            invoice_number=invoice_number,
            created_by=actor_id,
            currency=order.currency,
            exchange_rate=order.exchange_rate,
            notes=kwargs.get("notes"),
            due_date=kwargs.get("due_date"),
        )

        # Copy items from order to invoice
        for o_item in invoiceable_items:
            invoice_item = InvoiceItem.create(
                invoice_id=invoice.id,
                product_id=o_item.product_id,
                variant_id=o_item.variant_id,
                quantity=o_item.remaining_to_invoice(),
                unit_price=o_item.unit_price,
                discount_type=o_item.discount_type,
                discount_value=o_item.discount_value,
                tax_rate=o_item.tax_rate,
                metadata_=o_item.metadata_,
            )
            invoice_item.calculate_totals()
            self._session.add(invoice_item)

            # Update order item invoiced quantity
            o_item.quantity_invoiced = o_item.quantity

        # Calculate invoice totals
        invoice.calculate_totals()
        await self._session.flush()

        # Update order status
        order.status = (
            SalesOrderStatus.INVOICED
            if all(item.remaining_to_invoice() == 0 for item in order.items)
            else SalesOrderStatus.PARTIALLY_INVOICED
        )
        await self._session.flush()

        logger.info(
            "invoice_created_from_order",
            invoice_id=str(invoice.id),
            order_id=str(order.id),
            actor_id=str(actor_id) if actor_id else None,
        )

        return invoice

    async def get_invoice(self, invoice_id: UUID, organization_id: UUID) -> Invoice:
        """Get an invoice by ID within tenant boundaries."""
        return await self._invoice_repo.get_by_id_or_raise(invoice_id, organization_id)

    async def get_invoices(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        **filters: Any,
    ) -> Tuple[list[Invoice], int]:
        """Get invoices with filters."""
        return await self._invoice_repo.get_by_organization(
            organization_id=organization_id,
            limit=limit,
            offset=offset,
            **filters,
        )

    async def record_invoice_payment(
        self,
        invoice_id: UUID,
        organization_id: UUID,
        amount: Decimal,
        actor_id: Optional[UUID] = None,
    ) -> Invoice:
        """Record a payment against an invoice."""
        invoice = await self._invoice_repo.get_by_id_or_raise(invoice_id, organization_id)

        if invoice.status == InvoiceStatus.PAID:
            raise ConflictError("Invoice is already paid")

        if invoice.status == InvoiceStatus.CANCELLED:
            raise ValidationError("Cannot pay a cancelled invoice")

        if amount > invoice.balance_due:
            raise ValidationError(f"Amount exceeds balance due: {invoice.balance_due}")

        invoice.record_payment(amount)

        # If invoice is for an order, update order payment status
        if invoice.order_id:
            order = await self._order_repo.get_by_id(invoice.order_id, organization_id)
            if order:
                order.record_payment(amount)

        await self._session.flush()

        logger.info(
            "invoice_payment_recorded",
            invoice_id=str(invoice.id),
            actor_id=str(actor_id) if actor_id else None,
            amount=float(amount),
        )

        return invoice

    # ===== Fulfillment Operations =====

    async def create_fulfillment(
        self,
        order_id: UUID,
        organization_id: UUID,
        warehouse_id: UUID,
        items: list[dict[str, Any]],
        actor_id: Optional[UUID] = None,
        **kwargs: Any,
    ) -> OrderFulfillment:
        """Create an order fulfillment."""
        order = await self._order_repo.get_by_id_or_raise(order_id, organization_id)

        await self._warehouse_repo.get_by_id_and_org_or_raise(warehouse_id, organization_id)
        self._validate_unique_fulfillment_lines(items)

        # Validate items and check stock
        for item_data in items:
            order_item = next(
                (i for i in order.items if i.id == item_data["order_item_id"]),
                None,
            )
            if not order_item:
                raise ResourceNotFoundError("OrderItem", str(item_data["order_item_id"]))

            if item_data["quantity"] > order_item.remaining_to_ship():
                raise ValidationError(
                    f"Quantity exceeds remaining to ship for item {order_item.product_id}"
                )

            # Check stock availability
            balance = await self._stock_balance_repo.get_by_warehouse_product(
                warehouse_id=warehouse_id,
                product_id=order_item.product_id,
                variant_id=order_item.variant_id,
                organization_id=organization_id,
                for_update=True,
            )
            if not balance or balance.quantity_available < item_data["quantity"]:
                raise InsufficientInventoryError(
                    f"Insufficient stock for product {order_item.product_id} at warehouse {warehouse_id}"
                )

        # Generate fulfillment number
        fulfillment_number = self._generate_fulfillment_number(order.organization_id)

        # Create fulfillment
        fulfillment = await self._fulfillment_repo.create(
            organization_id=order.organization_id,
            order_id=order.id,
            warehouse_id=warehouse_id,
            fulfillment_number=fulfillment_number,
            created_by=actor_id,
            shipping_method=kwargs.get("shipping_method"),
            notes=kwargs.get("notes"),
            metadata_=kwargs.get("metadata_"),
        )

        # Create fulfillment items and update stock
        for item_data in items:
            order_item = next(
                (i for i in order.items if i.id == item_data["order_item_id"]),
                None,
            )
            if order_item:
                # Create fulfillment item
                f_item = FulfillmentItem.create(
                    fulfillment_id=fulfillment.id,
                    order_item_id=order_item.id,
                    product_id=order_item.product_id,
                    variant_id=order_item.variant_id,
                    quantity=item_data["quantity"],
                    metadata_=item_data.get("metadata_"),
                )
                self._session.add(f_item)

                # Update order item shipped quantity
                order_item.quantity_shipped += item_data["quantity"]

                # Reserve stock for fulfillment
                balance = await self._stock_balance_repo.get_by_warehouse_product(
                    warehouse_id=warehouse_id,
                    product_id=order_item.product_id,
                    variant_id=order_item.variant_id,
                    organization_id=organization_id,
                    for_update=True,
                )
                if balance:
                    balance.reserve_stock(item_data["quantity"])

        await self._session.flush()

        # Update order status if fully shipped
        if order.is_fully_shipped():
            order.status = SalesOrderStatus.SHIPPED
        else:
            order.status = SalesOrderStatus.PARTIALLY_SHIPPED

        await self._session.flush()

        logger.info(
            "order_fulfillment_created",
            fulfillment_id=str(fulfillment.id),
            order_id=str(order.id),
            actor_id=str(actor_id) if actor_id else None,
        )

        return fulfillment

    async def ship_fulfillment(
        self,
        fulfillment_id: UUID,
        organization_id: UUID,
        tracking_number: Optional[str] = None,
        actor_id: Optional[UUID] = None,
    ) -> OrderFulfillment:
        """Ship an order fulfillment."""
        fulfillment = await self._fulfillment_repo.get_by_id_or_raise(fulfillment_id, organization_id)

        if fulfillment.status == FulfillmentStatus.CANCELLED:
            raise ValidationError("Cannot ship a cancelled fulfillment")

        if fulfillment.status in [FulfillmentStatus.SHIPPED, FulfillmentStatus.DELIVERED]:
            raise ConflictError(f"Fulfillment already {fulfillment.status}")

        # Update fulfillment
        fulfillment.ship(tracking_number)

        # Update order status
        order = await self._order_repo.get_by_id(fulfillment.order_id, organization_id)
        if order:
            if order.is_fully_shipped():
                order.status = SalesOrderStatus.SHIPPED
            else:
                order.status = SalesOrderStatus.PARTIALLY_SHIPPED

        await self._session.flush()

        logger.info(
            "order_fulfillment_shipped",
            fulfillment_id=str(fulfillment.id),
            actor_id=str(actor_id) if actor_id else None,
        )

        return fulfillment

    async def receive_fulfillment(
        self,
        fulfillment_id: UUID,
        organization_id: UUID,
        actor_id: Optional[UUID] = None,
    ) -> OrderFulfillment:
        """Mark an order fulfillment as delivered."""
        fulfillment = await self._fulfillment_repo.get_by_id_or_raise(fulfillment_id, organization_id)

        if fulfillment.status != FulfillmentStatus.SHIPPED:
            raise ValidationError(f"Cannot deliver fulfillment with status {fulfillment.status}")

        fulfillment.deliver()

        # Update order status
        order = await self._order_repo.get_by_id(fulfillment.order_id, organization_id)
        if order:
            order.status = SalesOrderStatus.DELIVERED

        # Release stock reservations
        for item in fulfillment.items:
            balance = await self._stock_balance_repo.get_by_warehouse_product(
                warehouse_id=fulfillment.warehouse_id,
                product_id=item.product_id,
                variant_id=item.variant_id,
                organization_id=organization_id,
                for_update=True,
            )
            if balance:
                balance.release_reservation(item.quantity)
                balance.remove_stock(item.quantity)

        await self._session.flush()

        logger.info(
            "order_fulfillment_delivered",
            fulfillment_id=str(fulfillment.id),
            actor_id=str(actor_id) if actor_id else None,
        )

        return fulfillment

    async def get_order_summary(self, organization_id: UUID) -> dict[str, Any]:
        """Get sales order summary metrics scoped to organization."""
        return await self._order_repo.get_order_summary(organization_id)

    async def _validate_catalog_item(
        self,
        organization_id: UUID,
        product_id: UUID,
        variant_id: UUID | None = None,
    ) -> None:
        """Validate product and optional variant ownership inside the seller tenant."""
        await self._product_repo.get_by_id_or_raise(product_id, organization_id)
        if variant_id is None:
            return

        variant = await self._variant_repo.get_by_id_or_raise(variant_id, organization_id)
        if variant.product_id != product_id:
            raise ValidationError("Product variant does not belong to the specified product")

    def _validate_unique_item_lines(self, items: list[dict[str, Any]]) -> None:
        """Avoid duplicate product/variant lines with ambiguous pricing and quantities."""
        seen: set[tuple[UUID, UUID | None]] = set()
        for item in items:
            key = (item["product_id"], item.get("variant_id"))
            if key in seen:
                raise ValidationError("Duplicate product/variant lines are not allowed")
            seen.add(key)

    def _validate_unique_fulfillment_lines(self, items: list[dict[str, Any]]) -> None:
        """Avoid applying duplicate fulfillment quantities to the same order item."""
        seen: set[UUID] = set()
        for item in items:
            order_item_id = item["order_item_id"]
            if order_item_id in seen:
                raise ValidationError("Duplicate fulfillment lines are not allowed")
            seen.add(order_item_id)
