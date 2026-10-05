"""BizFlow Access module canonical permission system.

Centralized source of truth for platform permission definitions across all 14 BizFlow modules:
- identity, organization, crm, sales, inventory, finance, ai, purchasing,
  billing, access, catalog, audit, analysis, integration

Format: `module.resource.action` (lower snake_case).

Architectural Guarantees:
- Canonical Immutability: `code` is the globally unique, immutable authorization key.
- Managed Lifecycle Contract: Managed permissions cannot be renamed, modified, or deleted by tenants.
- Tenant & Business Size Independence: Definitions contain zero tenant, user, or business-profile context.
- Domain Boundary Integrity: Catalog owns product definitions. Organization owns branches AND
  warehouses (the physical/virtual location entities themselves — creation, addressing,
  lifecycle). Inventory owns stock: the movements, counts, and adjustments that happen inside
  a warehouse, referencing warehouse_id as a plain foreign reference, never as an owned entity.
  Analysis owns analytics/reporting.
- Zero Side-Effects: Contains no DB sessions, role assignments, or policy evaluation logic.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Sequence, Set, Tuple

# Canonical permission code format: lower_snake_case dot-delimited segments
PERMISSION_CODE_REGEX = re.compile(r"^[a-z0-9_]+(\.[a-z0-9_]+){2,3}$")


class PermissionValidationError(ValueError):
    """Raised when a permission definition or code violates canonical format invariants."""

    pass


class BizFlowModule(str, Enum):
    """The 14 canonical business modules of the BizFlow ecosystem."""

    IDENTITY = "identity"
    ORGANIZATION = "organization"
    ORG = "org"
    CRM = "crm"
    SALES = "sales"
    INVENTORY = "inventory"
    FINANCE = "finance"
    AI = "ai"
    PURCHASING = "purchasing"
    BILLING = "billing"
    PAYMENTS = "payments"
    ACCESS = "access"
    CATALOG = "catalog"
    AUDIT = "audit"
    ANALYTICS = "analytics"
    ANALYSIS = "analysis"
    INTEGRATION = "integration"
    RELIABILITY = "reliability"


@dataclass(frozen=True, slots=True)
class PermissionDefinition:
    """Immutable value object representing a platform permission definition."""

    module: str
    resource: str
    action: str
    description: str
    code: str = field(init=False)
    is_managed: bool = True

    def __post_init__(self) -> None:
        norm_module = self.module.strip().lower()
        norm_resource = self.resource.strip().lower()
        norm_action = self.action.strip().lower()

        if not norm_module or not norm_resource or not norm_action:
            raise PermissionValidationError(
                f"Invalid permission component: module='{self.module}', "
                f"resource='{self.resource}', action='{self.action}'. Components cannot be empty."
            )

        computed_code = f"{norm_module}.{norm_resource}.{norm_action}"
        if not PERMISSION_CODE_REGEX.match(computed_code):
            raise PermissionValidationError(
                f"Permission code '{computed_code}' violates canonical pattern 'module.resource.action'."
            )

        object.__setattr__(self, "module", norm_module)
        object.__setattr__(self, "resource", norm_resource)
        object.__setattr__(self, "action", norm_action)
        object.__setattr__(self, "code", computed_code)


class PermissionRegistry:
    """Centralized, in-memory capability catalog of all application permission definitions."""

    _permissions: Dict[str, PermissionDefinition] = {}

    @classmethod
    def register(
        cls,
        module: str | BizFlowModule,
        resource: str,
        action: str,
        description: str,
        is_managed: bool = True,
    ) -> PermissionDefinition:
        """Register a permission in the global catalog.

        Returns:
            The registered PermissionDefinition instance.
        """
        mod_str = module.value if isinstance(module, BizFlowModule) else str(module)
        definition = PermissionDefinition(
            module=mod_str,
            resource=resource,
            action=action,
            description=description,
            is_managed=is_managed,
        )

        if definition.code in cls._permissions:
            existing = cls._permissions[definition.code]
            if existing == definition:
                return existing
            raise PermissionValidationError(
                f"Permission code '{definition.code}' is already registered with conflicting metadata."
            )

        cls._permissions[definition.code] = definition
        return definition

    @classmethod
    def get(cls, code: str) -> PermissionDefinition | None:
        """Get a permission definition by its canonical code."""
        return cls._permissions.get(code.strip().lower())

    @classmethod
    def get_all(cls) -> Dict[str, PermissionDefinition]:
        """Get a copy of all registered permissions."""
        return cls._permissions.copy()

    @classmethod
    def get_by_module(cls, module: str | BizFlowModule) -> List[PermissionDefinition]:
        """Get all permissions belonging to a specific module."""
        mod_str = module.value if isinstance(module, BizFlowModule) else str(module).strip().lower()
        return [p for p in cls._permissions.values() if p.module == mod_str]

    @classmethod
    def get_by_resource(cls, module: str | BizFlowModule, resource: str) -> List[PermissionDefinition]:
        """Get all permissions for a specific resource within a module."""
        mod_str = module.value if isinstance(module, BizFlowModule) else str(module).strip().lower()
        norm_resource = resource.strip().lower()
        return [
            p for p in cls._permissions.values()
            if p.module == mod_str and p.resource == norm_resource
        ]

    @classmethod
    def get_codes(cls) -> Set[str]:
        """Get a set of all canonical permission codes."""
        return set(cls._permissions.keys())

    @classmethod
    def is_valid_code(cls, code: str) -> bool:
        """Check if a permission code exists in the catalog."""
        return code.strip().lower() in cls._permissions

    @classmethod
    def validate_codes(cls, codes: Sequence[str]) -> Tuple[Set[str], Set[str]]:
        """Validate a sequence of codes against the catalog.

        Returns:
            Tuple of (valid_codes, invalid_codes).
        """
        valid: Set[str] = set()
        invalid: Set[str] = set()
        for c in codes:
            norm = c.strip().lower()
            if norm in cls._permissions:
                valid.add(norm)
            else:
                invalid.add(c)
        return valid, invalid

    @classmethod
    def clear_registry_for_tests(cls) -> None:
        """Internal testing utility to reset the registry state."""
        cls._permissions.clear()


# ===== Canonical Permission Catalog Registration =====

def register_all_permissions() -> None:
    """Registers all system capabilities across all 14 BizFlow modules during startup."""

    # 1. Identity Module
    PermissionRegistry.register(BizFlowModule.IDENTITY, "user", "create", "Create user accounts")
    PermissionRegistry.register(BizFlowModule.IDENTITY, "user", "read", "View user profiles")
    PermissionRegistry.register(BizFlowModule.IDENTITY, "user", "update", "Update user details")
    PermissionRegistry.register(BizFlowModule.IDENTITY, "user", "delete", "Delete user accounts")
    PermissionRegistry.register(BizFlowModule.IDENTITY, "user", "manage", "Full user administration")

    # 2. Organization Module (Legacy & Canonical Aliases)
    PermissionRegistry.register(BizFlowModule.ORGANIZATION, "tenant", "read", "View organization settings")
    PermissionRegistry.register(BizFlowModule.ORGANIZATION, "tenant", "update", "Update organization details")
    PermissionRegistry.register(BizFlowModule.ORGANIZATION, "tenant", "delete", "Delete organization tenant")
    PermissionRegistry.register(BizFlowModule.ORGANIZATION, "tenant", "manage", "Full tenant administration")

    # Explicit Canonical org.* permission codes for Organization domain
    PermissionRegistry.register(BizFlowModule.ORG, "organization", "read", "View organization details")
    PermissionRegistry.register(BizFlowModule.ORG, "organization", "update", "Update organization details")
    PermissionRegistry.register(BizFlowModule.ORG, "organization", "switch", "Switch between organizations in the same business scope")
    PermissionRegistry.register(BizFlowModule.ORG, "organization", "delete", "Delete organization")

    PermissionRegistry.register(BizFlowModule.ORGANIZATION, "member", "add", "Add organization members")
    PermissionRegistry.register(BizFlowModule.ORGANIZATION, "member", "read", "View organization members")
    PermissionRegistry.register(BizFlowModule.ORGANIZATION, "member", "update", "Update member details")
    PermissionRegistry.register(BizFlowModule.ORGANIZATION, "member", "remove", "Remove organization members")
    PermissionRegistry.register(BizFlowModule.ORGANIZATION, "member", "manage", "Full member management")

    PermissionRegistry.register(BizFlowModule.ORG, "member", "read", "View organization members")
    PermissionRegistry.register(BizFlowModule.ORG, "member", "manage", "Manage organization members")

    PermissionRegistry.register(BizFlowModule.ORGANIZATION, "branch", "create", "Create business branches")
    PermissionRegistry.register(BizFlowModule.ORGANIZATION, "branch", "read", "View business branches")
    PermissionRegistry.register(BizFlowModule.ORGANIZATION, "branch", "update", "Update business branches")
    PermissionRegistry.register(BizFlowModule.ORGANIZATION, "branch", "delete", "Delete business branches")

    PermissionRegistry.register(BizFlowModule.ORG, "branch", "create", "Create business branches")
    PermissionRegistry.register(BizFlowModule.ORG, "branch", "read", "View business branches")
    PermissionRegistry.register(BizFlowModule.ORG, "branch", "update", "Update business branches")
    PermissionRegistry.register(BizFlowModule.ORG, "branch", "delete", "Delete business branches")

    PermissionRegistry.register(BizFlowModule.ORGANIZATION, "warehouse", "create", "Create warehouse facilities")
    PermissionRegistry.register(BizFlowModule.ORGANIZATION, "warehouse", "read", "View warehouse facilities")
    PermissionRegistry.register(BizFlowModule.ORGANIZATION, "warehouse", "update", "Update warehouse settings")
    PermissionRegistry.register(BizFlowModule.ORGANIZATION, "warehouse", "delete", "Delete warehouse facilities")

    PermissionRegistry.register(BizFlowModule.ORG, "warehouse", "create", "Create warehouse facilities")
    PermissionRegistry.register(BizFlowModule.ORG, "warehouse", "read", "View warehouse facilities")
    PermissionRegistry.register(BizFlowModule.ORG, "warehouse", "update", "Update warehouse settings")
    PermissionRegistry.register(BizFlowModule.ORG, "warehouse", "delete", "Delete warehouse facilities")

    # 3. CRM Module
    PermissionRegistry.register(BizFlowModule.CRM, "customer", "create", "Create CRM customer records")
    PermissionRegistry.register(BizFlowModule.CRM, "customer", "read", "View customer records")
    PermissionRegistry.register(BizFlowModule.CRM, "customer", "update", "Update customer details")
    PermissionRegistry.register(BizFlowModule.CRM, "customer", "delete", "Delete customer records")

    PermissionRegistry.register(BizFlowModule.CRM, "lead", "create", "Create sales leads")
    PermissionRegistry.register(BizFlowModule.CRM, "lead", "read", "View sales leads")
    PermissionRegistry.register(BizFlowModule.CRM, "lead", "update", "Update lead progress")
    PermissionRegistry.register(BizFlowModule.CRM, "lead", "delete", "Delete leads")
    PermissionRegistry.register(BizFlowModule.CRM, "lead", "convert", "Convert leads to customers")

    PermissionRegistry.register(BizFlowModule.CRM, "interaction", "log", "Log customer communications")
    PermissionRegistry.register(BizFlowModule.CRM, "interaction", "read", "View communication history")
    PermissionRegistry.register(BizFlowModule.CRM, "supplier", "create", "Create supplier records")
    PermissionRegistry.register(BizFlowModule.CRM, "supplier", "read", "View supplier records")
    PermissionRegistry.register(BizFlowModule.CRM, "supplier", "update", "Update supplier records")
    PermissionRegistry.register(BizFlowModule.CRM, "supplier", "delete", "Delete supplier records")
    PermissionRegistry.register(BizFlowModule.CRM, "contact", "create", "Create CRM contacts")
    PermissionRegistry.register(BizFlowModule.CRM, "contact", "read", "View CRM contacts")
    PermissionRegistry.register(BizFlowModule.CRM, "contact", "update", "Update CRM contacts")
    PermissionRegistry.register(BizFlowModule.CRM, "contact", "delete", "Delete CRM contacts")
    PermissionRegistry.register(BizFlowModule.CRM, "opportunity", "create", "Create opportunities")
    PermissionRegistry.register(BizFlowModule.CRM, "opportunity", "read", "View opportunities")
    PermissionRegistry.register(BizFlowModule.CRM, "opportunity", "update", "Update opportunities")
    PermissionRegistry.register(BizFlowModule.CRM, "opportunity", "win", "Mark opportunities as won")
    PermissionRegistry.register(BizFlowModule.CRM, "opportunity", "lose", "Mark opportunities as lost")
    PermissionRegistry.register(BizFlowModule.CRM, "opportunity", "delete", "Delete opportunities")
    PermissionRegistry.register(BizFlowModule.CRM, "communication", "create", "Create communications")
    PermissionRegistry.register(BizFlowModule.CRM, "communication", "read", "View communications")
    PermissionRegistry.register(BizFlowModule.CRM, "communication", "update", "Update communications")
    PermissionRegistry.register(BizFlowModule.CRM, "communication", "delete", "Delete communications")
    PermissionRegistry.register(BizFlowModule.CRM, "activity", "create", "Create activities")
    PermissionRegistry.register(BizFlowModule.CRM, "activity", "read", "View activities")
    PermissionRegistry.register(BizFlowModule.CRM, "activity", "update", "Update activities")
    PermissionRegistry.register(BizFlowModule.CRM, "activity", "complete", "Complete activities")
    PermissionRegistry.register(BizFlowModule.CRM, "activity", "delete", "Delete activities")
    PermissionRegistry.register(BizFlowModule.CRM, "note", "create", "Create notes")
    PermissionRegistry.register(BizFlowModule.CRM, "note", "read", "View notes")
    PermissionRegistry.register(BizFlowModule.CRM, "note", "update", "Update notes")
    PermissionRegistry.register(BizFlowModule.CRM, "note", "delete", "Delete notes")
    PermissionRegistry.register(BizFlowModule.CRM, "group", "create", "Create customer groups")
    PermissionRegistry.register(BizFlowModule.CRM, "group", "read", "View customer groups")
    PermissionRegistry.register(BizFlowModule.CRM, "group", "update", "Update customer groups")
    PermissionRegistry.register(BizFlowModule.CRM, "group", "delete", "Delete customer groups")
    PermissionRegistry.register(BizFlowModule.CRM, "segment", "create", "Create customer segments")
    PermissionRegistry.register(BizFlowModule.CRM, "segment", "read", "View customer segments")
    PermissionRegistry.register(BizFlowModule.CRM, "segment", "update", "Update customer segments")
    PermissionRegistry.register(BizFlowModule.CRM, "segment", "delete", "Delete customer segments")
    PermissionRegistry.register(BizFlowModule.CRM, "pipeline", "read", "View CRM pipeline summaries")

    # 4. Catalog Module
    PermissionRegistry.register(BizFlowModule.CATALOG, "product", "create", "Create product catalog items")
    PermissionRegistry.register(BizFlowModule.CATALOG, "product", "read", "View product catalog")
    PermissionRegistry.register(BizFlowModule.CATALOG, "product", "update", "Update catalog items")
    PermissionRegistry.register(BizFlowModule.CATALOG, "product", "delete", "Delete catalog items")

    PermissionRegistry.register(BizFlowModule.CATALOG, "category", "create", "Create product categories")
    PermissionRegistry.register(BizFlowModule.CATALOG, "category", "read", "View product categories")
    PermissionRegistry.register(BizFlowModule.CATALOG, "category", "update", "Update product categories")
    PermissionRegistry.register(BizFlowModule.CATALOG, "category", "delete", "Delete product categories")
    PermissionRegistry.register(BizFlowModule.CATALOG, "category", "manage", "Manage product categories")

    PermissionRegistry.register(BizFlowModule.CATALOG, "variant", "create", "Create product variants")
    PermissionRegistry.register(BizFlowModule.CATALOG, "variant", "read", "View product variants")
    PermissionRegistry.register(BizFlowModule.CATALOG, "variant", "update", "Update product variants")
    PermissionRegistry.register(BizFlowModule.CATALOG, "variant", "delete", "Delete product variants")

    PermissionRegistry.register(BizFlowModule.CATALOG, "price_list", "create", "Create price lists")
    PermissionRegistry.register(BizFlowModule.CATALOG, "price_list", "read", "View price lists")
    PermissionRegistry.register(BizFlowModule.CATALOG, "price_list", "update", "Manage pricing tiers")
    PermissionRegistry.register(BizFlowModule.CATALOG, "price_list", "delete", "Delete price lists")

    PermissionRegistry.register(BizFlowModule.CATALOG, "price_entry", "create", "Create price list entries")
    PermissionRegistry.register(BizFlowModule.CATALOG, "price_entry", "read", "View price list entries")
    PermissionRegistry.register(BizFlowModule.CATALOG, "price_entry", "update", "Update price list entries")
    PermissionRegistry.register(BizFlowModule.CATALOG, "price_entry", "delete", "Delete price list entries")
    PermissionRegistry.register(BizFlowModule.CATALOG, "price", "read", "View product prices")

    # 5. Inventory Module
    PermissionRegistry.register(BizFlowModule.INVENTORY, "stock", "read", "View physical stock levels")
    PermissionRegistry.register(BizFlowModule.INVENTORY, "stock", "adjust", "Perform stock level adjustments")
    PermissionRegistry.register(BizFlowModule.INVENTORY, "stock", "transfer", "Transfer stock between facilities")
    PermissionRegistry.register(BizFlowModule.INVENTORY, "stock", "manage", "Full inventory stock management")
    PermissionRegistry.register(BizFlowModule.INVENTORY, "movement", "create", "Create inventory movements")
    PermissionRegistry.register(BizFlowModule.INVENTORY, "movement", "read", "View inventory movements")
    PermissionRegistry.register(BizFlowModule.INVENTORY, "movement", "approve", "Approve inventory movements")
    PermissionRegistry.register(BizFlowModule.INVENTORY, "movement", "reject", "Reject inventory movements")
    PermissionRegistry.register(BizFlowModule.INVENTORY, "reservation", "create", "Create stock reservations")
    PermissionRegistry.register(BizFlowModule.INVENTORY, "reservation", "read", "View stock reservations")
    PermissionRegistry.register(BizFlowModule.INVENTORY, "reservation", "fulfill", "Fulfill stock reservations")
    PermissionRegistry.register(BizFlowModule.INVENTORY, "reservation", "cancel", "Cancel stock reservations")
    PermissionRegistry.register(BizFlowModule.INVENTORY, "transfer", "create", "Create stock transfers")
    PermissionRegistry.register(BizFlowModule.INVENTORY, "transfer", "read", "View stock transfers")
    PermissionRegistry.register(BizFlowModule.INVENTORY, "transfer", "approve", "Approve stock transfers")
    PermissionRegistry.register(BizFlowModule.INVENTORY, "transfer", "ship", "Ship stock transfers")
    PermissionRegistry.register(BizFlowModule.INVENTORY, "transfer", "receive", "Receive stock transfers")
    PermissionRegistry.register(BizFlowModule.INVENTORY, "count", "create", "Create inventory counts")
    PermissionRegistry.register(BizFlowModule.INVENTORY, "count", "read", "View inventory counts")
    PermissionRegistry.register(BizFlowModule.INVENTORY, "count", "start", "Start inventory counts")
    PermissionRegistry.register(BizFlowModule.INVENTORY, "count", "record", "Record inventory count quantities")
    PermissionRegistry.register(BizFlowModule.INVENTORY, "count", "complete", "Complete inventory counts")
    PermissionRegistry.register(BizFlowModule.INVENTORY, "alert", "read", "View inventory alerts")
    PermissionRegistry.register(BizFlowModule.INVENTORY, "alert", "resolve", "Resolve inventory alerts")

    # 6. Sales Module
    PermissionRegistry.register(BizFlowModule.SALES, "order", "create", "Create sales orders")
    PermissionRegistry.register(BizFlowModule.SALES, "order", "read", "View sales orders")
    PermissionRegistry.register(BizFlowModule.SALES, "order", "update", "Update sales orders")
    PermissionRegistry.register(BizFlowModule.SALES, "order", "approve", "Approve sales orders")
    PermissionRegistry.register(BizFlowModule.SALES, "order", "cancel", "Cancel sales orders")

    PermissionRegistry.register(BizFlowModule.SALES, "quote", "create", "Generate sales quotes")
    PermissionRegistry.register(BizFlowModule.SALES, "quote", "read", "View sales quotes")
    PermissionRegistry.register(BizFlowModule.SALES, "quote", "convert", "Convert quotes to orders")
    PermissionRegistry.register(BizFlowModule.SALES, "quotation", "create", "Create sales quotations")
    PermissionRegistry.register(BizFlowModule.SALES, "quotation", "read", "View sales quotations")
    PermissionRegistry.register(BizFlowModule.SALES, "quotation", "convert", "Convert sales quotations to orders")
    PermissionRegistry.register(BizFlowModule.SALES, "invoice", "create", "Create sales invoices")
    PermissionRegistry.register(BizFlowModule.SALES, "invoice", "read", "View sales invoices")
    PermissionRegistry.register(BizFlowModule.SALES, "invoice", "payment", "Record sales invoice payments")
    PermissionRegistry.register(BizFlowModule.SALES, "fulfillment", "create", "Create order fulfillments")
    PermissionRegistry.register(BizFlowModule.SALES, "fulfillment", "ship", "Ship order fulfillments")
    PermissionRegistry.register(BizFlowModule.SALES, "fulfillment", "deliver", "Mark order fulfillments delivered")
    PermissionRegistry.register(BizFlowModule.SALES, "summary", "read", "View sales summaries")

    # 7. Purchasing Module
    PermissionRegistry.register(BizFlowModule.PURCHASING, "vendor", "create", "Create vendor profiles")
    PermissionRegistry.register(BizFlowModule.PURCHASING, "vendor", "read", "View vendor profiles")
    PermissionRegistry.register(BizFlowModule.PURCHASING, "vendor", "update", "Update vendor profiles")

    PermissionRegistry.register(BizFlowModule.PURCHASING, "po", "create", "Create purchase orders")
    PermissionRegistry.register(BizFlowModule.PURCHASING, "po", "read", "View purchase orders")
    PermissionRegistry.register(BizFlowModule.PURCHASING, "po", "approve", "Approve purchase orders")
    PermissionRegistry.register(BizFlowModule.PURCHASING, "po", "receive", "Receive purchase goods")
    PermissionRegistry.register(BizFlowModule.PURCHASING, "requisition", "create", "Create purchase requisitions")
    PermissionRegistry.register(BizFlowModule.PURCHASING, "requisition", "read", "View purchase requisitions")
    PermissionRegistry.register(BizFlowModule.PURCHASING, "requisition", "update", "Update purchase requisitions")
    PermissionRegistry.register(BizFlowModule.PURCHASING, "requisition", "approve", "Approve purchase requisitions")
    PermissionRegistry.register(BizFlowModule.PURCHASING, "order", "create", "Create purchase orders")
    PermissionRegistry.register(BizFlowModule.PURCHASING, "order", "read", "View purchase orders")
    PermissionRegistry.register(BizFlowModule.PURCHASING, "order", "update", "Update purchase orders")
    PermissionRegistry.register(BizFlowModule.PURCHASING, "order", "approve", "Approve purchase orders")
    PermissionRegistry.register(BizFlowModule.PURCHASING, "order", "cancel", "Cancel purchase orders")
    PermissionRegistry.register(BizFlowModule.PURCHASING, "receipt", "create", "Create goods receipts")
    PermissionRegistry.register(BizFlowModule.PURCHASING, "receipt", "read", "View goods receipts")
    PermissionRegistry.register(BizFlowModule.PURCHASING, "return", "create", "Create purchase returns")
    PermissionRegistry.register(BizFlowModule.PURCHASING, "return", "read", "View purchase returns")
    PermissionRegistry.register(BizFlowModule.PURCHASING, "return", "approve", "Approve purchase returns")
    PermissionRegistry.register(BizFlowModule.PURCHASING, "return", "update", "Update purchase returns")
    PermissionRegistry.register(BizFlowModule.PURCHASING, "summary", "read", "View purchasing summaries")

    # 8. Finance Module
    PermissionRegistry.register(BizFlowModule.FINANCE, "account", "create", "Create financial accounts")
    PermissionRegistry.register(BizFlowModule.FINANCE, "account", "read", "View financial accounts")
    PermissionRegistry.register(BizFlowModule.FINANCE, "account", "update", "Update financial accounts")
    PermissionRegistry.register(BizFlowModule.FINANCE, "account", "delete", "Delete unused financial accounts")
    PermissionRegistry.register(BizFlowModule.FINANCE, "period", "create", "Create financial periods")
    PermissionRegistry.register(BizFlowModule.FINANCE, "period", "read", "View financial periods")
    PermissionRegistry.register(BizFlowModule.FINANCE, "period", "close", "Close financial periods")
    PermissionRegistry.register(BizFlowModule.FINANCE, "journal", "create", "Create journal entries")
    PermissionRegistry.register(BizFlowModule.FINANCE, "journal", "read", "View journal entries")
    PermissionRegistry.register(BizFlowModule.FINANCE, "journal", "post", "Post journal entries")
    PermissionRegistry.register(BizFlowModule.FINANCE, "journal", "cancel", "Cancel draft journal entries")
    PermissionRegistry.register(BizFlowModule.FINANCE, "receivable", "create", "Create receivables")
    PermissionRegistry.register(BizFlowModule.FINANCE, "receivable", "read", "View receivables")
    PermissionRegistry.register(BizFlowModule.FINANCE, "receivable", "pay", "Record receivable payments")
    PermissionRegistry.register(BizFlowModule.FINANCE, "payable", "create", "Create payables")
    PermissionRegistry.register(BizFlowModule.FINANCE, "payable", "read", "View payables")
    PermissionRegistry.register(BizFlowModule.FINANCE, "payable", "pay", "Record payable payments")
    PermissionRegistry.register(BizFlowModule.FINANCE, "report", "read", "View financial reports")
    PermissionRegistry.register(BizFlowModule.FINANCE, "invoice", "create", "Create customer invoices")
    PermissionRegistry.register(BizFlowModule.FINANCE, "invoice", "read", "View financial invoices")
    PermissionRegistry.register(BizFlowModule.FINANCE, "invoice", "approve", "Approve invoices for payment")

    PermissionRegistry.register(BizFlowModule.FINANCE, "transaction", "read", "View financial ledger transactions")
    PermissionRegistry.register(BizFlowModule.FINANCE, "transaction", "create", "Post manual ledger transactions")

    PermissionRegistry.register(BizFlowModule.FINANCE, "account", "reconcile", "Reconcile financial accounts")

    # 9. Billing Module
    PermissionRegistry.register(BizFlowModule.BILLING, "plan", "create", "Create subscription plans")
    PermissionRegistry.register(BizFlowModule.BILLING, "plan", "read", "View subscription plans")
    PermissionRegistry.register(BizFlowModule.BILLING, "plan", "update", "Update subscription plans")
    PermissionRegistry.register(BizFlowModule.BILLING, "plan", "delete", "Delete subscription plans")
    PermissionRegistry.register(BizFlowModule.BILLING, "subscription", "create", "Create customer subscriptions")
    PermissionRegistry.register(BizFlowModule.BILLING, "subscription", "read", "View customer subscriptions")
    PermissionRegistry.register(BizFlowModule.BILLING, "subscription", "update", "Update customer subscriptions")
    PermissionRegistry.register(BizFlowModule.BILLING, "subscription", "cancel", "Cancel customer subscriptions")
    PermissionRegistry.register(BizFlowModule.BILLING, "subscription", "pause", "Pause customer subscriptions")
    PermissionRegistry.register(BizFlowModule.BILLING, "subscription", "resume", "Resume customer subscriptions")
    PermissionRegistry.register(BizFlowModule.BILLING, "usage", "read", "View subscription usage")
    PermissionRegistry.register(BizFlowModule.BILLING, "usage", "track", "Track subscription usage")
    PermissionRegistry.register(BizFlowModule.BILLING, "invoice", "create", "Create billing invoices")
    PermissionRegistry.register(BizFlowModule.BILLING, "invoice", "read", "View billing invoices")
    PermissionRegistry.register(BizFlowModule.BILLING, "invoice", "send", "Send billing invoices")
    PermissionRegistry.register(BizFlowModule.BILLING, "payment", "create", "Record billing payments")
    PermissionRegistry.register(BizFlowModule.BILLING, "payment", "read", "View billing payments")
    PermissionRegistry.register(BizFlowModule.BILLING, "payment", "refund", "Refund billing payments")
    PermissionRegistry.register(BizFlowModule.BILLING, "payment_method", "manage", "Manage payment methods")
    PermissionRegistry.register(BizFlowModule.BILLING, "summary", "read", "View billing summaries")

    PermissionRegistry.register(BizFlowModule.PAYMENTS, "transaction", "create", "Create external payment transactions")
    PermissionRegistry.register(BizFlowModule.PAYMENTS, "transaction", "read", "View external payment transactions")
    PermissionRegistry.register(BizFlowModule.PAYMENTS, "transaction", "update", "Update external payment transaction state")
    PermissionRegistry.register(BizFlowModule.PAYMENTS, "config", "read", "View organization payment provider configuration")
    PermissionRegistry.register(BizFlowModule.PAYMENTS, "config", "manage", "Manage organization payment provider configuration")
    PermissionRegistry.register(BizFlowModule.PAYMENTS, "event", "read", "View payment provider events")
    PermissionRegistry.register(BizFlowModule.PAYMENTS, "reconciliation", "read", "View payment reconciliation runs")
    PermissionRegistry.register(BizFlowModule.PAYMENTS, "reconciliation", "run", "Run payment reconciliation")

    # 10. Access Module
    PermissionRegistry.register(BizFlowModule.ACCESS, "role", "create", "Create organization roles")
    PermissionRegistry.register(BizFlowModule.ACCESS, "role", "read", "View organization roles")
    PermissionRegistry.register(BizFlowModule.ACCESS, "role", "update", "Update organization roles")
    PermissionRegistry.register(BizFlowModule.ACCESS, "role", "delete", "Delete organization roles")
    PermissionRegistry.register(BizFlowModule.ACCESS, "role", "assign", "Assign roles to users")

    PermissionRegistry.register(BizFlowModule.ACCESS, "permission", "read", "View capability definitions")
    PermissionRegistry.register(BizFlowModule.ACCESS, "permission", "manage", "System permission management")

    # 10. Analytics Module
    PermissionRegistry.register(BizFlowModule.ANALYTICS, "data", "read", "View tenant analytics data")
    PermissionRegistry.register(BizFlowModule.ANALYTICS, "dashboard", "create", "Create analytics dashboards")
    PermissionRegistry.register(BizFlowModule.ANALYTICS, "dashboard", "read", "View analytics dashboards")
    PermissionRegistry.register(BizFlowModule.ANALYTICS, "dashboard", "update", "Update analytics dashboards")
    PermissionRegistry.register(BizFlowModule.ANALYTICS, "dashboard", "delete", "Delete analytics dashboards")
    PermissionRegistry.register(BizFlowModule.ANALYTICS, "widget", "create", "Create analytics dashboard widgets")
    PermissionRegistry.register(BizFlowModule.ANALYTICS, "widget", "update", "Update analytics dashboard widgets")
    PermissionRegistry.register(BizFlowModule.ANALYTICS, "widget", "delete", "Delete analytics dashboard widgets")
    PermissionRegistry.register(BizFlowModule.ANALYTICS, "report", "create", "Create analytics reports")
    PermissionRegistry.register(BizFlowModule.ANALYTICS, "report", "read", "View analytics reports")
    PermissionRegistry.register(BizFlowModule.ANALYTICS, "report", "update", "Update analytics reports")
    PermissionRegistry.register(BizFlowModule.ANALYTICS, "report", "delete", "Delete analytics reports")
    PermissionRegistry.register(BizFlowModule.ANALYTICS, "report", "generate", "Generate analytics reports")
    PermissionRegistry.register(BizFlowModule.ANALYTICS, "report", "export", "Export analytics reports")
    PermissionRegistry.register(BizFlowModule.ANALYTICS, "schedule", "create", "Create report schedules")
    PermissionRegistry.register(BizFlowModule.ANALYTICS, "schedule", "read", "View report schedules")
    PermissionRegistry.register(BizFlowModule.ANALYTICS, "schedule", "update", "Update report schedules")
    PermissionRegistry.register(BizFlowModule.ANALYTICS, "schedule", "delete", "Delete report schedules")

    # 10b. Legacy Analysis Permission Aliases
    PermissionRegistry.register(BizFlowModule.ANALYSIS, "report", "read", "View business analysis reports")
    PermissionRegistry.register(BizFlowModule.ANALYSIS, "report", "export", "Export analysis reports")
    PermissionRegistry.register(BizFlowModule.ANALYSIS, "dashboard", "configure", "Customize dashboard analytics")

    # 11. Audit Module
    PermissionRegistry.register(BizFlowModule.AUDIT, "log", "read", "View audit trails")
    PermissionRegistry.register(BizFlowModule.AUDIT, "log", "export", "Export audit trails")

    # 12. Integration Module
    PermissionRegistry.register(BizFlowModule.INTEGRATION, "integration", "create", "Create external provider integrations")
    PermissionRegistry.register(BizFlowModule.INTEGRATION, "integration", "read", "View external provider integrations")
    PermissionRegistry.register(BizFlowModule.INTEGRATION, "integration", "update", "Update external provider integrations")
    PermissionRegistry.register(BizFlowModule.INTEGRATION, "integration", "delete", "Delete external provider integrations")
    PermissionRegistry.register(BizFlowModule.INTEGRATION, "config", "read", "View integration configuration")
    PermissionRegistry.register(BizFlowModule.INTEGRATION, "config", "manage", "Manage integration configuration")
    PermissionRegistry.register(BizFlowModule.INTEGRATION, "health", "read", "View integration health")

    PermissionRegistry.register("integrations", "integration", "create", "Create external provider integrations")
    PermissionRegistry.register("integrations", "integration", "read", "View external provider integrations")
    PermissionRegistry.register("integrations", "integration", "update", "Update external provider integrations")
    PermissionRegistry.register("integrations", "integration", "delete", "Delete external provider integrations")
    PermissionRegistry.register("integrations", "config", "read", "View integration configuration")
    PermissionRegistry.register("integrations", "config", "manage", "Manage integration configuration")
    PermissionRegistry.register("integrations", "webhook", "create", "Create integration webhooks")
    PermissionRegistry.register("integrations", "webhook", "read", "View integration webhooks")
    PermissionRegistry.register("integrations", "webhook", "update", "Update integration webhooks")
    PermissionRegistry.register("integrations", "webhook", "delete", "Delete integration webhooks")
    PermissionRegistry.register("integrations", "webhook", "trigger", "Trigger integration webhooks")
    PermissionRegistry.register("integrations", "health", "read", "View integration health")

    PermissionRegistry.register(BizFlowModule.INTEGRATION, "webhook", "configure", "Configure outgoing webhooks")
    PermissionRegistry.register(BizFlowModule.INTEGRATION, "api_key", "create", "Generate API keys")
    PermissionRegistry.register(BizFlowModule.INTEGRATION, "api_key", "read", "View active API keys")
    PermissionRegistry.register(BizFlowModule.INTEGRATION, "api_key", "revoke", "Revoke API keys")

    # 13. AI Module
    PermissionRegistry.register(BizFlowModule.AI, "assistant", "use", "Interact with AI business assistant")
    PermissionRegistry.register(BizFlowModule.AI, "assistant", "configure", "Configure AI model parameters")

    PermissionRegistry.register(BizFlowModule.AI, "conversation", "create", "Create AI conversations")
    PermissionRegistry.register(BizFlowModule.AI, "conversation", "read", "View AI conversations and history")
    PermissionRegistry.register(BizFlowModule.AI, "conversation", "update", "Update AI conversation settings")
    PermissionRegistry.register(BizFlowModule.AI, "conversation", "archive", "Archive AI conversations")
    PermissionRegistry.register(BizFlowModule.AI, "conversation", "restore", "Restore archived AI conversations")
    PermissionRegistry.register(BizFlowModule.AI, "conversation", "delete", "Delete AI conversations")
    PermissionRegistry.register(BizFlowModule.AI, "conversation", "cleanup", "Clean up old AI conversations")

    PermissionRegistry.register(BizFlowModule.AI, "chat", "send", "Send chat messages to AI assistant")
    PermissionRegistry.register(BizFlowModule.AI, "query", "ask", "Ask business queries via AI")

    PermissionRegistry.register(BizFlowModule.AI, "file", "create", "Upload AI knowledge files")
    PermissionRegistry.register(BizFlowModule.AI, "file", "read", "View AI knowledge files")
    PermissionRegistry.register(BizFlowModule.AI, "file", "delete", "Delete AI knowledge files")
    PermissionRegistry.register(BizFlowModule.AI, "knowledge_base", "create", "Create AI knowledge bases")
    PermissionRegistry.register(BizFlowModule.AI, "knowledge_base", "read", "View AI knowledge bases")
    PermissionRegistry.register(BizFlowModule.AI, "rag", "read", "Retrieve AI knowledge-base context")
    PermissionRegistry.register(BizFlowModule.AI, "web_search", "execute", "Execute public web search through AI")

    PermissionRegistry.register(BizFlowModule.AI, "tools", "read", "List available AI tools")
    PermissionRegistry.register(BizFlowModule.AI, "tools", "execute", "Execute tools via AI assistant")
    PermissionRegistry.register(BizFlowModule.AI, "approval", "read", "View AI approval requests")
    PermissionRegistry.register(BizFlowModule.AI, "approval", "manage", "Approve or reject AI tool requests")

    PermissionRegistry.register(BizFlowModule.AI, "config", "create", "Create organization AI configurations")
    PermissionRegistry.register(BizFlowModule.AI, "config", "read", "View organization AI configurations")
    PermissionRegistry.register(BizFlowModule.AI, "config", "update", "Update organization AI configurations")
    PermissionRegistry.register(BizFlowModule.AI, "config", "delete", "Delete organization AI configurations")

    PermissionRegistry.register(BizFlowModule.AI, "usage", "read", "View organization AI usage metrics")
    PermissionRegistry.register(BizFlowModule.AI, "health", "read", "View AI provider health status")
    PermissionRegistry.register(BizFlowModule.AI, "insights", "read", "View AI-generated business insights")

    # 14. Reliability Module
    PermissionRegistry.register(BizFlowModule.RELIABILITY, "signal", "ingest", "Ingest observability reliability signals")
    PermissionRegistry.register(BizFlowModule.RELIABILITY, "signal", "read", "View reliability observability signals")
    PermissionRegistry.register(BizFlowModule.RELIABILITY, "incident", "read", "View correlated reliability incidents")
    PermissionRegistry.register(BizFlowModule.RELIABILITY, "incident", "manage", "Acknowledge and resolve reliability incidents")
    PermissionRegistry.register(BizFlowModule.RELIABILITY, "agent", "run", "Run Reliability Agent diagnosis workflows")
    PermissionRegistry.register(BizFlowModule.RELIABILITY, "agent", "read", "View Reliability Agent diagnosis outputs")
    PermissionRegistry.register(BizFlowModule.RELIABILITY, "pr", "create", "Prepare Reliability Agent pull requests")
    PermissionRegistry.register(BizFlowModule.RELIABILITY, "pr", "read", "View Reliability Agent pull request automation output")
    PermissionRegistry.register(BizFlowModule.RELIABILITY, "runbook", "read", "View controlled self-healing runbooks and executions")
    PermissionRegistry.register(BizFlowModule.RELIABILITY, "runbook", "execute", "Execute registered controlled self-healing runbooks")


# ===== Standard Operating Profile Role Templates =====

class RoleTemplate:
    """Canonical role templates for system roles and business operating profiles."""

    @staticmethod
    def get_system_roles() -> Dict[str, List[str]]:
        """System-wide global template roles (organization_id = NULL)."""
        return {
            "system_admin": [
                "identity.user.manage",
                "organization.tenant.manage",
                "org.organization.read",
                "org.organization.update",
                "org.organization.switch",
                "org.organization.delete",
                "organization.member.manage",
                "org.member.manage",
                "access.role.assign",
                "access.permission.manage",
                "audit.log.read",
                "audit.log.export",
                "analysis.report.read",
                "billing.subscription.update",
                "payments.transaction.read",
                "payments.config.manage",
                "payments.event.read",
            ],
        }

    @staticmethod
    def get_organization_roles() -> Dict[str, List[str]]:
        """Default tenant role templates across standard operating profiles."""
        return {
            "owner": [
                "organization.tenant.manage",
                "org.organization.read",
                "org.organization.update",
                "org.organization.switch",
                "org.organization.delete",
                "organization.member.manage",
                "org.member.read",
                "org.member.manage",
                "organization.branch.create",
                "organization.branch.read",
                "organization.branch.update",
                "organization.branch.delete",
                "org.branch.create",
                "org.branch.read",
                "org.branch.update",
                "org.branch.delete",
                "organization.warehouse.create",
                "organization.warehouse.read",
                "organization.warehouse.update",
                "organization.warehouse.delete",
                "org.warehouse.create",
                "org.warehouse.read",
                "org.warehouse.update",
                "org.warehouse.delete",
                "crm.customer.create",
                "crm.customer.read",
                "crm.customer.update",
                "crm.customer.delete",
                "crm.lead.create",
                "crm.lead.read",
                "crm.lead.update",
                "crm.lead.delete",
                "crm.lead.convert",
                "crm.supplier.create",
                "crm.supplier.read",
                "crm.supplier.update",
                "crm.supplier.delete",
                "crm.contact.create",
                "crm.contact.read",
                "crm.contact.update",
                "crm.contact.delete",
                "crm.opportunity.create",
                "crm.opportunity.read",
                "crm.opportunity.update",
                "crm.opportunity.win",
                "crm.opportunity.lose",
                "crm.opportunity.delete",
                "crm.communication.create",
                "crm.communication.read",
                "crm.communication.update",
                "crm.communication.delete",
                "crm.activity.create",
                "crm.activity.read",
                "crm.activity.update",
                "crm.activity.complete",
                "crm.activity.delete",
                "crm.note.create",
                "crm.note.read",
                "crm.note.update",
                "crm.note.delete",
                "crm.group.create",
                "crm.group.read",
                "crm.group.update",
                "crm.group.delete",
                "crm.segment.create",
                "crm.segment.read",
                "crm.segment.update",
                "crm.segment.delete",
                "crm.pipeline.read",
                "catalog.product.create",
                "catalog.product.read",
                "catalog.product.update",
                "catalog.product.delete",
                "catalog.category.create",
                "catalog.category.read",
                "catalog.category.update",
                "catalog.category.delete",
                "catalog.category.manage",
                "catalog.variant.create",
                "catalog.variant.read",
                "catalog.variant.update",
                "catalog.variant.delete",
                "catalog.price_list.create",
                "catalog.price_list.read",
                "catalog.price_list.update",
                "catalog.price_list.delete",
                "catalog.price_entry.create",
                "catalog.price_entry.read",
                "catalog.price_entry.update",
                "catalog.price_entry.delete",
                "catalog.price.read",
                "inventory.stock.manage",
                "inventory.stock.read",
                "inventory.stock.adjust",
                "inventory.movement.create",
                "inventory.movement.read",
                "inventory.movement.approve",
                "inventory.movement.reject",
                "inventory.reservation.create",
                "inventory.reservation.read",
                "inventory.reservation.fulfill",
                "inventory.reservation.cancel",
                "inventory.transfer.create",
                "inventory.transfer.read",
                "inventory.transfer.approve",
                "inventory.transfer.ship",
                "inventory.transfer.receive",
                "inventory.count.create",
                "inventory.count.read",
                "inventory.count.start",
                "inventory.count.record",
                "inventory.count.complete",
                "inventory.alert.read",
                "inventory.alert.resolve",
                "sales.order.create",
                "sales.order.read",
                "sales.order.update",
                "sales.order.approve",
                "sales.order.cancel",
                "sales.quotation.create",
                "sales.quotation.read",
                "sales.quotation.convert",
                "sales.invoice.create",
                "sales.invoice.read",
                "sales.invoice.payment",
                "sales.fulfillment.create",
                "sales.fulfillment.ship",
                "sales.fulfillment.deliver",
                "sales.summary.read",
                "purchasing.vendor.create",
                "purchasing.vendor.read",
                "purchasing.vendor.update",
                "purchasing.po.create",
                "purchasing.po.read",
                "purchasing.po.approve",
                "purchasing.po.receive",
                "purchasing.requisition.create",
                "purchasing.requisition.read",
                "purchasing.requisition.update",
                "purchasing.requisition.approve",
                "purchasing.order.create",
                "purchasing.order.read",
                "purchasing.order.update",
                "purchasing.order.approve",
                "purchasing.order.cancel",
                "purchasing.receipt.create",
                "purchasing.receipt.read",
                "purchasing.return.create",
                "purchasing.return.read",
                "purchasing.return.approve",
                "purchasing.return.update",
                "purchasing.summary.read",
                "finance.account.create",
                "finance.account.read",
                "finance.account.update",
                "finance.account.delete",
                "finance.period.create",
                "finance.period.read",
                "finance.period.close",
                "finance.journal.create",
                "finance.journal.read",
                "finance.journal.post",
                "finance.journal.cancel",
                "finance.receivable.create",
                "finance.receivable.read",
                "finance.receivable.pay",
                "finance.payable.create",
                "finance.payable.read",
                "finance.payable.pay",
                "finance.report.read",
                "billing.plan.create",
                "billing.plan.read",
                "billing.plan.update",
                "billing.plan.delete",
                "billing.subscription.create",
                "billing.subscription.read",
                "billing.subscription.update",
                "billing.subscription.cancel",
                "billing.subscription.pause",
                "billing.subscription.resume",
                "billing.usage.read",
                "billing.usage.track",
                "billing.invoice.create",
                "billing.invoice.read",
                "billing.invoice.send",
                "billing.payment.create",
                "billing.payment.read",
                "billing.payment.refund",
                "billing.summary.read",
                "payments.transaction.create",
                "payments.transaction.read",
                "payments.transaction.update",
                "payments.config.read",
                "payments.config.manage",
                "payments.event.read",
                "payments.reconciliation.read",
                "payments.reconciliation.run",
                "finance.invoice.create",
                "finance.invoice.read",
                "finance.invoice.approve",
                "finance.transaction.read",
                "finance.transaction.create",
                "finance.account.reconcile",
                "access.role.create",
                "access.role.read",
                "access.role.update",
                "access.role.delete",
                "access.role.assign",
                "analytics.data.read",
                "analytics.dashboard.create",
                "analytics.dashboard.read",
                "analytics.dashboard.update",
                "analytics.dashboard.delete",
                "analytics.widget.create",
                "analytics.widget.update",
                "analytics.widget.delete",
                "analytics.report.create",
                "analytics.report.read",
                "analytics.report.update",
                "analytics.report.delete",
                "analytics.report.generate",
                "analytics.report.export",
                "analytics.schedule.create",
                "analytics.schedule.read",
                "analytics.schedule.update",
                "analytics.schedule.delete",
                "integrations.integration.create",
                "integrations.integration.read",
                "integrations.integration.update",
                "integrations.integration.delete",
                "integrations.config.read",
                "integrations.config.manage",
                "integrations.webhook.create",
                "integrations.webhook.read",
                "integrations.webhook.update",
                "integrations.webhook.delete",
                "integrations.webhook.trigger",
                "integrations.health.read",
                "analysis.report.read",
                "analysis.report.export",
                "audit.log.read",
                "audit.log.export",
                "billing.subscription.read",
                "billing.subscription.update",
                "ai.assistant.use",
                "ai.conversation.create",
                "ai.conversation.read",
                "ai.conversation.update",
                "ai.conversation.archive",
                "ai.conversation.restore",
                "ai.conversation.delete",
                "ai.chat.send",
                "ai.query.ask",
                "ai.file.create",
                "ai.file.read",
                "ai.file.delete",
                "ai.knowledge_base.create",
                "ai.knowledge_base.read",
                "ai.rag.read",
                "ai.web_search.execute",
                "ai.tools.read",
                "ai.tools.execute",
                "ai.approval.read",
                "ai.approval.manage",
                "ai.config.create",
                "ai.config.read",
                "ai.config.update",
                "ai.config.delete",
                "ai.usage.read",
                "ai.health.read",
            ],
            "admin": [
                "organization.tenant.read",
                "organization.tenant.update",
                "org.organization.read",
                "org.organization.update",
                "organization.member.add",
                "organization.member.read",
                "org.member.read",
                "org.member.manage",
                "organization.member.update",
                "organization.member.remove",
                "organization.branch.read",
                "org.branch.read",
                "organization.warehouse.read",
                "org.warehouse.read",
                "crm.customer.create",
                "crm.customer.read",
                "crm.customer.update",
                "crm.supplier.create",
                "crm.supplier.read",
                "crm.supplier.update",
                "crm.contact.create",
                "crm.contact.read",
                "crm.contact.update",
                "crm.lead.create",
                "crm.lead.read",
                "crm.lead.update",
                "crm.lead.convert",
                "crm.opportunity.create",
                "crm.opportunity.read",
                "crm.opportunity.update",
                "crm.opportunity.win",
                "crm.opportunity.lose",
                "crm.communication.create",
                "crm.communication.read",
                "crm.communication.update",
                "crm.activity.create",
                "crm.activity.read",
                "crm.activity.update",
                "crm.activity.complete",
                "crm.note.create",
                "crm.note.read",
                "crm.note.update",
                "crm.group.create",
                "crm.group.read",
                "crm.group.update",
                "crm.segment.create",
                "crm.segment.read",
                "crm.segment.update",
                "crm.pipeline.read",
                "catalog.product.create",
                "catalog.product.read",
                "catalog.product.update",
                "catalog.category.create",
                "catalog.category.read",
                "catalog.category.update",
                "catalog.variant.create",
                "catalog.variant.read",
                "catalog.variant.update",
                "catalog.price_list.create",
                "catalog.price_list.read",
                "catalog.price_list.update",
                "catalog.price_entry.create",
                "catalog.price_entry.read",
                "catalog.price_entry.update",
                "catalog.price.read",
                "inventory.stock.manage",
                "inventory.stock.read",
                "inventory.stock.adjust",
                "inventory.movement.create",
                "inventory.movement.read",
                "inventory.movement.approve",
                "inventory.movement.reject",
                "inventory.reservation.create",
                "inventory.reservation.read",
                "inventory.reservation.fulfill",
                "inventory.reservation.cancel",
                "inventory.transfer.create",
                "inventory.transfer.read",
                "inventory.transfer.approve",
                "inventory.transfer.ship",
                "inventory.transfer.receive",
                "inventory.count.create",
                "inventory.count.read",
                "inventory.count.start",
                "inventory.count.record",
                "inventory.count.complete",
                "inventory.alert.read",
                "inventory.alert.resolve",
                "sales.order.create",
                "sales.order.read",
                "sales.order.update",
                "sales.order.approve",
                "sales.quotation.create",
                "sales.quotation.read",
                "sales.quotation.convert",
                "sales.invoice.create",
                "sales.invoice.read",
                "sales.invoice.payment",
                "sales.fulfillment.create",
                "sales.fulfillment.ship",
                "sales.fulfillment.deliver",
                "sales.summary.read",
                "purchasing.po.create",
                "purchasing.po.read",
                "purchasing.po.approve",
                "purchasing.requisition.create",
                "purchasing.requisition.read",
                "purchasing.requisition.update",
                "purchasing.requisition.approve",
                "purchasing.order.create",
                "purchasing.order.read",
                "purchasing.order.update",
                "purchasing.order.approve",
                "purchasing.order.cancel",
                "purchasing.receipt.create",
                "purchasing.receipt.read",
                "purchasing.return.create",
                "purchasing.return.read",
                "purchasing.return.approve",
                "purchasing.return.update",
                "purchasing.summary.read",
                "finance.account.create",
                "finance.account.read",
                "finance.account.update",
                "finance.period.create",
                "finance.period.read",
                "finance.period.close",
                "finance.journal.create",
                "finance.journal.read",
                "finance.journal.post",
                "finance.journal.cancel",
                "finance.receivable.create",
                "finance.receivable.read",
                "finance.receivable.pay",
                "finance.payable.create",
                "finance.payable.read",
                "finance.payable.pay",
                "finance.report.read",
                "billing.plan.create",
                "billing.plan.read",
                "billing.plan.update",
                "billing.subscription.create",
                "billing.subscription.read",
                "billing.subscription.update",
                "billing.subscription.cancel",
                "billing.subscription.pause",
                "billing.subscription.resume",
                "billing.usage.read",
                "billing.usage.track",
                "billing.invoice.create",
                "billing.invoice.read",
                "billing.invoice.send",
                "billing.payment.create",
                "billing.payment.read",
                "billing.payment.refund",
                "billing.summary.read",
                "payments.transaction.create",
                "payments.transaction.read",
                "payments.transaction.update",
                "payments.config.read",
                "payments.config.manage",
                "payments.event.read",
                "payments.reconciliation.read",
                "payments.reconciliation.run",
                "finance.invoice.create",
                "finance.invoice.read",
                "access.role.read",
                "access.role.assign",
                "analytics.data.read",
                "analytics.dashboard.create",
                "analytics.dashboard.read",
                "analytics.dashboard.update",
                "analytics.widget.create",
                "analytics.widget.update",
                "analytics.report.create",
                "analytics.report.read",
                "analytics.report.update",
                "analytics.report.generate",
                "analytics.report.export",
                "analytics.schedule.create",
                "analytics.schedule.read",
                "analytics.schedule.update",
                "integrations.integration.create",
                "integrations.integration.read",
                "integrations.integration.update",
                "integrations.config.read",
                "integrations.config.manage",
                "integrations.webhook.create",
                "integrations.webhook.read",
                "integrations.webhook.update",
                "integrations.webhook.trigger",
                "integrations.health.read",
                "analysis.report.read",
                "ai.assistant.use",
                "ai.conversation.create",
                "ai.conversation.read",
                "ai.chat.send",
                "ai.query.ask",
                "ai.file.create",
                "ai.file.read",
                "ai.file.delete",
                "ai.knowledge_base.create",
                "ai.knowledge_base.read",
                "ai.rag.read",
                "ai.web_search.execute",
                "ai.tools.read",
                "ai.tools.execute",
                "ai.approval.read",
                "ai.approval.manage",
                "ai.config.read",
                "ai.usage.read",
            ],
            "manager": [
                "organization.tenant.read",
                "org.organization.read",
                "organization.member.read",
                "org.member.read",
                "crm.customer.read",
                "crm.customer.update",
                "crm.supplier.read",
                "crm.contact.create",
                "crm.contact.read",
                "crm.contact.update",
                "crm.lead.create",
                "crm.lead.read",
                "crm.lead.update",
                "crm.lead.convert",
                "crm.opportunity.create",
                "crm.opportunity.read",
                "crm.opportunity.update",
                "crm.opportunity.win",
                "crm.opportunity.lose",
                "crm.communication.create",
                "crm.communication.read",
                "crm.communication.update",
                "crm.activity.create",
                "crm.activity.read",
                "crm.activity.update",
                "crm.activity.complete",
                "crm.note.create",
                "crm.note.read",
                "crm.note.update",
                "crm.group.read",
                "crm.segment.read",
                "crm.pipeline.read",
                "catalog.product.read",
                "catalog.category.read",
                "catalog.variant.read",
                "catalog.price_list.read",
                "catalog.price_entry.read",
                "catalog.price.read",
                "inventory.stock.read",
                "inventory.stock.adjust",
                "inventory.movement.create",
                "inventory.movement.read",
                "inventory.reservation.create",
                "inventory.reservation.read",
                "inventory.reservation.fulfill",
                "inventory.reservation.cancel",
                "inventory.transfer.create",
                "inventory.transfer.read",
                "inventory.transfer.ship",
                "inventory.transfer.receive",
                "inventory.count.create",
                "inventory.count.read",
                "inventory.count.start",
                "inventory.count.record",
                "inventory.count.complete",
                "inventory.alert.read",
                "inventory.alert.resolve",
                "sales.order.create",
                "sales.order.read",
                "sales.order.update",
                "sales.order.approve",
                "sales.quotation.create",
                "sales.quotation.read",
                "sales.quotation.convert",
                "sales.invoice.create",
                "sales.invoice.read",
                "sales.invoice.payment",
                "sales.fulfillment.create",
                "sales.fulfillment.ship",
                "sales.fulfillment.deliver",
                "sales.summary.read",
                "purchasing.po.create",
                "purchasing.po.read",
                "purchasing.requisition.create",
                "purchasing.requisition.read",
                "purchasing.requisition.update",
                "purchasing.requisition.approve",
                "purchasing.order.create",
                "purchasing.order.read",
                "purchasing.order.update",
                "purchasing.order.approve",
                "purchasing.receipt.create",
                "purchasing.receipt.read",
                "purchasing.return.create",
                "purchasing.return.read",
                "purchasing.return.approve",
                "purchasing.return.update",
                "purchasing.summary.read",
                "finance.account.read",
                "finance.period.read",
                "finance.journal.read",
                "finance.receivable.read",
                "finance.receivable.pay",
                "finance.payable.read",
                "finance.payable.pay",
                "finance.report.read",
                "billing.plan.read",
                "billing.subscription.create",
                "billing.subscription.read",
                "billing.subscription.update",
                "billing.usage.read",
                "billing.usage.track",
                "billing.invoice.create",
                "billing.invoice.read",
                "billing.payment.create",
                "billing.payment.read",
                "billing.summary.read",
                "payments.transaction.create",
                "payments.transaction.read",
                "payments.config.read",
                "analytics.data.read",
                "analytics.dashboard.read",
                "analytics.dashboard.update",
                "analytics.widget.create",
                "analytics.widget.update",
                "analytics.report.create",
                "analytics.report.read",
                "analytics.report.generate",
                "analytics.report.export",
                "analytics.schedule.create",
                "analytics.schedule.read",
                "analytics.schedule.update",
                "integrations.integration.read",
                "integrations.config.read",
                "integrations.webhook.create",
                "integrations.webhook.read",
                "integrations.webhook.update",
                "integrations.webhook.trigger",
                "integrations.health.read",
                "analysis.report.read",
                "ai.assistant.use",
                "ai.conversation.create",
                "ai.conversation.read",
                "ai.chat.send",
                "ai.query.ask",
                "ai.file.create",
                "ai.file.read",
                "ai.knowledge_base.read",
                "ai.rag.read",
                "ai.web_search.execute",
                "ai.tools.read",
                "ai.approval.read",
            ],
            "member": [
                "organization.tenant.read",
                "org.organization.read",
                "crm.customer.read",
                "crm.supplier.read",
                "crm.contact.read",
                "crm.lead.read",
                "crm.opportunity.read",
                "crm.communication.read",
                "crm.activity.read",
                "crm.note.read",
                "crm.group.read",
                "crm.segment.read",
                "crm.pipeline.read",
                "catalog.product.read",
                "catalog.category.read",
                "catalog.variant.read",
                "catalog.price.read",
                "inventory.stock.read",
                "inventory.movement.read",
                "inventory.reservation.read",
                "inventory.transfer.read",
                "inventory.count.read",
                "inventory.alert.read",
                "sales.order.create",
                "sales.order.read",
                "sales.quotation.create",
                "sales.quotation.read",
                "sales.invoice.read",
                "sales.summary.read",
                "purchasing.requisition.read",
                "purchasing.order.read",
                "purchasing.receipt.read",
                "purchasing.return.read",
                "purchasing.summary.read",
                "finance.account.read",
                "finance.period.read",
                "finance.journal.read",
                "finance.receivable.read",
                "finance.payable.read",
                "finance.report.read",
                "billing.plan.read",
                "billing.subscription.read",
                "billing.usage.read",
                "billing.invoice.read",
                "billing.payment.read",
                "billing.summary.read",
                "payments.transaction.read",
                "payments.config.read",
                "analytics.data.read",
                "analytics.dashboard.read",
                "analytics.report.read",
                "analytics.schedule.read",
                "integrations.integration.read",
                "integrations.webhook.read",
                "integrations.health.read",
                "ai.assistant.use",
                "ai.conversation.create",
                "ai.conversation.read",
                "ai.chat.send",
                "ai.file.read",
                "ai.knowledge_base.read",
                "ai.rag.read",
            ],
            "viewer": [
                "organization.tenant.read",
                "org.organization.read",
                "crm.customer.read",
                "crm.supplier.read",
                "crm.contact.read",
                "crm.lead.read",
                "crm.opportunity.read",
                "crm.communication.read",
                "crm.activity.read",
                "crm.note.read",
                "crm.group.read",
                "crm.segment.read",
                "crm.pipeline.read",
                "catalog.product.read",
                "inventory.stock.read",
                "inventory.movement.read",
                "inventory.reservation.read",
                "inventory.transfer.read",
                "inventory.count.read",
                "inventory.alert.read",
                "sales.order.read",
                "sales.quotation.read",
                "sales.invoice.read",
                "sales.summary.read",
                "purchasing.requisition.read",
                "purchasing.order.read",
                "purchasing.receipt.read",
                "purchasing.return.read",
                "purchasing.summary.read",
                "finance.account.read",
                "finance.period.read",
                "finance.journal.read",
                "finance.receivable.read",
                "finance.payable.read",
                "finance.report.read",
                "billing.plan.read",
                "billing.subscription.read",
                "billing.usage.read",
                "billing.invoice.read",
                "billing.payment.read",
                "billing.summary.read",
                "payments.transaction.read",
                "payments.config.read",
                "analytics.data.read",
                "analytics.dashboard.read",
                "analytics.report.read",
                "analytics.schedule.read",
                "integrations.integration.read",
                "integrations.webhook.read",
                "integrations.health.read",
                "analysis.report.read",
            ],
        }
