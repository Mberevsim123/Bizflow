"use client"

import { useState } from "react"
import { ArrowRight, BarChart3, Boxes, BriefcaseBusiness, FileText, LineChart, PackageSearch, ReceiptText, Users } from "lucide-react"
import { useRouter } from "next/navigation"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { ANALYTICS_PERIODS, ANALYTICS_ROUTES } from "@/features/analytics/constants"
import { useAnalyticsSummary, useKpis, useTrends } from "@/features/analytics/hooks"
import type { AnalyticsPeriod } from "@/features/analytics/types"
import { cn } from "@/lib/utils"
import {
  AnalyticsLoading,
  AnalyticsMetricCard,
  AnalyticsPageHeader,
  AnalyticsSectionCard,
  formatDate,
  formatMetric,
} from "./analytics-ui"

const workspaces = [
  { label: "Dashboards", route: ANALYTICS_ROUTES.DASHBOARDS, description: "Configure tenant dashboards and widgets.", icon: BarChart3 },
  { label: "Reports", route: ANALYTICS_ROUTES.REPORTS, description: "Create, generate, and export reports.", icon: FileText },
  { label: "Schedules", route: ANALYTICS_ROUTES.SCHEDULES, description: "Automate report delivery cycles.", icon: LineChart },
] as const

export function AnalyticsDashboard({ className }: { className?: string }) {
  const router = useRouter()
  const [period, setPeriod] = useState<AnalyticsPeriod>("month")
  const summary = useAnalyticsSummary()
  const kpis = useKpis(period)
  const trends = useTrends("revenue", period)
  const data = summary.data

  if (summary.isLoading) return <AnalyticsLoading />

  return (
    <div className={cn("space-y-6", className)}>
      <AnalyticsPageHeader
        title="Analytics"
        description="Tenant-scoped business intelligence across revenue, inventory, customers, finance, reports, and scheduled delivery."
        icon={BarChart3}
        actions={
          <Select value={period} onValueChange={(value) => setPeriod(value as AnalyticsPeriod)}>
            <SelectTrigger className="w-44">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              {ANALYTICS_PERIODS.map((item) => (
                <SelectItem key={item.value} value={item.value}>{item.label}</SelectItem>
              ))}
            </SelectContent>
          </Select>
        }
      />

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <AnalyticsMetricCard label="Revenue" value={formatMetric(data?.sales.total_revenue, "currency")} detail={`${data?.sales.total_orders || 0} orders`} icon={ReceiptText} tone="success" />
        <AnalyticsMetricCard label="Stock Value" value={formatMetric(data?.inventory.total_stock_value, "currency")} detail={`${data?.inventory.low_stock_items || 0} low stock items`} icon={Boxes} tone={(data?.inventory.low_stock_items || 0) > 0 ? "warning" : "default"} />
        <AnalyticsMetricCard label="Active Customers" value={formatMetric(data?.customers.active_customers)} detail={`${data?.customers.new_customers || 0} new this period`} icon={Users} tone="info" />
        <AnalyticsMetricCard label="Net Profit" value={formatMetric(data?.financial.net_profit, "currency")} detail={`${formatMetric(data?.financial.profit_margin, "percentage")} margin`} icon={BriefcaseBusiness} tone={(data?.financial.net_profit || 0) >= 0 ? "success" : "danger"} />
      </div>

      <div className="grid gap-6 xl:grid-cols-12">
        <AnalyticsSectionCard title="KPI Board" description="Backend-computed key performance indicators for the selected period." className="xl:col-span-7">
          <div className="grid gap-3 sm:grid-cols-2">
            {(kpis.data || []).map((item) => (
              <div key={item.name} className="rounded-md border p-4">
                <p className="text-sm text-muted-foreground">{item.name}</p>
                <div className="mt-2 text-xl font-semibold">{formatMetric(item.value, item.unit)}</div>
                <p className="mt-1 text-xs text-muted-foreground capitalize">{item.period}</p>
              </div>
            ))}
          </div>
        </AnalyticsSectionCard>

        <AnalyticsSectionCard title="Revenue Trend" description="Trend endpoint response for revenue analysis." className="xl:col-span-5">
          <div className="space-y-3">
            {(trends.data || []).slice(-6).map((point) => (
              <div key={point.period} className="flex items-center justify-between rounded-md border p-3">
                <span className="text-sm font-medium">{point.period}</span>
                <span className="text-sm text-muted-foreground">{formatMetric(point.value, "currency")}</span>
              </div>
            ))}
          </div>
        </AnalyticsSectionCard>
      </div>

      <AnalyticsSectionCard title="Analytics Workspaces" description={`Last refreshed ${formatDate(data?.timestamp)}`}>
        <div className="grid gap-3 md:grid-cols-3">
          {workspaces.map((workspace) => {
            const Icon = workspace.icon
            return (
              <button
                key={workspace.label}
                type="button"
                onClick={() => router.push(workspace.route)}
                className="group flex min-h-28 items-start gap-3 rounded-md border bg-background p-4 text-left transition-colors hover:border-primary/40 hover:bg-muted/40"
              >
                <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-md bg-muted">
                  <Icon className="h-4 w-4 text-muted-foreground" />
                </span>
                <span className="min-w-0 flex-1">
                  <span className="flex items-center justify-between gap-2 font-medium">
                    {workspace.label}
                    <ArrowRight className="h-4 w-4 text-muted-foreground transition-transform group-hover:translate-x-0.5" />
                  </span>
                  <span className="mt-1 block text-sm text-muted-foreground">{workspace.description}</span>
                </span>
              </button>
            )
          })}
        </div>
      </AnalyticsSectionCard>

      <AnalyticsSectionCard title="Risk Signals" description="Operational indicators that need attention.">
        <div className="grid gap-3 sm:grid-cols-3">
          <AnalyticsMetricCard label="Out of Stock" value={formatMetric(data?.inventory.out_of_stock_items)} icon={PackageSearch} tone={(data?.inventory.out_of_stock_items || 0) > 0 ? "danger" : "success"} />
          <AnalyticsMetricCard label="Receivables" value={formatMetric(data?.financial.accounts_receivable, "currency")} icon={ReceiptText} tone="warning" />
          <AnalyticsMetricCard label="Payables" value={formatMetric(data?.financial.accounts_payable, "currency")} icon={FileText} tone="info" />
        </div>
      </AnalyticsSectionCard>
    </div>
  )
}
