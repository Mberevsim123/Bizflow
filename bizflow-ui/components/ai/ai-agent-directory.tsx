"use client";

import Link from "next/link";
import type { Route } from "next";
import type { ComponentType } from "react";
import {
  BarChart3,
  Bot,
  Boxes,
  BriefcaseBusiness,
  CreditCard,
  FileClock,
  Landmark,
  Package,
  Plug,
  ReceiptText,
  ShieldCheck,
  ShoppingCart,
  Truck,
  Users,
  Wrench,
} from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { encodeAIContext } from "@/features/ai/context";
import type { AIUIContext } from "@/features/ai/types";
import { cn } from "@/lib/utils";

type AgentStatus = "active" | "guarded" | "read-only";

interface AgentDirectoryItem {
  id: string;
  name: string;
  domain: string;
  module: string;
  resource?: string;
  icon: ComponentType<{ className?: string }>;
  status: AgentStatus;
  description: string;
  tools: string[];
  risk: string;
}

const AGENTS: AgentDirectoryItem[] = [
  {
    id: "orchestrator",
    name: "BizFlow Assistant",
    domain: "Orchestration",
    module: "ai",
    icon: Bot,
    status: "active",
    description: "Routes business questions to the right specialist and combines cross-domain results.",
    tools: ["routing", "summaries", "approved tools"],
    risk: "R0-R5 policy gated",
  },
  {
    id: "catalog",
    name: "Catalog Agent",
    domain: "Products and pricing",
    module: "catalog",
    resource: "product",
    icon: Package,
    status: "guarded",
    description: "Supports product, category, variant, and price-list workflows through catalog services.",
    tools: ["product search", "product get", "product create"],
    risk: "Writes require policy review",
  },
  {
    id: "inventory",
    name: "Inventory Agent",
    domain: "Stock operations",
    module: "inventory",
    resource: "stock_balance",
    icon: Boxes,
    status: "guarded",
    description: "Analyzes stock, movements, reservations, transfers, counts, and low-stock signals.",
    tools: ["stock get", "stock analyze", "transfer prepare"],
    risk: "Operational actions guarded",
  },
  {
    id: "sales",
    name: "Sales Agent",
    domain: "Orders and revenue",
    module: "sales",
    resource: "sales_order",
    icon: ShoppingCart,
    status: "guarded",
    description: "Helps inspect orders, quotations, invoices, fulfillments, and sales performance.",
    tools: ["order get", "performance analyze"],
    risk: "Commercial changes guarded",
  },
  {
    id: "analytics",
    name: "Analytics Agent",
    domain: "Metrics and insight",
    module: "analytics",
    resource: "report",
    icon: BarChart3,
    status: "read-only",
    description: "Queries verified metrics and explains trends without inventing source calculations.",
    tools: ["metric query", "report explain"],
    risk: "Read and analysis",
  },
  {
    id: "crm",
    name: "CRM Agent",
    domain: "Customers and pipeline",
    module: "crm",
    resource: "customer",
    icon: Users,
    status: "guarded",
    description: "Assists with customer, lead, opportunity, supplier, and contact workflows.",
    tools: ["customer search", "lead analyze"],
    risk: "PII-aware guarded tools",
  },
  {
    id: "purchasing",
    name: "Purchasing Agent",
    domain: "Procurement",
    module: "purchasing",
    resource: "purchase_order",
    icon: Truck,
    status: "guarded",
    description: "Prepares and reviews requisitions, purchase orders, and receipt workflows.",
    tools: ["order prepare", "receipt inspect"],
    risk: "Approval for commitments",
  },
  {
    id: "finance",
    name: "Finance Agent",
    domain: "Ledger and receivables",
    module: "finance",
    resource: "receivable",
    icon: Landmark,
    status: "guarded",
    description: "Explains deterministic accounting outputs, periods, balances, payables, and receivables.",
    tools: ["invoice get", "receivables analyze"],
    risk: "Financial actions guarded",
  },
  {
    id: "payments",
    name: "Payments Agent",
    domain: "Transactions and reconciliation",
    module: "payments",
    resource: "transaction",
    icon: CreditCard,
    status: "guarded",
    description: "Supports payment transaction review, refund analysis, provider routing, and reconciliation.",
    tools: ["transaction inspect", "reconciliation explain"],
    risk: "Refunds require approval",
  },
  {
    id: "billing",
    name: "Billing Agent",
    domain: "Plans and invoices",
    module: "billing",
    resource: "invoice",
    icon: ReceiptText,
    status: "guarded",
    description: "Assists with invoices, plans, subscriptions, billing status, and account questions.",
    tools: ["invoice inspect", "subscription explain"],
    risk: "Billing changes guarded",
  },
  {
    id: "integrations",
    name: "Integrations Agent",
    domain: "Connected systems",
    module: "integrations",
    resource: "webhook",
    icon: Plug,
    status: "guarded",
    description: "Reviews webhook health, integration configuration, and external handoff failures.",
    tools: ["webhook inspect", "integration diagnose"],
    risk: "External effects guarded",
  },
  {
    id: "marketplace",
    name: "Marketplace Agent",
    domain: "Customer commerce",
    module: "marketplace",
    resource: "order",
    icon: BriefcaseBusiness,
    status: "active",
    description: "Helps with marketplace browsing, carts, storefronts, customer orders, and returns.",
    tools: ["business search", "order inspect"],
    risk: "Customer actions scoped",
  },
  {
    id: "audit",
    name: "Audit Agent",
    domain: "Governance",
    module: "audit",
    icon: FileClock,
    status: "read-only",
    description: "Explains audit trails, AI execution records, approvals, and security-relevant events.",
    tools: ["audit query", "timeline explain"],
    risk: "Read-only audit views",
  },
  {
    id: "reliability",
    name: "Reliability Agent",
    domain: "SRE and diagnostics",
    module: "reliability",
    icon: Wrench,
    status: "guarded",
    description: "Detects failures, summarizes diagnostics, and proposes testable remediations.",
    tools: ["failure inspect", "runbook explain"],
    risk: "No autonomous deploys",
  },
];

