"use client"

import Link from "next/link"
import type { Route } from "next"
import { useSearchParams } from "next/navigation"
import { PackageSearch, ReceiptText } from "lucide-react"
import { useMarketplaceOrders } from "@/features/marketplace"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Separator } from "@/components/ui/separator"

function money(value: string | number, currency = "USD") {
  return new Intl.NumberFormat(undefined, { style: "currency", currency }).format(Number(value))
}

function date(value: string) {
  return new Intl.DateTimeFormat(undefined, { dateStyle: "medium", timeStyle: "short" }).format(new Date(value))
}

export default function CustomerOrdersPage() {
  const searchParams = useSearchParams()
  const highlightedOrderId = searchParams.get("orderId")
  const orders = useMarketplaceOrders({ pageSize: 30 })

  if (!orders.data?.items.length && !orders.isLoading) {
    return (
      <div className="mx-auto flex min-h-[55vh] w-full max-w-2xl flex-col items-center justify-center text-center">
        <ReceiptText className="h-10 w-10 text-muted-foreground" />
        <h1 className="mt-4 text-2xl font-semibold">No orders yet</h1>
        <p className="mt-2 text-sm text-muted-foreground">Your marketplace purchases will appear here after checkout.</p>
        <Button asChild className="mt-5">
          <Link href={"/products" as Route}>Browse Products</Link>
        </Button>
      </div>
    )
  }

  return (
    <div className="mx-auto w-full max-w-7xl space-y-6">
      <div className="flex flex-col gap-4 md:flex-row md:items-end md:justify-between">
        <div>
          <p className="text-sm font-medium text-muted-foreground">Orders</p>
          <h1 className="mt-2 text-3xl font-semibold tracking-tight">Purchase history</h1>
          <p className="mt-2 text-sm text-muted-foreground">Track customer orders created from marketplace checkout.</p>
        </div>
        <Button asChild variant="outline" className="w-full gap-2 md:w-auto">
          <Link href={"/products" as Route}>
            <PackageSearch className="h-4 w-4" />
            Browse Products
          </Link>
        </Button>
      </div>

      <div className="space-y-4">
        {(orders.data?.items || []).map((order) => (
          <Card key={order.id} className={highlightedOrderId === order.id ? "border-primary" : undefined}>
            <CardHeader className="flex flex-col gap-3 md:flex-row md:items-start md:justify-between">
              <div>
                <CardTitle className="text-lg">{order.order_number}</CardTitle>
                <p className="mt-1 text-sm text-muted-foreground">{order.business_name || "Marketplace business"} · {date(order.order_date)}</p>
              </div>
              <div className="flex flex-wrap gap-2">
                <Badge variant="outline">{order.status.replaceAll("_", " ")}</Badge>
                <Badge variant={Number(order.balance_due) > 0 ? "warning" : "success"}>
                  {Number(order.balance_due) > 0 ? "Balance due" : "Paid"}
                </Badge>
              </div>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="grid gap-3 md:grid-cols-4">
                <div>
                  <p className="text-xs text-muted-foreground">Total</p>
                  <p className="font-semibold">{money(order.total, order.currency)}</p>
                </div>
                <div>
                  <p className="text-xs text-muted-foreground">Paid</p>
                  <p className="font-semibold">{money(order.paid_amount, order.currency)}</p>
                </div>
                <div>
                  <p className="text-xs text-muted-foreground">Balance</p>
                  <p className="font-semibold">{money(order.balance_due, order.currency)}</p>
                </div>
                <div>
                  <p className="text-xs text-muted-foreground">Tracking</p>
                  <p className="truncate font-semibold">{order.tracking_number || "Not shipped"}</p>
                </div>
              </div>
              <Separator />
              <div className="space-y-2">
                {order.items.map((item) => (
                  <div key={item.id} className="flex items-center justify-between gap-3 text-sm">
                    <div className="min-w-0">
                      <p className="truncate font-medium">{item.product_name || "Product"}</p>
                      <p className="truncate text-muted-foreground">{item.variant_name || item.product_sku || item.product_id}</p>
                    </div>
                    <p className="shrink-0 font-medium">
                      {item.quantity} x {money(item.unit_price, order.currency)}
                    </p>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  )
}
