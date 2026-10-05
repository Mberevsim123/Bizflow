"use client"

import Link from "next/link"
import { FormEvent, useMemo, useState } from "react"
import { ArrowRight, CheckCircle2, Eye, KeyRound, Plus, Plug, RefreshCw, Trash2 } from "lucide-react"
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
import { INTEGRATION_PERMISSIONS, INTEGRATION_ROUTES, INTEGRATION_STATUSES, INTEGRATION_TYPES, STATUS_TONES } from "@/features/integrations/constants"
import { useCreateIntegration, useDeleteIntegration, useIntegrationHealth, useIntegrations, useSetIntegrationConfig, useUpdateIntegration } from "@/features/integrations/hooks"
import type { Integration, IntegrationFilters, IntegrationStatus, IntegrationType } from "@/features/integrations/types"
import { usePermissions } from "@/hooks/use-permissions"
import { useToast } from "@/hooks/use-toast"

const emptyIntegration = {
  name: "",
  type: "payment" as IntegrationType,
  provider: "",
  config: "{}",
  metadata: "{}",
}

function parseJson(value: string): Record<string, unknown> | undefined {
  const trimmed = value.trim()
  return trimmed ? JSON.parse(trimmed) : undefined
}

function formatDate(value?: string | null) {
  if (!value) return "Never"
  return new Intl.DateTimeFormat(undefined, { dateStyle: "medium", timeStyle: "short" }).format(new Date(value))
}

function titleize(value: string) {
  return value.replaceAll("_", " ").replaceAll(".", " ")
}

