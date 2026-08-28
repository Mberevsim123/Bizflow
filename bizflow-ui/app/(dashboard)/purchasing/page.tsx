"use client"

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { FileText, ShoppingCart, Package, ArrowLeftRight, Truck } from "lucide-react"
import Link from "next/link"
import { Button } from "@/components/ui/button"
import { PURCHASING_ROUTES } from "@/features/purchasing/constants"

export default function PurchasingPage() {
  const stats = [
    {
      title: "Requisitions",
      value: "0",
      icon: FileText,
      href: PURCHASING_ROUTES.REQUISITIONS,
    },
    {
      title: "Purchase Orders",
      value: "0",
      icon: ShoppingCart,
      href: PURCHASING_ROUTES.ORDERS,
    },
    {
      title: "Receipts",
      value: "0",
      icon: Package,
      href: PURCHASING_ROUTES.RECEIPTS,
    },
    {
      title: "Returns",
      value: "0",
      icon: ArrowLeftRight,
      href: PURCHASING_ROUTES.RETURNS,
    },
  ]

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Purchasing</h1>
        <p className="text-muted-foreground">
          Manage requisitions, purchase orders, receipts, and returns.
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
            <CardTitle>Requisitions</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-sm text-muted-foreground">
              Create and manage internal purchase requests.
            </p>
            <Button className="mt-4" asChild>
              <Link href={PURCHASING_ROUTES.REQUISITIONS}>View Requisitions</Link>
            </Button>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Purchase Orders</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-sm text-muted-foreground">
              Create and manage supplier orders.
            </p>
            <Button className="mt-4" variant="outline" asChild>
              <Link href={PURCHASING_ROUTES.ORDERS}>View Orders</Link>
            </Button>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Goods Receipt</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-sm text-muted-foreground">
              Receive items and manage inventory.
            </p>
            <Button className="mt-4" variant="outline" asChild>
              <Link href={PURCHASING_ROUTES.RECEIPTS}>View Receipts</Link>
            </Button>
          </CardContent>
        </Card>
      </div>
    </div>
  )
}