"use client"

import { useState } from "react"
import { useRouter } from "next/navigation"
import { ArrowLeft, Calendar, DollarSign, MoreHorizontal, Package, Sparkles, Trash2 } from "lucide-react"

import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from "@/components/ui/alert-dialog"
import { Button } from "@/components/ui/button"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import { Skeleton } from "@/components/ui/skeleton"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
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
  EnterpriseStatusBadge,
  EnterpriseTableSurface,
} from "@/components/shared/enterprise-ui"
import { useAgentAction, type AgentAnalysisResult } from "@/features/ai"
import { ORDER_STATUSES, SALES_ROUTES } from "@/features/sales/constants"
import { useDeleteOrder, useOrder, useUpdateOrderStatus } from "@/features/sales/hooks"
import { SalesOrderStatus } from "@/features/sales/types"
import { useToast } from "@/hooks"
import { formatCurrency, formatDate } from "@/lib"
import { FulfillmentList } from "./fulfillment-list"
import { InvoiceList } from "./invoice-list"
import { SalesAIAnalysis } from "./sales-ai-analysis"

interface OrderDetailProps {
  id: string
}

export function OrderDetail({ id }: OrderDetailProps) {
  const router = useRouter()
  const { toast } = useToast()
  const [showDeleteDialog, setShowDeleteDialog] = useState(false)
  const [orderAnalysis, setOrderAnalysis] = useState<AgentAnalysisResult | null>(null)

  const { data: order, isLoading, isError, refetch } = useOrder(id)
  const updateStatusMutation = useUpdateOrderStatus()
  const deleteMutation = useDeleteOrder()
  const analyzeOrderMutation = useAgentAction()

  const handleStatusChange = (status: string) => {
    updateStatusMutation.mutate({ orderId: id, data: { status: status as SalesOrderStatus } })
  }

  const handleDelete = () => {
    deleteMutation.mutate(id, {
      onSuccess: () => router.push(SALES_ROUTES.ORDERS),
    })
  }

  const handleAnalyzeOrder = async () => {
    if (!order) return

    try {
      const response = await analyzeOrderMutation.mutateAsync({
        context: {
          domain: "sales",
          resource: "sales_order",
          action: "analyze_detail",
          resourceId: order.id,
          route: `/sales/orders/${order.id}`,
          routeId: "sales.orders.detail",
        },
        input: {
          order_id: order.id,
          visible_context: {
            order_number: order.order_number,
            status: order.status,
            customer_id: order.customer_id,
            customer_name: order.customer_name ?? null,
            total: order.total,
            balance_due: order.balance_due,
            paid_amount: order.paid_amount,
            item_count: order.items?.length || 0,
            is_fully_paid: order.is_fully_paid ?? null,
            is_fully_shipped: order.is_fully_shipped ?? null,
          },
        },
        prompt: [
          "Analyze this sales order detail workflow using existing SalesAgent read tools.",
          "Return JSON only using this exact contract:",
          '{"status":"success","type":"analysis","resource":"sales_order","summary":"...","data":{"signals":[],"risks":[],"next_actions":[]},"recommendations":[]}',
          "Ground the analysis in the order_id and visible context. Do not invent payment, invoice, or fulfillment records.",
        ].join("\n"),
      })

      if (response.result.type !== "analysis") {
        toast.error("AI analysis unavailable", response.result.message || "The agent did not return order analysis.")
        return
      }

      setOrderAnalysis(response.result)
      toast.success("Order analysis ready")
    } catch (error) {
      toast.error("AI analysis failed", error)
    }
  }

  if (isLoading) {
    return (
      <EnterprisePage>
        <Skeleton className="h-10 w-72" />
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {Array.from({ length: 4 }).map((_, index) => (
            <Skeleton key={index} className="h-24 w-full" />
          ))}
        </div>
        <Skeleton className="h-80 w-full" />
      </EnterprisePage>
    )
  }

  if (isError || !order) {
    return <EnterpriseErrorState title="Failed to load order details" onRetry={() => refetch()} />
  }

  return (
    <EnterprisePage>
      <EnterprisePageHeader
        eyebrow="Sales Order"
        title={order.order_number}
        description={`Created ${formatDate(order.created_at)} · ${order.customer_name || order.customer_id.slice(0, 8)}`}
        icon={Package}
        actions={
          <>
            <Button
              type="button"
              variant="outline"
              onClick={handleAnalyzeOrder}
              disabled={analyzeOrderMutation.isPending}
              loading={analyzeOrderMutation.isPending}
            >
              <Sparkles className="mr-2 h-4 w-4" />
              {analyzeOrderMutation.isPending ? "Analyzing..." : "Analyze Order"}
            </Button>
            <DropdownMenu>
              <DropdownMenuTrigger asChild>
                <Button variant="outline">
                  <MoreHorizontal className="mr-2 h-4 w-4" />
                  Status
                </Button>
              </DropdownMenuTrigger>
              <DropdownMenuContent align="end">
                {ORDER_STATUSES.map((status) => (
                  <DropdownMenuItem
                    key={status.value}
                    onClick={() => handleStatusChange(status.value)}
                    disabled={status.value === order.status || updateStatusMutation.isPending}
                  >
                    {status.label}
                  </DropdownMenuItem>
                ))}
              </DropdownMenuContent>
            </DropdownMenu>
            <Button variant="destructive" onClick={() => setShowDeleteDialog(true)}>
              <Trash2 className="mr-2 h-4 w-4" />
              Delete
            </Button>
          </>
        }
      />

      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <EnterpriseStatusBadge status={order.status} />
        <Button variant="ghost" className="w-fit px-0" onClick={() => router.push(SALES_ROUTES.ORDERS)}>
          <ArrowLeft className="mr-2 h-4 w-4" />
          Back to Orders
        </Button>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <EnterpriseMetric label="Total" value={formatCurrency(order.total)} icon={DollarSign} />
        <EnterpriseMetric
          label="Balance Due"
          value={formatCurrency(order.balance_due)}
          icon={DollarSign}
          tone={order.balance_due > 0 ? "danger" : "success"}
        />
        <EnterpriseMetric label="Items" value={order.items?.length || 0} icon={Package} />
        <EnterpriseMetric label="Order Date" value={formatDate(order.order_date)} icon={Calendar} />
      </div>

      {orderAnalysis && <SalesAIAnalysis title="Order Intelligence" analysis={orderAnalysis} />}

      <Tabs defaultValue="items">
        <TabsList>
          <TabsTrigger value="items">Items ({order.items?.length || 0})</TabsTrigger>
          <TabsTrigger value="fulfillments">Fulfillments</TabsTrigger>
          <TabsTrigger value="invoices">Invoices</TabsTrigger>
        </TabsList>
        <TabsContent value="items" className="space-y-4">
          <EnterpriseTableSurface>
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Product</TableHead>
                  <TableHead>Quantity</TableHead>
                  <TableHead>Unit Price</TableHead>
                  <TableHead>Total</TableHead>
                  <TableHead>Shipped</TableHead>
                  <TableHead>Invoiced</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {order.items?.map((item) => (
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
                    <TableCell>{item.quantity_shipped}</TableCell>
                    <TableCell>{item.quantity_invoiced}</TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </EnterpriseTableSurface>
        </TabsContent>
        <TabsContent value="fulfillments">
          <FulfillmentList orderId={order.id} />
        </TabsContent>
        <TabsContent value="invoices">
          <InvoiceList orderId={order.id} />
        </TabsContent>
      </Tabs>

      <AlertDialog open={showDeleteDialog} onOpenChange={setShowDeleteDialog}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Delete Order</AlertDialogTitle>
            <AlertDialogDescription>
              This action cannot be undone. This will permanently delete the order.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancel</AlertDialogCancel>
            <AlertDialogAction
              onClick={handleDelete}
              className="bg-destructive text-destructive-foreground hover:bg-destructive/90"
            >
              {deleteMutation.isPending ? "Deleting..." : "Delete"}
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </EnterprisePage>
  )
}
