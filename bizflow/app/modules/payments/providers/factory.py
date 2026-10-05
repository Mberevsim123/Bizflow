"""Payment provider registration from application settings."""
from __future__ import annotations

from app.core.config import Settings
from app.core.logging import get_logger
from app.modules.payments.providers.http import FlutterwavePaymentProvider, MonnifyPaymentProvider, PaystackPaymentProvider
from app.modules.payments.providers.registry import PaymentProviderRegistry, payment_provider_registry

logger = get_logger(__name__)


def _secret(value):
    return value.get_secret_value() if value else None


def register_configured_payment_providers(settings: Settings, registry: PaymentProviderRegistry = payment_provider_registry) -> PaymentProviderRegistry:
    if settings.paystack_secret_key:
        registry.register(
            PaystackPaymentProvider(
                secret_key=_secret(settings.paystack_secret_key),
                webhook_secret=_secret(settings.paystack_webhook_secret) or _secret(settings.payment_webhook_secret),
                base_url=settings.paystack_base_url,
            )
        )
    if settings.flutterwave_secret_key:
        registry.register(
            FlutterwavePaymentProvider(
                secret_key=_secret(settings.flutterwave_secret_key),
                webhook_secret=_secret(settings.flutterwave_webhook_secret) or _secret(settings.payment_webhook_secret),
                base_url=settings.flutterwave_base_url,
            )
        )
    if settings.monnify_api_key and settings.monnify_secret_key and settings.monnify_contract_code:
        registry.register(
            MonnifyPaymentProvider(
                api_key=_secret(settings.monnify_api_key),
                secret_key=_secret(settings.monnify_secret_key),
                contract_code=settings.monnify_contract_code,
                webhook_secret=_secret(settings.monnify_webhook_secret) or _secret(settings.payment_webhook_secret),
                base_url=settings.monnify_base_url,
            )
        )
    logger.info("payment_providers_registered", providers=[provider.value for provider in registry.available()])
    return registry
