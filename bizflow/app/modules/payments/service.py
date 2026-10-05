"""Payments module service layer."""
from __future__ import annotations

from decimal import Decimal
from typing import Any, Mapping, Optional
from uuid import UUID, uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from app.common.utils import utc_now
from app.core.exceptions import ConflictError, ValidationError
from app.core.logging import get_logger
from app.modules.payments.enums import PaymentMethod, PaymentProviderCode, PaymentPurpose, PaymentRefundStatus, PaymentStatus, ReconciliationStatus
from app.modules.payments.exceptions import PaymentAmountMismatch
from app.modules.payments.provider import PaymentInitializationRequest, ProviderCustomer
from app.modules.payments.providers.registry import PaymentProviderRegistry, payment_provider_registry
from app.modules.payments.repository import (
    OrganizationPaymentConfigRepository,
    PaymentAttemptRepository,
    PaymentProviderEventRepository,
    PaymentReconciliationRunRepository,
    PaymentRefundRepository,
    PaymentTransactionRepository,
)

logger = get_logger(__name__)


class PaymentService:
    """Provider-agnostic payment orchestration foundation.

    Sprint 1 deliberately creates transactions/configuration only. External
    provider initialization and webhook transitions are added in later sprints.
    """

    def __init__(self, session: AsyncSession, provider_registry: PaymentProviderRegistry = payment_provider_registry) -> None:
        self._session = session
        self._provider_registry = provider_registry
        self._transaction_repo = PaymentTransactionRepository(session)
        self._attempt_repo = PaymentAttemptRepository(session)
        self._event_repo = PaymentProviderEventRepository(session)
        self._refund_repo = PaymentRefundRepository(session)
        self._reconciliation_repo = PaymentReconciliationRunRepository(session)
        self._config_repo = OrganizationPaymentConfigRepository(session)

    def generate_internal_reference(self, purpose: PaymentPurpose) -> str:
        prefix = "BFSUB" if purpose == PaymentPurpose.BIZFLOW_SUBSCRIPTION else "BFCOM"
        return f"{prefix}-{uuid4().hex.upper()}"

    async def create_transaction(
        self,
        *,
        provider: PaymentProviderCode,
        payment_method: PaymentMethod,
        payment_purpose: PaymentPurpose,
        amount: Decimal,
        currency: str,
        organization_id: Optional[UUID] = None,
        user_id: Optional[UUID] = None,
        order_id: Optional[UUID] = None,
        subscription_id: Optional[UUID] = None,
        billing_invoice_id: Optional[UUID] = None,
        metadata_: Optional[dict[str, Any]] = None,
    ):
        self._validate_transaction_scope(
            payment_purpose=payment_purpose,
            organization_id=organization_id,
            order_id=order_id,
            subscription_id=subscription_id,
            billing_invoice_id=billing_invoice_id,
        )
        transaction = await self._transaction_repo.create(
            organization_id=organization_id,
            user_id=user_id,
            order_id=order_id,
            subscription_id=subscription_id,
            billing_invoice_id=billing_invoice_id,
            provider=provider,
            internal_reference=self.generate_internal_reference(payment_purpose),
            payment_method=payment_method,
            payment_purpose=payment_purpose,
            amount=amount,
            currency=currency.upper(),
            metadata_=metadata_,
        )
        await self._attempt_repo.create(
            transaction_id=transaction.id,
            provider=provider.value,
            status=PaymentStatus.PENDING.value,
            attempt_number=1,
        )
        await self._session.flush()
        return await self._transaction_repo.get_by_id_or_raise(transaction.id, organization_id)

    async def initialize_provider_payment(
        self,
        transaction_id: UUID,
        organization_id: UUID,
        *,
        customer: ProviderCustomer | None = None,
        callback_url: str | None = None,
    ):
        transaction = await self._transaction_repo.get_by_id_or_raise(transaction_id, organization_id)
        provider = self._provider_registry.get(PaymentProviderCode(transaction.provider))
        settlement_config = None
        if transaction.payment_purpose == PaymentPurpose.COMMERCE_ORDER.value:
            config = await self._config_repo.get_by_provider_currency(
                organization_id,
                PaymentProviderCode(transaction.provider),
                transaction.currency,
            )
            if config and config.is_active and config.subaccount_id:
                settlement_config = {
                    "provider_merchant_id": config.provider_merchant_id,
                    "subaccount_id": config.subaccount_id,
                    "settlement_status": config.settlement_status,
                    "verification_status": config.verification_status,
                    "currency": config.currency,
                    "metadata": config.metadata_ or {},
                }
        request = PaymentInitializationRequest(
            reference=transaction.internal_reference,
            amount=transaction.amount,
            currency=transaction.currency,
            method=PaymentMethod(transaction.payment_method),
            customer=customer or ProviderCustomer(),
            callback_url=callback_url,
            metadata={
                **(transaction.metadata_ or {}),
                "transaction_id": str(transaction.id),
                "organization_id": str(organization_id),
                "payment_purpose": transaction.payment_purpose,
            },
            settlement_config=settlement_config,
        )
        result = (
            await provider.initialize_bank_transfer(request)
            if request.method == PaymentMethod.BANK_TRANSFER
            else await provider.initialize_payment(request)
        )
        transaction.mark_processing(result.provider_reference)
        await self._attempt_repo.create(
            transaction_id=transaction.id,
            provider=transaction.provider,
            provider_reference=result.provider_reference,
            status=PaymentStatus.PROCESSING.value,
            attempt_number=len(transaction.attempts or []) + 1,
            metadata_=result.raw,
        )
        await self._session.flush()
        return result

    async def verify_provider_payment(self, transaction_id: UUID, organization_id: UUID):
        transaction = await self._transaction_repo.get_by_id_or_raise(transaction_id, organization_id)
        provider = self._provider_registry.get(PaymentProviderCode(transaction.provider))
        result = await provider.verify_payment(transaction.internal_reference)
        if result.internal_reference != transaction.internal_reference:
            raise PaymentAmountMismatch("Provider verification reference does not match the transaction")
        if result.currency.upper() != transaction.currency.upper() or result.amount != transaction.amount:
            raise PaymentAmountMismatch("Provider verification amount or currency does not match the transaction")
        previous_status = PaymentStatus(transaction.status)
        if result.status == PaymentStatus.SUCCESS:
            transaction.mark_success(result.provider_reference)
        elif result.status == PaymentStatus.FAILED:
            transaction.mark_failed()
        else:
            transaction.mark_processing(result.provider_reference)
        await self._apply_success_side_effect(transaction, result.status, result.amount, previous_status=previous_status)
        await self._session.flush()
        return result

    async def process_provider_webhook(
        self,
        *,
        provider_code: PaymentProviderCode,
        headers: Mapping[str, str],
        body: bytes,
    ) -> dict[str, Any]:
        provider = self._provider_registry.get(provider_code)
        normalized = await provider.verify_webhook(headers, body)
        existing_event = await self._event_repo.get_by_provider_event_id(provider_code, normalized.event_id)
        if existing_event is not None:
            return {
                "provider": provider_code,
                "event_id": normalized.event_id,
                "event_type": existing_event.event_type,
                "duplicate": True,
                "processed": existing_event.processed_at is not None,
                "transaction_id": existing_event.transaction_id,
                "internal_reference": existing_event.internal_reference,
                "status": normalized.status,
                "message": "Duplicate webhook event ignored",
            }

        transaction = None
        if normalized.internal_reference:
            transaction = await self._transaction_repo.get_by_internal_reference(normalized.internal_reference)

        event = await self._event_repo.create(
            transaction_id=transaction.id if transaction else None,
            provider=provider_code.value,
            provider_event_id=normalized.event_id,
            event_type=normalized.event_type,
            provider_reference=normalized.provider_reference,
            internal_reference=normalized.internal_reference,
            payload=normalized.raw,
        )

        if transaction is not None and normalized.status is not None:
            previous_status = PaymentStatus(transaction.status)
            if normalized.amount is not None and normalized.amount != transaction.amount:
                raise PaymentAmountMismatch("Webhook amount does not match the transaction")
            if normalized.currency and normalized.currency.upper() != transaction.currency.upper():
                raise PaymentAmountMismatch("Webhook currency does not match the transaction")
            if normalized.status == PaymentStatus.SUCCESS:
                transaction.mark_success(normalized.provider_reference)
            elif normalized.status == PaymentStatus.FAILED:
                transaction.mark_failed()
            elif normalized.status in {PaymentStatus.PENDING, PaymentStatus.PROCESSING}:
                transaction.mark_processing(normalized.provider_reference)
            await self._apply_success_side_effect(
                transaction,
                normalized.status,
                normalized.amount or transaction.amount,
                previous_status=previous_status,
            )

        await self._event_repo.mark_processed(event, utc_now())
        await self._session.flush()
        return {
            "provider": provider_code,
            "event_id": normalized.event_id,
            "event_type": normalized.event_type,
            "duplicate": False,
            "processed": True,
            "transaction_id": transaction.id if transaction else None,
            "internal_reference": normalized.internal_reference,
            "status": normalized.status,
            "message": "Webhook event processed",
        }

    async def get_transaction(self, transaction_id: UUID, organization_id: UUID | None = None):
        return await self._transaction_repo.get_by_id_or_raise(transaction_id, organization_id)

    async def refund_transaction(
        self,
        *,
        transaction_id: UUID,
        organization_id: UUID,
        amount: Decimal | None = None,
        reason: str | None = None,
    ):
        transaction = await self._transaction_repo.get_by_id_or_raise(transaction_id, organization_id)
        if transaction.status not in {PaymentStatus.SUCCESS.value, PaymentStatus.PARTIALLY_REFUNDED.value}:
            raise ValidationError("Only successful payments can be refunded")
        refunded_amount = Decimal(str(await self._refund_repo.sum_successful_by_transaction(transaction.id)))
        remaining = transaction.amount - refunded_amount
        refund_amount = amount or remaining
        if refund_amount <= Decimal("0") or refund_amount > remaining:
            raise ValidationError(f"Refund amount exceeds refundable balance {remaining}")
        provider = self._provider_registry.get(PaymentProviderCode(transaction.provider))
        reference = transaction.provider_reference or transaction.internal_reference
        result = await provider.refund_payment(reference, refund_amount)
        refund = await self._refund_repo.create(
            transaction_id=transaction.id,
            organization_id=transaction.organization_id,
            provider=transaction.provider,
            refund_reference=result.refund_reference,
            provider_reference=result.provider_reference,
            amount=result.amount or refund_amount,
            currency=result.currency or transaction.currency,
            status=result.status.value,
            reason=reason,
            metadata_=result.raw,
        )
        if result.status == PaymentRefundStatus.SUCCESS:
            total_refunded = refunded_amount + refund_amount
            transaction.mark_refunded(partial=total_refunded < transaction.amount)
        await self._session.flush()
        return refund

    async def list_transactions(
        self,
        organization_id: UUID,
        *,
        limit: int,
        offset: int,
        status: PaymentStatus | None = None,
        purpose: PaymentPurpose | None = None,
    ):
        return await self._transaction_repo.list_by_organization(
            organization_id=organization_id,
            limit=limit,
            offset=offset,
            status=status,
            purpose=purpose,
        )

    async def list_refunds(self, organization_id: UUID, *, limit: int, offset: int):
        return await self._refund_repo.list_by_organization(organization_id, limit=limit, offset=offset)

    async def list_reconciliation_runs(self, organization_id: UUID, *, limit: int, offset: int):
        return await self._reconciliation_repo.list_by_organization(organization_id, limit=limit, offset=offset)

    async def run_reconciliation(
        self,
        *,
        organization_id: UUID,
        provider: PaymentProviderCode | None = None,
        limit: int = 100,
    ):
        run = await self._reconciliation_repo.create(
            organization_id=organization_id,
            provider=provider.value if provider else None,
            status=ReconciliationStatus.RUNNING.value,
        )
        transactions = await self._transaction_repo.list_for_reconciliation(
            organization_id,
            limit=limit,
            provider=provider,
        )
        checked = 0
        updated = 0
        failed = 0
        errors: list[dict[str, str]] = []
        for transaction in transactions:
            checked += 1
            previous_status = transaction.status
            try:
                await self.verify_provider_payment(transaction.id, organization_id)
                if transaction.status != previous_status:
                    updated += 1
            except Exception as exc:
                failed += 1
                errors.append({"transaction_id": str(transaction.id), "error": str(exc)})
        status = ReconciliationStatus.SUCCESS
        if failed and checked != failed:
            status = ReconciliationStatus.PARTIAL_SUCCESS
        elif failed and checked == failed:
            status = ReconciliationStatus.FAILED
        return await self._reconciliation_repo.complete(
            run,
            status=status,
            checked_count=checked,
            updated_count=updated,
            failed_count=failed,
            metadata_={"errors": errors[:50]},
        )

    async def list_organization_configs(self, organization_id: UUID):
        return await self._config_repo.list_by_organization(organization_id)

    async def resolve_active_config(
        self,
        *,
        organization_id: UUID,
        currency: str,
        payment_method: PaymentMethod,
        provider: PaymentProviderCode | None = None,
    ):
        configs = await self._config_repo.list_active_by_currency(organization_id, currency)
        if provider:
            configs = [item for item in configs if item.provider == provider.value]
        for config in configs:
            if payment_method.value in (config.enabled_payment_methods or []):
                return config
        provider_label = f" for {provider.value}" if provider else ""
        raise ValidationError(f"No active payment provider{provider_label} supports {payment_method.value} in {currency.upper()}")

    async def upsert_organization_config(
        self,
        *,
        organization_id: UUID,
        provider: PaymentProviderCode,
        currency: str,
        enabled_payment_methods: list[PaymentMethod],
        provider_merchant_id: str | None = None,
        subaccount_id: str | None = None,
        settlement_status: str = "pending",
        verification_status: str = "unverified",
        is_active: bool = True,
        metadata_: dict[str, Any] | None = None,
    ):
        return await self._config_repo.upsert(
            organization_id=organization_id,
            provider=provider,
            provider_merchant_id=provider_merchant_id,
            subaccount_id=subaccount_id,
            settlement_status=settlement_status,
            verification_status=verification_status,
            currency=currency.upper(),
            enabled_payment_methods=[method.value if isinstance(method, PaymentMethod) else method for method in enabled_payment_methods],
            is_active=is_active,
            metadata_=metadata_,
        )

    async def onboard_organization_settlement_account(
        self,
        *,
        organization_id: UUID,
        provider: PaymentProviderCode,
        currency: str,
        business_name: str,
        bank_code: str,
        account_number: str,
        contact_email: str | None = None,
        contact_name: str | None = None,
        contact_phone: str | None = None,
        country: str = "NG",
        split_type: str | None = "percentage",
        split_value: Decimal | None = Decimal("0"),
        percentage_charge: Decimal | None = Decimal("0"),
        enabled_payment_methods: list[PaymentMethod] | None = None,
        is_active: bool = True,
        metadata_: dict[str, Any] | None = None,
    ):
        gateway = self._provider_registry.get(provider)
        result = await gateway.create_or_register_merchant_account({
            "organization_id": str(organization_id),
            "provider": provider.value,
            "currency": currency.upper(),
            "business_name": business_name,
            "bank_code": bank_code,
            "account_number": account_number,
            "contact_email": contact_email,
            "contact_name": contact_name,
            "contact_phone": contact_phone,
            "country": country.upper(),
            "split_type": split_type,
            "split_value": split_value,
            "percentage_charge": percentage_charge,
            "metadata": metadata_ or {},
        })
        provider_metadata = result.get("metadata") if isinstance(result.get("metadata"), dict) else {}
        merged_metadata = {
            **(metadata_ or {}),
            **provider_metadata,
            "settlement_source": "provider_onboarding",
        }
        return await self._config_repo.upsert(
            organization_id=organization_id,
            provider=provider,
            provider_merchant_id=result.get("provider_merchant_id"),
            subaccount_id=result.get("subaccount_id"),
            settlement_status=result.get("settlement_status") or "pending",
            verification_status=result.get("verification_status") or "pending",
            currency=(result.get("currency") or currency).upper(),
            enabled_payment_methods=[method.value if isinstance(method, PaymentMethod) else method for method in (enabled_payment_methods or [PaymentMethod.CARD, PaymentMethod.BANK_TRANSFER])],
            is_active=is_active,
            metadata_=merged_metadata,
        )

    async def refresh_organization_settlement_account(
        self,
        *,
        organization_id: UUID,
        provider: PaymentProviderCode,
        currency: str,
    ):
        config = await self._config_repo.get_by_provider_currency(organization_id, provider, currency)
        if config is None:
            raise ValidationError(f"No payment configuration found for {provider.value} in {currency.upper()}")
        gateway = self._provider_registry.get(provider)
        result = await gateway.resolve_settlement_configuration({
            "provider_merchant_id": config.provider_merchant_id,
            "subaccount_id": config.subaccount_id,
            "settlement_status": config.settlement_status,
            "verification_status": config.verification_status,
            "currency": config.currency,
            "metadata": config.metadata_ or {},
        })
        provider_metadata = result.get("metadata") if isinstance(result.get("metadata"), dict) else {}
        return await self._config_repo.upsert(
            organization_id=organization_id,
            provider=provider,
            provider_merchant_id=result.get("provider_merchant_id") or config.provider_merchant_id,
            subaccount_id=result.get("subaccount_id") or config.subaccount_id,
            settlement_status=result.get("settlement_status") or config.settlement_status,
            verification_status=result.get("verification_status") or config.verification_status,
            currency=(result.get("currency") or config.currency).upper(),
            enabled_payment_methods=[PaymentMethod(method) for method in (config.enabled_payment_methods or [])],
            is_active=config.is_active,
            metadata_={
                **(config.metadata_ or {}),
                **provider_metadata,
                "settlement_source": "provider_refresh",
            },
        )

    async def _apply_success_side_effect(
        self,
        transaction,
        status: PaymentStatus,
        amount: Decimal,
        *,
        previous_status: PaymentStatus | None = None,
    ) -> None:
        if status != PaymentStatus.SUCCESS:
            return
        if previous_status == PaymentStatus.SUCCESS:
            return
        if transaction.payment_purpose != PaymentPurpose.COMMERCE_ORDER.value or transaction.order_id is None:
            if transaction.payment_purpose == PaymentPurpose.BIZFLOW_SUBSCRIPTION.value:
                from app.modules.billing.service import BillingService

                await BillingService(self._session).apply_external_payment_transaction(transaction)
            return
        from app.modules.sales.repository import SalesOrderRepository

        if transaction.organization_id is None:
            return
        order = await SalesOrderRepository(self._session).get_by_id(transaction.order_id, transaction.organization_id)
        if order is None:
            return
        if order.balance_due <= Decimal("0"):
            return
        order.record_payment(min(amount, order.balance_due))

    @staticmethod
    def _validate_transaction_scope(
        *,
        payment_purpose: PaymentPurpose,
        organization_id: UUID | None,
        order_id: UUID | None,
        subscription_id: UUID | None,
        billing_invoice_id: UUID | None,
    ) -> None:
        if organization_id is None:
            raise ValidationError("organization_id is required for tenant-scoped payments")
        if payment_purpose == PaymentPurpose.COMMERCE_ORDER and order_id is None:
            raise ValidationError("order_id is required for commerce order payments")
        if payment_purpose == PaymentPurpose.BIZFLOW_SUBSCRIPTION and not (subscription_id or billing_invoice_id):
            raise ValidationError("subscription_id or billing_invoice_id is required for BizFlow subscription payments")
