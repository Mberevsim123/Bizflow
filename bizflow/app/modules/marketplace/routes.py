"""Customer-facing marketplace routes."""
from __future__ import annotations

from typing import Annotated, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.pagination import PaginatedResponse, PaginationParams
from app.common.responses import APIResponse
from app.core.dependencies import get_current_user_id, get_db
from app.core.exceptions import ValidationError
from app.modules.marketplace.schemas import (
    MarketplaceBusinessResponse,
    MarketplaceCheckoutRequest,
    MarketplaceCheckoutResponse,
    MarketplaceOrderCreateRequest,
    MarketplaceOrderItemResponse,
    MarketplaceOrderResponse,
    MarketplacePaymentVerificationResponse,
    MarketplaceProductImageResponse,
    MarketplaceProductResponse,
    MarketplaceVariantResponse,
)
from app.modules.marketplace.service import MarketplaceService
from app.modules.payments.schemas import PaymentInitializationResponse, PaymentTransactionResponse, PaymentVerificationResponse

router = APIRouter(prefix="/marketplace", tags=["Marketplace"])


@router.get(
    "/businesses",
    response_model=APIResponse[PaginatedResponse[MarketplaceBusinessResponse]],
    summary="List active marketplace businesses",
)
async def list_businesses(
    _: Annotated[UUID, Depends(get_current_user_id)],
    pagination: Annotated[PaginationParams, Depends()],
    search: Optional[str] = Query(None, description="Search active businesses"),
    session: AsyncSession = Depends(get_db),
) -> APIResponse[PaginatedResponse[MarketplaceBusinessResponse]]:
    service = MarketplaceService(session)
    businesses, total = await service.list_businesses(
        limit=pagination.limit,
        offset=pagination.offset,
        search=search,
    )
    return APIResponse(
        data=PaginatedResponse[MarketplaceBusinessResponse].create(
            items=[MarketplaceBusinessResponse.model_validate(item) for item in businesses],
            total=total,
            pagination=pagination,
        )
    )


