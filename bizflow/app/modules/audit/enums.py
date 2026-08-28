"""Audit module enumerations."""
from enum import Enum


class AuditAction(str, Enum):
    """Audit action types."""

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
    POST = "post"
    CANCEL = "cancel"
    SEND = "send"
    RECEIVE = "receive"
    PAY = "pay"
    REFUND = "refund"
    SYSTEM = "system"
    OTHER = "other"


class AuditEntityType(str, Enum):
    """Audit entity types."""

    USER = "user"
    ORGANIZATION = "organization"
    CUSTOMER = "customer"
    SUPPLIER = "supplier"
    PRODUCT = "product"
    CATEGORY = "category"
    INVENTORY = "inventory"
    SALES_ORDER = "sales_order"
    PURCHASE_ORDER = "purchase_order"
    INVOICE = "invoice"
    PAYMENT = "payment"
    QUOTATION = "quotation"
    RECEIPT = "receipt"
    ACCOUNT = "account"
    JOURNAL_ENTRY = "journal_entry"
    ROLE = "role"
    PERMISSION = "permission"
    SYSTEM = "system"
    OTHER = "other"