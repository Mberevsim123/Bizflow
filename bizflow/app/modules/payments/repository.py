"""Payments module repository layer."""
from __future__ import annotations

from datetime import datetime
from typing import Any, Optional
from uuid import UUID

from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.common.utils import utc_now
from app.core.exceptions import ResourceNotFoundError
from app.core.logging import get_logger
from app.modules.payments.enums import PaymentProviderCode, PaymentPurpose, PaymentStatus, ReconciliationStatus
from app.modules.payments.models import OrganizationPaymentConfig, PaymentAttempt, PaymentProviderEvent, PaymentReconciliationRun, PaymentRefund, PaymentTransaction

logger = get_logger(__name__)


class PaymentTransactionRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(self, **kwargs: Any) -> PaymentTransaction:
        transaction = PaymentTransaction.create(**kwargs)
        self._session.add(transaction)
        await self._session.flush()
        logger.info("payment_transaction_created", transaction_id=str(transaction.id))
        return transaction

    async def get_by_id(self, transaction_id: UUID, organization_id: UUID | None = None) -> PaymentTransaction | None:
        stmt = select(PaymentTransaction).where(PaymentTransaction.id == transaction_id)
        if organization_id:
            stmt = stmt.where(PaymentTransaction.organization_id == organization_id)
        stmt = stmt.options(selectinload(PaymentTransaction.attempts))
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_id_or_raise(self, transaction_id: UUID, organization_id: UUID | None = None) -> PaymentTransaction:
        transaction = await self.get_by_id(transaction_id, organization_id)
        if transaction is None:
            raise ResourceNotFoundError("PaymentTransaction", str(transaction_id))
        return transaction

    async def get_by_internal_reference(self, internal_reference: str) -> PaymentTransaction | None:
        stmt = (
            select(PaymentTransaction)
            .where(PaymentTransaction.internal_reference == internal_reference)
            .options(selectinload(PaymentTransaction.attempts))
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_by_organization(
        self,
        organization_id: UUID,
        *,
        limit: int,
        offset: int,
        status: PaymentStatus | None = None,
        purpose: PaymentPurpose | None = None,
    ) -> tuple[list[PaymentTransaction], int]:
        conditions = [PaymentTransaction.organization_id == organization_id]
        if status:
            conditions.append(PaymentTransaction.status == status.value)
        if purpose:
            conditions.append(PaymentTransaction.payment_purpose == purpose.value)
        count_stmt = select(func.count()).select_from(PaymentTransaction).where(and_(*conditions))
        total = await self._session.scalar(count_stmt) or 0
        stmt = (
            select(PaymentTransaction)
            .where(and_(*conditions))
            .options(selectinload(PaymentTransaction.attempts))
            .order_by(PaymentTransaction.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all()), total

    async def list_for_reconciliation(
        self,
        organization_id: UUID,
        *,
        limit: int,
        provider: PaymentProviderCode | None = None,
    ) -> list[PaymentTransaction]:
        conditions = [
            PaymentTransaction.organization_id == organization_id,
            PaymentTransaction.status.in_([
                PaymentStatus.PENDING.value,
                PaymentStatus.PROCESSING.value,
                PaymentStatus.SUCCESS.value,
            ]),
        ]
        if provider:
            conditions.append(PaymentTransaction.provider == provider.value)
        stmt = (
            select(PaymentTransaction)
            .where(and_(*conditions))
            .options(selectinload(PaymentTransaction.attempts))
            .order_by(PaymentTransaction.created_at.desc())
            .limit(limit)
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def update(self, transaction: PaymentTransaction, **kwargs: Any) -> PaymentTransaction:
        for key, value in kwargs.items():
            if hasattr(transaction, key):
                setattr(transaction, key, value)
        await self._session.flush()
        return transaction


class PaymentAttemptRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(self, **kwargs: Any) -> PaymentAttempt:
        attempt = PaymentAttempt(**kwargs)
        self._session.add(attempt)
        await self._session.flush()
        return attempt


class PaymentProviderEventRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_provider_event_id(self, provider: PaymentProviderCode, provider_event_id: str) -> PaymentProviderEvent | None:
        stmt = select(PaymentProviderEvent).where(
            PaymentProviderEvent.provider == provider.value,
            PaymentProviderEvent.provider_event_id == provider_event_id,
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def create(self, **kwargs: Any) -> PaymentProviderEvent:
        event = PaymentProviderEvent(**kwargs)
        self._session.add(event)
        await self._session.flush()
        return event

    async def mark_processed(self, event: PaymentProviderEvent, processed_at: datetime) -> PaymentProviderEvent:
        event.processed_at = processed_at
        await self._session.flush()
        return event


class PaymentRefundRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(self, **kwargs: Any) -> PaymentRefund:
        refund = PaymentRefund(**kwargs)
        self._session.add(refund)
        await self._session.flush()
        return refund

    async def sum_successful_by_transaction(self, transaction_id: UUID) -> Any:
        stmt = select(func.coalesce(func.sum(PaymentRefund.amount), 0)).where(
            PaymentRefund.transaction_id == transaction_id,
            PaymentRefund.status.in_(["success", "processing", "pending"]),
        )
        return await self._session.scalar(stmt) or 0

    async def list_by_organization(
        self,
        organization_id: UUID,
        *,
        limit: int,
        offset: int,
    ) -> tuple[list[PaymentRefund], int]:
        conditions = [PaymentRefund.organization_id == organization_id]
        total = await self._session.scalar(select(func.count()).select_from(PaymentRefund).where(and_(*conditions))) or 0
        stmt = (
            select(PaymentRefund)
            .where(and_(*conditions))
            .order_by(PaymentRefund.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all()), total


class PaymentReconciliationRunRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(self, **kwargs: Any) -> PaymentReconciliationRun:
        run = PaymentReconciliationRun(**kwargs)
        self._session.add(run)
        await self._session.flush()
        return run

    async def complete(
        self,
        run: PaymentReconciliationRun,
        *,
        status: ReconciliationStatus,
        checked_count: int,
        updated_count: int,
        failed_count: int,
        metadata_: dict[str, Any] | None = None,
    ) -> PaymentReconciliationRun:
        run.status = status.value
        run.checked_count = checked_count
        run.updated_count = updated_count
        run.failed_count = failed_count
        run.completed_at = utc_now()
        run.metadata_ = metadata_
        await self._session.flush()
        return run

    async def list_by_organization(
        self,
        organization_id: UUID,
        *,
        limit: int,
        offset: int,
    ) -> tuple[list[PaymentReconciliationRun], int]:
        conditions = [PaymentReconciliationRun.organization_id == organization_id]
        total = await self._session.scalar(select(func.count()).select_from(PaymentReconciliationRun).where(and_(*conditions))) or 0
        stmt = (
            select(PaymentReconciliationRun)
            .where(and_(*conditions))
            .order_by(PaymentReconciliationRun.started_at.desc())
            .offset(offset)
            .limit(limit)
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all()), total


class OrganizationPaymentConfigRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_provider_currency(
        self,
        organization_id: UUID,
        provider: PaymentProviderCode,
        currency: str,
    ) -> OrganizationPaymentConfig | None:
        stmt = select(OrganizationPaymentConfig).where(
            OrganizationPaymentConfig.organization_id == organization_id,
            OrganizationPaymentConfig.provider == provider.value,
            OrganizationPaymentConfig.currency == currency.upper(),
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_by_organization(self, organization_id: UUID) -> list[OrganizationPaymentConfig]:
        stmt = (
            select(OrganizationPaymentConfig)
            .where(OrganizationPaymentConfig.organization_id == organization_id)
            .order_by(OrganizationPaymentConfig.provider, OrganizationPaymentConfig.currency)
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def list_active_by_currency(
        self,
        organization_id: UUID,
        currency: str,
    ) -> list[OrganizationPaymentConfig]:
        stmt = (
            select(OrganizationPaymentConfig)
            .where(
                OrganizationPaymentConfig.organization_id == organization_id,
                OrganizationPaymentConfig.currency == currency.upper(),
                OrganizationPaymentConfig.is_active.is_(True),
            )
            .order_by(OrganizationPaymentConfig.provider)
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def upsert(self, **kwargs: Any) -> OrganizationPaymentConfig:
        existing = await self.get_by_provider_currency(
            kwargs["organization_id"],
            kwargs["provider"],
            kwargs["currency"],
        )
        if existing:
            for key, value in kwargs.items():
                if hasattr(existing, key):
                    setattr(existing, key, value)
            await self._session.flush()
            return existing
        config = OrganizationPaymentConfig(**{
            **kwargs,
            "provider": kwargs["provider"].value if isinstance(kwargs["provider"], PaymentProviderCode) else kwargs["provider"],
        })
        self._session.add(config)
        await self._session.flush()
        return config
