"""Customer-facing marketplace service."""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Any, Optional
from uuid import UUID

from sqlalchemy import and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.common.enums import CustomerStatus, CustomerType, OrganizationStatus, ProductStatus, SalesOrderStatus
from app.common.utils import utc_now
from app.core.exceptions import InsufficientInventoryError, ResourceNotFoundError, ValidationError
from app.core.logging import get_logger
from app.modules.catalog.models import PriceList, PriceListEntry, Product, ProductVariant
from app.modules.crm.models import Customer
from app.modules.identity.repository import UserRepository
from app.modules.inventory.models import StockBalance
from app.modules.organization.models import Organization
from app.modules.payments.enums import PaymentMethod, PaymentProviderCode, PaymentPurpose, PaymentStatus
from app.modules.payments.provider import ProviderCustomer
from app.modules.payments.service import PaymentService
from app.modules.sales.models import SalesOrder, SalesOrderItem
from app.modules.sales.service import SalesService

logger = get_logger(__name__)


@dataclass(frozen=True)
class ResolvedMarketplacePrice:
    amount: Decimal
    currency: str
    compare_at_price: Optional[Decimal]
    tax_inclusive: bool


class MarketplaceService:
    """Read and checkout workflows for authenticated customer mode."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._sales_service = SalesService(session)
        self._payment_service = PaymentService(session)
        self._user_repo = UserRepository(session)

    async def list_businesses(
        self,
        *,
        limit: int,
        offset: int,
        search: Optional[str] = None,
    ) -> tuple[list[Organization], int]:
        conditions = [
            Organization.status == OrganizationStatus.ACTIVE,
            Organization.deleted_at.is_(None),
        ]
        conditions.append(self._business_visible_expression())
        if search:
            term = f"%{search.strip()}%"
            conditions.append(or_(Organization.name.ilike(term), Organization.description.ilike(term)))

        count_stmt = select(func.count()).select_from(Organization).where(and_(*conditions))
        total = await self._session.scalar(count_stmt) or 0
        stmt = (
            select(Organization)
            .where(and_(*conditions))
            .order_by(Organization.name)
            .offset(offset)
            .limit(limit)
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all()), total

    async def get_business(self, slug: str) -> Organization:
        stmt = select(Organization).where(
            Organization.slug == slug,
            Organization.status == OrganizationStatus.ACTIVE,
            Organization.deleted_at.is_(None),
        )
        result = await self._session.execute(stmt)
        business = result.scalar_one_or_none()
        if business is None:
            raise ResourceNotFoundError("Business", slug)
        return business

    async def list_products(
        self,
        *,
        limit: int,
        offset: int,
        organization_id: Optional[UUID] = None,
        search: Optional[str] = None,
        category_id: Optional[UUID] = None,
    ) -> tuple[list[Product], int]:
        conditions = [
            Product.status == ProductStatus.ACTIVE,
            Product.deleted_at.is_(None),
            Organization.status == OrganizationStatus.ACTIVE,
            Organization.deleted_at.is_(None),
        ]
        conditions.append(self._business_visible_expression())
        conditions.append(self._product_visible_expression())
        if organization_id:
            conditions.append(Product.organization_id == organization_id)
        if category_id:
            conditions.append(Product.category_id == category_id)
        if search:
            term = f"%{search.strip()}%"
            conditions.append(
                or_(
                    Product.name.ilike(term),
                    Product.short_description.ilike(term),
                    Product.description.ilike(term),
                    Product.brand.ilike(term),
                )
            )

        count_stmt = (
            select(func.count())
            .select_from(Product)
            .join(Organization, Organization.id == Product.organization_id)
            .where(and_(*conditions))
        )
        total = await self._session.scalar(count_stmt) or 0
        stmt = (
            select(Product)
            .join(Organization, Organization.id == Product.organization_id)
            .where(and_(*conditions))
            .options(
                selectinload(Product.organization),
                selectinload(Product.category),
                selectinload(Product.images),
                selectinload(Product.variants),
            )
            .order_by(Product.published_at.desc().nullslast(), Product.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all()), total

    async def get_product(self, product_id: UUID) -> Product:
        stmt = (
            select(Product)
            .where(
                Product.id == product_id,
                Product.status == ProductStatus.ACTIVE,
                Product.deleted_at.is_(None),
            )
            .options(
                selectinload(Product.organization),
                selectinload(Product.category),
                selectinload(Product.images),
                selectinload(Product.variants),
            )
        )
        result = await self._session.execute(stmt)
        product = result.scalar_one_or_none()
        if (
            product is None
            or product.organization.status != OrganizationStatus.ACTIVE
            or product.organization.deleted_at is not None
            or not self.is_business_visible(product.organization)
            or not self.is_product_visible(product)
        ):
            raise ResourceNotFoundError("Product", str(product_id))
        return product

    async def create_order(
        self,
        *,
        user_id: UUID,
        organization_id: UUID,
        items: list[dict[str, Any]],
        currency: str,
        shipping_address: Optional[dict[str, Any]],
        billing_address: Optional[dict[str, Any]],
        shipping_method: Optional[str],
        notes: Optional[str],
    ) -> SalesOrder:
        user = await self._user_repo.get_by_id_or_raise(user_id)
        await self._get_active_business_by_id(organization_id)
        customer = await self._get_or_create_customer(organization_id, user_id)

        order_items: list[dict[str, Any]] = []
        for item in items:
            product = await self.get_product(item["product_id"])
            if product.organization_id != organization_id:
                raise ValidationError("All marketplace order items must belong to the selected business")

            variant_id = item.get("variant_id")
            variant = self._resolve_active_variant(product, variant_id)
            price = await self.resolve_price(
                organization_id=organization_id,
                product=product,
                variant=variant,
                quantity=item["quantity"],
            )
            if product.is_track_inventory and product.product_type == "physical":
                await self.ensure_available_stock(
                    organization_id=organization_id,
                    product=product,
                    variant=variant,
                    quantity=item["quantity"],
                )
            order_items.append(
                {
                    "product_id": product.id,
                    "variant_id": variant.id if variant else None,
                    "quantity": item["quantity"],
                    "unit_price": price.amount,
                    "tax_rate": product.tax_rate if product.is_taxable else None,
                    "metadata_": {"source": "marketplace"},
                }
            )
            if order_items[0]["unit_price"] is not None and price.currency != (order_items[0].get("currency") or price.currency):
                raise ValidationError("Marketplace checkout cannot mix currencies in one order")
            order_items[-1]["currency"] = price.currency

        derived_currency = order_items[0]["currency"] if order_items else currency
        if currency and currency != derived_currency:
            logger.info(
                "marketplace_checkout_currency_overridden",
                requested_currency=currency,
                derived_currency=derived_currency,
                organization_id=str(organization_id),
            )

        metadata = {
            "source": "marketplace",
            "marketplace_customer_user_id": str(user_id),
            "customer_email": user.email,
            "submitted_at": utc_now().isoformat(),
        }

        order = await self._sales_service.create_order(
            organization_id=organization_id,
            customer_id=customer.id,
            items=order_items,
            actor_id=None,
            currency=derived_currency,
            shipping_address=shipping_address,
            billing_address=billing_address,
            shipping_method=shipping_method,
            notes=notes,
            status=SalesOrderStatus.PENDING,
            metadata_=metadata,
        )
        for item in items:
            product = await self.get_product(item["product_id"])
            variant = self._resolve_active_variant(product, item.get("variant_id"))
            if product.is_track_inventory and product.product_type == "physical":
                await self.reserve_available_stock(
                    organization_id=organization_id,
                    product=product,
                    variant=variant,
                    quantity=item["quantity"],
                )
        logger.info("marketplace_order_created", order_id=str(order.id), user_id=str(user_id))
        return order

    async def checkout_order(
        self,
        *,
        user_id: UUID,
        organization_id: UUID,
        items: list[dict[str, Any]],
        currency: str,
        shipping_address: Optional[dict[str, Any]],
        billing_address: Optional[dict[str, Any]],
        shipping_method: Optional[str],
        notes: Optional[str],
        payment_method: PaymentMethod,
        provider: Optional[PaymentProviderCode],
        callback_url: Optional[str],
    ) -> tuple[SalesOrder, Any, Any]:
        user = await self._user_repo.get_by_id_or_raise(user_id)
        order = await self.create_order(
            user_id=user_id,
            organization_id=organization_id,
            items=items,
            currency=currency,
            shipping_address=shipping_address,
            billing_address=billing_address,
            shipping_method=shipping_method,
            notes=notes,
        )
        config = await self._payment_service.resolve_active_config(
            organization_id=organization_id,
            currency=order.currency,
            payment_method=payment_method,
            provider=provider,
        )
        transaction = await self._payment_service.create_transaction(
            organization_id=organization_id,
            user_id=user_id,
            order_id=order.id,
            provider=PaymentProviderCode(config.provider),
            payment_method=payment_method,
            payment_purpose=PaymentPurpose.COMMERCE_ORDER,
            amount=order.balance_due,
            currency=order.currency,
            metadata_={
                "source": "marketplace",
                "order_number": order.order_number,
                "marketplace_customer_user_id": str(user_id),
            },
        )
        initialization = await self._payment_service.initialize_provider_payment(
            transaction_id=transaction.id,
            organization_id=organization_id,
            customer=ProviderCustomer(
                email=user.email,
                name=user.full_name,
                phone=user.phone_number,
            ),
            callback_url=callback_url,
        )
        transaction = await self._payment_service.get_transaction(transaction.id, organization_id)
        logger.info(
            "marketplace_checkout_payment_initialized",
            order_id=str(order.id),
            transaction_id=str(transaction.id),
            provider=transaction.provider,
        )
        return order, transaction, initialization

    async def verify_order_payment(
        self,
        *,
        user_id: UUID,
        order_id: UUID,
        transaction_id: UUID,
    ):
        order = await self.get_customer_order(user_id=user_id, order_id=order_id)
        transaction = await self._payment_service.get_transaction(transaction_id, order.organization_id)
        if transaction.order_id != order.id:
            raise ResourceNotFoundError("PaymentTransaction", str(transaction_id))
        was_success = transaction.status == PaymentStatus.SUCCESS.value
        verification = await self._payment_service.verify_provider_payment(transaction_id, order.organization_id)
        if verification.status == PaymentStatus.SUCCESS and not was_success:
            order.record_payment(min(verification.amount, order.balance_due))
            await self._session.flush()
        refreshed = await self._payment_service.get_transaction(transaction_id, order.organization_id)
        return order, refreshed, verification

    async def list_customer_orders(
        self,
        *,
        user_id: UUID,
        limit: int,
        offset: int,
    ) -> tuple[list[SalesOrder], int]:
        conditions = [
            SalesOrder.metadata_["source"].as_string() == "marketplace",
            SalesOrder.metadata_["marketplace_customer_user_id"].as_string() == str(user_id),
        ]
        count_stmt = select(func.count()).select_from(SalesOrder).where(and_(*conditions))
        total = await self._session.scalar(count_stmt) or 0
        stmt = (
            select(SalesOrder)
            .where(and_(*conditions))
            .options(
                selectinload(SalesOrder.organization),
                selectinload(SalesOrder.items).selectinload(SalesOrderItem.product),
                selectinload(SalesOrder.items).selectinload(SalesOrderItem.variant),
            )
            .order_by(SalesOrder.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all()), total

    async def get_customer_order(self, *, user_id: UUID, order_id: UUID) -> SalesOrder:
        stmt = (
            select(SalesOrder)
            .where(
                SalesOrder.id == order_id,
                SalesOrder.metadata_["source"].as_string() == "marketplace",
                SalesOrder.metadata_["marketplace_customer_user_id"].as_string() == str(user_id),
            )
            .options(
                selectinload(SalesOrder.organization),
                selectinload(SalesOrder.items).selectinload(SalesOrderItem.product),
                selectinload(SalesOrder.items).selectinload(SalesOrderItem.variant),
            )
        )
        result = await self._session.execute(stmt)
        order = result.scalar_one_or_none()
        if order is None:
            raise ResourceNotFoundError("Order", str(order_id))
        return order

    async def _get_active_business_by_id(self, organization_id: UUID) -> Organization:
        stmt = select(Organization).where(
            Organization.id == organization_id,
            Organization.status == OrganizationStatus.ACTIVE,
            Organization.deleted_at.is_(None),
        )
        result = await self._session.execute(stmt)
        business = result.scalar_one_or_none()
        if business is None:
            raise ResourceNotFoundError("Business", str(organization_id))
        if not self.is_business_visible(business):
            raise ResourceNotFoundError("Business", str(organization_id))
        return business

    async def _get_or_create_customer(self, organization_id: UUID, user_id: UUID) -> Customer:
        user = await self._user_repo.get_by_id_or_raise(user_id)
        email = user.email.strip().lower() if user.email else None
        if email:
            existing_stmt = select(Customer).where(
                Customer.organization_id == organization_id,
                func.lower(Customer.email) == email,
                Customer.deleted_at.is_(None),
            )
            existing = (await self._session.execute(existing_stmt)).scalar_one_or_none()
            if existing:
                return existing

        display_name = user.full_name or user.email or user.phone_number or "BizFlow Customer"
        customer = Customer.create(
            organization_id=organization_id,
            display_name=display_name,
            customer_type=CustomerType.INDIVIDUAL,
            email=email,
            phone=user.phone_number,
            status=CustomerStatus.ACTIVE,
            metadata_={"source": "marketplace", "user_id": str(user_id)},
        )
        self._session.add(customer)
        await self._session.flush()
        return customer

    def _resolve_active_variant(self, product: Product, variant_id: Optional[UUID]) -> Optional[ProductVariant]:
        if variant_id is None:
            return None
        variant = next((item for item in product.variants if item.id == variant_id), None)
        if variant is None or not variant.is_active:
            raise ResourceNotFoundError("ProductVariant", str(variant_id))
        return variant

    async def resolve_price(
        self,
        *,
        organization_id: UUID,
        product: Product,
        variant: Optional[ProductVariant],
        quantity: int,
    ) -> ResolvedMarketplacePrice:
        stmt = (
            select(PriceListEntry)
            .join(PriceList, PriceList.id == PriceListEntry.price_list_id)
            .where(
                PriceList.organization_id == organization_id,
                PriceList.is_default.is_(True),
                PriceList.is_active.is_(True),
                PriceListEntry.product_id == product.id,
                PriceListEntry.is_active.is_(True),
                PriceListEntry.min_quantity <= quantity,
                or_(PriceListEntry.max_quantity.is_(None), PriceListEntry.max_quantity >= quantity),
                or_(PriceList.valid_from.is_(None), PriceList.valid_from <= utc_now()),
                or_(PriceList.valid_to.is_(None), PriceList.valid_to >= utc_now()),
            )
            .options(selectinload(PriceListEntry.price_list))
            .order_by(
                (PriceListEntry.variant_id == (variant.id if variant else None)).desc(),
                PriceListEntry.min_quantity.desc(),
            )
        )
        result = await self._session.execute(stmt)
        entries = list(result.scalars().all())
        for entry in entries:
            if variant and entry.variant_id == variant.id:
                return ResolvedMarketplacePrice(
                    amount=entry.price,
                    currency=entry.price_list.currency,
                    compare_at_price=entry.compare_at_price,
                    tax_inclusive=entry.price_list.tax_inclusive,
                )
            if entry.variant_id is None:
                base = entry.price
                if variant and variant.price_adjustment:
                    base += variant.price_adjustment
                return ResolvedMarketplacePrice(
                    amount=max(base, Decimal("0")),
                    currency=entry.price_list.currency,
                    compare_at_price=entry.compare_at_price,
                    tax_inclusive=entry.price_list.tax_inclusive,
                )
        raise ValidationError(f"Product '{product.name}' does not have an active marketplace price")

    async def available_quantity(
        self,
        *,
        organization_id: UUID,
        product: Product,
        variant: Optional[ProductVariant],
    ) -> Optional[int]:
        if not product.is_track_inventory or product.product_type != "physical":
            return None
        stmt = select(func.coalesce(func.sum(StockBalance.quantity_available), 0)).where(
            StockBalance.organization_id == organization_id,
            StockBalance.product_id == product.id,
            StockBalance.variant_id == (variant.id if variant else None),
        )
        return int(await self._session.scalar(stmt) or 0)

    async def ensure_available_stock(
        self,
        *,
        organization_id: UUID,
        product: Product,
        variant: Optional[ProductVariant],
        quantity: int,
    ) -> None:
        available = await self.available_quantity(
            organization_id=organization_id,
            product=product,
            variant=variant,
        )
        if available is not None and available < quantity:
            raise InsufficientInventoryError(
                f"Insufficient stock for '{product.name}'. Available: {available}, requested: {quantity}"
            )

    async def reserve_available_stock(
        self,
        *,
        organization_id: UUID,
        product: Product,
        variant: Optional[ProductVariant],
        quantity: int,
    ) -> None:
        remaining = quantity
        stmt = (
            select(StockBalance)
            .where(
                StockBalance.organization_id == organization_id,
                StockBalance.product_id == product.id,
                StockBalance.variant_id == (variant.id if variant else None),
                StockBalance.quantity_available > 0,
            )
            .order_by(StockBalance.quantity_available.desc())
            .with_for_update()
        )
        result = await self._session.execute(stmt)
        balances = list(result.scalars().all())
        for balance in balances:
            if remaining <= 0:
                break
            reserve_quantity = min(balance.quantity_available, remaining)
            balance.reserve_stock(reserve_quantity)
            remaining -= reserve_quantity
        if remaining > 0:
            raise InsufficientInventoryError(
                f"Insufficient stock for '{product.name}'. Remaining shortage: {remaining}"
            )
        await self._session.flush()

    @staticmethod
    def is_business_visible(organization: Organization) -> bool:
        marketplace_settings = (organization.settings or {}).get("marketplace", {})
        return marketplace_settings.get("enabled", True) is not False

    @staticmethod
    def is_product_visible(product: Product) -> bool:
        marketplace_metadata = (product.metadata_ or {}).get("marketplace", {})
        return marketplace_metadata.get("visible", True) is not False

    @staticmethod
    def _business_visible_expression():
        return or_(
            Organization.settings.is_(None),
            Organization.settings["marketplace"].is_(None),
            Organization.settings["marketplace"]["enabled"].as_boolean().is_not(False),
        )

    @staticmethod
    def _product_visible_expression():
        return or_(
            Product.metadata_.is_(None),
            Product.metadata_["marketplace"].is_(None),
            Product.metadata_["marketplace"]["visible"].as_boolean().is_not(False),
        )
