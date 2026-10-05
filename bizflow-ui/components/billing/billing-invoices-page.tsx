"use client"

import { FormEvent, useMemo, useState } from "react"
import Link from "next/link"
import { ArrowLeft, CreditCard, ExternalLink, FileText, Plus, RefreshCw, Send } from "lucide-react"
import { PermissionGuard } from "@/components/access/permission-guard"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle, DialogTrigger } from "@/components/ui/dialog"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { Skeleton } from "@/components/ui/skeleton"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import { Textarea } from "@/components/ui/textarea"
import { BILLING_PERMISSIONS, BILLING_ROUTES, INVOICE_STATUSES, PAYMENT_METHODS, PAYMENT_STATUSES, STATUS_TONES } from "@/features/billing/constants"
import { useCreateInvoice, useInitializeExternalInvoicePayment, useInvoice, useInvoices, usePayments, useRecordPayment, useRefundPayment, useSendInvoice, useSubscriptions } from "@/features/billing/hooks"
import type { BillingInvoice, CreateInvoiceItemRequest, InvoiceFilters, InvoiceStatus, Payment, PaymentMethod, PaymentStatus } from "@/features/billing/types"
import { PAYMENT_METHODS as EXTERNAL_PAYMENT_METHODS, PAYMENT_PROVIDERS } from "@/features/payments/constants"
import type { PaymentMethod as ExternalPaymentMethod, PaymentProviderCode } from "@/features/payments/types"
import { useCustomers } from "@/features/crm/hooks"
import { usePermissions } from "@/hooks/use-permissions"
import { useOrganizationStore } from "@/stores"

const emptyInvoice = {
  customer_id: "",
  subscription_id: "none",
  due_date: "",
  currency: "USD",
  notes: "",
}

