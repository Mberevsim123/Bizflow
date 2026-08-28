"""Common enumerations used across the application.

Prefer enums over string literals for type safety and consistency.
"""
from enum import Enum


class AccountStatus(str, Enum):
    """User account lifecycle states."""

    ACTIVE = "active"
    INACTIVE = "inactive"
    SUSPENDED = "suspended"
    PENDING_VERIFICATION = "pending_verification"
    DEACTIVATED = "deactivated"


class PhoneVerificationStatus(str, Enum):
    """Phone verification states."""

    UNVERIFIED = "unverified"
    PENDING = "pending"
    VERIFIED = "verified"
    FAILED = "failed"


class LoginMethod(str, Enum):
    """Supported login methods."""

    EMAIL = "email"
    PHONE = "phone"
    EMAIL_OR_PHONE = "email_or_phone"
    OAUTH_GOOGLE = "oauth_google"
    OAUTH_GITHUB = "oauth_github"
    OAUTH_MICROSOFT = "oauth_microsoft"
    SAML = "saml"
    SSO = "sso"


class OrganizationStatus(str, Enum):
    """Organization lifecycle states."""

    ACTIVE = "active"
    INACTIVE = "inactive"
    SUSPENDED = "suspended"
    TRIAL = "trial"
    CANCELLED = "cancelled"


class ProductStatus(str, Enum):
    """Product lifecycle states."""

    ACTIVE = "active"
    INACTIVE = "inactive"
    DRAFT = "draft"
    DISCONTINUED = "discontinued"


class OrderStatus(str, Enum):
    """Sales order lifecycle states."""

    DRAFT = "draft"
    PENDING = "pending"
    CONFIRMED = "confirmed"
    PROCESSING = "processing"
    SHIPPED = "shipped"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"
    RETURNED = "returned"


class InventoryMovementType(str, Enum):
    """Types of inventory movements."""

    INBOUND = "inbound"
    OUTBOUND = "outbound"
    ADJUSTMENT = "adjustment"
    TRANSFER_IN = "transfer_in"
    TRANSFER_OUT = "transfer_out"
    RETURN = "return"
    COUNT_ADJUSTMENT = "count_adjustment"
    RECEIPT = "receipt"
    SHIPMENT = "shipment"


class InventoryMovementStatus(str, Enum):
    """Status of inventory movements."""

    PENDING = "pending"
    APPROVED = "approved"
    COMPLETED = "completed"
    REJECTED = "rejected"
    CANCELLED = "cancelled"


class StockReservationStatus(str, Enum):
    """Status of stock reservations."""

    PENDING = "pending"
    CONFIRMED = "confirmed"
    FULFILLED = "fulfilled"
    PARTIALLY_FULFILLED = "partially_fulfilled"
    CANCELLED = "cancelled"
    EXPIRED = "expired"


class StockTransferStatus(str, Enum):
    """Status of stock transfers."""

    PENDING = "pending"
    APPROVED = "approved"
    SHIPPED = "shipped"
    RECEIVED = "received"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class InventoryCountStatus(str, Enum):
    """Status of inventory counts."""

    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class AuditAction(str, Enum):
    """Types of audit actions."""

    CREATE = "create"
    READ = "read"
    UPDATE = "update"
    DELETE = "delete"
    LOGIN = "login"
    LOGOUT = "logout"
    EXPORT = "export"
    IMPORT = "import"
    APPROVE = "approve"
    REJECT = "reject"


class SubscriptionStatus(str, Enum):
    """Subscription lifecycle states."""

    ACTIVE = "active"
    TRIALING = "trialing"
    PAST_DUE = "past_due"
    CANCELLED = "cancelled"
    UNPAID = "unpaid"
    PAUSED = "paused"


class SubscriptionPlan(str, Enum):
    """Available SaaS subscription plans."""

    FREE = "free"
    STARTER = "starter"
    PROFESSIONAL = "professional"
    ENTERPRISE = "enterprise"


class CustomerType(str, Enum):
    """Types of customers."""

    BUSINESS = "business"
    INDIVIDUAL = "individual"
    NON_PROFIT = "non_profit"
    GOVERNMENT = "government"


class CustomerStatus(str, Enum):
    """Customer status states."""

    ACTIVE = "active"
    INACTIVE = "inactive"
    LEAD = "lead"
    PROSPECT = "prospect"
    CHURNED = "churned"


class LeadStatus(str, Enum):
    """Lead lifecycle states."""

    NEW = "new"
    CONTACTED = "contacted"
    QUALIFIED = "qualified"
    UNQUALIFIED = "unqualified"
    CONVERTED = "converted"
    LOST = "lost"


class LeadSource(str, Enum):
    """Lead source types."""

    WEBSITE = "website"
    REFERRAL = "referral"
    SOCIAL_MEDIA = "social_media"
    EMAIL_CAMPAIGN = "email_campaign"
    EVENT = "event"
    COLD_CALL = "cold_call"
    ADVERTISEMENT = "advertisement"
    PARTNER = "partner"
    OTHER = "other"


class OpportunityStage(str, Enum):
    """Sales pipeline stages."""

    PROSPECTING = "prospecting"
    QUALIFICATION = "qualification"
    NEEDS_ANALYSIS = "needs_analysis"
    VALUE_PROPOSITION = "value_proposition"
    DECISION_MAKER = "decision_maker"
    PROPOSAL = "proposal"
    NEGOTIATION = "negotiation"
    CLOSING = "closing"
    CLOSED_WON = "closed_won"
    CLOSED_LOST = "closed_lost"


class CommunicationType(str, Enum):
    """Communication types."""

    EMAIL = "email"
    PHONE_CALL = "phone_call"
    MEETING = "meeting"
    SMS = "sms"
    LETTER = "letter"
    NOTE = "note"
    TASK = "task"
    OTHER = "other"


