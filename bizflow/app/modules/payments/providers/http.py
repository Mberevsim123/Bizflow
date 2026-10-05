"""HTTP payment provider adapters."""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
from uuid import uuid4
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Any, Mapping

import httpx

from app.modules.payments.enums import PaymentMethod, PaymentProviderCode, PaymentRefundStatus, PaymentStatus
from app.modules.payments.exceptions import InvalidWebhookSignature, PaymentInitializationError, PaymentProviderUnavailable, PaymentVerificationError
from app.modules.payments.provider import (
    NormalizedWebhookEvent,
    PaymentInitializationRequest,
    PaymentInitializationResult,
    PaymentRefundResult,
    PaymentVerificationResult,
)


def _parse_datetime(value: Any) -> datetime | None:
    if not value or not isinstance(value, str):
        return None
    normalized = value.replace("Z", "+00:00")
    try:
        return datetime.fromisoformat(normalized)
    except ValueError:
        return None


def _decimal(value: Any) -> Decimal:
    return Decimal(str(value or "0"))


def _header(headers: Mapping[str, str], key: str) -> str | None:
    lower_key = key.lower()
    for name, value in headers.items():
        if name.lower() == lower_key:
            return value
    return None


def _metadata(data: dict[str, Any] | None) -> dict[str, Any]:
    metadata = (data or {}).get("metadata")
    return metadata if isinstance(metadata, dict) else {}


def _active_status(active: Any = True) -> str:
    return "active" if active is not False and active != 0 else "disabled"


def _verification_status(verified: Any = None) -> str:
    if verified is True:
        return "verified"
    if verified is False:
        return "unverified"
    return "pending"


class HTTPPaymentProvider:
    code: PaymentProviderCode

    def __init__(self, *, base_url: str, secret_key: str | None = None, webhook_secret: str | None = None, client: httpx.AsyncClient | None = None) -> None:
        self.base_url = base_url.rstrip("/")
        self.secret_key = secret_key
        self.webhook_secret = webhook_secret or secret_key
        self._client = client

    async def _request(self, method: str, path: str, *, headers: dict[str, str] | None = None, json_body: dict[str, Any] | None = None, params: dict[str, Any] | None = None) -> dict[str, Any]:
        if not self._client:
            async with httpx.AsyncClient(timeout=30) as client:
                response = await client.request(method, f"{self.base_url}{path}", headers=headers, json=json_body, params=params)
        else:
            response = await self._client.request(method, f"{self.base_url}{path}", headers=headers, json=json_body, params=params)
        try:
            response.raise_for_status()
        except httpx.HTTPStatusError as exc:
            raise PaymentProviderUnavailable(str(exc)) from exc
        return response.json()

    def _require_secret(self, value: str | None, label: str) -> str:
        if not value:
            raise PaymentProviderUnavailable(f"{self.code.value} {label} is not configured")
        return value

    def _load_signed_payload(self, headers: Mapping[str, str], body: bytes, signature_header: str, expected_signature: str) -> dict[str, Any]:
        provided = _header(headers, signature_header)
        if not provided or not hmac.compare_digest(provided, expected_signature):
            raise InvalidWebhookSignature(f"Invalid {self.code.value} webhook signature")
        return json.loads(body.decode("utf-8"))


