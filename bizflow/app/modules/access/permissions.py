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
    ACCESS = "access"
    CATALOG = "catalog"
    AUDIT = "audit"
    ANALYSIS = "analysis"
    INTEGRATION = "integration"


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

    PermissionRegistry.register(BizFlowModule.CRM, "interaction", "log", "Log customer communications")
    PermissionRegistry.register(BizFlowModule.CRM, "interaction", "read", "View communication history")

    # 4. Catalog Module
    PermissionRegistry.register(BizFlowModule.CATALOG, "product", "create", "Create product catalog items")
    PermissionRegistry.register(BizFlowModule.CATALOG, "product", "read", "View product catalog")
    PermissionRegistry.register(BizFlowModule.CATALOG, "product", "update", "Update catalog items")
    PermissionRegistry.register(BizFlowModule.CATALOG, "product", "delete", "Delete catalog items")

    PermissionRegistry.register(BizFlowModule.CATALOG, "category", "manage", "Manage product categories")
    PermissionRegistry.register(BizFlowModule.CATALOG, "price_list", "update", "Manage pricing tiers")

    # 5. Inventory Module
    PermissionRegistry.register(BizFlowModule.INVENTORY, "stock", "read", "View physical stock levels")
    PermissionRegistry.register(BizFlowModule.INVENTORY, "stock", "adjust", "Perform stock level adjustments")
    PermissionRegistry.register(BizFlowModule.INVENTORY, "stock", "transfer", "Transfer stock between facilities")
    PermissionRegistry.register(BizFlowModule.INVENTORY, "stock", "manage", "Full inventory stock management")

    # 6. Sales Module
    PermissionRegistry.register(BizFlowModule.SALES, "order", "create", "Create sales orders")
    PermissionRegistry.register(BizFlowModule.SALES, "order", "read", "View sales orders")
    PermissionRegistry.register(BizFlowModule.SALES, "order", "update", "Update sales orders")
    PermissionRegistry.register(BizFlowModule.SALES, "order", "approve", "Approve sales orders")
    PermissionRegistry.register(BizFlowModule.SALES, "order", "cancel", "Cancel sales orders")

    PermissionRegistry.register(BizFlowModule.SALES, "quote", "create", "Generate sales quotes")
    PermissionRegistry.register(BizFlowModule.SALES, "quote", "read", "View sales quotes")
    PermissionRegistry.register(BizFlowModule.SALES, "quote", "convert", "Convert quotes to orders")

    # 7. Purchasing Module
    PermissionRegistry.register(BizFlowModule.PURCHASING, "vendor", "create", "Create vendor profiles")
    PermissionRegistry.register(BizFlowModule.PURCHASING, "vendor", "read", "View vendor profiles")
    PermissionRegistry.register(BizFlowModule.PURCHASING, "vendor", "update", "Update vendor profiles")

    PermissionRegistry.register(BizFlowModule.PURCHASING, "po", "create", "Create purchase orders")
    PermissionRegistry.register(BizFlowModule.PURCHASING, "po", "read", "View purchase orders")
    PermissionRegistry.register(BizFlowModule.PURCHASING, "po", "approve", "Approve purchase orders")
    PermissionRegistry.register(BizFlowModule.PURCHASING, "po", "receive", "Receive purchase goods")

    # 8. Finance Module
    PermissionRegistry.register(BizFlowModule.FINANCE, "invoice", "create", "Create customer invoices")
    PermissionRegistry.register(BizFlowModule.FINANCE, "invoice", "read", "View financial invoices")
    PermissionRegistry.register(BizFlowModule.FINANCE, "invoice", "approve", "Approve invoices for payment")

    PermissionRegistry.register(BizFlowModule.FINANCE, "transaction", "read", "View financial ledger transactions")
    PermissionRegistry.register(BizFlowModule.FINANCE, "transaction", "create", "Post manual ledger transactions")

    PermissionRegistry.register(BizFlowModule.FINANCE, "account", "reconcile", "Reconcile financial accounts")

    # 9. Access Module
    PermissionRegistry.register(BizFlowModule.ACCESS, "role", "create", "Create organization roles")
    PermissionRegistry.register(BizFlowModule.ACCESS, "role", "read", "View organization roles")
    PermissionRegistry.register(BizFlowModule.ACCESS, "role", "update", "Update organization roles")
    PermissionRegistry.register(BizFlowModule.ACCESS, "role", "delete", "Delete organization roles")
    PermissionRegistry.register(BizFlowModule.ACCESS, "role", "assign", "Assign roles to users")

    PermissionRegistry.register(BizFlowModule.ACCESS, "permission", "read", "View capability definitions")
    PermissionRegistry.register(BizFlowModule.ACCESS, "permission", "manage", "System permission management")

    # 10. Analysis Module
    PermissionRegistry.register(BizFlowModule.ANALYSIS, "report", "read", "View business analysis reports")
    PermissionRegistry.register(BizFlowModule.ANALYSIS, "report", "export", "Export analysis reports")
    PermissionRegistry.register(BizFlowModule.ANALYSIS, "dashboard", "configure", "Customize dashboard analytics")

    # 11. Audit Module
    PermissionRegistry.register(BizFlowModule.AUDIT, "log", "read", "View audit trails")
    PermissionRegistry.register(BizFlowModule.AUDIT, "log", "export", "Export audit trails")

    # 12. Integration Module
    PermissionRegistry.register(BizFlowModule.INTEGRATION, "webhook", "configure", "Configure outgoing webhooks")
    PermissionRegistry.register(BizFlowModule.INTEGRATION, "api_key", "create", "Generate API keys")
    PermissionRegistry.register(BizFlowModule.INTEGRATION, "api_key", "read", "View active API keys")
    PermissionRegistry.register(BizFlowModule.INTEGRATION, "api_key", "revoke", "Revoke API keys")

    # 13. Billing Module
    PermissionRegistry.register(BizFlowModule.BILLING, "subscription", "read", "View subscription billing status")
    PermissionRegistry.register(BizFlowModule.BILLING, "subscription", "update", "Change billing subscription plans")
    PermissionRegistry.register(BizFlowModule.BILLING, "payment_method", "manage", "Manage payment methods")

    # 14. AI Module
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

    PermissionRegistry.register(BizFlowModule.AI, "tools", "read", "List available AI tools")
    PermissionRegistry.register(BizFlowModule.AI, "tools", "execute", "Execute tools via AI assistant")

    PermissionRegistry.register(BizFlowModule.AI, "config", "create", "Create organization AI configurations")
    PermissionRegistry.register(BizFlowModule.AI, "config", "read", "View organization AI configurations")
    PermissionRegistry.register(BizFlowModule.AI, "config", "update", "Update organization AI configurations")
    PermissionRegistry.register(BizFlowModule.AI, "config", "delete", "Delete organization AI configurations")

    PermissionRegistry.register(BizFlowModule.AI, "usage", "read", "View organization AI usage metrics")
    PermissionRegistry.register(BizFlowModule.AI, "health", "read", "View AI provider health status")
    PermissionRegistry.register(BizFlowModule.AI, "insights", "read", "View AI-generated business insights")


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
                "org.organization.delete",
                "organization.member.manage",
                "org.member.manage",
                "access.role.assign",
                "access.permission.manage",
                "audit.log.read",
                "audit.log.export",
                "analysis.report.read",
                "billing.subscription.update",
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
                "catalog.product.create",
                "catalog.product.read",
                "catalog.product.update",
                "catalog.product.delete",
                "catalog.category.manage",
                "catalog.price_list.update",
                "inventory.stock.manage",
                "sales.order.create",
                "sales.order.read",
                "sales.order.update",
                "sales.order.approve",
                "sales.order.cancel",
                "purchasing.vendor.create",
                "purchasing.vendor.read",
                "purchasing.vendor.update",
                "purchasing.po.create",
                "purchasing.po.read",
                "purchasing.po.approve",
                "purchasing.po.receive",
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
                "analysis.report.read",
                "analysis.report.export",
                "audit.log.read",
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
                "ai.tools.read",
                "ai.tools.execute",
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
                "catalog.product.create",
                "catalog.product.read",
                "catalog.product.update",
                "inventory.stock.manage",
                "sales.order.create",
                "sales.order.read",
                "sales.order.update",
                "sales.order.approve",
                "purchasing.po.create",
                "purchasing.po.read",
                "purchasing.po.approve",
                "finance.invoice.create",
                "finance.invoice.read",
                "access.role.read",
                "access.role.assign",
                "analysis.report.read",
                "ai.assistant.use",
                "ai.conversation.create",
                "ai.conversation.read",
                "ai.chat.send",
                "ai.query.ask",
                "ai.tools.read",
                "ai.tools.execute",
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
                "catalog.product.read",
                "inventory.stock.read",
                "inventory.stock.adjust",
                "sales.order.create",
                "sales.order.read",
                "sales.order.update",
                "sales.order.approve",
                "purchasing.po.create",
                "purchasing.po.read",
                "analysis.report.read",
                "ai.assistant.use",
                "ai.conversation.create",
                "ai.conversation.read",
                "ai.chat.send",
                "ai.query.ask",
                "ai.tools.read",
            ],
            "member": [
                "organization.tenant.read",
                "org.organization.read",
                "crm.customer.read",
                "catalog.product.read",
                "inventory.stock.read",
                "sales.order.create",
                "sales.order.read",
                "ai.assistant.use",
                "ai.conversation.create",
                "ai.conversation.read",
                "ai.chat.send",
            ],
            "viewer": [
                "organization.tenant.read",
                "org.organization.read",
                "crm.customer.read",
                "catalog.product.read",
                "inventory.stock.read",
                "sales.order.read",
                "analysis.report.read",
            ],
        }