class CommunicationDirection(str, Enum):
    """Communication direction."""

    INBOUND = "inbound"
    OUTBOUND = "outbound"


class ActivityType(str, Enum):
    """Activity/Task types."""

    CALL = "call"
    EMAIL = "email"
    MEETING = "meeting"
    TASK = "task"
    REMINDER = "reminder"
    FOLLOW_UP = "follow_up"
    DEMO = "demo"
    PRESENTATION = "presentation"
    REVIEW = "review"
    OTHER = "other"


class ActivityStatus(str, Enum):
    """Activity status states."""

    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    DEFERRED = "deferred"


class PaymentTerms(str, Enum):
    """Payment terms."""

    NET_15 = "net_15"
    NET_30 = "net_30"
    NET_45 = "net_45"
    NET_60 = "net_60"
    DUE_ON_RECEIPT = "due_on_receipt"
    COD = "cod"
    PREPAID = "prepaid"
    LETTER_OF_CREDIT = "letter_of_credit"


class SalesOrderStatus(str, Enum):
    """Sales order lifecycle states."""

    DRAFT = "draft"
    PENDING = "pending"
    CONFIRMED = "confirmed"
    PROCESSING = "processing"
    PARTIALLY_SHIPPED = "partially_shipped"
    SHIPPED = "shipped"
    DELIVERED = "delivered"
    PARTIALLY_INVOICED = "partially_invoiced"
    INVOICED = "invoiced"
    CANCELLED = "cancelled"
    RETURNED = "returned"


class SalesQuotationStatus(str, Enum):
    """Sales quotation lifecycle states."""

    DRAFT = "draft"
    SENT = "sent"
    EXPIRED = "expired"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    CONVERTED = "converted"
    CANCELLED = "cancelled"


class InvoiceStatus(str, Enum):
    """Invoice lifecycle states."""

    DRAFT = "draft"
    SENT = "sent"
    PAID = "paid"
    PARTIALLY_PAID = "partially_paid"
    OVERDUE = "overdue"
    CANCELLED = "cancelled"
    REFUNDED = "refunded"


class FulfillmentStatus(str, Enum):
    """Order fulfillment status."""

    PENDING = "pending"
    PROCESSING = "processing"
    PICKING = "picking"
    PACKING = "packing"
    SHIPPED = "shipped"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"
    PARTIALLY_SHIPPED = "partially_shipped"


class DiscountType(str, Enum):
    """Discount calculation types."""

    PERCENTAGE = "percentage"
    FIXED = "fixed"


class TaxCalculationType(str, Enum):
    """Tax calculation types."""

    EXCLUSIVE = "exclusive"
    INCLUSIVE = "inclusive"


class RequisitionStatus(str, Enum):
    """Purchase requisition lifecycle states."""

    DRAFT = "draft"
    PENDING_APPROVAL = "pending_approval"
    APPROVED = "approved"
    REJECTED = "rejected"
    CONVERTED = "converted"
    CANCELLED = "cancelled"


class PurchaseOrderStatus(str, Enum):
    """Purchase order lifecycle states."""

    DRAFT = "draft"
    PENDING_APPROVAL = "pending_approval"
    APPROVED = "approved"
    SENT = "sent"
    ACKNOWLEDGED = "acknowledged"
    PARTIALLY_RECEIVED = "partially_received"
    RECEIVED = "received"
    CANCELLED = "cancelled"
    CLOSED = "closed"


class ReceiptStatus(str, Enum):
    """Goods receipt lifecycle states."""

    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    PARTIALLY_RECEIVED = "partially_received"


class ReturnStatus(str, Enum):
    """Purchase return lifecycle states."""

    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    RETURNED = "returned"
    CREDITED = "credited"
    CANCELLED = "cancelled"


class PurchaseOrderType(str, Enum):
    """Purchase order types."""

    STANDARD = "standard"
    DROP_SHIP = "drop_ship"
    CONSIGNMENT = "consignment"
    SERVICE = "service"


class AccountType(str, Enum):
    """Chart of accounts types."""

    ASSET = "asset"
    LIABILITY = "liability"
    EQUITY = "equity"
    REVENUE = "revenue"
    EXPENSE = "expense"
    COST_OF_GOODS_SOLD = "cost_of_goods_sold"
    OTHER_INCOME = "other_income"
    OTHER_EXPENSE = "other_expense"


class JournalEntryStatus(str, Enum):
    """Journal entry status."""

    DRAFT = "draft"
    POSTED = "posted"
    REVERSED = "reversed"
    CANCELLED = "cancelled"


class PaymentStatus(str, Enum):
    """Payment status for transactions, receivables, and payables."""

    PENDING = "pending"
    PROCESSING = "processing"
    PARTIALLY_PAID = "partially_paid"
    PAID = "paid"
    COMPLETED = "completed"
    OVERDUE = "overdue"
    FAILED = "failed"
    REFUNDED = "refunded"
    PARTIALLY_REFUNDED = "partially_refunded"
    CANCELLED = "cancelled"


class FinancialPeriodStatus(str, Enum):
    """Financial period status."""

    OPEN = "open"
    CLOSED = "closed"
    LOCKED = "locked"


class PaymentMethod(str, Enum):
    """Payment methods."""

    CASH = "cash"
    BANK_TRANSFER = "bank_transfer"
    CREDIT_CARD = "credit_card"
    DEBIT_CARD = "debit_card"
    CHECK = "check"
    ONLINE_PAYMENT = "online_payment"
    OTHER = "other"


class SortDirection(str, Enum):
    """Sort direction for queries."""

    ASC = "asc"
    DESC = "desc"