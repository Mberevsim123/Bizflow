"use client"

import Link from "next/link"
import { ArrowRight, CreditCard, FileText, Package, RefreshCw } from "lucide-react"
import { PermissionGuard } from "@/components/access/permission-guard"
import { Badge } from "@/components/ui/badge"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Skeleton } from "@/components/ui/skeleton"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import { BILLING_PERMISSIONS, BILLING_ROUTES, STATUS_TONES } from "@/features/billing/constants"
import { useBillingSummary, useInvoices, usePlans, useSubscriptions } from "@/features/billing/hooks"

function money(value?: string | number | null, currency = "USD") {
  return new Intl.NumberFormat(undefined, { style: "currency", currency }).format(Number(value || 0))
}

function titleize(value: string) {
  return value.replaceAll("_", " ")
}

const workspaces = [
  { label: "Plans", href: BILLING_ROUTES.PLANS, icon: Package, description: "Pricing, limits, trials, and default plan controls." },
  { label: "Subscriptions", href: BILLING_ROUTES.SUBSCRIPTIONS, icon: RefreshCw, description: "Customer subscriptions, lifecycle states, usage, and renewals." },
  { label: "Invoices", href: BILLING_ROUTES.INVOICES, icon: FileText, description: "Invoices, payment capture, refunds, and collection status." },
] as const

export default function BillingPage() {
  const summary = useBillingSummary()
  const plans = usePlans({ page: 1, page_size: 5, include_inactive: true })
  const subscriptions = useSubscriptions({ page: 1, page_size: 5 })
  const invoices = useInvoices({ page: 1, page_size: 5 })

  return (
    <PermissionGuard
      permission={BILLING_PERMISSIONS.SUMMARY_READ}
      fallback={
        <div className="mx-auto w-full max-w-7xl px-4 py-6 sm:px-6 lg:px-8">
          <Card><CardHeader><CardTitle>Billing</CardTitle><CardDescription>You do not have permission to view billing.</CardDescription></CardHeader></Card>
        </div>
      }
    >
      <div className="mx-auto w-full max-w-7xl space-y-6 px-4 py-6 sm:px-6 lg:px-8">
        <div>
          <div className="flex items-center gap-2 text-sm font-medium text-muted-foreground">
            <CreditCard className="h-4 w-4" />
            Revenue Operations
          </div>
          <h1 className="mt-2 text-3xl font-semibold tracking-tight">Billing</h1>
          <p className="mt-1 max-w-2xl text-sm text-muted-foreground">
            Manage subscription plans, customer billing lifecycle, invoices, payments, and usage governance.
          </p>
        </div>

        <div className="grid gap-4 md:grid-cols-4">
          {summary.isLoading ? Array.from({ length: 4 }).map((_, index) => <Skeleton key={index} className="h-28" />) : (
            <>
              <Card><CardHeader className="pb-2"><CardDescription>MRR</CardDescription><CardTitle className="text-2xl">{money(summary.data?.monthly_recurring_revenue)}</CardTitle></CardHeader></Card>
              <Card><CardHeader className="pb-2"><CardDescription>ARR</CardDescription><CardTitle className="text-2xl">{money(summary.data?.annual_recurring_revenue)}</CardTitle></CardHeader></Card>
              <Card><CardHeader className="pb-2"><CardDescription>Active Subscriptions</CardDescription><CardTitle className="text-2xl">{summary.data?.active_subscriptions || 0}</CardTitle></CardHeader></Card>
              <Card><CardHeader className="pb-2"><CardDescription>Trials</CardDescription><CardTitle className="text-2xl">{summary.data?.trial_subscriptions || 0}</CardTitle></CardHeader></Card>
            </>
          )}
        </div>

        <Card>
          <CardHeader>
            <CardTitle className="text-xl">Workspaces</CardTitle>
            <CardDescription>Operational billing surfaces for finance and tenant administrators.</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="grid gap-3 md:grid-cols-3">
              {workspaces.map((workspace) => {
                const Icon = workspace.icon
                return (
                  <Link key={workspace.href} href={workspace.href} className="group flex min-h-28 items-start gap-3 rounded-md border bg-background p-4 transition-colors hover:border-primary/40 hover:bg-muted/40">
                    <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-md bg-muted"><Icon className="h-4 w-4 text-muted-foreground" /></span>
                    <span className="min-w-0 flex-1">
                      <span className="flex items-center justify-between gap-2 font-medium">{workspace.label}<ArrowRight className="h-4 w-4 text-muted-foreground transition-transform group-hover:translate-x-0.5" /></span>
                      <span className="mt-1 block text-sm text-muted-foreground">{workspace.description}</span>
                    </span>
                  </Link>
                )
              })}
            </div>
          </CardContent>
        </Card>

        <div className="grid gap-6 xl:grid-cols-2">
          <Card>
            <CardHeader><CardTitle className="text-xl">Plan Mix</CardTitle><CardDescription>{plans.data?.total || 0} configured plans</CardDescription></CardHeader>
            <CardContent>
              <Table>
                <TableHeader><TableRow><TableHead>Plan</TableHead><TableHead>Price</TableHead><TableHead>Status</TableHead></TableRow></TableHeader>
                <TableBody>
                  {(plans.data?.items || []).map((plan) => (
                    <TableRow key={plan.id}><TableCell className="font-medium">{plan.name}</TableCell><TableCell>{money(plan.price)}</TableCell><TableCell><Badge variant={plan.is_active ? "success" : "outline"}>{plan.is_active ? "Active" : "Inactive"}</Badge></TableCell></TableRow>
                  ))}
                  {!(plans.data?.items || []).length && <TableRow><TableCell colSpan={3} className="h-20 text-center text-muted-foreground">No plans found.</TableCell></TableRow>}
                </TableBody>
              </Table>
            </CardContent>
          </Card>

          <Card>
            <CardHeader><CardTitle className="text-xl">Recent Invoices</CardTitle><CardDescription>{invoices.data?.total || 0} invoices</CardDescription></CardHeader>
            <CardContent>
              <Table>
                <TableHeader><TableRow><TableHead>Invoice</TableHead><TableHead>Total</TableHead><TableHead>Status</TableHead></TableRow></TableHeader>
                <TableBody>
                  {(invoices.data?.items || []).map((invoice) => (
                    <TableRow key={invoice.id}><TableCell className="font-medium">{invoice.invoice_number}</TableCell><TableCell>{money(invoice.total, invoice.currency)}</TableCell><TableCell><Badge variant={STATUS_TONES[invoice.status] || "outline"}>{titleize(invoice.status)}</Badge></TableCell></TableRow>
                  ))}
                  {!(invoices.data?.items || []).length && <TableRow><TableCell colSpan={3} className="h-20 text-center text-muted-foreground">No invoices found.</TableCell></TableRow>}
                </TableBody>
              </Table>
            </CardContent>
          </Card>
        </div>

        <Card>
          <CardHeader><CardTitle className="text-xl">Subscription Status</CardTitle><CardDescription>{subscriptions.data?.total || 0} customer subscriptions</CardDescription></CardHeader>
          <CardContent>
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
              {(summary.data?.by_status || []).map((item) => (
                <div key={item.status} className="rounded-md border p-4">
                  <p className="text-sm text-muted-foreground capitalize">{titleize(item.status)}</p>
                  <p className="mt-2 text-2xl font-semibold">{item.count}</p>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      </div>
    </PermissionGuard>
  )
}
