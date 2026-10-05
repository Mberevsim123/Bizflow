"use client"

import { useState } from "react"
import Link from "next/link"
import { DollarSign, FileText, Package, Plus, ShoppingCart, Sparkles } from "lucide-react"

import { Button } from "@/components/ui/button"
import {
  EnterpriseMetric,
  EnterprisePage,
  EnterprisePageHeader,
  EnterpriseSection,
} from "@/components/shared/enterprise-ui"
import { useAgentAction, type AgentAnalysisResult } from "@/features/ai"
import { SALES_ROUTES } from "@/features/sales/constants"
import { useToast } from "@/hooks"
import { SalesAIAnalysis } from "./sales-ai-analysis"

const metrics = [
  { label: "Orders", value: "0", icon: ShoppingCart },
  { label: "Quotations", value: "0", icon: FileText },
  { label: "Invoices", value: "0", icon: DollarSign },
  { label: "Fulfillments", value: "0", icon: Package },
] as const

const operations = [
  {
    title: "Orders",
    icon: ShoppingCart,
    href: SALES_ROUTES.ORDERS,
    createHref: SALES_ROUTES.ORDER_CREATE,
    createLabel: "New Order",
  },
  {
    title: "Quotations",
    icon: FileText,
    href: SALES_ROUTES.QUOTATIONS,
    createHref: SALES_ROUTES.QUOTATION_CREATE,
    createLabel: "New Quotation",
  },
  {
    title: "Invoices",
    icon: DollarSign,
    href: SALES_ROUTES.INVOICES,
    createHref: null,
    createLabel: null,
  },
  {
    title: "Fulfillments",
    icon: Package,
    href: SALES_ROUTES.FULFILLMENTS,
    createHref: null,
    createLabel: null,
  },
] as const

export function SalesDashboard() {
  const { toast } = useToast()
  const analyzeSalesMutation = useAgentAction()
  const [salesAnalysis, setSalesAnalysis] = useState<AgentAnalysisResult | null>(null)

  const handleAnalyzeSales = async () => {
    try {
      const response = await analyzeSalesMutation.mutateAsync({
        context: {
          domain: "sales",
          resource: "sales_performance",
          action: "analyze_dashboard",
          route: "/sales",
          routeId: "sales.dashboard",
        },
        input: {
          period: "this_month",
        },
        prompt: [
          "Analyze the sales dashboard using existing SalesAgent read tools.",
          "Return JSON only using this exact contract:",
          '{"status":"success","type":"analysis","resource":"sales_performance","summary":"...","data":{"signals":[],"risks":[],"next_actions":[]},"recommendations":[]}',
          "Use grounded sales tool data only. Do not suggest direct AI order creation because it is not enabled for the SalesAgent.",
        ].join("\n"),
      })

      if (response.result.type !== "analysis") {
        toast.error("AI analysis unavailable", response.result.message || "The agent did not return sales analysis.")
        return
      }

      setSalesAnalysis(response.result)
      toast.success("Sales analysis ready")
    } catch (error) {
      toast.error("AI analysis failed", error)
    }
  }

  return (
    <EnterprisePage>
      <EnterprisePageHeader
        eyebrow="Sales"
        title="Sales"
        icon={ShoppingCart}
        actions={
          <>
            <Button
              type="button"
              variant="outline"
              onClick={handleAnalyzeSales}
              disabled={analyzeSalesMutation.isPending}
              loading={analyzeSalesMutation.isPending}
            >
              <Sparkles className="mr-2 h-4 w-4" />
              {analyzeSalesMutation.isPending ? "Analyzing..." : "Analyze Sales"}
            </Button>
            <Button asChild>
              <Link href={SALES_ROUTES.ORDER_CREATE}>
                <Plus className="mr-2 h-4 w-4" />
                New Order
              </Link>
            </Button>
          </>
        }
      />

      {salesAnalysis && <SalesAIAnalysis title="Sales Intelligence" analysis={salesAnalysis} />}

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {metrics.map((metric) => (
          <EnterpriseMetric key={metric.label} label={metric.label} value={metric.value} icon={metric.icon} />
        ))}
      </div>

      <EnterpriseSection title="Operations">
        <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-4">
          {operations.map((operation) => {
            const Icon = operation.icon
            return (
              <div key={operation.title} className="rounded-md border bg-background p-4">
                <Link href={operation.href} className="flex items-center gap-3 transition-colors hover:text-primary">
                  <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-md border bg-muted/30">
                    <Icon className="h-4 w-4 text-muted-foreground" />
                  </span>
                  <span className="min-w-0 text-sm font-semibold text-foreground">{operation.title}</span>
                </Link>
                <div className="mt-4 flex gap-2">
                  <Button variant="outline" size="sm" asChild>
                    <Link href={operation.href}>Open</Link>
                  </Button>
                  {operation.createHref && (
                    <Button size="sm" asChild>
                      <Link href={operation.createHref}>{operation.createLabel}</Link>
                    </Button>
                  )}
                </div>
              </div>
            )
          })}
        </div>
      </EnterpriseSection>
    </EnterprisePage>
  )
}
