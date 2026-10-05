from __future__ import annotations

import hashlib
import hmac
import json
from decimal import Decimal

import httpx
import pytest

from app.modules.payments.enums import PaymentMethod, PaymentProviderCode, PaymentRefundStatus, PaymentStatus
from app.modules.payments.provider import PaymentInitializationRequest, ProviderCustomer
from app.modules.payments.providers.http import FlutterwavePaymentProvider, MonnifyPaymentProvider, PaystackPaymentProvider


@pytest.mark.asyncio
async def test_paystack_initialization_and_verification_are_normalized() -> None:
    async def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/transaction/initialize":
            payload = json.loads(request.content.decode())
            assert payload["amount"] == 125000
            return httpx.Response(200, json={"status": True, "data": {"authorization_url": "https://checkout", "access_code": "abc", "reference": payload["reference"]}})
        return httpx.Response(200, json={"status": True, "data": {"id": 123, "status": "success", "reference": "BFCOM-1", "amount": 125000, "currency": "NGN"}})

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler), base_url="https://api.paystack.co") as client:
        provider = PaystackPaymentProvider(secret_key="sk", base_url="https://api.paystack.co", client=client)
        init = await provider.initialize_payment(
            PaymentInitializationRequest(
                reference="BFCOM-1",
                amount=Decimal("1250.00"),
                currency="NGN",
                method=PaymentMethod.CARD,
                customer=ProviderCustomer(email="buyer@example.com"),
            )
        )
        verified = await provider.verify_payment("BFCOM-1")

    assert init.provider == PaymentProviderCode.PAYSTACK
    assert init.checkout_url == "https://checkout"
    assert verified.status == PaymentStatus.SUCCESS
    assert verified.amount == Decimal("1250")


@pytest.mark.asyncio
async def test_paystack_refund_is_normalized() -> None:
    async def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/refund"
        payload = json.loads(request.content.decode())
        assert payload["transaction"] == "PS-1"
        assert payload["amount"] == 50000
        return httpx.Response(
            200,
            json={
                "status": True,
                "data": {
                    "id": 44,
                    "status": "processed",
                    "amount": 50000,
                    "currency": "NGN",
                    "transaction": {"reference": "PS-1", "currency": "NGN"},
                },
            },
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler), base_url="https://api.paystack.co") as client:
        provider = PaystackPaymentProvider(secret_key="sk", base_url="https://api.paystack.co", client=client)
        refund = await provider.refund_payment("PS-1", Decimal("500.00"))

    assert refund.refund_reference == "44"
    assert refund.provider_reference == "PS-1"
    assert refund.status == PaymentRefundStatus.SUCCESS
    assert refund.amount == Decimal("500")


@pytest.mark.asyncio
async def test_flutterwave_initialization_and_webhook_are_normalized() -> None:
    async def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/v3/payments"
        return httpx.Response(200, json={"status": "success", "data": {"link": "https://flutterwave"}})

    payload = {"event": "charge.completed", "data": {"id": 12, "flw_ref": "FLW-1", "tx_ref": "BFCOM-2", "status": "successful", "amount": 2000, "currency": "NGN"}}
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler), base_url="https://api.flutterwave.com") as client:
        provider = FlutterwavePaymentProvider(secret_key="sk", webhook_secret="hook", base_url="https://api.flutterwave.com", client=client)
        init = await provider.initialize_payment(
            PaymentInitializationRequest(
                reference="BFCOM-2",
                amount=Decimal("2000"),
                currency="NGN",
                method=PaymentMethod.CARD,
                customer=ProviderCustomer(email="buyer@example.com"),
            )
        )
        event = await provider.verify_webhook({"verif-hash": "hook"}, json.dumps(payload).encode())

    assert init.checkout_url == "https://flutterwave"
    assert event.internal_reference == "BFCOM-2"
    assert event.status == PaymentStatus.SUCCESS


@pytest.mark.asyncio
async def test_monnify_initialization_and_webhook_are_normalized() -> None:
    async def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/api/v1/auth/login":
            return httpx.Response(200, json={"requestSuccessful": True, "responseBody": {"accessToken": "token"}})
        payload = json.loads(request.content.decode())
        assert payload["paymentReference"] == "BFCOM-3"
        return httpx.Response(200, json={"requestSuccessful": True, "responseBody": {"transactionReference": "MNFY-1", "checkoutUrl": "https://monnify"}})

    webhook_payload = {
        "eventType": "SUCCESSFUL_TRANSACTION",
        "eventData": {"transactionReference": "MNFY-1", "paymentReference": "BFCOM-3", "paymentStatus": "PAID", "amountPaid": 3000, "currencyCode": "NGN"},
    }
    body = json.dumps(webhook_payload).encode()
    signature = hmac.new("secret".encode(), body, hashlib.sha512).hexdigest()

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler), base_url="https://api.monnify.com") as client:
        provider = MonnifyPaymentProvider(api_key="api", secret_key="secret", contract_code="contract", base_url="https://api.monnify.com", client=client)
        init = await provider.initialize_bank_transfer(
            PaymentInitializationRequest(
                reference="BFCOM-3",
                amount=Decimal("3000"),
                currency="NGN",
                method=PaymentMethod.BANK_TRANSFER,
                customer=ProviderCustomer(email="buyer@example.com"),
            )
        )
        event = await provider.verify_webhook({"monnify-signature": signature}, body)

    assert init.provider_reference == "MNFY-1"
    assert init.checkout_url == "https://monnify"
    assert event.status == PaymentStatus.SUCCESS
    assert event.internal_reference == "BFCOM-3"
