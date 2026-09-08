"""Integrations module enumerations."""
from enum import Enum


class IntegrationType(str, Enum):
    """Integration types."""

    PAYMENT = "payment"
    EMAIL = "email"
    SMS = "sms"
    CRM = "crm"
    ERP = "erp"
    ECOMMERCE = "ecommerce"
    MARKETING = "marketing"
    ANALYTICS = "analytics"
    STORAGE = "storage"
    AI = "ai"
    AUTHENTICATION = "authentication"
    WEBHOOK = "webhook"
    OTHER = "other"


SUPPORTED_PROVIDERS: dict[IntegrationType, set[str]] = {
    IntegrationType.PAYMENT: {
        "stripe",
        "paystack",
        "flutterwave",
        "monnify",
        "adyen",
        "square",
    },
    IntegrationType.EMAIL: {"sendgrid", "mailgun", "postmark", "resend", "ses"},
    IntegrationType.SMS: {"twilio", "termii", "africastalking"},
    IntegrationType.CRM: {"hubspot", "salesforce", "zoho"},
    IntegrationType.ERP: {"quickbooks", "xero", "netsuite"},
    IntegrationType.ECOMMERCE: {"shopify", "woocommerce"},
    IntegrationType.MARKETING: {"mailchimp", "hubspot"},
    IntegrationType.ANALYTICS: {"google_analytics", "mixpanel", "segment"},
    IntegrationType.STORAGE: {"s3", "gcs", "azure_blob"},
    IntegrationType.AI: {"openai", "gemini", "anthropic"},
    IntegrationType.AUTHENTICATION: {"google", "microsoft", "github", "okta", "auth0"},
    IntegrationType.WEBHOOK: {"generic"},
    IntegrationType.OTHER: set(),
}


class IntegrationStatus(str, Enum):
    """Integration status states."""

    ACTIVE = "active"
    INACTIVE = "inactive"
    ERROR = "error"
    PENDING = "pending"
    CONFIGURED = "configured"
    DISABLED = "disabled"


class WebhookEvent(str, Enum):
    """Webhook event types."""

    # Sales events
    ORDER_CREATED = "order.created"
    ORDER_UPDATED = "order.updated"
    ORDER_CANCELLED = "order.cancelled"
    ORDER_SHIPPED = "order.shipped"
    ORDER_DELIVERED = "order.delivered"

    # Invoice events
    INVOICE_CREATED = "invoice.created"
    INVOICE_PAID = "invoice.paid"
    INVOICE_OVERDUE = "invoice.overdue"

    # Customer events
    CUSTOMER_CREATED = "customer.created"
    CUSTOMER_UPDATED = "customer.updated"

    # Product events
    PRODUCT_CREATED = "product.created"
    PRODUCT_UPDATED = "product.updated"
    PRODUCT_LOW_STOCK = "product.low_stock"

    # Inventory events
    INVENTORY_UPDATED = "inventory.updated"
    STOCK_TRANSFER_COMPLETED = "stock_transfer.completed"

    # Payment events
    PAYMENT_RECEIVED = "payment.received"
    PAYMENT_REFUNDED = "payment.refunded"

    # System events
    SYSTEM_ALERT = "system.alert"
    SYSTEM_ERROR = "system.error"


class WebhookDeliveryStatus(str, Enum):
    """Webhook delivery status."""

    PENDING = "pending"
    DELIVERED = "delivered"
    FAILED = "failed"
    RETRYING = "retrying"
    EXPIRED = "expired"


class OAuthProvider(str, Enum):
    """OAuth provider types."""

    GOOGLE = "google"
    MICROSOFT = "microsoft"
    GITHUB = "github"
    STRIPE = "stripe"
    SALESFORCE = "salesforce"
    SHOPIFY = "shopify"
    OTHER = "other"
