"use client"

import { FormEvent, useState } from "react"
import { Plus, ReceiptText } from "lucide-react"
import { FINANCE_PERMISSIONS, PAYMENT_STATUSES } from "@/features/finance/constants"
import { useCreateReceivable, usePayReceivable, useReceivables } from "@/features/finance/hooks"
import type { PaymentStatus, Receivable } from "@/features/finance/types"
import { PermissionGuard } from "@/components/access/permission-guard"
import { Button } from "@/components/ui/button"
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import { Textarea } from "@/components/ui/textarea"
import { CustomerSelector, InvoiceSelector } from "./finance-selectors"
import { FinanceEmptyState, FinanceLoading, FinancePageHeader, FinanceStatusBadge, formatDate, formatMoney, localDateTimeValue, toIsoDateTime } from "./finance-ui"
import { PaymentDialog } from "./payment-dialog"

export function ReceivableList() {
  const [status, setStatus] = useState<PaymentStatus | "all">("all")
  const [customerId, setCustomerId] = useState<string | null>(null)
  const [startDate, setStartDate] = useState("")
  const [endDate, setEndDate] = useState("")
  const [createOpen, setCreateOpen] = useState(false)
  const [paying, setPaying] = useState<Receivable | null>(null)
  const receivables = useReceivables({
    page: 1,
    page_size: 100,
    status: status === "all" ? undefined : status,
    customer_id: customerId || undefined,
    start_date: startDate ? new Date(startDate).toISOString() : undefined,
    end_date: endDate ? new Date(endDate).toISOString() : undefined,
  })
  const payReceivable = usePayReceivable({ onSuccess: () => setPaying(null) })

  return (
    <div className="space-y-6">
      <FinancePageHeader
        title="Receivables"
        description="Track customer balances, overdue invoices, and payment collection activity."
        icon={ReceiptText}
        actions={
          <PermissionGuard permission={FINANCE_PERMISSIONS.RECEIVABLE_CREATE}>
            <Button onClick={() => setCreateOpen(true)}>
              <Plus className="mr-2 h-4 w-4" />
              New Receivable
            </Button>
          </PermissionGuard>
        }
      />

      <div className="grid gap-3 rounded-lg border bg-card p-4 lg:grid-cols-[240px_1fr_180px_180px_auto]">
        <Select value={status} onValueChange={(value) => setStatus(value as PaymentStatus | "all")}>
          <SelectTrigger>
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">All statuses</SelectItem>
            {PAYMENT_STATUSES.map((option) => (
              <SelectItem key={option.value} value={option.value}>
                {option.label}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
        <CustomerSelector value={customerId} onChange={setCustomerId} />
        <Input type="date" value={startDate} onChange={(event) => setStartDate(event.target.value)} />
        <Input type="date" value={endDate} onChange={(event) => setEndDate(event.target.value)} />
        <Button type="button" variant="outline" onClick={() => {
          setStatus("all")
          setCustomerId(null)
          setStartDate("")
          setEndDate("")
        }}>
          Reset
        </Button>
      </div>

      {receivables.isLoading ? (
        <FinanceLoading label="Loading receivables..." />
      ) : receivables.isError ? (
        <FinanceEmptyState title="Receivables unavailable" description="Customer balances could not be loaded." />
      ) : (receivables.data?.items || []).length === 0 ? (
        <FinanceEmptyState title="No receivables found" description="Create a receivable when a customer owes this organization." />
      ) : (
        <div className="rounded-lg border bg-card">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Reference</TableHead>
                <TableHead>Customer</TableHead>
                <TableHead>Due Date</TableHead>
                <TableHead>Status</TableHead>
                <TableHead className="text-right">Amount</TableHead>
                <TableHead className="text-right">Balance</TableHead>
                <TableHead className="w-32 text-right">Actions</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {(receivables.data?.items || []).map((item) => (
                <TableRow key={item.id}>
                  <TableCell className="font-medium">{item.reference_number}</TableCell>
                  <TableCell>{item.customer_name || "Customer"}</TableCell>
                  <TableCell>{formatDate(item.due_date)}</TableCell>
                  <TableCell>
                    <FinanceStatusBadge status={item.is_overdue ? "overdue" : item.status} />
                  </TableCell>
                  <TableCell className="text-right">{formatMoney(item.amount)}</TableCell>
                  <TableCell className="text-right">{formatMoney(item.balance)}</TableCell>
                  <TableCell className="text-right">
                    {item.balance > 0 && !["paid", "cancelled"].includes(item.status) && (
                      <PermissionGuard permission={FINANCE_PERMISSIONS.RECEIVABLE_PAY}>
                        <Button variant="outline" size="sm" onClick={() => setPaying(item)}>
                          Pay
                        </Button>
                      </PermissionGuard>
                    )}
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </div>
      )}

      <ReceivableDialog open={createOpen} onOpenChange={setCreateOpen} />
      {paying && (
        <PaymentDialog
          open={Boolean(paying)}
          onOpenChange={(open) => !open && setPaying(null)}
          title="Record Receivable Payment"
          description={paying.reference_number}
          balance={paying.balance}
          pending={payReceivable.isPending}
          onSubmit={(payment) => payReceivable.mutate({ id: paying.id, data: payment })}
        />
      )}
    </div>
  )
}

function ReceivableDialog({ open, onOpenChange }: { open: boolean; onOpenChange: (open: boolean) => void }) {
  const [customerId, setCustomerId] = useState<string | null>(null)
  const [invoiceId, setInvoiceId] = useState<string | null>(null)
  const [referenceNumber, setReferenceNumber] = useState("")
  const [amount, setAmount] = useState("")
  const [dueDate, setDueDate] = useState(localDateTimeValue())
  const [notes, setNotes] = useState("")
  const createReceivable = useCreateReceivable({ onSuccess: () => onOpenChange(false) })

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!customerId) return
    createReceivable.mutate({
      customer_id: customerId,
      invoice_id: invoiceId || null,
      reference_number: referenceNumber.trim(),
      amount: Number(amount),
      due_date: toIsoDateTime(dueDate),
      notes: notes || null,
    })
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>New Receivable</DialogTitle>
          <DialogDescription>Create a customer balance using active organization customers.</DialogDescription>
        </DialogHeader>
        <form className="space-y-4" onSubmit={submit}>
          <div className="space-y-2">
            <Label>Customer</Label>
            <CustomerSelector value={customerId} onChange={(value) => {
              setCustomerId(value)
              setInvoiceId(null)
            }} />
          </div>
          <div className="space-y-2">
            <Label>Invoice</Label>
            <InvoiceSelector customerId={customerId} value={invoiceId} onChange={setInvoiceId} disabled={!customerId} />
          </div>
          <div className="grid gap-4 sm:grid-cols-2">
            <div className="space-y-2">
              <Label htmlFor="receivable-reference">Reference</Label>
              <Input id="receivable-reference" value={referenceNumber} onChange={(event) => setReferenceNumber(event.target.value)} required />
            </div>
            <div className="space-y-2">
              <Label htmlFor="receivable-amount">Amount</Label>
              <Input id="receivable-amount" type="number" min="0.01" step="0.01" value={amount} onChange={(event) => setAmount(event.target.value)} required />
            </div>
          </div>
          <div className="space-y-2">
            <Label htmlFor="receivable-due">Due Date</Label>
            <Input id="receivable-due" type="datetime-local" value={dueDate} onChange={(event) => setDueDate(event.target.value)} required />
          </div>
          <div className="space-y-2">
            <Label htmlFor="receivable-notes">Notes</Label>
            <Textarea id="receivable-notes" value={notes} onChange={(event) => setNotes(event.target.value)} />
          </div>
          <DialogFooter>
            <Button type="button" variant="outline" onClick={() => onOpenChange(false)}>
              Cancel
            </Button>
            <Button type="submit" disabled={!customerId || createReceivable.isPending}>
              Create Receivable
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  )
}