class PaystackPaymentProvider(HTTPPaymentProvider):
    code = PaymentProviderCode.PAYSTACK

    async def initialize_payment(self, request: PaymentInitializationRequest) -> PaymentInitializationResult:
        secret = self._require_secret(self.secret_key, "secret key")
        payload = {
            "email": request.customer.email or "customer@bizflow.local",
            "amount": int((request.amount * Decimal("100")).quantize(Decimal("1"))),
            "currency": request.currency.upper(),
            "reference": request.reference,
            "channels": ["card"] if request.method == PaymentMethod.CARD else ["bank_transfer"],
            "metadata": request.metadata,
        }
        settlement = request.settlement_config or {}
        subaccount_id = settlement.get("subaccount_id")
        if subaccount_id:
            payload["subaccount"] = subaccount_id
        transaction_charge = _metadata(settlement).get("transaction_charge")
        if transaction_charge is not None:
            payload["transaction_charge"] = transaction_charge
        if request.callback_url:
            payload["callback_url"] = request.callback_url
        body = await self._request("POST", "/transaction/initialize", headers={"Authorization": f"Bearer {secret}"}, json_body=payload)
        if not body.get("status"):
            raise PaymentInitializationError(body.get("message") or "Paystack initialization failed")
        data = body.get("data") or {}
        return PaymentInitializationResult(
            provider=self.code,
            provider_reference=data.get("reference") or request.reference,
            checkout_url=data.get("authorization_url"),
            authorization_code=data.get("access_code"),
            raw=body,
        )

    async def initialize_bank_transfer(self, request: PaymentInitializationRequest) -> PaymentInitializationResult:
        return await self.initialize_payment(request)

    async def verify_payment(self, reference: str) -> PaymentVerificationResult:
        secret = self._require_secret(self.secret_key, "secret key")
        body = await self._request("GET", f"/transaction/verify/{reference}", headers={"Authorization": f"Bearer {secret}"})
        if not body.get("status"):
            raise PaymentVerificationError(body.get("message") or "Paystack verification failed")
        data = body.get("data") or {}
        return PaymentVerificationResult(
            provider=self.code,
            provider_reference=str(data.get("id") or data.get("reference") or reference),
            internal_reference=data.get("reference") or reference,
            status=self._map_status(data.get("status")),
            amount=(_decimal(data.get("amount")) / Decimal("100")),
            currency=str(data.get("currency") or "NGN").upper(),
            paid_at=_parse_datetime(data.get("paid_at") or data.get("created_at")),
            raw=body,
        )

    async def refund_payment(self, reference: str, amount: Decimal | None = None) -> PaymentRefundResult:
        secret = self._require_secret(self.secret_key, "secret key")
        payload: dict[str, Any] = {"transaction": reference}
        if amount is not None:
            payload["amount"] = int((amount * Decimal("100")).quantize(Decimal("1")))
        body = await self._request("POST", "/refund", headers={"Authorization": f"Bearer {secret}"}, json_body=payload)
        if not body.get("status"):
            raise PaymentVerificationError(body.get("message") or "Paystack refund failed")
        data = body.get("data") or {}
        refund_amount = _decimal(data.get("amount")) / Decimal("100") if data.get("amount") is not None else (amount or Decimal("0"))
        transaction = data.get("transaction") or {}
        return PaymentRefundResult(
            provider=self.code,
            refund_reference=str(data.get("id") or data.get("refund_reference") or f"paystack-{uuid4().hex}"),
            provider_reference=str(transaction.get("reference") or reference),
            internal_reference=str(transaction.get("reference") or reference),
            status=self._map_refund_status(data.get("status")),
            amount=refund_amount,
            currency=str(data.get("currency") or transaction.get("currency") or "NGN").upper(),
            raw=body,
        )

    async def get_transaction(self, reference: str) -> PaymentVerificationResult:
        return await self.verify_payment(reference)

    async def verify_webhook(self, headers: Mapping[str, str], body: bytes) -> NormalizedWebhookEvent:
        secret = self._require_secret(self.webhook_secret, "webhook secret")
        expected = hmac.new(secret.encode(), body, hashlib.sha512).hexdigest()
        payload = self._load_signed_payload(headers, body, "x-paystack-signature", expected)
        data = payload.get("data") or {}
        return NormalizedWebhookEvent(
            provider=self.code,
            event_id=str(data.get("id") or data.get("reference") or payload.get("event")),
            event_type=str(payload.get("event") or "unknown"),
            internal_reference=data.get("reference"),
            provider_reference=str(data.get("id") or data.get("reference") or ""),
            status=self._map_status(data.get("status")),
            amount=(_decimal(data.get("amount")) / Decimal("100")) if data.get("amount") is not None else None,
            currency=str(data.get("currency") or "NGN").upper(),
            occurred_at=_parse_datetime(data.get("paid_at") or data.get("created_at")),
            raw=payload,
        )

    async def create_or_register_merchant_account(self, data: dict[str, Any]) -> dict[str, Any]:
        secret = self._require_secret(self.secret_key, "secret key")
        metadata = _metadata(data)
        payload = {
            "business_name": data["business_name"],
            "settlement_bank": data["bank_code"],
            "account_number": data["account_number"],
            "percentage_charge": float(data.get("percentage_charge") or metadata.get("percentage_charge") or 0),
            "description": data.get("description") or metadata.get("description"),
            "primary_contact_email": data.get("contact_email"),
            "primary_contact_name": data.get("contact_name"),
            "primary_contact_phone": data.get("contact_phone"),
            "metadata": json.dumps(metadata) if metadata else None,
        }
        body = await self._request("POST", "/subaccount", headers={"Authorization": f"Bearer {secret}"}, json_body={key: value for key, value in payload.items() if value is not None})
        if not body.get("status"):
            raise PaymentInitializationError(body.get("message") or "Paystack subaccount creation failed")
        account = body.get("data") or {}
        return {
            "provider_merchant_id": str(account.get("id") or ""),
            "subaccount_id": account.get("subaccount_code"),
            "settlement_status": _active_status(account.get("active", True)),
            "verification_status": _verification_status(account.get("is_verified")),
            "currency": str(account.get("currency") or data.get("currency") or "NGN").upper(),
            "metadata": {"provider_account": account},
        }

    async def resolve_settlement_configuration(self, data: dict[str, Any]) -> dict[str, Any]:
        subaccount_id = data.get("subaccount_id")
        if not subaccount_id:
            return data
        secret = self._require_secret(self.secret_key, "secret key")
        body = await self._request("GET", f"/subaccount/{subaccount_id}", headers={"Authorization": f"Bearer {secret}"})
        if not body.get("status"):
            raise PaymentVerificationError(body.get("message") or "Paystack subaccount lookup failed")
        account = body.get("data") or {}
        return {
            **data,
            "provider_merchant_id": str(account.get("id") or data.get("provider_merchant_id") or ""),
            "subaccount_id": account.get("subaccount_code") or subaccount_id,
            "settlement_status": _active_status(account.get("active", True)),
            "verification_status": _verification_status(account.get("is_verified")),
            "currency": str(account.get("currency") or data.get("currency") or "NGN").upper(),
            "metadata": {"provider_account": account},
        }

    @staticmethod
    def _map_status(status: Any) -> PaymentStatus:
        return PaymentStatus.SUCCESS if status == "success" else PaymentStatus.FAILED if status in {"failed", "abandoned"} else PaymentStatus.PENDING

    @staticmethod
    def _map_refund_status(status: Any) -> PaymentRefundStatus:
        return PaymentRefundStatus.SUCCESS if status == "processed" else PaymentRefundStatus.FAILED if status in {"failed"} else PaymentRefundStatus.PROCESSING