const statusTone: Record<AgentStatus, string> = {
  active: "border-emerald-500/25 bg-emerald-500/8 text-emerald-700",
  guarded: "border-amber-500/25 bg-amber-500/8 text-amber-700",
  "read-only": "border-blue-500/25 bg-blue-500/8 text-blue-700",
};

function buildAgentChatHref(agent: AgentDirectoryItem): Route {
  const context: AIUIContext = {
    route: `/${agent.module}`,
    module: agent.module,
    ...(agent.resource ? { resource: agent.resource } : {}),
  };

  const params = new URLSearchParams({
    tab: "chat",
    context: encodeAIContext(context),
  });

  return `/ai?${params.toString()}` as Route;
}

export function AIAgentDirectory() {
  return (
    <div className="h-full min-h-0 overflow-y-auto overscroll-contain">
      <div className="mx-auto flex w-full max-w-7xl flex-col gap-5 px-1 pb-8">
        <div className="flex flex-col gap-2 sm:flex-row sm:items-end sm:justify-between">
          <div>
            <h1 className="text-xl font-semibold tracking-tight text-foreground">
              AI Agents
            </h1>
            <p className="mt-1 max-w-2xl text-sm leading-6 text-muted-foreground">
              Domain specialists are scoped by permissions, tenant context, risk policy, and approval workflow.
            </p>
          </div>

          <Badge
            variant="outline"
            className="h-7 w-fit border-primary/20 bg-primary/5 px-3 text-xs text-primary"
          >
            <ShieldCheck className="mr-1.5 h-3.5 w-3.5" />
            BizFlow provides authority
          </Badge>
        </div>

        <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">
          {AGENTS.map((agent) => {
            const Icon = agent.icon;

            return (
              <Card key={agent.id} className="overflow-hidden">
                <CardHeader className="space-y-3 pb-3">
                  <div className="flex items-start justify-between gap-3">
                    <div className="flex min-w-0 items-center gap-3">
                      <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg border border-border bg-muted/40">
                        <Icon className="h-5 w-5 text-foreground/75" />
                      </span>

                      <div className="min-w-0">
                        <CardTitle className="truncate text-base">
                          {agent.name}
                        </CardTitle>
                        <CardDescription className="truncate text-xs">
                          {agent.domain}
                        </CardDescription>
                      </div>
                    </div>

                    <Badge
                      variant="outline"
                      className={cn(
                        "h-6 shrink-0 px-2 text-[10px] font-medium capitalize",
                        statusTone[agent.status]
                      )}
                    >
                      {agent.status}
                    </Badge>
                  </div>

                  <p className="text-sm leading-6 text-muted-foreground">
                    {agent.description}
                  </p>
                </CardHeader>

                <CardContent className="space-y-4">
                  <div className="flex flex-wrap gap-1.5">
                    {agent.tools.map((tool) => (
                      <Badge
                        key={tool}
                        variant="secondary"
                        className="rounded-md px-2 py-0.5 text-[10px] font-normal"
                      >
                        {tool}
                      </Badge>
                    ))}
                  </div>

                  <div className="flex items-center justify-between gap-3 border-t pt-3">
                    <span className="text-xs text-muted-foreground">
                      {agent.risk}
                    </span>

                    <Button size="sm" variant="outline" asChild>
                      <Link href={buildAgentChatHref(agent)}>
                        Open chat
                      </Link>
                    </Button>
                  </div>
                </CardContent>
              </Card>
            );
          })}
        </div>
      </div>
    </div>
  );
}
