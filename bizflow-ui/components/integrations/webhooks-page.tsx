"use client"

import { FormEvent, useState } from "react"
import Link from "next/link"
import { ArrowLeft, BellRing, Play, Plus, Trash2 } from "lucide-react"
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
import { INTEGRATION_PERMISSIONS, INTEGRATION_ROUTES, STATUS_TONES, WEBHOOK_EVENTS } from "@/features/integrations/constants"
import { useCreateWebhook, useDeleteWebhook, useDeliverWebhook, useIntegrations, useUpdateWebhook, useWebhookDeliveries, useWebhooks } from "@/features/integrations/hooks"
import type { Webhook, WebhookFilters } from "@/features/integrations/types"
import { usePermissions } from "@/hooks/use-permissions"
import { useToast } from "@/hooks/use-toast"

const emptyWebhook = {
  name: "",
  url: "",
  events: ["order.created"],
  integration_id: "none",
  secret: "",
  retry_count: 3,
  timeout_seconds: 30,
}

function parseJson(value: string): Record<string, unknown> {
  const trimmed = value.trim()
  return trimmed ? JSON.parse(trimmed) : {}
}

function formatDate(value?: string | null) {
  if (!value) return "Never"
  return new Intl.DateTimeFormat(undefined, { dateStyle: "medium", timeStyle: "short" }).format(new Date(value))
}