class FlutterwavePaymentProvider(HTTPPaymentProvider):
    code = PaymentProviderCode.FLUTTERWAVE

    async def initialize_payment(self, request: PaymentInitializationRequest) -> PaymentInitializationResult:
        secret = self._require_secret(self.secret_key, "secret key")
        payload = {
            "tx_ref": request.reference,
            "amount": str(request.amount),
            "currency": request.currency.upper(),
            "redirect_url": request.callback_url,
            "payment_options": "card" if request.method == PaymentMethod.CARD else "banktransfer",
            "customer": {
                "email": request.customer.email or "customer@bizflow.local",
                "name": request.customer.name,
                "phonenumber": request.customer.phone,
            },
            "meta": request.metadata,
        }
        settlement = request.settlement_config or {}
        subaccount_id = settlement.get("subaccount_id")
        if subaccount_id:
            payload["subaccounts"] = [{"id": subaccount_id}]
        body = await self._request("POST", "/v3/payments", headers={"Authorization": f"Bearer {secret}"}, json_body=payload)
        if body.get("status") != "success":
            raise PaymentInitializationError(body.get("message") or "Flutterwave initialization failed")
        data = body.get("data") or {}
        return PaymentInitializationResult(provider=self.code, provider_reference=request.reference, checkout_url=data.get("link"), raw=body)

    async def initialize_bank_transfer(self, request: PaymentInitializationRequest) -> PaymentInitializationResult:
        return await self.initialize_payment(request)

    async def verify_payment(self, reference: str) -> PaymentVerificationResult:
        secret = self._require_secret(self.secret_key, "secret key")
        body = await self._request("GET", "/v3/transactions/verify_by_reference", headers={"Authorization": f"Bearer {secret}"}, params={"tx_ref": reference})
        if body.get("status") != "success":
            raise PaymentVerificationError(body.get("message") or "Flutterwave verification failed")
        data = body.get("data") or {}
        return PaymentVerificationResult(
            provider=self.code,
            provider_reference=str(data.get("flw_ref") or data.get("id") or reference),
            internal_reference=data.get("tx_ref") or reference,
            status=self._map_status(data.get("status")),
            amount=_decimal(data.get("amount")),
            currency=str(data.get("currency") or "NGN").upper(),
            paid_at=_parse_datetime(data.get("created_at")),
            raw=body,
        )

    async def refund_payment(self, reference: str, amount: Decimal | None = None) -> PaymentRefundResult:
        secret = self._require_secret(self.secret_key, "secret key")
        transaction_id = reference
        if not str(reference).isdigit():
            verified = await self.verify_payment(reference)
            transaction_id = str((verified.raw.get("data") or {}).get("id") or reference)
        payload: dict[str, Any] = {}
        if amount is not None:
            payload["amount"] = float(amount)
        payload["comments"] = "BizFlow refund"
        body = await self._request("POST", f"/v3/transactions/{transaction_id}/refund", headers={"Authorization": f"Bearer {secret}"}, json_body=payload)
        if body.get("status") != "success":
            raise PaymentVerificationError(body.get("message") or "Flutterwave refund failed")
        data = body.get("data") or {}
        return PaymentRefundResult(
            provider=self.code,
            refund_reference=str(data.get("id") or f"flutterwave-{uuid4().hex}"),
            provider_reference=str(transaction_id),
            internal_reference=reference,
            status=self._map_refund_status(data.get("status")),
            amount=_decimal(data.get("amount_refunded") or data.get("amount") or amount or 0),
            currency=str(data.get("currency") or "NGN").upper(),
            raw=body,
        )

    async def get_transaction(self, reference: str) -> PaymentVerificationResult:
        return await self.verify_payment(reference)

    async def verify_webhook(self, headers: Mapping[str, str], body: bytes) -> NormalizedWebhookEvent:
        secret = self._require_secret(self.webhook_secret, "webhook secret")
        provided = _header(headers, "verif-hash")
        if not provided or not hmac.compare_digest(provided, secret):
            raise InvalidWebhookSignature("Invalid flutterwave webhook signature")
        payload = json.loads(body.decode("utf-8"))
        data = payload.get("data") or payload
        return NormalizedWebhookEvent(
            provider=self.code,
            event_id=str(data.get("id") or data.get("tx_ref") or payload.get("event")),
            event_type=str(payload.get("event") or payload.get("event.type") or "unknown"),
            internal_reference=data.get("tx_ref"),
            provider_reference=str(data.get("flw_ref") or data.get("id") or ""),
            status=self._map_status(data.get("status")),
            amount=_decimal(data.get("amount")) if data.get("amount") is not None else None,
            currency=str(data.get("currency") or "NGN").upper(),
            occurred_at=_parse_datetime(data.get("created_at")),
            raw=payload,
        )

    async def create_or_register_merchant_account(self, data: dict[str, Any]) -> dict[str, Any]:
        secret = self._require_secret(self.secret_key, "secret key")
        metadata = _metadata(data)
        payload = {
            "account_bank": data["bank_code"],
            "account_number": data["account_number"],
            "business_name": data["business_name"],
            "business_email": data.get("contact_email"),
            "business_contact": data.get("contact_name"),
            "business_contact_mobile": data.get("contact_phone"),
            "business_mobile": data.get("business_mobile") or data.get("contact_phone"),
            "country": data.get("country") or "NG",
            "split_type": data.get("split_type") or metadata.get("split_type") or "percentage",
            "split_value": float(data.get("split_value") or metadata.get("split_value") or 0),
            "meta": [{"meta_name": key, "meta_value": str(value)} for key, value in metadata.items()],
        }
        body = await self._request("POST", "/v3/subaccounts", headers={"Authorization": f"Bearer {secret}"}, json_body={key: value for key, value in payload.items() if value not in (None, [])})
        if body.get("status") != "success":
            raise PaymentInitializationError(body.get("message") or "Flutterwave subaccount creation failed")
        account = body.get("data") or {}
        return {
            "provider_merchant_id": str(account.get("id") or ""),
            "subaccount_id": str(account.get("subaccount_id") or account.get("id") or ""),
            "settlement_status": "active",
            "verification_status": "pending",
            "currency": str(account.get("currency") or data.get("currency") or "NGN").upper(),
            "metadata": {"provider_account": account},
        }

    async def resolve_settlement_configuration(self, data: dict[str, Any]) -> dict[str, Any]:
        merchant_id = data.get("provider_merchant_id") or data.get("subaccount_id")
        if not merchant_id:
            return data
        secret = self._require_secret(self.secret_key, "secret key")
        body = await self._request("GET", f"/v3/subaccounts/{merchant_id}", headers={"Authorization": f"Bearer {secret}"})
        if body.get("status") != "success":
            raise PaymentVerificationError(body.get("message") or "Flutterwave subaccount lookup failed")
        account = body.get("data") or {}
        return {
            **data,
            "provider_merchant_id": str(account.get("id") or data.get("provider_merchant_id") or ""),
            "subaccount_id": str(account.get("subaccount_id") or account.get("id") or data.get("subaccount_id") or ""),
            "settlement_status": "active",
            "verification_status": "pending",
            "currency": str(account.get("currency") or data.get("currency") or "NGN").upper(),
            "metadata": {"provider_account": account},
        }

    @staticmethod
    def _map_status(status: Any) -> PaymentStatus:
        return PaymentStatus.SUCCESS if status == "successful" else PaymentStatus.FAILED if status in {"failed", "cancelled"} else PaymentStatus.PENDING

    @staticmethod
    def _map_refund_status(status: Any) -> PaymentRefundStatus:
        return PaymentRefundStatus.SUCCESS if status in {"completed", "successful", "success"} else PaymentRefundStatus.FAILED if status == "failed" else PaymentRefundStatus.PROCESSING


