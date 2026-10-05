"use client"

import { FormEvent, useMemo, useState } from "react"
import Link from "next/link"
import { ArrowLeft, Check, Package, Plus, Star, Trash2 } from "lucide-react"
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
import { Textarea } from "@/components/ui/textarea"
import { BILLING_PERIODS, BILLING_PERMISSIONS, BILLING_ROUTES } from "@/features/billing/constants"
import { useCreatePlan, useDeletePlan, usePlans, useUpdatePlan } from "@/features/billing/hooks"
import type { BillingPeriod, SubscriptionPlan } from "@/features/billing/types"
import { usePermissions } from "@/hooks/use-permissions"
import { useToast } from "@/hooks/use-toast"

const emptyForm = {
  name: "",
  slug: "",
  description: "",
  price: 0,
  billing_period: "monthly" as BillingPeriod,
  trial_days: 0,
  is_active: true,
  is_default: false,
  features: "[]",
  limits: "{}",
}

function money(value?: string | number | null) {
  return new Intl.NumberFormat(undefined, { style: "currency", currency: "USD" }).format(Number(value || 0))
}

function parseJson(value: string) {
  const trimmed = value.trim()
  return trimmed ? JSON.parse(trimmed) : undefined
}

export default function BillingPlansPage() {
  const { can } = usePermissions()
  const { toast } = useToast()
  const [includeInactive, setIncludeInactive] = useState(true)
  const [open, setOpen] = useState(false)
  const [editing, setEditing] = useState<SubscriptionPlan | null>(null)
  const [form, setForm] = useState(emptyForm)
  const plansQuery = usePlans({ page: 1, page_size: 100, include_inactive: includeInactive })
  const createPlan = useCreatePlan({ onSuccess: () => closeDialog() })
  const updatePlan = useUpdatePlan({ onSuccess: () => closeDialog() })
  const deletePlan = useDeletePlan()
  const plans = useMemo(() => plansQuery.data?.items || [], [plansQuery.data?.items])

  const closeDialog = () => {
    setOpen(false)
    setEditing(null)
    setForm(emptyForm)
  }

  const editPlan = (plan: SubscriptionPlan) => {
    setEditing(plan)
    setForm({
      name: plan.name,
      slug: plan.slug,
      description: plan.description || "",
      price: Number(plan.price),
      billing_period: plan.billing_period,
      trial_days: plan.trial_days,
      is_active: plan.is_active,
      is_default: plan.is_default,
      features: JSON.stringify(plan.features || [], null, 2),
      limits: JSON.stringify(plan.limits || {}, null, 2),
    })
    setOpen(true)
  }

  const submit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    let features: Record<string, unknown>[] | undefined
    let limits: Record<string, unknown> | undefined
    try {
      features = parseJson(form.features)
      limits = parseJson(form.limits)
    } catch {
      toast.error("Invalid JSON", "Features and limits must be valid JSON.")
      return
    }
    const payload = {
      name: form.name,
      description: form.description || undefined,
      price: Number(form.price),
      billing_period: form.billing_period,
      trial_days: Number(form.trial_days),
      is_active: form.is_active,
      is_default: form.is_default,
      features,
      limits,
    }
    if (editing) {
      updatePlan.mutate({ id: editing.id, data: payload })
    } else {
      createPlan.mutate({ ...payload, slug: form.slug || undefined })
    }
  }

  return (
    <PermissionGuard permission={BILLING_PERMISSIONS.PLAN_READ} fallback={<div className="mx-auto w-full max-w-7xl px-4 py-6 sm:px-6 lg:px-8"><Card><CardHeader><CardTitle>Plans</CardTitle><CardDescription>You do not have permission to view plans.</CardDescription></CardHeader></Card></div>}>
      <div className="mx-auto w-full max-w-7xl space-y-6 px-4 py-6 sm:px-6 lg:px-8">
        <div className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
          <div>
            <Button variant="ghost" asChild className="mb-2 -ml-3"><Link href={BILLING_ROUTES.DASHBOARD}><ArrowLeft className="mr-2 h-4 w-4" />Billing</Link></Button>
            <div className="flex items-center gap-2 text-sm font-medium text-muted-foreground"><Package className="h-4 w-4" />Plan Catalog</div>
            <h1 className="mt-2 text-3xl font-semibold tracking-tight">Subscription Plans</h1>
            <p className="mt-1 max-w-2xl text-sm text-muted-foreground">Manage commercial packaging, billing periods, plan limits, and trial policies.</p>
          </div>
          <div className="flex items-center gap-3">
            <div className="flex items-center gap-2 rounded-md border px-3 py-2"><Label htmlFor="inactive">Inactive</Label><Switch id="inactive" checked={includeInactive} onCheckedChange={setIncludeInactive} /></div>
            <PermissionGuard permission={BILLING_PERMISSIONS.PLAN_CREATE}>
              <Dialog open={open} onOpenChange={(next) => next ? setOpen(true) : closeDialog()}>
                <DialogTrigger asChild><Button><Plus className="mr-2 h-4 w-4" />New</Button></DialogTrigger>
                <DialogContent className="max-w-2xl">
                  <form onSubmit={submit} className="space-y-4">
                    <DialogHeader><DialogTitle>{editing ? "Edit Plan" : "Create Plan"}</DialogTitle><DialogDescription>Plan slugs are immutable after creation.</DialogDescription></DialogHeader>
                    <div className="grid gap-3 sm:grid-cols-2">
                      <div><Label>Name</Label><Input value={form.name} onChange={(event) => setForm({ ...form, name: event.target.value })} required /></div>
                      <div><Label>Slug</Label><Input value={form.slug} onChange={(event) => setForm({ ...form, slug: event.target.value })} disabled={Boolean(editing)} /></div>
                      <div><Label>Price</Label><Input type="number" min={0} step="0.01" value={form.price} onChange={(event) => setForm({ ...form, price: Number(event.target.value) })} /></div>
                      <div><Label>Period</Label><Select value={form.billing_period} onValueChange={(value) => setForm({ ...form, billing_period: value as BillingPeriod })}><SelectTrigger><SelectValue /></SelectTrigger><SelectContent>{BILLING_PERIODS.map((item) => <SelectItem key={item.value} value={item.value}>{item.label}</SelectItem>)}</SelectContent></Select></div>
                      <div><Label>Trial Days</Label><Input type="number" min={0} value={form.trial_days} onChange={(event) => setForm({ ...form, trial_days: Number(event.target.value) })} /></div>
                      <div className="flex items-center justify-between rounded-md border p-3"><Label>Default Plan</Label><Switch checked={form.is_default} onCheckedChange={(checked) => setForm({ ...form, is_default: checked })} /></div>
                    </div>
                    <Label>Description</Label><Textarea value={form.description} onChange={(event) => setForm({ ...form, description: event.target.value })} />
                    <div className="grid gap-3 sm:grid-cols-2">
                      <div><Label>Features JSON</Label><Textarea className="min-h-32 font-mono" value={form.features} onChange={(event) => setForm({ ...form, features: event.target.value })} /></div>
                      <div><Label>Limits JSON</Label><Textarea className="min-h-32 font-mono" value={form.limits} onChange={(event) => setForm({ ...form, limits: event.target.value })} /></div>
                    </div>
                    <div className="flex items-center justify-between rounded-md border p-3"><Label>Active</Label><Switch checked={form.is_active} onCheckedChange={(checked) => setForm({ ...form, is_active: checked })} /></div>
                    <DialogFooter><Button type="submit" loading={createPlan.isPending || updatePlan.isPending}>{editing ? "Save" : "Create"}</Button></DialogFooter>
                  </form>
                </DialogContent>
              </Dialog>
            </PermissionGuard>
          </div>
        </div>

        <Card>
          <CardHeader><CardTitle className="text-xl">Plans</CardTitle><CardDescription>{plansQuery.data?.total || 0} plans in this tenant.</CardDescription></CardHeader>
          <CardContent>
            {plansQuery.isLoading ? <div className="space-y-3">{Array.from({ length: 6 }).map((_, index) => <Skeleton key={index} className="h-12 w-full" />)}</div> : (
              <Table>
                <TableHeader><TableRow><TableHead>Name</TableHead><TableHead>Price</TableHead><TableHead>Trial</TableHead><TableHead>Limits</TableHead><TableHead>Status</TableHead><TableHead className="text-right">Actions</TableHead></TableRow></TableHeader>
                <TableBody>
                  {plans.map((plan) => (
                    <TableRow key={plan.id}>
                      <TableCell><div className="flex items-center gap-2 font-medium">{plan.name}{plan.is_default && <Star className="h-4 w-4 text-amber-500" />}</div><div className="text-xs text-muted-foreground">{plan.slug}</div></TableCell>
                      <TableCell>{money(plan.price)} <span className="text-xs text-muted-foreground">/{plan.billing_period}</span></TableCell>
                      <TableCell>{plan.trial_days} days</TableCell>
                      <TableCell>{Object.keys(plan.limits || {}).length} metrics</TableCell>
                      <TableCell><Badge variant={plan.is_active ? "success" : "outline"}>{plan.is_active ? "Active" : "Inactive"}</Badge></TableCell>
                      <TableCell><div className="flex justify-end gap-1">
                        {can(BILLING_PERMISSIONS.PLAN_UPDATE) && <Button variant="ghost" size="icon" onClick={() => editPlan(plan)} aria-label="Edit plan"><Check className="h-4 w-4" /></Button>}
                        {can(BILLING_PERMISSIONS.PLAN_DELETE) && <Button variant="ghost" size="icon" onClick={() => deletePlan.mutate(plan.id)} aria-label="Delete plan"><Trash2 className="h-4 w-4" /></Button>}
                      </div></TableCell>
                    </TableRow>
                  ))}
                  {!plans.length && <TableRow><TableCell colSpan={6} className="h-24 text-center text-muted-foreground">No plans found.</TableCell></TableRow>}
                </TableBody>
              </Table>
            )}
          </CardContent>
        </Card>
      </div>
    </PermissionGuard>
  )
}
