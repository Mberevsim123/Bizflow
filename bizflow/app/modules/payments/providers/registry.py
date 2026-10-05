"""Payment provider registry and selection boundary."""
from __future__ import annotations

from app.modules.payments.enums import PaymentProviderCode
from app.modules.payments.exceptions import PaymentProviderUnavailable
from app.modules.payments.provider import PaymentProvider


class PaymentProviderRegistry:
    """Small provider registry used by services, never controllers."""

    def __init__(self) -> None:
        self._providers: dict[PaymentProviderCode, PaymentProvider] = {}

    def register(self, provider: PaymentProvider) -> None:
        self._providers[provider.code] = provider

    def get(self, provider_code: PaymentProviderCode) -> PaymentProvider:
        provider = self._providers.get(provider_code)
        if provider is None:
            raise PaymentProviderUnavailable(f"Payment provider '{provider_code.value}' is not configured")
        return provider

    def available(self) -> list[PaymentProviderCode]:
        return sorted(self._providers.keys(), key=lambda item: item.value)


payment_provider_registry = PaymentProviderRegistry()