export default function IntegrationsPage() {
  const { can } = usePermissions()
  const { toast } = useToast()
  const [filters, setFilters] = useState<IntegrationFilters>({ page: 1, page_size: 20 })
  const [createOpen, setCreateOpen] = useState(false)
  const [configTarget, setConfigTarget] = useState<Integration | null>(null)
  const [form, setForm] = useState(emptyIntegration)
  const [configForm, setConfigForm] = useState({ key: "", value: "", is_secret: true })

  const integrationsQuery = useIntegrations(filters)
  const healthQuery = useIntegrationHealth()
  const createIntegration = useCreateIntegration({ onSuccess: () => {
    setCreateOpen(false)
    setForm(emptyIntegration)
  } })
  const updateIntegration = useUpdateIntegration()
  const deleteIntegration = useDeleteIntegration()
  const setConfig = useSetIntegrationConfig({ onSuccess: () => {
    setConfigTarget(null)
    setConfigForm({ key: "", value: "", is_secret: true })
  } })

  const integrations = useMemo(() => integrationsQuery.data?.items || [], [integrationsQuery.data?.items])
  const page = integrationsQuery.data?.page || 1
  const pages = integrationsQuery.data?.pages || 1
  const total = integrationsQuery.data?.total || 0
  const healthById = useMemo(() => new Map((healthQuery.data || []).map((item) => [item.integration_id, item])), [healthQuery.data])

  const stats = useMemo(() => ({
    active: integrations.filter((item) => item.status === "active").length,
    configured: integrations.filter((item) => item.status === "configured").length,
    errors: integrations.filter((item) => item.status === "error").length,
  }), [integrations])

  const createSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    let config: Record<string, unknown> | undefined
    let metadata: Record<string, unknown> | undefined
    try {
      config = parseJson(form.config)
      metadata = parseJson(form.metadata)
    } catch {
      toast.error("Invalid JSON", "Config and metadata must be valid JSON objects.")
      return
    }
    createIntegration.mutate({
      name: form.name,
      type: form.type,
      provider: form.provider,
      config,
      metadata,
    })
  }

  const configSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    if (!configTarget) return
    setConfig.mutate({ id: configTarget.id, data: configForm })
  }

  return (
    <PermissionGuard
      permission={INTEGRATION_PERMISSIONS.INTEGRATION_READ}
      fallback={
        <div className="mx-auto w-full max-w-7xl px-4 py-6 sm:px-6 lg:px-8">
          <Card>
            <CardHeader>
              <CardTitle>Integrations</CardTitle>
              <CardDescription>You do not have permission to view integrations.</CardDescription>
            </CardHeader>
          </Card>
        </div>
      }
    >
      <div className="mx-auto w-full max-w-7xl space-y-6 px-4 py-6 sm:px-6 lg:px-8">
        <div className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
          <div>
            <div className="flex items-center gap-2 text-sm font-medium text-muted-foreground">
              <Plug className="h-4 w-4" />
              Platform Operations
            </div>
            <h1 className="mt-2 text-3xl font-semibold tracking-tight">Integrations</h1>
            <p className="mt-1 max-w-2xl text-sm text-muted-foreground">
              Configure provider connections, secrets, health checks, and outbound automation.
            </p>
          </div>
          <div className="flex gap-2">
            <Button variant="outline" asChild>
              <Link href={INTEGRATION_ROUTES.WEBHOOKS}>
                Webhooks
                <ArrowRight className="ml-2 h-4 w-4" />
              </Link>
            </Button>
            <PermissionGuard permission={INTEGRATION_PERMISSIONS.INTEGRATION_CREATE}>
              <Dialog open={createOpen} onOpenChange={setCreateOpen}>
                <DialogTrigger asChild>
                  <Button><Plus className="mr-2 h-4 w-4" />New</Button>
                </DialogTrigger>
                <DialogContent>
                  <form onSubmit={createSubmit} className="space-y-4">
                    <DialogHeader>
                      <DialogTitle>Create Integration</DialogTitle>
                      <DialogDescription>Provider must match the selected integration type.</DialogDescription>
                    </DialogHeader>
                    <div className="grid gap-3">
                      <Label>Name</Label>
                      <Input value={form.name} onChange={(event) => setForm({ ...form, name: event.target.value })} required />
                      <Label>Type</Label>
                      <Select value={form.type} onValueChange={(value) => setForm({ ...form, type: value as IntegrationType })}>
                        <SelectTrigger><SelectValue /></SelectTrigger>
                        <SelectContent>{INTEGRATION_TYPES.map((item) => <SelectItem key={item.value} value={item.value}>{item.label}</SelectItem>)}</SelectContent>
                      </Select>
                      <Label>Provider</Label>
                      <Input value={form.provider} onChange={(event) => setForm({ ...form, provider: event.target.value })} placeholder="stripe" required />
                      <Label>Config JSON</Label>
                      <Textarea value={form.config} onChange={(event) => setForm({ ...form, config: event.target.value })} />
                      <Label>Metadata JSON</Label>
                      <Textarea value={form.metadata} onChange={(event) => setForm({ ...form, metadata: event.target.value })} />
                    </div>
                    <DialogFooter>
                      <Button type="submit" loading={createIntegration.isPending}>Create</Button>
                    </DialogFooter>
                  </form>
                </DialogContent>
              </Dialog>
            </PermissionGuard>
          </div>
        </div>

        <div className="grid gap-4 md:grid-cols-4">
          <Card><CardHeader className="pb-2"><CardDescription>Total</CardDescription><CardTitle className="text-2xl">{total}</CardTitle></CardHeader></Card>
          <Card><CardHeader className="pb-2"><CardDescription>Active</CardDescription><CardTitle className="text-2xl">{stats.active}</CardTitle></CardHeader></Card>
          <Card><CardHeader className="pb-2"><CardDescription>Configured</CardDescription><CardTitle className="text-2xl">{stats.configured}</CardTitle></CardHeader></Card>
          <Card><CardHeader className="pb-2"><CardDescription>Errors</CardDescription><CardTitle className="text-2xl">{stats.errors}</CardTitle></CardHeader></Card>
        </div>

        <Card>
          <CardHeader>
            <CardTitle className="text-xl">Directory</CardTitle>
            <CardDescription>Filter by provider type, lifecycle status, enabled state, or provider name.</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="mb-4 grid gap-3 md:grid-cols-4">
              <Input value={filters.search || ""} onChange={(event) => setFilters((current) => ({ ...current, search: event.target.value, page: 1 }))} placeholder="Search integrations" />
              <Select value={filters.integration_type || "all"} onValueChange={(value) => setFilters((current) => ({ ...current, integration_type: value as IntegrationType | "all", page: 1 }))}>
                <SelectTrigger><SelectValue /></SelectTrigger>
                <SelectContent><SelectItem value="all">All types</SelectItem>{INTEGRATION_TYPES.map((item) => <SelectItem key={item.value} value={item.value}>{item.label}</SelectItem>)}</SelectContent>
              </Select>
              <Select value={filters.status || "all"} onValueChange={(value) => setFilters((current) => ({ ...current, status: value as IntegrationStatus | "all", page: 1 }))}>
                <SelectTrigger><SelectValue /></SelectTrigger>
                <SelectContent><SelectItem value="all">All statuses</SelectItem>{INTEGRATION_STATUSES.map((item) => <SelectItem key={item.value} value={item.value}>{item.label}</SelectItem>)}</SelectContent>
              </Select>
              <Select value={String(filters.is_enabled ?? "all")} onValueChange={(value) => setFilters((current) => ({ ...current, is_enabled: value === "all" ? "all" : value === "true", page: 1 }))}>
                <SelectTrigger><SelectValue /></SelectTrigger>
                <SelectContent><SelectItem value="all">All states</SelectItem><SelectItem value="true">Enabled</SelectItem><SelectItem value="false">Disabled</SelectItem></SelectContent>
              </Select>
            </div>

            {integrationsQuery.isLoading ? (
              <div className="space-y-3">{Array.from({ length: 6 }).map((_, index) => <Skeleton key={index} className="h-12 w-full" />)}</div>
            ) : (
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Name</TableHead>
                    <TableHead>Provider</TableHead>
                    <TableHead>Status</TableHead>
                    <TableHead>Health</TableHead>
                    <TableHead>Updated</TableHead>
                    <TableHead className="text-right">Actions</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {integrations.map((integration) => {
                    const health = healthById.get(integration.id)
                    return (
                      <TableRow key={integration.id}>
                        <TableCell>
                          <div className="font-medium">{integration.name}</div>
                          <div className="text-xs text-muted-foreground capitalize">{titleize(integration.type)}</div>
                        </TableCell>
                        <TableCell className="capitalize">{titleize(integration.provider)}</TableCell>
                        <TableCell><Badge variant={STATUS_TONES[integration.status] || "outline"}>{titleize(integration.status)}</Badge></TableCell>
                        <TableCell>
                          <div className="flex items-center gap-2">
                            <CheckCircle2 className="h-4 w-4 text-muted-foreground" />
                            <span className="text-sm">{health?.error || (integration.is_enabled ? "Ready" : "Disabled")}</span>
                          </div>
                        </TableCell>
                        <TableCell>{formatDate(integration.updated_at)}</TableCell>
                        <TableCell>
                          <div className="flex justify-end gap-1">
                            {can(INTEGRATION_PERMISSIONS.CONFIG_MANAGE) && (
                              <Button variant="ghost" size="icon" onClick={() => setConfigTarget(integration)} aria-label="Set configuration">
                                <KeyRound className="h-4 w-4" />
                              </Button>
                            )}
                            {can(INTEGRATION_PERMISSIONS.INTEGRATION_UPDATE) && (
                              <Button
                                variant="ghost"
                                size="icon"
                                onClick={() => updateIntegration.mutate({ id: integration.id, data: { is_enabled: !integration.is_enabled } })}
                                aria-label="Toggle integration"
                              >
                                <RefreshCw className="h-4 w-4" />
                              </Button>
                            )}
                            {can(INTEGRATION_PERMISSIONS.INTEGRATION_DELETE) && (
                              <Button variant="ghost" size="icon" onClick={() => deleteIntegration.mutate(integration.id)} aria-label="Delete integration">
                                <Trash2 className="h-4 w-4" />
                              </Button>
                            )}
                            <Button variant="ghost" size="icon" asChild aria-label="View webhooks">
                              <Link href={INTEGRATION_ROUTES.WEBHOOKS}><Eye className="h-4 w-4" /></Link>
                            </Button>
                          </div>
                        </TableCell>
                      </TableRow>
                    )
                  })}
                  {!integrations.length && <TableRow><TableCell colSpan={6} className="h-24 text-center text-muted-foreground">No integrations found.</TableCell></TableRow>}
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

        <Dialog open={Boolean(configTarget)} onOpenChange={(open) => !open && setConfigTarget(null)}>
          <DialogContent>
            <form onSubmit={configSubmit} className="space-y-4">
              <DialogHeader>
                <DialogTitle>Set Configuration</DialogTitle>
                <DialogDescription>{configTarget?.name}</DialogDescription>
              </DialogHeader>
              <div className="grid gap-3">
                <Label>Key</Label>
                <Input value={configForm.key} onChange={(event) => setConfigForm({ ...configForm, key: event.target.value })} required />
                <Label>Value</Label>
                <Textarea value={configForm.value} onChange={(event) => setConfigForm({ ...configForm, value: event.target.value })} required />
                <div className="flex items-center justify-between rounded-md border p-3">
                  <Label htmlFor="secret-config">Secret value</Label>
                  <Switch id="secret-config" checked={configForm.is_secret} onCheckedChange={(checked) => setConfigForm({ ...configForm, is_secret: checked })} />
                </div>
              </div>
              <DialogFooter>
                <Button type="submit" loading={setConfig.isPending}>Save</Button>
              </DialogFooter>
            </form>
          </DialogContent>
        </Dialog>
      </div>
    </PermissionGuard>
  )
}