const emptyItem: CreateInvoiceItemRequest = {
  description: "",
  quantity: 1,
  unit_price: 0,
  tax: 0,
  discount: 0,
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

export default function BillingInvoicesPage() {
  const { can } = usePermissions()
  const organizationId = useOrganizationStore((state) => state.currentOrganization?.id || "")
  const [filters, setFilters] = useState<InvoiceFilters>({ page: 1, page_size: 20 })
  const [paymentFilters, setPaymentFilters] = useState<{ status?: PaymentStatus | "all" }>({ status: "all" })
  const [open, setOpen] = useState(false)
  const [invoiceForm, setInvoiceForm] = useState(emptyInvoice)
  const [items, setItems] = useState<CreateInvoiceItemRequest[]>([{ ...emptyItem }])
  const [detailTarget, setDetailTarget] = useState<BillingInvoice | null>(null)
  const [paymentTarget, setPaymentTarget] = useState<BillingInvoice | null>(null)
  const [externalPaymentTarget, setExternalPaymentTarget] = useState<BillingInvoice | null>(null)
  const [paymentForm, setPaymentForm] = useState({ amount: 0, method: "bank_transfer" as PaymentMethod, transaction_id: "", notes: "" })
  const [externalPaymentForm, setExternalPaymentForm] = useState<{ payment_method: ExternalPaymentMethod; provider: PaymentProviderCode | "auto" }>({ payment_method: "card", provider: "auto" })

  const invoicesQuery = useInvoices(filters)
  const paymentsQuery = usePayments({ page: 1, page_size: 20, status: paymentFilters.status })
  const detailQuery = useInvoice(detailTarget?.id)
  const customersQuery = useCustomers(organizationId, { limit: 100, offset: 0 }, { enabled: Boolean(organizationId) })
  const subscriptionsQuery = useSubscriptions({ page: 1, page_size: 100 })
  const createInvoice = useCreateInvoice({ onSuccess: () => {
    setOpen(false)
    setInvoiceForm(emptyInvoice)
    setItems([{ ...emptyItem }])
  } })
  const sendInvoice = useSendInvoice()
  const initializeExternalPayment = useInitializeExternalInvoicePayment({
    onSuccess: (response) => {
      setExternalPaymentTarget(null)
      const checkoutUrl = response.data.initialization.checkout_url
      if (checkoutUrl) {
        window.location.assign(checkoutUrl)
      }
    },
  })
  const recordPayment = useRecordPayment({ onSuccess: () => {
    setPaymentTarget(null)
    setPaymentForm({ amount: 0, method: "bank_transfer", transaction_id: "", notes: "" })
  } })
  const refundPayment = useRefundPayment()

  const invoices = useMemo(() => invoicesQuery.data?.items || [], [invoicesQuery.data?.items])
  const payments = paymentsQuery.data?.items || []
  const customers = customersQuery.data?.items || []
  const subscriptions = subscriptionsQuery.data?.items || []
  const page = invoicesQuery.data?.page || 1
  const pages = invoicesQuery.data?.pages || 1

  const submitInvoice = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    createInvoice.mutate({
      customer_id: invoiceForm.customer_id,
      subscription_id: invoiceForm.subscription_id === "none" ? undefined : invoiceForm.subscription_id,
      due_date: invoiceForm.due_date ? new Date(invoiceForm.due_date).toISOString() : undefined,
      currency: invoiceForm.currency,
      notes: invoiceForm.notes || undefined,
      items,
    })
  }

  const submitPayment = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    if (!paymentTarget) return
    recordPayment.mutate({
      invoice_id: paymentTarget.id,
      amount: Number(paymentForm.amount),
      method: paymentForm.method,
      transaction_id: paymentForm.transaction_id || undefined,
      notes: paymentForm.notes || undefined,
    })
  }

  const submitExternalPayment = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    if (!externalPaymentTarget) return
    initializeExternalPayment.mutate({
      id: externalPaymentTarget.id,
      data: {
        payment_method: externalPaymentForm.payment_method,
        provider: externalPaymentForm.provider === "auto" ? null : externalPaymentForm.provider,
        callback_url: typeof window !== "undefined" ? `${window.location.origin}/billing/invoices` : null,
      },
    })
  }

  const updateItem = (index: number, item: Partial<CreateInvoiceItemRequest>) => {
    setItems((current) => current.map((existing, itemIndex) => itemIndex === index ? { ...existing, ...item } : existing))
  }

  return (
    <PermissionGuard permission={BILLING_PERMISSIONS.INVOICE_READ} fallback={<div className="mx-auto w-full max-w-7xl px-4 py-6 sm:px-6 lg:px-8"><Card><CardHeader><CardTitle>Invoices</CardTitle><CardDescription>You do not have permission to view invoices.</CardDescription></CardHeader></Card></div>}>
      <div className="mx-auto w-full max-w-7xl space-y-6 px-4 py-6 sm:px-6 lg:px-8">
        <div className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
          <div>
            <Button variant="ghost" asChild className="mb-2 -ml-3"><Link href={BILLING_ROUTES.DASHBOARD}><ArrowLeft className="mr-2 h-4 w-4" />Billing</Link></Button>
            <div className="flex items-center gap-2 text-sm font-medium text-muted-foreground"><FileText className="h-4 w-4" />Receivables</div>
            <h1 className="mt-2 text-3xl font-semibold tracking-tight">Invoices & Payments</h1>
            <p className="mt-1 max-w-2xl text-sm text-muted-foreground">Create invoices, send them, record collections, and manage payment refunds.</p>
          </div>
          <PermissionGuard permission={BILLING_PERMISSIONS.INVOICE_CREATE}>
            <Dialog open={open} onOpenChange={setOpen}>
              <DialogTrigger asChild><Button><Plus className="mr-2 h-4 w-4" />New</Button></DialogTrigger>
              <DialogContent className="max-w-4xl">
                <form onSubmit={submitInvoice} className="space-y-4">
                  <DialogHeader><DialogTitle>Create Invoice</DialogTitle><DialogDescription>Invoices require at least one line item.</DialogDescription></DialogHeader>
                  <div className="grid gap-3 sm:grid-cols-2">
                    <div><Label>Customer</Label><Select value={invoiceForm.customer_id} onValueChange={(value) => setInvoiceForm({ ...invoiceForm, customer_id: value })}><SelectTrigger><SelectValue placeholder="Select customer" /></SelectTrigger><SelectContent>{customers.map((customer) => <SelectItem key={customer.id} value={customer.id}>{customer.display_name}</SelectItem>)}</SelectContent></Select></div>
                    <div><Label>Subscription</Label><Select value={invoiceForm.subscription_id} onValueChange={(value) => setInvoiceForm({ ...invoiceForm, subscription_id: value })}><SelectTrigger><SelectValue /></SelectTrigger><SelectContent><SelectItem value="none">No subscription</SelectItem>{subscriptions.map((subscription) => <SelectItem key={subscription.id} value={subscription.id}>{subscription.customer_name || subscription.customer_id} - {subscription.plan_name}</SelectItem>)}</SelectContent></Select></div>
                    <div><Label>Due Date</Label><Input type="datetime-local" value={invoiceForm.due_date} onChange={(event) => setInvoiceForm({ ...invoiceForm, due_date: event.target.value })} /></div>
                    <div><Label>Currency</Label><Input value={invoiceForm.currency} maxLength={3} onChange={(event) => setInvoiceForm({ ...invoiceForm, currency: event.target.value.toUpperCase() })} /></div>
                  </div>
                  <Label>Notes</Label><Textarea value={invoiceForm.notes} onChange={(event) => setInvoiceForm({ ...invoiceForm, notes: event.target.value })} />
                  <div className="space-y-3">
                    <div className="flex items-center justify-between"><Label>Line Items</Label><Button type="button" variant="outline" onClick={() => setItems((current) => [...current, { ...emptyItem }])}>Add Item</Button></div>
                    {items.map((item, index) => (
                      <div key={index} className="grid gap-3 rounded-md border p-3 md:grid-cols-[1fr_90px_120px_120px_120px]">
                        <Input value={item.description} onChange={(event) => updateItem(index, { description: event.target.value })} placeholder="Description" required />
                        <Input type="number" min={1} value={item.quantity} onChange={(event) => updateItem(index, { quantity: Number(event.target.value) })} />
                        <Input type="number" min={0} step="0.01" value={item.unit_price} onChange={(event) => updateItem(index, { unit_price: Number(event.target.value) })} />
                        <Input type="number" min={0} step="0.01" value={item.tax || 0} onChange={(event) => updateItem(index, { tax: Number(event.target.value) })} />
                        <Input type="number" min={0} step="0.01" value={item.discount || 0} onChange={(event) => updateItem(index, { discount: Number(event.target.value) })} />
                      </div>
                    ))}
                  </div>
                  <DialogFooter><Button type="submit" loading={createInvoice.isPending}>Create</Button></DialogFooter>
                </form>
              </DialogContent>
            </Dialog>
          </PermissionGuard>
        </div>

        <Card>
          <CardHeader><CardTitle className="text-xl">Invoices</CardTitle><CardDescription>{invoicesQuery.data?.total || 0} invoices</CardDescription></CardHeader>
          <CardContent>
            <div className="mb-4 grid gap-3 md:grid-cols-4">
              <Select value={filters.status || "all"} onValueChange={(value) => setFilters((current) => ({ ...current, status: value as InvoiceStatus | "all", page: 1 }))}>
                <SelectTrigger><SelectValue /></SelectTrigger>
                <SelectContent><SelectItem value="all">All statuses</SelectItem>{INVOICE_STATUSES.map((item) => <SelectItem key={item.value} value={item.value}>{item.label}</SelectItem>)}</SelectContent>
              </Select>
              <Select value={filters.customer_id || "all"} onValueChange={(value) => setFilters((current) => ({ ...current, customer_id: value === "all" ? undefined : value, page: 1 }))}>
                <SelectTrigger><SelectValue /></SelectTrigger>
                <SelectContent><SelectItem value="all">All customers</SelectItem>{customers.map((customer) => <SelectItem key={customer.id} value={customer.id}>{customer.display_name}</SelectItem>)}</SelectContent>
              </Select>
            </div>
            {invoicesQuery.isLoading ? <div className="space-y-3">{Array.from({ length: 6 }).map((_, index) => <Skeleton key={index} className="h-12 w-full" />)}</div> : (
              <Table>
                <TableHeader><TableRow><TableHead>Invoice</TableHead><TableHead>Customer</TableHead><TableHead>Due</TableHead><TableHead>Total</TableHead><TableHead>Balance</TableHead><TableHead>Status</TableHead><TableHead className="text-right">Actions</TableHead></TableRow></TableHeader>
                <TableBody>
                  {invoices.map((invoice) => (
                    <TableRow key={invoice.id}>
                      <TableCell><button className="font-medium hover:underline" onClick={() => setDetailTarget(invoice)}>{invoice.invoice_number}</button></TableCell>
                      <TableCell>{invoice.customer_name || invoice.customer_id}</TableCell>
                      <TableCell>{formatDate(invoice.due_date)}</TableCell>
                      <TableCell>{money(invoice.total, invoice.currency)}</TableCell>
                      <TableCell>{money(invoice.balance_due, invoice.currency)}</TableCell>
                      <TableCell><Badge variant={STATUS_TONES[invoice.status] || "outline"}>{titleize(invoice.status)}</Badge></TableCell>
                      <TableCell><div className="flex justify-end gap-1">
                        {can(BILLING_PERMISSIONS.INVOICE_SEND) && ["draft", "sent"].includes(invoice.status) && <Button variant="ghost" size="icon" onClick={() => sendInvoice.mutate(invoice.id)} aria-label="Send invoice"><Send className="h-4 w-4" /></Button>}
                        {can(BILLING_PERMISSIONS.PAYMENT_CREATE) && Number(invoice.balance_due) > 0 && <Button variant="ghost" size="icon" onClick={() => { setPaymentTarget(invoice); setPaymentForm((current) => ({ ...current, amount: Number(invoice.balance_due) })) }} aria-label="Record payment"><CreditCard className="h-4 w-4" /></Button>}
                        {can(BILLING_PERMISSIONS.PAYMENT_CREATE) && Number(invoice.balance_due) > 0 && <Button variant="ghost" size="icon" onClick={() => setExternalPaymentTarget(invoice)} aria-label="Initialize external payment"><ExternalLink className="h-4 w-4" /></Button>}
                      </div></TableCell>
                    </TableRow>
                  ))}
                  {!invoices.length && <TableRow><TableCell colSpan={7} className="h-24 text-center text-muted-foreground">No invoices found.</TableCell></TableRow>}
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

        <PermissionGuard permission={BILLING_PERMISSIONS.PAYMENT_READ}>
          <Card>
            <CardHeader><CardTitle className="text-xl">Payments</CardTitle><CardDescription>Recent payment activity and refund controls.</CardDescription></CardHeader>
            <CardContent>
              <div className="mb-4 max-w-xs"><Select value={paymentFilters.status || "all"} onValueChange={(value) => setPaymentFilters({ status: value as PaymentStatus | "all" })}><SelectTrigger><SelectValue /></SelectTrigger><SelectContent><SelectItem value="all">All statuses</SelectItem>{PAYMENT_STATUSES.map((item) => <SelectItem key={item.value} value={item.value}>{item.label}</SelectItem>)}</SelectContent></Select></div>
              <Table>
                <TableHeader><TableRow><TableHead>Payment</TableHead><TableHead>Invoice</TableHead><TableHead>Amount</TableHead><TableHead>Method</TableHead><TableHead>Status</TableHead><TableHead className="text-right">Actions</TableHead></TableRow></TableHeader>
                <TableBody>
                  {payments.map((payment: Payment) => (
                    <TableRow key={payment.id}>
                      <TableCell className="font-medium">{payment.payment_number}</TableCell>
                      <TableCell>{payment.invoice_number || payment.invoice_id}</TableCell>
                      <TableCell>{money(payment.amount)}</TableCell>
                      <TableCell className="capitalize">{titleize(payment.method)}</TableCell>
                      <TableCell><Badge variant={STATUS_TONES[payment.status] || "outline"}>{titleize(payment.status)}</Badge></TableCell>
                      <TableCell className="text-right">{can(BILLING_PERMISSIONS.PAYMENT_REFUND) && payment.status === "completed" && <Button variant="ghost" size="icon" onClick={() => refundPayment.mutate(payment.id)} aria-label="Refund payment"><RefreshCw className="h-4 w-4" /></Button>}</TableCell>
                    </TableRow>
                  ))}
                  {!payments.length && <TableRow><TableCell colSpan={6} className="h-20 text-center text-muted-foreground">No payments found.</TableCell></TableRow>}
                </TableBody>
              </Table>
            </CardContent>
          </Card>
        </PermissionGuard>

        <Dialog open={Boolean(detailTarget)} onOpenChange={(openDetail) => !openDetail && setDetailTarget(null)}>
          <DialogContent className="max-w-4xl">
            <DialogHeader><DialogTitle>{detailTarget?.invoice_number}</DialogTitle><DialogDescription>{detailTarget?.customer_name || detailTarget?.customer_id}</DialogDescription></DialogHeader>
            <Table>
              <TableHeader><TableRow><TableHead>Description</TableHead><TableHead>Qty</TableHead><TableHead>Unit</TableHead><TableHead>Total</TableHead></TableRow></TableHeader>
              <TableBody>
                {(detailQuery.data?.items || []).map((item) => <TableRow key={item.id}><TableCell>{item.description}</TableCell><TableCell>{item.quantity}</TableCell><TableCell>{money(item.unit_price, detailTarget?.currency)}</TableCell><TableCell>{money(item.total, detailTarget?.currency)}</TableCell></TableRow>)}
              </TableBody>
            </Table>
          </DialogContent>
        </Dialog>

        <Dialog open={Boolean(paymentTarget)} onOpenChange={(openPayment) => !openPayment && setPaymentTarget(null)}>
          <DialogContent>
            <form onSubmit={submitPayment} className="space-y-4">
              <DialogHeader><DialogTitle>Record Payment</DialogTitle><DialogDescription>{paymentTarget?.invoice_number}</DialogDescription></DialogHeader>
              <Label>Amount</Label><Input type="number" min={0.01} step="0.01" value={paymentForm.amount} onChange={(event) => setPaymentForm({ ...paymentForm, amount: Number(event.target.value) })} />
              <Label>Method</Label><Select value={paymentForm.method} onValueChange={(value) => setPaymentForm({ ...paymentForm, method: value as PaymentMethod })}><SelectTrigger><SelectValue /></SelectTrigger><SelectContent>{PAYMENT_METHODS.map((item) => <SelectItem key={item.value} value={item.value}>{item.label}</SelectItem>)}</SelectContent></Select>
              <Label>Transaction ID</Label><Input value={paymentForm.transaction_id} onChange={(event) => setPaymentForm({ ...paymentForm, transaction_id: event.target.value })} />
              <Label>Notes</Label><Textarea value={paymentForm.notes} onChange={(event) => setPaymentForm({ ...paymentForm, notes: event.target.value })} />
              <DialogFooter><Button type="submit" loading={recordPayment.isPending}>Record</Button></DialogFooter>
            </form>
          </DialogContent>
        </Dialog>

        <Dialog open={Boolean(externalPaymentTarget)} onOpenChange={(openPayment) => !openPayment && setExternalPaymentTarget(null)}>
          <DialogContent>
            <form onSubmit={submitExternalPayment} className="space-y-4">
              <DialogHeader>
                <DialogTitle>External Payment</DialogTitle>
                <DialogDescription>{externalPaymentTarget?.invoice_number} · {money(externalPaymentTarget?.balance_due, externalPaymentTarget?.currency)}</DialogDescription>
              </DialogHeader>
              <div className="space-y-2">
                <Label>Payment Method</Label>
                <Select value={externalPaymentForm.payment_method} onValueChange={(value) => setExternalPaymentForm((current) => ({ ...current, payment_method: value as ExternalPaymentMethod }))}>
                  <SelectTrigger><SelectValue /></SelectTrigger>
                  <SelectContent>{EXTERNAL_PAYMENT_METHODS.map((item) => <SelectItem key={item.value} value={item.value}>{item.label}</SelectItem>)}</SelectContent>
                </Select>
              </div>
              <div className="space-y-2">
                <Label>Provider</Label>
                <Select value={externalPaymentForm.provider} onValueChange={(value) => setExternalPaymentForm((current) => ({ ...current, provider: value as PaymentProviderCode | "auto" }))}>
                  <SelectTrigger><SelectValue /></SelectTrigger>
                  <SelectContent>
                    <SelectItem value="auto">Auto select</SelectItem>
                    {PAYMENT_PROVIDERS.map((item) => <SelectItem key={item.value} value={item.value}>{item.label}</SelectItem>)}
                  </SelectContent>
                </Select>
              </div>
              <DialogFooter><Button type="submit" loading={initializeExternalPayment.isPending}>Initialize</Button></DialogFooter>
            </form>
          </DialogContent>
        </Dialog>
      </div>
    </PermissionGuard>
  )
}
