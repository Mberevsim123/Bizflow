"use client"

import { FormEvent, useState } from "react"
import { FileText, Plus } from "lucide-react"
import { FINANCE_PERMISSIONS, PAYMENT_STATUSES } from "@/features/finance/constants"
import { useCreatePayable, usePayPayable, usePayables } from "@/features/finance/hooks"
import type { Payable, PaymentStatus } from "@/features/finance/types"
import { PermissionGuard } from "@/components/access/permission-guard"
import { Button } from "@/components/ui/button"
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import { Textarea } from "@/components/ui/textarea"
import { PurchaseOrderSelector, SupplierSelector } from "./finance-selectors"
import { FinanceEmptyState, FinanceLoading, FinancePageHeader, FinanceStatusBadge, formatDate, formatMoney, localDateTimeValue, toIsoDateTime } from "./finance-ui"
import { PaymentDialog } from "./payment-dialog"

export function PayableList() {
  const [status, setStatus] = useState<PaymentStatus | "all">("all")
  const [supplierId, setSupplierId] = useState<string | null>(null)
  const [startDate, setStartDate] = useState("")
  const [endDate, setEndDate] = useState("")
  const [createOpen, setCreateOpen] = useState(false)
  const [paying, setPaying] = useState<Payable | null>(null)
  const payables = usePayables({
    page: 1,
    page_size: 100,
    status: status === "all" ? undefined : status,
    supplier_id: supplierId || undefined,
    start_date: startDate ? new Date(startDate).toISOString() : undefined,
    end_date: endDate ? new Date(endDate).toISOString() : undefined,
  })
  const payPayable = usePayPayable({ onSuccess: () => setPaying(null) })

  return (
    <div className="space-y-6">
      <FinancePageHeader
        title="Payables"
        description="Control supplier obligations, overdue bills, and outgoing payment activity."
        icon={FileText}
        actions={
          <PermissionGuard permission={FINANCE_PERMISSIONS.PAYABLE_CREATE}>
            <Button onClick={() => setCreateOpen(true)}>
              <Plus className="mr-2 h-4 w-4" />
              New Payable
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
        <SupplierSelector value={supplierId} onChange={setSupplierId} />
        <Input type="date" value={startDate} onChange={(event) => setStartDate(event.target.value)} />
        <Input type="date" value={endDate} onChange={(event) => setEndDate(event.target.value)} />
        <Button type="button" variant="outline" onClick={() => {
          setStatus("all")
          setSupplierId(null)
          setStartDate("")
          setEndDate("")
        }}>
          Reset
        </Button>
      </div>

      {payables.isLoading ? (
        <FinanceLoading label="Loading payables..." />
      ) : payables.isError ? (
        <FinanceEmptyState title="Payables unavailable" description="Supplier balances could not be loaded." />
      ) : (payables.data?.items || []).length === 0 ? (
        <FinanceEmptyState title="No payables found" description="Create a payable when this organization owes a supplier." />
      ) : (
        <div className="rounded-lg border bg-card">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Reference</TableHead>
                <TableHead>Supplier</TableHead>
                <TableHead>Due Date</TableHead>
                <TableHead>Status</TableHead>
                <TableHead className="text-right">Amount</TableHead>
                <TableHead className="text-right">Balance</TableHead>
                <TableHead className="w-32 text-right">Actions</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {(payables.data?.items || []).map((item) => (
                <TableRow key={item.id}>
                  <TableCell className="font-medium">{item.reference_number}</TableCell>
                  <TableCell>{item.supplier_name || "Supplier"}</TableCell>
                  <TableCell>{formatDate(item.due_date)}</TableCell>
                  <TableCell>
                    <FinanceStatusBadge status={item.is_overdue ? "overdue" : item.status} />
                  </TableCell>
                  <TableCell className="text-right">{formatMoney(item.amount)}</TableCell>
                  <TableCell className="text-right">{formatMoney(item.balance)}</TableCell>
                  <TableCell className="text-right">
                    {item.balance > 0 && !["paid", "cancelled"].includes(item.status) && (
                      <PermissionGuard permission={FINANCE_PERMISSIONS.PAYABLE_PAY}>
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

      <PayableDialog open={createOpen} onOpenChange={setCreateOpen} />
      {paying && (
        <PaymentDialog
          open={Boolean(paying)}
          onOpenChange={(open) => !open && setPaying(null)}
          title="Record Payable Payment"
          description={paying.reference_number}
          balance={paying.balance}
          pending={payPayable.isPending}
          onSubmit={(payment) => payPayable.mutate({ id: paying.id, data: payment })}
        />
      )}
    </div>
  )
}

function PayableDialog({ open, onOpenChange }: { open: boolean; onOpenChange: (open: boolean) => void }) {
  const [supplierId, setSupplierId] = useState<string | null>(null)
  const [purchaseOrderId, setPurchaseOrderId] = useState<string | null>(null)
  const [referenceNumber, setReferenceNumber] = useState("")
  const [amount, setAmount] = useState("")
  const [dueDate, setDueDate] = useState(localDateTimeValue())
  const [notes, setNotes] = useState("")
  const createPayable = useCreatePayable({ onSuccess: () => onOpenChange(false) })

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!supplierId) return
    createPayable.mutate({
      supplier_id: supplierId,
      purchase_order_id: purchaseOrderId || null,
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
          <DialogTitle>New Payable</DialogTitle>
          <DialogDescription>Create a supplier balance using active organization suppliers.</DialogDescription>
        </DialogHeader>
        <form className="space-y-4" onSubmit={submit}>
          <div className="space-y-2">
            <Label>Supplier</Label>
            <SupplierSelector value={supplierId} onChange={(value) => {
              setSupplierId(value)
              setPurchaseOrderId(null)
            }} />
          </div>
          <div className="space-y-2">
            <Label>Purchase Order</Label>
            <PurchaseOrderSelector supplierId={supplierId} value={purchaseOrderId} onChange={setPurchaseOrderId} disabled={!supplierId} />
          </div>
          <div className="grid gap-4 sm:grid-cols-2">
            <div className="space-y-2">
              <Label htmlFor="payable-reference">Reference</Label>
              <Input id="payable-reference" value={referenceNumber} onChange={(event) => setReferenceNumber(event.target.value)} required />
            </div>
            <div className="space-y-2">
              <Label htmlFor="payable-amount">Amount</Label>
              <Input id="payable-amount" type="number" min="0.01" step="0.01" value={amount} onChange={(event) => setAmount(event.target.value)} required />
            </div>
          </div>
          <div className="space-y-2">
            <Label htmlFor="payable-due">Due Date</Label>
            <Input id="payable-due" type="datetime-local" value={dueDate} onChange={(event) => setDueDate(event.target.value)} required />
          </div>
          <div className="space-y-2">
            <Label htmlFor="payable-notes">Notes</Label>
            <Textarea id="payable-notes" value={notes} onChange={(event) => setNotes(event.target.value)} />
          </div>
          <DialogFooter>
            <Button type="button" variant="outline" onClick={() => onOpenChange(false)}>
              Cancel
            </Button>
            <Button type="submit" disabled={!supplierId || createPayable.isPending}>
              Create Payable
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  )
}
