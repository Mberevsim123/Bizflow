"use client"

import { FormEvent, useMemo, useState } from "react"
import Link from "next/link"
import { ArrowLeft, Ban, Pause, Play, Plus, RefreshCw } from "lucide-react"
import { PermissionGuard } from "@/components/access/permission-guard"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle, DialogTrigger } from "@/components/ui/dialog"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { Skeleton } from "@/components/ui/skeleton"
import { Switch } from "@/components/ui/switch"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import { BILLING_PERMISSIONS, BILLING_ROUTES, STATUS_TONES, SUBSCRIPTION_STATUSES } from "@/features/billing/constants"
import { useCreateSubscription, usePlans, useSubscription, useSubscriptionAction, useSubscriptions, useTrackUsage, useUsageLimits } from "@/features/billing/hooks"
import type { Subscription, SubscriptionFilters, SubscriptionStatus } from "@/features/billing/types"
import { useCustomers } from "@/features/crm/hooks"
import { usePermissions } from "@/hooks/use-permissions"
import { useOrganizationStore } from "@/stores"

const emptyForm = {
  customer_id: "",
  plan_id: "",
  currency: "USD",
  billing_day: 1,
  discount: 0,
  auto_renew: true,
}

function money(value?: string | number | null, currency = "USD") {
  return new Intl.NumberFormat(undefined, { style: "currency", currency }).format(Number(value || 0))
}

function formatDate(value?: string | null) {
  if (!value) return "Never"
  return new Intl.DateTimeFormat(undefined, { dateStyle: "medium" }).format(new Date(value))
}

function titleize(value: string) {
  return value.replaceAll("_", " ")
}