class MonnifyPaymentProvider(HTTPPaymentProvider):
    code = PaymentProviderCode.MONNIFY

    def __init__(self, *, api_key: str | None, secret_key: str | None, contract_code: str | None, base_url: str, webhook_secret: str | None = None, client: httpx.AsyncClient | None = None) -> None:
        super().__init__(base_url=base_url, secret_key=secret_key, webhook_secret=webhook_secret or secret_key, client=client)
        self.api_key = api_key
        self.contract_code = contract_code

    async def _access_token(self) -> str:
        api_key = self._require_secret(self.api_key, "api key")
        secret = self._require_secret(self.secret_key, "secret key")
        credentials = base64.b64encode(f"{api_key}:{secret}".encode()).decode()
        body = await self._request("POST", "/api/v1/auth/login", headers={"Authorization": f"Basic {credentials}"})
        token = ((body.get("responseBody") or {}).get("accessToken"))
        if not token:
            raise PaymentProviderUnavailable("Monnify access token was not returned")
        return token

    async def initialize_payment(self, request: PaymentInitializationRequest) -> PaymentInitializationResult:
        contract_code = self._require_secret(self.contract_code, "contract code")
        token = await self._access_token()
        payload = {
            "amount": float(request.amount),
            "customerEmail": request.customer.email or "customer@bizflow.local",
            "customerName": request.customer.name,
            "paymentReference": request.reference,
            "paymentDescription": request.metadata.get("description") or "BizFlow payment",
            "currencyCode": request.currency.upper(),
            "contractCode": contract_code,
            "redirectUrl": request.callback_url,
            "paymentMethods": ["CARD"] if request.method == PaymentMethod.CARD else ["ACCOUNT_TRANSFER"],
            "metadata": request.metadata,
        }
        settlement = request.settlement_config or {}
        subaccount_id = settlement.get("subaccount_id")
        split_percentage = _metadata(settlement).get("split_percentage")
        if subaccount_id and split_percentage is not None:
            payload["incomeSplitConfig"] = [{
                "subAccountCode": subaccount_id,
                "splitPercentage": float(split_percentage),
                "feePercentage": float(_metadata(settlement).get("fee_percentage") or 0),
            }]
        body = await self._request("POST", "/api/v1/merchant/transactions/init-transaction", headers={"Authorization": f"Bearer {token}"}, json_body=payload)
        if not body.get("requestSuccessful"):
            raise PaymentInitializationError(body.get("responseMessage") or "Monnify initialization failed")
        data = body.get("responseBody") or {}
        return PaymentInitializationResult(
            provider=self.code,
            provider_reference=data.get("transactionReference") or request.reference,
            checkout_url=data.get("checkoutUrl"),
            expires_at=datetime.now(timezone.utc) + timedelta(minutes=40),
            raw=body,
        )

    async def initialize_bank_transfer(self, request: PaymentInitializationRequest) -> PaymentInitializationResult:
        return await self.initialize_payment(request)

    async def verify_payment(self, reference: str) -> PaymentVerificationResult:
        token = await self._access_token()
        body = await self._request("GET", f"/api/v2/transactions/{reference}", headers={"Authorization": f"Bearer {token}"})
        if not body.get("requestSuccessful"):
            raise PaymentVerificationError(body.get("responseMessage") or "Monnify verification failed")
        data = body.get("responseBody") or {}
        return PaymentVerificationResult(
            provider=self.code,
            provider_reference=data.get("transactionReference") or reference,
            internal_reference=data.get("paymentReference") or reference,
            status=self._map_status(data.get("paymentStatus")),
            amount=_decimal(data.get("amountPaid") or data.get("amount")),
            currency=str(data.get("currencyCode") or "NGN").upper(),
            paid_at=_parse_datetime(data.get("paidOn") or data.get("createdOn")),
            raw=body,
        )

    async def refund_payment(self, reference: str, amount: Decimal | None = None) -> PaymentRefundResult:
        token = await self._access_token()
        refund_reference = f"RF-{uuid4().hex.upper()}"
        payload = {
            "transactionReference": reference,
            "refundReference": refund_reference,
            "refundAmount": float(amount or Decimal("0")),
            "refundReason": "BizFlow refund",
            "customerNote": "Refund",
        }
        body = await self._request("POST", "/api/v1/refunds/initiate-refund", headers={"Authorization": f"Bearer {token}"}, json_body=payload)
        if not body.get("requestSuccessful"):
            raise PaymentVerificationError(body.get("responseMessage") or "Monnify refund failed")
        data = body.get("responseBody") or {}
        return PaymentRefundResult(
            provider=self.code,
            refund_reference=data.get("refundReference") or refund_reference,
            provider_reference=data.get("transactionReference") or reference,
            internal_reference=reference,
            status=self._map_refund_status(data.get("refundStatus")),
            amount=_decimal(data.get("refundAmount") or amount or 0),
            currency="NGN",
            raw=body,
        )

    async def get_transaction(self, reference: str) -> PaymentVerificationResult:
        return await self.verify_payment(reference)

    async def verify_webhook(self, headers: Mapping[str, str], body: bytes) -> NormalizedWebhookEvent:
        secret = self._require_secret(self.webhook_secret, "webhook secret")
        expected = hmac.new(secret.encode(), body, hashlib.sha512).hexdigest()
        payload = self._load_signed_payload(headers, body, "monnify-signature", expected)
        data = payload.get("eventData") or {}
        return NormalizedWebhookEvent(
            provider=self.code,
            event_id=str(data.get("transactionReference") or data.get("paymentReference") or payload.get("eventType")),
            event_type=str(payload.get("eventType") or "unknown"),
            internal_reference=data.get("paymentReference"),
            provider_reference=data.get("transactionReference"),
            status=self._map_status(data.get("paymentStatus")),
            amount=_decimal(data.get("amountPaid") or data.get("amount")) if (data.get("amountPaid") is not None or data.get("amount") is not None) else None,
            currency=str(data.get("currencyCode") or "NGN").upper(),
            occurred_at=_parse_datetime(data.get("paidOn") or data.get("transactionTime")),
            raw=payload,
        )

    async def create_or_register_merchant_account(self, data: dict[str, Any]) -> dict[str, Any]:
        token = await self._access_token()
        metadata = _metadata(data)
        payload = [{
            "currencyCode": (data.get("currency") or "NGN").upper(),
            "bankCode": data["bank_code"],
            "accountNumber": data["account_number"],
            "email": data.get("contact_email"),
            "defaultSplitPercentage": str(data.get("split_value") or metadata.get("split_percentage") or metadata.get("default_split_percentage") or 0),
        }]
        body = await self._request("POST", "/api/v1/sub-accounts", headers={"Authorization": f"Bearer {token}"}, json_body=payload)
        if not body.get("requestSuccessful"):
            raise PaymentInitializationError(body.get("responseMessage") or "Monnify subaccount creation failed")
        accounts = body.get("responseBody") or []
        account = accounts[0] if accounts else {}
        return {
            "provider_merchant_id": account.get("settlementProfileCode"),
            "subaccount_id": account.get("subAccountCode"),
            "settlement_status": "active",
            "verification_status": "verified" if account.get("accountName") else "pending",
            "currency": str(account.get("currencyCode") or data.get("currency") or "NGN").upper(),
            "metadata": {"provider_account": account, "split_percentage": payload[0]["defaultSplitPercentage"]},
        }

    async def resolve_settlement_configuration(self, data: dict[str, Any]) -> dict[str, Any]:
        subaccount_id = data.get("subaccount_id")
        if not subaccount_id:
            return data
        token = await self._access_token()
        body = await self._request("GET", "/api/v1/sub-accounts", headers={"Authorization": f"Bearer {token}"})
        if not body.get("requestSuccessful"):
            raise PaymentVerificationError(body.get("responseMessage") or "Monnify subaccount lookup failed")
        accounts = body.get("responseBody") or []
        account = next((item for item in accounts if item.get("subAccountCode") == subaccount_id), {})
        return {
            **data,
            "provider_merchant_id": account.get("settlementProfileCode") or data.get("provider_merchant_id"),
            "subaccount_id": account.get("subAccountCode") or subaccount_id,
            "settlement_status": "active" if account else data.get("settlement_status", "pending"),
            "verification_status": "verified" if account.get("accountName") else data.get("verification_status", "pending"),
            "currency": str(account.get("currencyCode") or data.get("currency") or "NGN").upper(),
            "metadata": {"provider_account": account} if account else data.get("metadata", {}),
        }

    @staticmethod
    def _map_status(status: Any) -> PaymentStatus:
        return PaymentStatus.SUCCESS if status == "PAID" else PaymentStatus.FAILED if status in {"FAILED", "EXPIRED", "CANCELLED"} else PaymentStatus.PENDING

    @staticmethod
    def _map_refund_status(status: Any) -> PaymentRefundStatus:
        return PaymentRefundStatus.SUCCESS if status == "COMPLETED" else PaymentRefundStatus.FAILED if status == "FAILED" else PaymentRefundStatus.PROCESSING