@router.get(
    "/businesses/{slug}",
    response_model=APIResponse[MarketplaceBusinessResponse],
    summary="Get active marketplace business",
)
async def get_business(
    slug: str,
    _: Annotated[UUID, Depends(get_current_user_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[MarketplaceBusinessResponse]:
    service = MarketplaceService(session)
    business = await service.get_business(slug)
    return APIResponse(data=MarketplaceBusinessResponse.model_validate(business))


@router.get(
    "/products",
    response_model=APIResponse[PaginatedResponse[MarketplaceProductResponse]],
    summary="List customer-visible products",
)
async def list_products(
    _: Annotated[UUID, Depends(get_current_user_id)],
    pagination: Annotated[PaginationParams, Depends()],
    organization_id: Optional[UUID] = Query(None, description="Filter by business"),
    category_id: Optional[UUID] = Query(None, description="Filter by category"),
    search: Optional[str] = Query(None, description="Search product catalog"),
    session: AsyncSession = Depends(get_db),
) -> APIResponse[PaginatedResponse[MarketplaceProductResponse]]:
    service = MarketplaceService(session)
    products, total = await service.list_products(
        limit=pagination.limit,
        offset=pagination.offset,
        organization_id=organization_id,
        category_id=category_id,
        search=search,
    )
    items = [await _product_response(service, product) for product in products]
    return APIResponse(
        data=PaginatedResponse[MarketplaceProductResponse].create(
            items=items,
            total=total,
            pagination=pagination,
        )
    )


@router.get(
    "/products/{product_id}",
    response_model=APIResponse[MarketplaceProductResponse],
    summary="Get customer-visible product",
)
async def get_product(
    product_id: UUID,
    _: Annotated[UUID, Depends(get_current_user_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[MarketplaceProductResponse]:
    service = MarketplaceService(session)
    product = await service.get_product(product_id)
    return APIResponse(data=await _product_response(service, product))


@router.post(
    "/orders",
    status_code=status.HTTP_201_CREATED,
    response_model=APIResponse[MarketplaceOrderResponse],
    summary="Create a customer marketplace order",
)
async def create_order(
    request_data: MarketplaceOrderCreateRequest,
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[MarketplaceOrderResponse]:
    service = MarketplaceService(session)
    order = await service.create_order(
        user_id=user_id,
        organization_id=request_data.organization_id,
        items=[item.model_dump() for item in request_data.items],
        currency=request_data.currency,
        shipping_address=request_data.shipping_address,
        billing_address=request_data.billing_address,
        shipping_method=request_data.shipping_method,
        notes=request_data.notes,
    )
    return APIResponse(data=_order_response(order), message="Marketplace order created")


@router.post(
    "/checkout",
    status_code=status.HTTP_201_CREATED,
    response_model=APIResponse[MarketplaceCheckoutResponse],
    summary="Create a marketplace order and initialize external payment",
)
async def checkout(
    request_data: MarketplaceCheckoutRequest,
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[MarketplaceCheckoutResponse]:
    service = MarketplaceService(session)
    order, transaction, initialization = await service.checkout_order(
        user_id=user_id,
        organization_id=request_data.organization_id,
        items=[item.model_dump() for item in request_data.items],
        currency=request_data.currency,
        shipping_address=request_data.shipping_address,
        billing_address=request_data.billing_address,
        shipping_method=request_data.shipping_method,
        notes=request_data.notes,
        payment_method=request_data.payment_method,
        provider=request_data.provider,
        callback_url=request_data.callback_url,
    )
    return APIResponse(
        data=MarketplaceCheckoutResponse(
            order=_order_response(order),
            payment=PaymentTransactionResponse.model_validate(transaction),
            initialization=PaymentInitializationResponse(**{key: value for key, value in initialization.__dict__.items() if key != "raw"}),
        ),
        message="Marketplace checkout initialized",
    )


@router.get(
    "/orders",
    response_model=APIResponse[PaginatedResponse[MarketplaceOrderResponse]],
    summary="List current customer's marketplace orders",
)
async def list_orders(
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    pagination: Annotated[PaginationParams, Depends()],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[PaginatedResponse[MarketplaceOrderResponse]]:
    service = MarketplaceService(session)
    orders, total = await service.list_customer_orders(
        user_id=user_id,
        limit=pagination.limit,
        offset=pagination.offset,
    )
    return APIResponse(
        data=PaginatedResponse[MarketplaceOrderResponse].create(
            items=[_order_response(order) for order in orders],
            total=total,
            pagination=pagination,
        )
    )


@router.get(
    "/orders/{order_id}",
    response_model=APIResponse[MarketplaceOrderResponse],
    summary="Get current customer's marketplace order",
)
async def get_order(
    order_id: UUID,
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[MarketplaceOrderResponse]:
    service = MarketplaceService(session)
    order = await service.get_customer_order(user_id=user_id, order_id=order_id)
    return APIResponse(data=_order_response(order))


@router.post(
    "/orders/{order_id}/payments/{transaction_id}/verify",
    response_model=APIResponse[MarketplacePaymentVerificationResponse],
    summary="Verify current customer's marketplace payment",
)
async def verify_order_payment(
    order_id: UUID,
    transaction_id: UUID,
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[MarketplacePaymentVerificationResponse]:
    service = MarketplaceService(session)
    order, transaction, verification = await service.verify_order_payment(
        user_id=user_id,
        order_id=order_id,
        transaction_id=transaction_id,
    )
    return APIResponse(
        data=MarketplacePaymentVerificationResponse(
            order=_order_response(order),
            payment=PaymentTransactionResponse.model_validate(transaction),
            verification=PaymentVerificationResponse(**{key: value for key, value in verification.__dict__.items() if key != "raw"}),
        ),
        message="Marketplace payment verified",
    )


async def _product_response(service: MarketplaceService, product) -> MarketplaceProductResponse:
    base_price = None
    compare_at_price = None
    base_currency = "USD"
    available_quantity = None
    try:
        resolved_price = await service.resolve_price(
            organization_id=product.organization_id,
            product=product,
            variant=None,
            quantity=1,
        )
        base_price = resolved_price.amount
        compare_at_price = resolved_price.compare_at_price
        base_currency = resolved_price.currency
    except ValidationError:
        base_price = None
    available_quantity = await service.available_quantity(
        organization_id=product.organization_id,
        product=product,
        variant=None,
    )

    primary_image = next((image for image in product.images if image.is_primary), None)
    if primary_image is None and product.images:
        primary_image = sorted(product.images, key=lambda image: image.display_order)[0]

    variants = []
    for variant in product.variants:
        if not variant.is_active:
            continue
        variant_price = base_price
        variant_compare_at_price = compare_at_price
        variant_currency = base_currency
        variant_available_quantity = available_quantity
        try:
            resolved_variant_price = await service.resolve_price(
                organization_id=product.organization_id,
                product=product,
                variant=variant,
                quantity=1,
            )
            variant_price = resolved_variant_price.amount
            variant_compare_at_price = resolved_variant_price.compare_at_price
            variant_currency = resolved_variant_price.currency
        except ValidationError:
            variant_price = base_price
        variant_available_quantity = await service.available_quantity(
            organization_id=product.organization_id,
            product=product,
            variant=variant,
        )
        variants.append(
            MarketplaceVariantResponse(
                id=variant.id,
                product_id=variant.product_id,
                name=variant.name,
                sku=variant.sku,
                attributes=variant.attributes,
                image_url=variant.image_url,
                price=variant_price,
                compare_at_price=variant_compare_at_price,
                currency=variant_currency,
                available_quantity=variant_available_quantity,
                in_stock=variant_available_quantity is None or variant_available_quantity > 0,
                is_active=variant.is_active,
            )
        )

    return MarketplaceProductResponse(
        id=product.id,
        organization_id=product.organization_id,
        business_name=product.organization.name,
        business_slug=product.organization.slug,
        category_id=product.category_id,
        category_name=product.category.name if product.category else None,
        name=product.name,
        slug=product.slug,
        sku=product.sku,
        product_type=product.product_type,
        short_description=product.short_description,
        description=product.description,
        brand=product.brand,
        status=product.status,
        primary_image_url=primary_image.url if primary_image else None,
        price=base_price,
        compare_at_price=compare_at_price,
        currency=base_currency,
        available_quantity=available_quantity,
        in_stock=available_quantity is None or available_quantity > 0,
        published_at=product.published_at,
        images=[MarketplaceProductImageResponse.model_validate(image) for image in product.images],
        variants=variants,
    )


def _order_response(order) -> MarketplaceOrderResponse:
    return MarketplaceOrderResponse(
        id=order.id,
        organization_id=order.organization_id,
        business_name=order.organization.name if order.organization else None,
        order_number=order.order_number,
        status=order.status,
        order_date=order.order_date,
        currency=order.currency,
        subtotal=order.subtotal,
        tax_total=order.tax_total,
        discount_total=order.discount_total,
        total=order.total,
        paid_amount=order.paid_amount,
        balance_due=order.balance_due,
        shipping_address=order.shipping_address,
        billing_address=order.billing_address,
        shipping_method=order.shipping_method,
        tracking_number=order.tracking_number,
        notes=order.notes,
        items=[
            MarketplaceOrderItemResponse(
                id=item.id,
                product_id=item.product_id,
                variant_id=item.variant_id,
                product_name=item.product.name if item.product else None,
                product_sku=item.product.sku if item.product else None,
                variant_name=item.variant.name if item.variant else None,
                quantity=item.quantity,
                unit_price=item.unit_price,
                subtotal=item.subtotal,
                tax_amount=item.tax_amount,
                discount_amount=item.discount_amount,
                total=item.total,
            )
            for item in order.items
        ],
        created_at=order.created_at,
        updated_at=order.updated_at,
    )
