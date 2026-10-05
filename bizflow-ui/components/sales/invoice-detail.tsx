"use client"

import { useState } from "react"
import { useRouter } from "next/navigation"
import { ArrowLeft, CreditCard, DollarSign, MoreHorizontal, Printer, ReceiptText, Send } from "lucide-react"

import { Button } from "@/components/ui/button"
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Skeleton } from "@/components/ui/skeleton"
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table"
import {
  EnterpriseErrorState,
  EnterpriseMetric,
  EnterprisePage,
  EnterprisePageHeader,
  EnterpriseSection,
  EnterpriseStatusBadge,
  EnterpriseTableSurface,
} from "@/components/shared/enterprise-ui"
import { SALES_ROUTES } from "@/features/sales/constants"
import { useInvoice, useRecordInvoicePayment } from "@/features/sales/hooks"
import { cn, formatCurrency, formatDate } from "@/lib"

interface InvoiceDetailProps {
  id: string
}

export function InvoiceDetail({ id }: InvoiceDetailProps) {
  const router = useRouter()
  const [showPaymentDialog, setShowPaymentDialog] = useState(false)
  const [paymentAmount, setPaymentAmount] = useState<number>(0)

  const { data: invoice, isLoading, isError, refetch } = useInvoice(id)
  const paymentMutation = useRecordInvoicePayment()

  const handleRecordPayment = () => {
    if (paymentAmount > 0 && invoice) {
      paymentMutation.mutate(
        { invoiceId: invoice.id, amount: paymentAmount },
        {
          onSuccess: () => {
            setShowPaymentDialog(false)
            setPaymentAmount(0)
          },
        }
      )
    }
  }

  if (isLoading) {
    return (
      <EnterprisePage>
        <Skeleton className="h-10 w-72" />
        <div className="grid gap-4 sm:grid-cols-3">
          {Array.from({ length: 3 }).map((_, index) => (
            <Skeleton key={index} className="h-24 w-full" />
          ))}
        </div>
        <Skeleton className="h-72 w-full" />
      </EnterprisePage>
    )
  }

  if (isError || !invoice) {
    return <EnterpriseErrorState title="Failed to load invoice details" onRetry={() => refetch()} />
  }

  const canPay = invoice.status !== "paid" && invoice.status !== "cancelled" && invoice.balance_due > 0

  return (
    <EnterprisePage>
      <EnterprisePageHeader
        eyebrow="Sales Invoice"
        title={invoice.invoice_number}
        description={`Created ${formatDate(invoice.created_at)} · ${invoice.customer_name || invoice.customer_id.slice(0, 8)}`}
        icon={ReceiptText}
        actions={
          <>
            <Button variant="outline">
              <Printer className="mr-2 h-4 w-4" />
              Print
            </Button>
            <Button variant="outline">
              <Send className="mr-2 h-4 w-4" />
              Send
            </Button>
            {canPay && (
              <Dialog open={showPaymentDialog} onOpenChange={setShowPaymentDialog}>
                <DialogTrigger asChild>
                  <Button>
                    <CreditCard className="mr-2 h-4 w-4" />
                    Record Payment
                  </Button>
                </DialogTrigger>
                <DialogContent>
                  <DialogHeader>
                    <DialogTitle>Record Payment</DialogTitle>
                  </DialogHeader>
                  <div className="space-y-4 py-4">
                    <div className="space-y-2">
                      <Label>Balance Due</Label>
                      <p className="text-2xl font-bold">{formatCurrency(invoice.balance_due)}</p>
                    </div>
                    <div className="space-y-2">
                      <Label>Payment Amount</Label>
                      <Input
                        type="number"
                        step="0.01"
                        placeholder="0.00"
                        value={paymentAmount || ""}
                        onChange={(event) => setPaymentAmount(parseFloat(event.target.value) || 0)}
                        max={invoice.balance_due}
                      />
                    </div>
                    <Button
                      className="w-full"
                      onClick={handleRecordPayment}
                      disabled={paymentAmount <= 0 || paymentAmount > invoice.balance_due || paymentMutation.isPending}
                    >
                      {paymentMutation.isPending ? "Processing..." : "Record Payment"}
                    </Button>
                  </div>
                </DialogContent>
              </Dialog>
            )}
            <DropdownMenu>
              <DropdownMenuTrigger asChild>
                <Button variant="outline" aria-label="More invoice actions">
                  <MoreHorizontal className="h-4 w-4" />
                </Button>
              </DropdownMenuTrigger>
              <DropdownMenuContent align="end">
                <DropdownMenuItem>Edit</DropdownMenuItem>
                <DropdownMenuItem className="text-destructive">Cancel</DropdownMenuItem>
              </DropdownMenuContent>
            </DropdownMenu>
          </>
        }
      />

      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <EnterpriseStatusBadge status={invoice.status} />
        <Button variant="ghost" className="w-fit px-0" onClick={() => router.push(SALES_ROUTES.INVOICES)}>
          <ArrowLeft className="mr-2 h-4 w-4" />
          Back to Invoices
        </Button>
      </div>

      <div className="grid gap-4 sm:grid-cols-3">
        <EnterpriseMetric label="Total" value={formatCurrency(invoice.total)} icon={DollarSign} />
        <EnterpriseMetric label="Paid" value={formatCurrency(invoice.paid_amount)} icon={CreditCard} />
        <EnterpriseMetric
          label="Balance Due"
          value={formatCurrency(invoice.balance_due)}
          icon={DollarSign}
          tone={invoice.balance_due > 0 ? "danger" : "success"}
        />
      </div>

      <EnterpriseSection title="Items" icon={ReceiptText} className="border bg-background p-4">
        <EnterpriseTableSurface>
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Product</TableHead>
                <TableHead>Quantity</TableHead>
                <TableHead>Unit Price</TableHead>
                <TableHead>Total</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {invoice.items?.map((item) => (
                <TableRow key={item.id}>
                  <TableCell>
                    <div>
                      <p className="font-medium">{item.product_name || item.product_id.slice(0, 8)}</p>
                      {item.variant_name && <p className="text-xs text-muted-foreground">{item.variant_name}</p>}
                    </div>
                  </TableCell>
                  <TableCell>{item.quantity}</TableCell>
                  <TableCell>{formatCurrency(item.unit_price)}</TableCell>
                  <TableCell className="font-medium">{formatCurrency(item.total)}</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </EnterpriseTableSurface>
      </EnterpriseSection>

      <div className="grid gap-4 md:grid-cols-2">
        <EnterpriseSection title="Invoice Details" icon={ReceiptText} className="border bg-background p-4">
          <dl className="space-y-3">
            <div>
              <dt className="text-xs font-medium uppercase tracking-normal text-muted-foreground">Invoice Date</dt>
              <dd className="mt-1 text-sm">{formatDate(invoice.invoice_date)}</dd>
            </div>
            {invoice.due_date && (
              <div>
                <dt className="text-xs font-medium uppercase tracking-normal text-muted-foreground">Due Date</dt>
                <dd className="mt-1 text-sm">{formatDate(invoice.due_date)}</dd>
              </div>
            )}
            {invoice.order_id && (
              <div>
                <dt className="text-xs font-medium uppercase tracking-normal text-muted-foreground">Order</dt>
                <dd className="mt-1 text-sm">{invoice.order_number || invoice.order_id}</dd>
              </div>
            )}
          </dl>
        </EnterpriseSection>

        <EnterpriseSection title="Notes" icon={ReceiptText} className="border bg-background p-4">
          <p className={cn("text-sm", !invoice.notes && "text-muted-foreground")}>{invoice.notes || "No notes"}</p>
        </EnterpriseSection>
      </div>
    </EnterprisePage>
  )
}
