"use client"

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { ShoppingCart, FileText, DollarSign, Package } from "lucide-react"
import Link from "next/link"
import { Button } from "@/components/ui/button"
import { SALES_ROUTES } from "@/features/sales/constants"

export default function SalesPage() {
  const stats = [
    {
      title: "Total Orders",
      value: "0",
      icon: ShoppingCart,
      href: SALES_ROUTES.ORDERS,
    },
    {
      title: "Quotations",
      value: "0",
      icon: FileText,
      href: SALES_ROUTES.QUOTATIONS,
    },
    {
      title: "Invoices",
      value: "0",
      icon: DollarSign,
      href: SALES_ROUTES.INVOICES,
    },
    {
      title: "Fulfillments",
      value: "0",
      icon: Package,
      href: SALES_ROUTES.FULFILLMENTS,
    },
    {
      title: "Orders",
      value: "0",
      icon: ShoppingCart,
      href: SALES_ROUTES.ORDERS,
    },
    
  ]

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Sales</h1>
        <p className="text-muted-foreground">
          Manage orders, quotations, invoices, and fulfillments.
        </p>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {stats.map((stat) => {
          const Icon = stat.icon
          return (
            <Card key={stat.title}>
              <CardHeader className="flex flex-row items-center justify-between pb-2">
                <CardTitle className="text-sm font-medium text-muted-foreground">
                  {stat.title}
                </CardTitle>
                <Icon className="h-4 w-4 text-muted-foreground" />
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold">{stat.value}</div>
                <Button variant="ghost" size="sm" className="mt-2 px-0" asChild>
                  <Link href={stat.href}>View Details →</Link>
                </Button>
              </CardContent>
            </Card>
          )
        })}
      </div>

      <div className="grid gap-6 md:grid-cols-3">
        <Card>
          <CardHeader>
            <CardTitle>Orders</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-sm text-muted-foreground">
              Manage sales orders and track fulfillment.
            </p>
            <Button className="mt-4" asChild>
              <Link href={SALES_ROUTES.ORDERS}>View Orders</Link>
            </Button>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Quotations</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-sm text-muted-foreground">
              Create and manage customer quotations.
            </p>
            <Button className="mt-4" variant="outline" asChild>
              <Link href={SALES_ROUTES.QUOTATIONS}>View Quotations</Link>
            </Button>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Invoices</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-sm text-muted-foreground">
              Manage invoices and track payments.
            </p>
            <Button className="mt-4" variant="outline" asChild>
              <Link href={SALES_ROUTES.INVOICES}>View Invoices</Link>
            </Button>
          </CardContent>
        </Card>
      </div>
    </div>
  )
}