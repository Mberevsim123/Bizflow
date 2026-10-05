import type { Route } from "next";

import type { AIUIContext } from "@/features/ai/types";
import { ROUTES } from "@/lib/constants";

const MODULE_ALIASES: Record<string, string> = {
  businesses: "marketplace",
  products: "marketplace",
  orders: "marketplace",
  cart: "marketplace",
  returns: "marketplace",
};

const RESOURCE_BY_MODULE: Record<string, Record<string, string>> = {
  access: {
    roles: "role",
    permissions: "permission",
  },
  analytics: {
    dashboards: "dashboard",
    reports: "report",
    schedules: "schedule",
  },
  billing: {
    invoices: "invoice",
    plans: "plan",
    subscriptions: "subscription",
  },
  catalog: {
    categories: "category",
    products: "product",
    "price-lists": "price_list",
    variants: "variant",
  },
  crm: {
    contacts: "contact",
    customers: "customer",
    leads: "lead",
    opportunities: "opportunity",
    suppliers: "supplier",
  },
  finance: {
    accounts: "account",
    "journal-entries": "journal_entry",
    payables: "payable",
    periods: "period",
    receivables: "receivable",
    "trial-balance": "trial_balance",
  },
  integrations: {
    webhooks: "webhook",
  },
  inventory: {
    alerts: "alert",
    balances: "stock_balance",
    counts: "inventory_count",
    movements: "stock_movement",
    reservations: "reservation",
    transfers: "stock_transfer",
  },
  marketplace: {
    businesses: "business",
    cart: "cart",
    orders: "order",
    products: "product",
    returns: "return",
  },
  organization: {
    branches: "branch",
    members: "member",
    roles: "role",
    warehouses: "warehouse",
  },
  payments: {
    transactions: "transaction",
  },
  purchasing: {
    orders: "purchase_order",
    receipts: "goods_receipt",
    requisitions: "purchase_requisition",
  },
  sales: {
    fulfillments: "fulfillment",
    invoices: "invoice",
    orders: "sales_order",
    quotations: "quotation",
  },
};

const NON_RESOURCE_SEGMENTS = new Set([
  "create",
  "edit",
  "record",
  "adjust",
]);

function normalizeModule(segment?: string) {
  if (!segment) {
    return undefined;
  }

  return MODULE_ALIASES[segment] ?? segment;
}

function looksLikeResourceId(segment?: string) {
  if (!segment || NON_RESOURCE_SEGMENTS.has(segment)) {
    return false;
  }

  return /^[a-zA-Z0-9_-]{8,}$/.test(segment);
}

export function buildAIContextFromPath(pathname: string): AIUIContext {
  const route = pathname || "/";
  const segments = route.split("/").filter(Boolean);
  const moduleName = normalizeModule(segments[0]);
  const moduleResources = moduleName ? RESOURCE_BY_MODULE[moduleName] : undefined;

  let resource: string | undefined;
  let selectedResourceId: string | undefined;

  if (moduleResources) {
    for (let index = 1; index < segments.length; index += 1) {
      const segment = segments[index];
      const mappedResource = moduleResources[segment];

      if (!mappedResource) {
        continue;
      }

      resource = mappedResource;

      const nextSegment = segments[index + 1];
      if (looksLikeResourceId(nextSegment)) {
        selectedResourceId = nextSegment;
      }

      break;
    }
  }

  return {
    route,
    ...(moduleName ? { module: moduleName } : {}),
    ...(moduleName ? { domain: moduleName } : {}),
    ...(resource ? { resource } : {}),
    ...(selectedResourceId ? { selected_resource_id: selectedResourceId } : {}),
    ...(selectedResourceId ? { resource_id: selectedResourceId } : {}),
    ...(selectedResourceId ? { selected_resource_ids: [selectedResourceId] } : {}),
  };
}

export function encodeAIContext(context: AIUIContext) {
  return encodeURIComponent(JSON.stringify(context));
}

export function decodeAIContext(value: string | null): AIUIContext | undefined {
  if (!value) {
    return undefined;
  }

  try {
    const decoded = JSON.parse(decodeURIComponent(value));
    if (!decoded || typeof decoded !== "object") {
      return undefined;
    }

    return decoded as AIUIContext;
  } catch {
    return undefined;
  }
}

export function buildAIHrefFromPath(pathname: string): Route {
  const params = new URLSearchParams({
    tab: "chat",
    context: encodeAIContext(buildAIContextFromPath(pathname)),
  });

  return `${ROUTES.AI}?${params.toString()}` as Route;
}
