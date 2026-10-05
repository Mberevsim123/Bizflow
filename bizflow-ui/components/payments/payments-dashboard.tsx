"use client"

import { useEffect, useMemo, useState, type FormEvent } from "react"
import { Activity, CreditCard, RefreshCw, RotateCcw, Save, SlidersHorizontal } from "lucide-react"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Checkbox } from "@/components/ui/checkbox"
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { Switch } from "@/components/ui/switch"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import { Textarea } from "@/components/ui/textarea"
import {
  PAYMENT_METHODS,
  PAYMENT_PERMISSIONS,
  PAYMENT_PROVIDERS,
  PAYMENT_PURPOSES,
  PAYMENT_RECONCILIATION_STATUS_TONES,
  PAYMENT_REFUND_STATUS_TONES,
  PAYMENT_STATUSES,
  PAYMENT_STATUS_TONES,
} from "@/features/payments/constants"
import {
  usePaymentConfigs,
  usePaymentReconciliationRuns,
  usePaymentRefunds,
  usePaymentTransactions,
  useRefundPaymentTransaction,
  useRunPaymentReconciliation,
  useUpsertPaymentConfig,
} from "@/features/payments/hooks"
import type { PaymentMethod, PaymentProviderCode, PaymentPurpose, PaymentStatus, PaymentTransaction } from "@/features/payments/types"
import { usePermissions } from "@/hooks/use-permissions"

const money = (amount: string | number, currency: string) =>
  new Intl.NumberFormat("en", { style: "currency", currency }).format(Number(amount || 0))

