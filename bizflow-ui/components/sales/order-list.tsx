"use client"

import { useState } from "react"
import { useRouter } from "next/navigation"
import { ShoppingCart, Search, Eye, MoreHorizontal, Sparkles } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Checkbox } from "@/components/ui/checkbox"
import { Skeleton } from "@/components/ui/skeleton"
import {
  EnterpriseEmptyState,
  EnterpriseErrorState,
  EnterpriseStatusBadge,
  EnterpriseTableSurface,
  EnterpriseToolbar,
} from "@/components/shared/enterprise-ui"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table"
import { useOrders } from "@/features/sales/hooks"
import { ORDER_STATUS_OPTIONS, SALES_ROUTES } from "@/features/sales/constants"
import { useAgentAction, type AgentAnalysisResult } from "@/features/ai"
import { useToast } from "@/hooks"
import { cn, formatDate, formatCurrency, useDebounce } from "@/lib"
import { SalesOrderStatus } from "@/features/sales/types"
import { SalesAIAnalysis } from "./sales-ai-analysis"

interface OrderListProps {
  className?: string
}

export function OrderList({ className }: OrderListProps) {
  const router = useRouter()
  const { toast } = useToast()
  const [page, setPage] = useState(1)
  const [status, setStatus] = useState<SalesOrderStatus | "all">("all")
  const [search, setSearch] = useState("")
  const [selectedOrderIds, setSelectedOrderIds] = useState<Set<string>>(new Set())
  const [selectionAnalysis, setSelectionAnalysis] = useState<AgentAnalysisResult | null>(null)
  const debouncedSearch = useDebounce(search, 300)
  const pageSize = 20

  const { data, isLoading, isError, refetch } = useOrders({
    page,
    limit: pageSize,
    offset: (page - 1) * pageSize,
    status: status === "all" ? undefined : status,
    search: debouncedSearch || undefined,
  })

  const orders = data?.items || []
  const totalPages = data?.pages || 1
  const selectedCount = selectedOrderIds.size
  const analyzeSelectedMutation = useAgentAction()

  const toggleSelectedOrder = (orderId: string, checked: boolean) => {
    setSelectedOrderIds((current) => {
      const next = new Set(current)
      if (checked) {
        next.add(orderId)
      } else {
        next.delete(orderId)
      }
      return next
    })
  }

  const handleAnalyzeSelected = async () => {
    const selectedIds = Array.from(selectedOrderIds)

    if (selectedIds.length === 0) {
      toast.error("Select orders first", "Choose one or more sales orders to analyze.")
      return
    }

    try {
      const response = await analyzeSelectedMutation.mutateAsync({
        context: {
          domain: "sales",
          resource: "sales_order",
          action: "analyze_selected",
          route: "/sales/orders",
          routeId: "sales.orders",
          selectedResourceIds: selectedIds,
        },
        input: {
          selected_order_ids: selectedIds,
          visible_filters: {
            status: status === "all" ? null : status,
            search: debouncedSearch || null,
          },
        },
        prompt: [
          "Analyze the selected sales orders using existing SalesAgent read tools.",
          "Return JSON only using this exact contract:",
          '{"status":"success","type":"analysis","resource":"sales_order","summary":"...","data":{"signals":[],"risks":[],"next_actions":[]},"recommendations":[]}',
          "Use selected IDs as references only. Backend tools must retrieve authoritative order records.",
        ].join("\n"),
      })

      if (response.result.type !== "analysis") {
        toast.error("AI analysis unavailable", response.result.message || "The agent did not return selected order analysis.")
        return
      }

      setSelectionAnalysis(response.result)
      toast.success("Selected orders analyzed")
    } catch (error) {
      toast.error("AI analysis failed", error)
    }
  }

  if (isLoading) {
    return (
      <div className={cn("space-y-4", className)}>
        <div className="flex gap-3">
          <Skeleton className="h-10 flex-1" />
          <Skeleton className="h-10 w-36" />
        </div>
        <Skeleton className="h-80 w-full" />
      </div>
    )
  }

  if (isError) {
    return <EnterpriseErrorState title="Failed to load orders" onRetry={() => refetch()} />
  }

  return (
    <div className={cn("space-y-4", className)}>
      <EnterpriseToolbar>
        <div className="relative flex-1">
          <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
          <Input
            placeholder="Search orders..."
            className="pl-9"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </div>
        <Select value={status} onValueChange={(value) => {
          setStatus(value as SalesOrderStatus | "all")
          setPage(1)
        }}>
          <SelectTrigger className="w-full sm:w-40">
            <SelectValue placeholder="All Status" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">All Status</SelectItem>
            {ORDER_STATUS_OPTIONS.map((s) => (
              <SelectItem key={s.value} value={s.value}>
                {s.label}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
        <Button
          type="button"
          variant="outline"
          onClick={handleAnalyzeSelected}
          disabled={selectedCount === 0 || analyzeSelectedMutation.isPending}
          loading={analyzeSelectedMutation.isPending}
        >
          <Sparkles className="mr-2 h-4 w-4" />
          {analyzeSelectedMutation.isPending ? "Analyzing..." : `Analyze Selected${selectedCount > 0 ? ` (${selectedCount})` : ""}`}
        </Button>
      </EnterpriseToolbar>

      {selectionAnalysis && (
        <SalesAIAnalysis title="Selected Order Intelligence" analysis={selectionAnalysis} />
      )}

      {orders.length === 0 ? (
        <EnterpriseEmptyState
          icon={ShoppingCart}
          title="No orders"
          description={search || status !== "all" ? "Try adjusting your filters." : "Create the first sales order."}
        />
      ) : (
        <>
          <EnterpriseTableSurface>
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead className="w-10" />
                  <TableHead>Order #</TableHead>
                  <TableHead>Customer</TableHead>
                  <TableHead>Date</TableHead>
                  <TableHead>Total</TableHead>
                  <TableHead>Status</TableHead>
                  <TableHead className="text-right">Actions</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {orders.map((order) => (
                    <TableRow
                      key={order.id}
                      className="cursor-pointer hover:bg-muted/50"
                      onClick={() => router.push(SALES_ROUTES.ORDER_DETAIL(order.id))}
                    >
                      <TableCell onClick={(e) => e.stopPropagation()}>
                        <Checkbox
                          checked={selectedOrderIds.has(order.id)}
                          aria-label={`Select order ${order.order_number}`}
                          onCheckedChange={(checked) => toggleSelectedOrder(order.id, checked === true)}
                        />
                      </TableCell>
                      <TableCell className="font-medium">{order.order_number}</TableCell>
                      <TableCell>{order.customer_name || order.customer_id.slice(0, 8)}</TableCell>
                      <TableCell>{formatDate(order.order_date)}</TableCell>
                      <TableCell className="font-medium">{formatCurrency(order.total)}</TableCell>
                      <TableCell>
                        <EnterpriseStatusBadge status={order.status} />
                      </TableCell>
                      <TableCell className="text-right" onClick={(e) => e.stopPropagation()}>
                        <DropdownMenu>
                          <DropdownMenuTrigger asChild>
                            <Button variant="ghost" size="icon">
                              <MoreHorizontal className="h-4 w-4" />
                            </Button>
                          </DropdownMenuTrigger>
                          <DropdownMenuContent align="end">
                            <DropdownMenuItem onClick={() => router.push(SALES_ROUTES.ORDER_DETAIL(order.id))}>
                              <Eye className="mr-2 h-4 w-4" />
                              View
                            </DropdownMenuItem>
                          </DropdownMenuContent>
                        </DropdownMenu>
                      </TableCell>
                    </TableRow>
                ))}
              </TableBody>
            </Table>
          </EnterpriseTableSurface>

          {totalPages > 1 && (
            <div className="flex items-center justify-between gap-2 border-t pt-3">
              <span className="text-sm text-muted-foreground">
                Page {page} of {totalPages}
              </span>
              <div className="flex gap-2">
              <Button
                variant="outline"
                size="sm"
                onClick={() => setPage(page - 1)}
                disabled={page <= 1}
              >
                Previous
              </Button>
              <Button
                variant="outline"
                size="sm"
                onClick={() => setPage(page + 1)}
                disabled={page >= totalPages}
              >
                Next
              </Button>
              </div>
            </div>
          )}
        </>
      )}
    </div>
  )
}