export default function BillingSubscriptionsPage() {
  const { can } = usePermissions()
  const organizationId = useOrganizationStore((state) => state.currentOrganization?.id || "")
  const [filters, setFilters] = useState<SubscriptionFilters>({ page: 1, page_size: 20 })
  const [open, setOpen] = useState(false)
  const [selected, setSelected] = useState<Subscription | null>(null)
  const [usageForm, setUsageForm] = useState({ metric: "", amount: 1 })
  const [form, setForm] = useState(emptyForm)

  const subscriptionsQuery = useSubscriptions(filters)
  const plansQuery = usePlans({ page: 1, page_size: 100 })
  const customersQuery = useCustomers(organizationId, { limit: 100, offset: 0 }, { enabled: Boolean(organizationId) })
  const detailQuery = useSubscription(selected?.id)
  const limitsQuery = useUsageLimits(selected?.id)
  const createSubscription = useCreateSubscription({ onSuccess: () => {
    setOpen(false)
    setForm(emptyForm)
  } })
  const cancelSubscription = useSubscriptionAction("cancel")
  const pauseSubscription = useSubscriptionAction("pause")
  const resumeSubscription = useSubscriptionAction("resume")
  const trackUsage = useTrackUsage({ onSuccess: () => setUsageForm({ metric: "", amount: 1 }) })

  const subscriptions = useMemo(() => subscriptionsQuery.data?.items || [], [subscriptionsQuery.data?.items])
  const plans = plansQuery.data?.items || []
  const customers = customersQuery.data?.items || []
  const page = subscriptionsQuery.data?.page || 1
  const pages = subscriptionsQuery.data?.pages || 1

  const submit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    createSubscription.mutate({
      customer_id: form.customer_id,
      plan_id: form.plan_id,
      currency: form.currency,
      billing_day: Number(form.billing_day),
      discount: Number(form.discount),
      auto_renew: form.auto_renew,
    })
  }

  const trackSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    if (!selected) return
    trackUsage.mutate({ id: selected.id, metric: usageForm.metric, amount: Number(usageForm.amount) })
  }

  return (
    <PermissionGuard permission={BILLING_PERMISSIONS.SUBSCRIPTION_READ} fallback={<div className="mx-auto w-full max-w-7xl px-4 py-6 sm:px-6 lg:px-8"><Card><CardHeader><CardTitle>Subscriptions</CardTitle><CardDescription>You do not have permission to view subscriptions.</CardDescription></CardHeader></Card></div>}>
      <div className="mx-auto w-full max-w-7xl space-y-6 px-4 py-6 sm:px-6 lg:px-8">
        <div className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
          <div>
            <Button variant="ghost" asChild className="mb-2 -ml-3"><Link href={BILLING_ROUTES.DASHBOARD}><ArrowLeft className="mr-2 h-4 w-4" />Billing</Link></Button>
            <div className="flex items-center gap-2 text-sm font-medium text-muted-foreground"><RefreshCw className="h-4 w-4" />Lifecycle</div>
            <h1 className="mt-2 text-3xl font-semibold tracking-tight">Subscriptions</h1>
            <p className="mt-1 max-w-2xl text-sm text-muted-foreground">Manage customer plans, renewals, pauses, cancellations, and usage tracking.</p>
          </div>
          <PermissionGuard permission={BILLING_PERMISSIONS.SUBSCRIPTION_CREATE}>
            <Dialog open={open} onOpenChange={setOpen}>
              <DialogTrigger asChild><Button><Plus className="mr-2 h-4 w-4" />New</Button></DialogTrigger>
              <DialogContent>
                <form onSubmit={submit} className="space-y-4">
                  <DialogHeader><DialogTitle>Create Subscription</DialogTitle><DialogDescription>Creating a subscription will generate the initial invoice.</DialogDescription></DialogHeader>
                  <div className="grid gap-3">
                    <Label>Customer</Label>
                    <Select value={form.customer_id} onValueChange={(value) => setForm({ ...form, customer_id: value })}>
                      <SelectTrigger><SelectValue placeholder="Select customer" /></SelectTrigger>
                      <SelectContent>{customers.map((customer) => <SelectItem key={customer.id} value={customer.id}>{customer.display_name}</SelectItem>)}</SelectContent>
                    </Select>
                    <Label>Plan</Label>
                    <Select value={form.plan_id} onValueChange={(value) => setForm({ ...form, plan_id: value })}>
                      <SelectTrigger><SelectValue placeholder="Select plan" /></SelectTrigger>
                      <SelectContent>{plans.map((plan) => <SelectItem key={plan.id} value={plan.id}>{plan.name} - {money(plan.price)}</SelectItem>)}</SelectContent>
                    </Select>
                    <div className="grid gap-3 sm:grid-cols-3">
                      <div><Label>Currency</Label><Input value={form.currency} maxLength={3} onChange={(event) => setForm({ ...form, currency: event.target.value.toUpperCase() })} /></div>
                      <div><Label>Billing Day</Label><Input type="number" min={1} max={28} value={form.billing_day} onChange={(event) => setForm({ ...form, billing_day: Number(event.target.value) })} /></div>
                      <div><Label>Discount %</Label><Input type="number" min={0} max={100} value={form.discount} onChange={(event) => setForm({ ...form, discount: Number(event.target.value) })} /></div>
                    </div>
                    <div className="flex items-center justify-between rounded-md border p-3"><Label>Auto renew</Label><Switch checked={form.auto_renew} onCheckedChange={(checked) => setForm({ ...form, auto_renew: checked })} /></div>
                  </div>
                  <DialogFooter><Button type="submit" loading={createSubscription.isPending}>Create</Button></DialogFooter>
                </form>
              </DialogContent>
            </Dialog>
          </PermissionGuard>
        </div>

        <Card>
          <CardHeader><CardTitle className="text-xl">Subscriptions</CardTitle><CardDescription>{subscriptionsQuery.data?.total || 0} subscriptions</CardDescription></CardHeader>
          <CardContent>
            <div className="mb-4 grid gap-3 md:grid-cols-3">
              <Select value={filters.status || "all"} onValueChange={(value) => setFilters((current) => ({ ...current, status: value as SubscriptionStatus | "all", page: 1 }))}>
                <SelectTrigger><SelectValue /></SelectTrigger>
                <SelectContent><SelectItem value="all">All statuses</SelectItem>{SUBSCRIPTION_STATUSES.map((item) => <SelectItem key={item.value} value={item.value}>{item.label}</SelectItem>)}</SelectContent>
              </Select>
              <Select value={filters.plan_id || "all"} onValueChange={(value) => setFilters((current) => ({ ...current, plan_id: value === "all" ? undefined : value, page: 1 }))}>
                <SelectTrigger><SelectValue /></SelectTrigger>
                <SelectContent><SelectItem value="all">All plans</SelectItem>{plans.map((plan) => <SelectItem key={plan.id} value={plan.id}>{plan.name}</SelectItem>)}</SelectContent>
              </Select>
            </div>

            {subscriptionsQuery.isLoading ? <div className="space-y-3">{Array.from({ length: 6 }).map((_, index) => <Skeleton key={index} className="h-12 w-full" />)}</div> : (
              <Table>
                <TableHeader><TableRow><TableHead>Customer</TableHead><TableHead>Plan</TableHead><TableHead>Status</TableHead><TableHead>Renewal</TableHead><TableHead>Billing</TableHead><TableHead className="text-right">Actions</TableHead></TableRow></TableHeader>
                <TableBody>
                  {subscriptions.map((subscription) => (
                    <TableRow key={subscription.id}>
                      <TableCell><button className="text-left font-medium hover:underline" onClick={() => setSelected(subscription)}>{subscription.customer_name || subscription.customer_id}</button></TableCell>
                      <TableCell>{subscription.plan_name || subscription.plan_id}</TableCell>
                      <TableCell><Badge variant={STATUS_TONES[subscription.status] || "outline"}>{titleize(subscription.status)}</Badge></TableCell>
                      <TableCell>{formatDate(subscription.end_date)}</TableCell>
                      <TableCell>{money(subscription.plan_price, subscription.currency)} on day {subscription.billing_day}</TableCell>
                      <TableCell><div className="flex justify-end gap-1">
                        {can(BILLING_PERMISSIONS.SUBSCRIPTION_PAUSE) && subscription.status === "active" && <Button variant="ghost" size="icon" onClick={() => pauseSubscription.mutate(subscription.id)} aria-label="Pause subscription"><Pause className="h-4 w-4" /></Button>}
                        {can(BILLING_PERMISSIONS.SUBSCRIPTION_RESUME) && subscription.status === "paused" && <Button variant="ghost" size="icon" onClick={() => resumeSubscription.mutate(subscription.id)} aria-label="Resume subscription"><Play className="h-4 w-4" /></Button>}
                        {can(BILLING_PERMISSIONS.SUBSCRIPTION_CANCEL) && ["active", "trialing"].includes(subscription.status) && <Button variant="ghost" size="icon" onClick={() => cancelSubscription.mutate(subscription.id)} aria-label="Cancel subscription"><Ban className="h-4 w-4" /></Button>}
                      </div></TableCell>
                    </TableRow>
                  ))}
                  {!subscriptions.length && <TableRow><TableCell colSpan={6} className="h-24 text-center text-muted-foreground">No subscriptions found.</TableCell></TableRow>}
                </TableBody>
              </Table>
            )}
            <div className="mt-4 flex items-center justify-between">
              <Button variant="outline" disabled={page <= 1} onClick={() => setFilters((current) => ({ ...current, page: Math.max(1, page - 1) }))}>Previous</Button>
              <span className="text-sm text-muted-foreground">Page {page} of {pages}</span>
              <Button variant="outline" disabled={page >= pages} onClick={() => setFilters((current) => ({ ...current, page: page + 1 }))}>Next</Button>
            </div>
          </CardContent>
        </Card>

        <Dialog open={Boolean(selected)} onOpenChange={(openDetail) => !openDetail && setSelected(null)}>
          <DialogContent className="max-w-4xl">
            <DialogHeader><DialogTitle>Subscription Detail</DialogTitle><DialogDescription>{selected?.customer_name || selected?.customer_id}</DialogDescription></DialogHeader>
            <div className="max-h-[70vh] space-y-4 overflow-auto">
              <div className="grid gap-3 md:grid-cols-3">
                <div className="rounded-md border p-3"><p className="text-xs text-muted-foreground">Days Remaining</p><p className="text-xl font-semibold">{detailQuery.data?.days_remaining ?? "-"}</p></div>
                <div className="rounded-md border p-3"><p className="text-xs text-muted-foreground">Trial Days</p><p className="text-xl font-semibold">{detailQuery.data?.days_in_trial ?? "-"}</p></div>
                <div className="rounded-md border p-3"><p className="text-xs text-muted-foreground">Auto Renew</p><p className="text-xl font-semibold">{detailQuery.data?.auto_renew ? "Yes" : "No"}</p></div>
              </div>
              <div>
                <p className="mb-2 text-sm font-medium">Usage Limits</p>
                <div className="space-y-2">
                  {(limitsQuery.data || []).map((limit) => (
                    <div key={limit.metric} className="rounded-md border p-3">
                      <div className="flex items-center justify-between text-sm"><span className="font-medium">{limit.metric}</span><span>{limit.current_usage} / {limit.limit ?? "unlimited"} {limit.unit}</span></div>
                      <div className="mt-2 h-2 overflow-hidden rounded bg-muted"><div className="h-full bg-primary" style={{ width: `${Math.min(100, limit.percentage_used)}%` }} /></div>
                    </div>
                  ))}
                  {!(limitsQuery.data || []).length && <p className="text-sm text-muted-foreground">No plan limits configured.</p>}
                </div>
              </div>
              {can(BILLING_PERMISSIONS.USAGE_TRACK) && (
                <form onSubmit={trackSubmit} className="grid gap-3 rounded-md border p-3 sm:grid-cols-[1fr_140px_auto]">
                  <Input value={usageForm.metric} onChange={(event) => setUsageForm({ ...usageForm, metric: event.target.value })} placeholder="Metric" required />
                  <Input type="number" min={0.01} step="0.01" value={usageForm.amount} onChange={(event) => setUsageForm({ ...usageForm, amount: Number(event.target.value) })} required />
                  <Button type="submit" loading={trackUsage.isPending}>Track</Button>
                </form>
              )}
            </div>
          </DialogContent>
        </Dialog>
      </div>
    </PermissionGuard>
  )
}
