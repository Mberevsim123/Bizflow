from __future__ import annotations

from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.core.exceptions import ResourceNotFoundError
from app.modules.marketplace.service import MarketplaceService


class FakeSession:
    async def flush(self) -> None:
        return None


def test_business_visibility_defaults_to_visible_and_allows_explicit_disable() -> None:
    visible_business = SimpleNamespace(settings=None)
    enabled_business = SimpleNamespace(settings={"marketplace": {"enabled": True}})
    hidden_business = SimpleNamespace(settings={"marketplace": {"enabled": False}})

    assert MarketplaceService.is_business_visible(visible_business) is True
    assert MarketplaceService.is_business_visible(enabled_business) is True
    assert MarketplaceService.is_business_visible(hidden_business) is False


def test_product_visibility_defaults_to_visible_and_allows_explicit_disable() -> None:
    visible_product = SimpleNamespace(metadata_=None)
    enabled_product = SimpleNamespace(metadata_={"marketplace": {"visible": True}})
    hidden_product = SimpleNamespace(metadata_={"marketplace": {"visible": False}})

    assert MarketplaceService.is_product_visible(visible_product) is True
    assert MarketplaceService.is_product_visible(enabled_product) is True
    assert MarketplaceService.is_product_visible(hidden_product) is False


def test_resolve_active_variant_rejects_inactive_or_unknown_variant() -> None:
    service = MarketplaceService(FakeSession())  # type: ignore[arg-type]
    active_variant_id = uuid4()
    inactive_variant_id = uuid4()
    product = SimpleNamespace(
        variants=[
            SimpleNamespace(id=active_variant_id, is_active=True),
            SimpleNamespace(id=inactive_variant_id, is_active=False),
        ]
    )

    assert service._resolve_active_variant(product, active_variant_id).id == active_variant_id

    with pytest.raises(ResourceNotFoundError):
        service._resolve_active_variant(product, inactive_variant_id)

    with pytest.raises(ResourceNotFoundError):
        service._resolve_active_variant(product, uuid4())