export default function PaymentsDashboard() {
  const { can, canAny } = usePermissions()
  const canRead = canAny([PAYMENT_PERMISSIONS.TRANSACTION_READ, PAYMENT_PERMISSIONS.CONFIG_READ, PAYMENT_PERMISSIONS.RECONCILIATION_READ])
  const canManageConfig = can(PAYMENT_PERMISSIONS.CONFIG_MANAGE)
  const canRefund = can(PAYMENT_PERMISSIONS.TRANSACTION_UPDATE)
  const canRunReconciliation = can(PAYMENT_PERMISSIONS.RECONCILIATION_RUN)
  const [filters, setFilters] = useState<{ status: PaymentStatus | "all"; purpose: PaymentPurpose | "all" }>({ status: "all", purpose: "all" })
  const [provider, setProvider] = useState<PaymentProviderCode>("paystack")
  const [currency, setCurrency] = useState("NGN")
  const [merchantId, setMerchantId] = useState("")
  const [subaccountId, setSubaccountId] = useState("")
  const [active, setActive] = useState(true)
  const [methods, setMethods] = useState<PaymentMethod[]>(["card", "bank_transfer"])
  const [refundTarget, setRefundTarget] = useState<PaymentTransaction | null>(null)
  const [refundAmount, setRefundAmount] = useState("")
  const [refundReason, setRefundReason] = useState("")

  const configsQuery = usePaymentConfigs()
  const transactionsQuery = usePaymentTransactions({ page: 1, page_size: 20, status: filters.status, purpose: filters.purpose })
  const refundsQuery = usePaymentRefunds({ page: 1, page_size: 8 })
  const reconciliationQuery = usePaymentReconciliationRuns({ page: 1, page_size: 5 })
  const upsertConfig = useUpsertPaymentConfig()
  const refundPayment = useRefundPaymentTransaction({
    onSuccess: () => {
      setRefundTarget(null)
      setRefundAmount("")
      setRefundReason("")
    },
  })
  const runReconciliation = useRunPaymentReconciliation()

  const configs = useMemo(() => configsQuery.data || [], [configsQuery.data])
  const transactions = transactionsQuery.data?.items || []
  const refunds = refundsQuery.data?.items || []
  const reconciliationRuns = reconciliationQuery.data?.items || []
  const selectedConfig = useMemo(
    () => configs.find((item) => item.provider === provider && item.currency === currency),
    [configs, provider, currency]
  )

  useEffect(() => {
    if (!selectedConfig) return
    queueMicrotask(() => {
      setMerchantId(selectedConfig.provider_merchant_id || "")
      setSubaccountId(selectedConfig.subaccount_id || "")
      setActive(selectedConfig.is_active)
      setMethods(selectedConfig.enabled_payment_methods.length ? selectedConfig.enabled_payment_methods : ["card", "bank_transfer"])
    })
  }, [selectedConfig])

  if (!canRead) {
    return (
      <Card>
        <CardHeader>
          <CardTitle>Payments</CardTitle>
          <CardDescription>You do not have permission to view payment operations.</CardDescription>
        </CardHeader>
      </Card>
    )
  }

  const stats = {
    configs: configs.length,
    activeConfigs: configs.filter((item) => item.is_active).length,
    pendingTransactions: transactions.filter((item) => item.status === "pending" || item.status === "processing").length,
    successfulTransactions: transactions.filter((item) => item.status === "success").length,
    refunds: refunds.filter((item) => item.status === "success" || item.status === "processing" || item.status === "pending").length,
  }

  function toggleMethod(method: PaymentMethod, checked: boolean) {
    setMethods((current) => checked ? Array.from(new Set([...current, method])) : current.filter((item) => item !== method))
  }

  function saveConfig() {
    upsertConfig.mutate({
      provider,
      provider_merchant_id: merchantId || null,
      subaccount_id: subaccountId || null,
      settlement_status: selectedConfig?.settlement_status || "pending",
      verification_status: selectedConfig?.verification_status || "unverified",
      currency: currency.trim().toUpperCase(),
      enabled_payment_methods: methods,
      is_active: active,
    })
  }

  function refreshAll() {
    configsQuery.refetch()
    transactionsQuery.refetch()
    refundsQuery.refetch()
    reconciliationQuery.refetch()
  }

  function openRefundDialog(transaction: PaymentTransaction) {
    setRefundTarget(transaction)
    setRefundAmount(String(transaction.amount))
    setRefundReason("")
  }

  function submitRefund(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!refundTarget) return
    refundPayment.mutate({
      id: refundTarget.id,
      data: {
        amount: refundAmount ? Number(refundAmount) : undefined,
        reason: refundReason.trim() || undefined,
      },
    })
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Payments</h1>
          <p className="mt-1 max-w-2xl text-sm text-muted-foreground">Configure external providers and monitor provider-routed payment transactions.</p>
        </div>
        <Button variant="outline" onClick={refreshAll}>
          <RefreshCw className="mr-2 h-4 w-4" /> Refresh
        </Button>
      </div>

      <div className="grid gap-4 md:grid-cols-5">
        <Card><CardHeader><CardDescription>Configured Providers</CardDescription><CardTitle>{stats.configs}</CardTitle></CardHeader></Card>
        <Card><CardHeader><CardDescription>Active Routes</CardDescription><CardTitle>{stats.activeConfigs}</CardTitle></CardHeader></Card>
        <Card><CardHeader><CardDescription>Pending Transactions</CardDescription><CardTitle>{stats.pendingTransactions}</CardTitle></CardHeader></Card>
        <Card><CardHeader><CardDescription>Successful Transactions</CardDescription><CardTitle>{stats.successfulTransactions}</CardTitle></CardHeader></Card>
        <Card><CardHeader><CardDescription>Open Refunds</CardDescription><CardTitle>{stats.refunds}</CardTitle></CardHeader></Card>
      </div>

      <div className="grid gap-6 lg:grid-cols-[420px_1fr]">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2"><SlidersHorizontal className="h-5 w-5" /> Provider Setup</CardTitle>
            <CardDescription>Store organization settlement metadata for provider onboarding and later checkout routing.</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-1">
              <div className="space-y-2">
                <Label>Provider</Label>
                <Select value={provider} onValueChange={(value) => setProvider(value as PaymentProviderCode)}>
                  <SelectTrigger><SelectValue /></SelectTrigger>
                  <SelectContent>{PAYMENT_PROVIDERS.map((item) => <SelectItem key={item.value} value={item.value}>{item.label}</SelectItem>)}</SelectContent>
                </Select>
              </div>
              <div className="space-y-2">
                <Label>Currency</Label>
                <Input value={currency} maxLength={3} onChange={(event) => setCurrency(event.target.value.toUpperCase())} />
              </div>
            </div>
            <div className="space-y-2">
              <Label>Provider Merchant ID</Label>
              <Input value={merchantId} onChange={(event) => setMerchantId(event.target.value)} placeholder="Provider business identifier" />
            </div>
            <div className="space-y-2">
              <Label>Subaccount ID</Label>
              <Input value={subaccountId} onChange={(event) => setSubaccountId(event.target.value)} placeholder="Settlement subaccount reference" />
            </div>
            <div className="space-y-3">
              <Label>Payment Methods</Label>
              {PAYMENT_METHODS.map((item) => (
                <label key={item.value} className="flex items-center gap-2 text-sm">
                  <Checkbox checked={methods.includes(item.value)} onCheckedChange={(checked) => toggleMethod(item.value, checked === true)} />
                  {item.label}
                </label>
              ))}
            </div>
            <div className="flex items-center justify-between rounded-md border p-3">
              <div>
                <Label>Active</Label>
                <p className="text-xs text-muted-foreground">Allow this provider configuration to be selected for payment routing.</p>
              </div>
              <Switch checked={active} onCheckedChange={setActive} />
            </div>
            <Button className="w-full" disabled={!canManageConfig || !methods.length || upsertConfig.isPending} onClick={saveConfig}>
              <Save className="mr-2 h-4 w-4" /> Save Configuration
            </Button>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2"><CreditCard className="h-5 w-5" /> Transactions</CardTitle>
            <CardDescription>Foundation records for commerce orders and BizFlow subscription payments.</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="grid gap-3 sm:grid-cols-2">
              <Select value={filters.status} onValueChange={(value) => setFilters((current) => ({ ...current, status: value as PaymentStatus | "all" }))}>
                <SelectTrigger><SelectValue /></SelectTrigger>
                <SelectContent><SelectItem value="all">All statuses</SelectItem>{PAYMENT_STATUSES.map((item) => <SelectItem key={item.value} value={item.value}>{item.label}</SelectItem>)}</SelectContent>
              </Select>
              <Select value={filters.purpose} onValueChange={(value) => setFilters((current) => ({ ...current, purpose: value as PaymentPurpose | "all" }))}>
                <SelectTrigger><SelectValue /></SelectTrigger>
                <SelectContent><SelectItem value="all">All purposes</SelectItem>{PAYMENT_PURPOSES.map((item) => <SelectItem key={item.value} value={item.value}>{item.label}</SelectItem>)}</SelectContent>
              </Select>
            </div>
            <div className="overflow-x-auto">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Reference</TableHead>
                    <TableHead>Provider</TableHead>
                    <TableHead>Purpose</TableHead>
                    <TableHead>Amount</TableHead>
                    <TableHead>Status</TableHead>
                    <TableHead className="w-[96px] text-right">Actions</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {transactions.map((transaction) => (
                    <TableRow key={transaction.id}>
                      <TableCell className="font-mono text-xs">{transaction.internal_reference}</TableCell>
                      <TableCell>{PAYMENT_PROVIDERS.find((item) => item.value === transaction.provider)?.label || transaction.provider}</TableCell>
                      <TableCell>{PAYMENT_PURPOSES.find((item) => item.value === transaction.payment_purpose)?.label || transaction.payment_purpose}</TableCell>
                      <TableCell>{money(transaction.amount, transaction.currency)}</TableCell>
                      <TableCell><Badge variant={PAYMENT_STATUS_TONES[transaction.status]}>{transaction.status.replace("_", " ")}</Badge></TableCell>
                      <TableCell className="text-right">
                        {canRefund && (transaction.status === "success" || transaction.status === "partially_refunded") && (
                          <Button variant="ghost" size="sm" onClick={() => openRefundDialog(transaction)}>
                            <RotateCcw className="h-4 w-4" />
                          </Button>
                        )}
                      </TableCell>
                    </TableRow>
                  ))}
                  {!transactions.length && (
                    <TableRow>
                      <TableCell colSpan={6} className="h-24 text-center text-muted-foreground">
                        {transactionsQuery.isLoading ? "Loading transactions..." : "No payment transactions found."}
                      </TableCell>
                    </TableRow>
                  )}
                </TableBody>
              </Table>
            </div>
          </CardContent>
        </Card>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2"><RotateCcw className="h-5 w-5" /> Refunds</CardTitle>
            <CardDescription>Recent provider refund requests and their settlement status.</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="overflow-x-auto">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Refund</TableHead>
                    <TableHead>Provider</TableHead>
                    <TableHead>Amount</TableHead>
                    <TableHead>Status</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {refunds.map((refund) => (
                    <TableRow key={refund.id}>
                      <TableCell className="font-mono text-xs">{refund.refund_reference}</TableCell>
                      <TableCell>{PAYMENT_PROVIDERS.find((item) => item.value === refund.provider)?.label || refund.provider}</TableCell>
                      <TableCell>{money(refund.amount, refund.currency)}</TableCell>
                      <TableCell><Badge variant={PAYMENT_REFUND_STATUS_TONES[refund.status]}>{refund.status.replace("_", " ")}</Badge></TableCell>
                    </TableRow>
                  ))}
                  {!refunds.length && (
                    <TableRow>
                      <TableCell colSpan={4} className="h-24 text-center text-muted-foreground">
                        {refundsQuery.isLoading ? "Loading refunds..." : "No refunds recorded."}
                      </TableCell>
                    </TableRow>
                  )}
                </TableBody>
              </Table>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="gap-3 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <CardTitle className="flex items-center gap-2"><Activity className="h-5 w-5" /> Reconciliation</CardTitle>
              <CardDescription>Verify provider status against local payment transactions.</CardDescription>
            </div>
            <Button
              variant="outline"
              disabled={!canRunReconciliation || runReconciliation.isPending}
              onClick={() => runReconciliation.mutate({ limit: 100 })}
            >
              <RefreshCw className="mr-2 h-4 w-4" /> Run
            </Button>
          </CardHeader>
          <CardContent>
            <div className="overflow-x-auto">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Status</TableHead>
                    <TableHead>Provider</TableHead>
                    <TableHead>Checked</TableHead>
                    <TableHead>Updated</TableHead>
                    <TableHead>Failed</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {reconciliationRuns.map((run) => (
                    <TableRow key={run.id}>
                      <TableCell><Badge variant={PAYMENT_RECONCILIATION_STATUS_TONES[run.status]}>{run.status.replace("_", " ")}</Badge></TableCell>
                      <TableCell>{run.provider ? PAYMENT_PROVIDERS.find((item) => item.value === run.provider)?.label || run.provider : "All"}</TableCell>
                      <TableCell>{run.checked_count}</TableCell>
                      <TableCell>{run.updated_count}</TableCell>
                      <TableCell>{run.failed_count}</TableCell>
                    </TableRow>
                  ))}
                  {!reconciliationRuns.length && (
                    <TableRow>
                      <TableCell colSpan={5} className="h-24 text-center text-muted-foreground">
                        {reconciliationQuery.isLoading ? "Loading reconciliation runs..." : "No reconciliation runs yet."}
                      </TableCell>
                    </TableRow>
                  )}
                </TableBody>
              </Table>
            </div>
          </CardContent>
        </Card>
      </div>

      <Dialog open={Boolean(refundTarget)} onOpenChange={(open) => !open && setRefundTarget(null)}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Refund Payment</DialogTitle>
            <DialogDescription>
              {refundTarget ? `${refundTarget.internal_reference} · ${money(refundTarget.amount, refundTarget.currency)}` : "Submit a provider refund request."}
            </DialogDescription>
          </DialogHeader>
          <form className="space-y-4" onSubmit={submitRefund}>
            <div className="space-y-2">
              <Label>Amount</Label>
              <Input min="0" step="0.01" type="number" value={refundAmount} onChange={(event) => setRefundAmount(event.target.value)} />
            </div>
            <div className="space-y-2">
              <Label>Reason</Label>
              <Textarea value={refundReason} onChange={(event) => setRefundReason(event.target.value)} placeholder="Optional refund note" />
            </div>
            <DialogFooter>
              <Button type="button" variant="outline" onClick={() => setRefundTarget(null)}>Cancel</Button>
              <Button type="submit" disabled={refundPayment.isPending || !refundAmount}>
                <RotateCcw className="mr-2 h-4 w-4" /> Submit Refund
              </Button>
            </DialogFooter>
          </form>
        </DialogContent>
      </Dialog>
    </div>
  )
}