export default function WebhooksPage() {
  const { can } = usePermissions()
  const { toast } = useToast()
  const [filters, setFilters] = useState<WebhookFilters>({ page: 1, page_size: 20 })
  const [createOpen, setCreateOpen] = useState(false)
  const [deliveryTarget, setDeliveryTarget] = useState<Webhook | null>(null)
  const [historyTarget, setHistoryTarget] = useState<Webhook | null>(null)
  const [form, setForm] = useState(emptyWebhook)
  const [deliveryForm, setDeliveryForm] = useState({ event: "order.created", payload: "{\n  \"source\": \"manual\"\n}", idempotency_key: "" })

  const integrationsQuery = useIntegrations({ page: 1, page_size: 100 })
  const webhooksQuery = useWebhooks(filters)
  const deliveriesQuery = useWebhookDeliveries(historyTarget?.id, { page: 1, page_size: 20 })
  const createWebhook = useCreateWebhook({ onSuccess: () => {
    setCreateOpen(false)
    setForm(emptyWebhook)
  } })
  const updateWebhook = useUpdateWebhook()
  const deleteWebhook = useDeleteWebhook()
  const deliverWebhook = useDeliverWebhook({ onSuccess: () => {
    setDeliveryTarget(null)
    setDeliveryForm({ event: "order.created", payload: "{\n  \"source\": \"manual\"\n}", idempotency_key: "" })
  } })

  const webhooks = webhooksQuery.data?.items || []
  const page = webhooksQuery.data?.page || 1
  const pages = webhooksQuery.data?.pages || 1
  const integrations = integrationsQuery.data?.items || []

  const createSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    createWebhook.mutate({
      name: form.name,
      url: form.url,
      events: form.events,
      integration_id: form.integration_id === "none" ? undefined : form.integration_id,
      secret: form.secret || undefined,
      retry_count: form.retry_count,
      timeout_seconds: form.timeout_seconds,
      is_active: true,
    })
  }

  const deliverySubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    if (!deliveryTarget) return
    let payload: Record<string, unknown>
    try {
      payload = parseJson(deliveryForm.payload)
    } catch {
      toast.error("Invalid JSON", "Delivery payload must be a valid JSON object.")
      return
    }
    deliverWebhook.mutate({
      id: deliveryTarget.id,
      data: {
        event: deliveryForm.event,
        payload,
        idempotency_key: deliveryForm.idempotency_key || undefined,
      },
    })
  }

  return (
    <PermissionGuard
      permission={INTEGRATION_PERMISSIONS.WEBHOOK_READ}
      fallback={
        <div className="mx-auto w-full max-w-7xl px-4 py-6 sm:px-6 lg:px-8">
          <Card>
            <CardHeader>
              <CardTitle>Webhooks</CardTitle>
              <CardDescription>You do not have permission to view webhooks.</CardDescription>
            </CardHeader>
          </Card>
        </div>
      }
    >
      <div className="mx-auto w-full max-w-7xl space-y-6 px-4 py-6 sm:px-6 lg:px-8">
        <div className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
          <div>
            <Button variant="ghost" asChild className="mb-2 -ml-3">
              <Link href={INTEGRATION_ROUTES.INDEX}><ArrowLeft className="mr-2 h-4 w-4" />Integrations</Link>
            </Button>
            <div className="flex items-center gap-2 text-sm font-medium text-muted-foreground">
              <BellRing className="h-4 w-4" />
              Event Delivery
            </div>
            <h1 className="mt-2 text-3xl font-semibold tracking-tight">Webhooks</h1>
            <p className="mt-1 max-w-2xl text-sm text-muted-foreground">
              Manage outbound event subscriptions, delivery retries, and manual trigger validation.
            </p>
          </div>
          <PermissionGuard permission={INTEGRATION_PERMISSIONS.WEBHOOK_CREATE}>
            <Dialog open={createOpen} onOpenChange={setCreateOpen}>
              <DialogTrigger asChild><Button><Plus className="mr-2 h-4 w-4" />New</Button></DialogTrigger>
              <DialogContent>
                <form onSubmit={createSubmit} className="space-y-4">
                  <DialogHeader>
                    <DialogTitle>Create Webhook</DialogTitle>
                    <DialogDescription>HTTPS endpoints are required outside localhost.</DialogDescription>
                  </DialogHeader>
                  <div className="grid gap-3">
                    <Label>Name</Label>
                    <Input value={form.name} onChange={(event) => setForm({ ...form, name: event.target.value })} required />
                    <Label>URL</Label>
                    <Input value={form.url} onChange={(event) => setForm({ ...form, url: event.target.value })} placeholder="https://example.com/webhooks/bizflow" required />
                    <Label>Integration</Label>
                    <Select value={form.integration_id} onValueChange={(value) => setForm({ ...form, integration_id: value })}>
                      <SelectTrigger><SelectValue /></SelectTrigger>
                      <SelectContent>
                        <SelectItem value="none">No linked integration</SelectItem>
                        {integrations.map((integration) => <SelectItem key={integration.id} value={integration.id}>{integration.name}</SelectItem>)}
                      </SelectContent>
                    </Select>
                    <Label>Event</Label>
                    <Select value={form.events[0]} onValueChange={(value) => setForm({ ...form, events: [value] })}>
                      <SelectTrigger><SelectValue /></SelectTrigger>
                      <SelectContent>{WEBHOOK_EVENTS.map((event) => <SelectItem key={event} value={event}>{event}</SelectItem>)}</SelectContent>
                    </Select>
                    <Label>Secret</Label>
                    <Input value={form.secret} onChange={(event) => setForm({ ...form, secret: event.target.value })} placeholder="Optional HMAC secret" />
                    <div className="grid gap-3 sm:grid-cols-2">
                      <div><Label>Retries</Label><Input type="number" min={0} max={10} value={form.retry_count} onChange={(event) => setForm({ ...form, retry_count: Number(event.target.value) })} /></div>
                      <div><Label>Timeout Seconds</Label><Input type="number" min={1} max={60} value={form.timeout_seconds} onChange={(event) => setForm({ ...form, timeout_seconds: Number(event.target.value) })} /></div>
                    </div>
                  </div>
                  <DialogFooter><Button type="submit" loading={createWebhook.isPending}>Create</Button></DialogFooter>
                </form>
              </DialogContent>
            </Dialog>
          </PermissionGuard>
        </div>

        <Card>
          <CardHeader>
            <CardTitle className="text-xl">Subscriptions</CardTitle>
            <CardDescription>Filter active or disabled event subscriptions.</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="mb-4 grid gap-3 md:grid-cols-3">
              <Select value={String(filters.is_active ?? "all")} onValueChange={(value) => setFilters((current) => ({ ...current, is_active: value === "all" ? "all" : value === "true", page: 1 }))}>
                <SelectTrigger><SelectValue /></SelectTrigger>
                <SelectContent><SelectItem value="all">All states</SelectItem><SelectItem value="true">Active</SelectItem><SelectItem value="false">Inactive</SelectItem></SelectContent>
              </Select>
              <Select value={filters.integration_id || "all"} onValueChange={(value) => setFilters((current) => ({ ...current, integration_id: value === "all" ? undefined : value, page: 1 }))}>
                <SelectTrigger><SelectValue /></SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All integrations</SelectItem>
                  {integrations.map((integration) => <SelectItem key={integration.id} value={integration.id}>{integration.name}</SelectItem>)}
                </SelectContent>
              </Select>
            </div>

            {webhooksQuery.isLoading ? (
              <div className="space-y-3">{Array.from({ length: 6 }).map((_, index) => <Skeleton key={index} className="h-12 w-full" />)}</div>
            ) : (
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Name</TableHead>
                    <TableHead>URL</TableHead>
                    <TableHead>Events</TableHead>
                    <TableHead>Retry</TableHead>
                    <TableHead>Status</TableHead>
                    <TableHead className="text-right">Actions</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {webhooks.map((webhook) => (
                    <TableRow key={webhook.id}>
                      <TableCell><div className="font-medium">{webhook.name}</div><div className="text-xs text-muted-foreground">{formatDate(webhook.updated_at)}</div></TableCell>
                      <TableCell className="max-w-xs truncate">{webhook.url}</TableCell>
                      <TableCell><div className="flex flex-wrap gap-1">{webhook.events.map((event) => <Badge key={event} variant="outline">{event}</Badge>)}</div></TableCell>
                      <TableCell>{webhook.retry_count} / {webhook.timeout_seconds}s</TableCell>
                      <TableCell><Badge variant={webhook.is_active ? "success" : "outline"}>{webhook.is_active ? "Active" : "Inactive"}</Badge></TableCell>
                      <TableCell>
                        <div className="flex justify-end gap-1">
                          {can(INTEGRATION_PERMISSIONS.WEBHOOK_UPDATE) && (
                            <Switch checked={webhook.is_active} onCheckedChange={(checked) => updateWebhook.mutate({ id: webhook.id, data: { is_active: checked } })} aria-label="Toggle webhook" />
                          )}
                          {can(INTEGRATION_PERMISSIONS.WEBHOOK_TRIGGER) && (
                            <Button variant="ghost" size="icon" onClick={() => setDeliveryTarget(webhook)} aria-label="Deliver test event"><Play className="h-4 w-4" /></Button>
                          )}
                          <Button variant="ghost" size="icon" onClick={() => setHistoryTarget(webhook)} aria-label="View deliveries"><BellRing className="h-4 w-4" /></Button>
                          {can(INTEGRATION_PERMISSIONS.WEBHOOK_DELETE) && (
                            <Button variant="ghost" size="icon" onClick={() => deleteWebhook.mutate(webhook.id)} aria-label="Delete webhook"><Trash2 className="h-4 w-4" /></Button>
                          )}
                        </div>
                      </TableCell>
                    </TableRow>
                  ))}
                  {!webhooks.length && <TableRow><TableCell colSpan={6} className="h-24 text-center text-muted-foreground">No webhooks found.</TableCell></TableRow>}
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

        <Dialog open={Boolean(deliveryTarget)} onOpenChange={(open) => !open && setDeliveryTarget(null)}>
          <DialogContent>
            <form onSubmit={deliverySubmit} className="space-y-4">
              <DialogHeader>
                <DialogTitle>Deliver Event</DialogTitle>
                <DialogDescription>{deliveryTarget?.name}</DialogDescription>
              </DialogHeader>
              <Label>Event</Label>
              <Select value={deliveryForm.event} onValueChange={(value) => setDeliveryForm({ ...deliveryForm, event: value })}>
                <SelectTrigger><SelectValue /></SelectTrigger>
                <SelectContent>{WEBHOOK_EVENTS.map((event) => <SelectItem key={event} value={event}>{event}</SelectItem>)}</SelectContent>
              </Select>
              <Label>Payload JSON</Label>
              <Textarea value={deliveryForm.payload} onChange={(event) => setDeliveryForm({ ...deliveryForm, payload: event.target.value })} className="min-h-40 font-mono" />
              <Label>Idempotency Key</Label>
              <Input value={deliveryForm.idempotency_key} onChange={(event) => setDeliveryForm({ ...deliveryForm, idempotency_key: event.target.value })} />
              <DialogFooter><Button type="submit" loading={deliverWebhook.isPending}>Deliver</Button></DialogFooter>
            </form>
          </DialogContent>
        </Dialog>

        <Dialog open={Boolean(historyTarget)} onOpenChange={(open) => !open && setHistoryTarget(null)}>
          <DialogContent className="max-w-4xl">
            <DialogHeader>
              <DialogTitle>Delivery History</DialogTitle>
              <DialogDescription>{historyTarget?.name}</DialogDescription>
            </DialogHeader>
            <Table>
              <TableHeader><TableRow><TableHead>Created</TableHead><TableHead>Event</TableHead><TableHead>Status</TableHead><TableHead>HTTP</TableHead><TableHead>Error</TableHead></TableRow></TableHeader>
              <TableBody>
                {(deliveriesQuery.data?.items || []).map((delivery) => (
                  <TableRow key={delivery.id}>
                    <TableCell>{formatDate(delivery.created_at)}</TableCell>
                    <TableCell>{delivery.event}</TableCell>
                    <TableCell><Badge variant={STATUS_TONES[delivery.status] || "outline"}>{delivery.status}</Badge></TableCell>
                    <TableCell>{delivery.response_status || "-"}</TableCell>
                    <TableCell className="max-w-xs truncate">{delivery.error || "-"}</TableCell>
                  </TableRow>
                ))}
                {!(deliveriesQuery.data?.items || []).length && <TableRow><TableCell colSpan={5} className="h-24 text-center text-muted-foreground">No deliveries recorded.</TableCell></TableRow>}
              </TableBody>
            </Table>
          </DialogContent>
        </Dialog>
      </div>
    </PermissionGuard>
  )
}
