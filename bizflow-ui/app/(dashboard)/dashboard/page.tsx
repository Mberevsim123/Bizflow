"use client"

import { cn } from "@/lib/utils"
import { useAuthStore, useOrganizationStore } from "@/stores"
import { CustomerDashboard } from "@/components/customer/customer-dashboard"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Button } from "@/components/ui/button"
import Link from "next/link"
import { 
  TrendingUp, 
  TrendingDown, 
  Package, 
  Users, 
  ShoppingCart, 
  DollarSign,
  ArrowRight
} from "lucide-react"

export default function DashboardPage() {
  const { user } = useAuthStore()
  const { contextMode, currentOrganization } = useOrganizationStore()

  if (contextMode === "personal" || !currentOrganization) {
    return <CustomerDashboard />
  }

  const stats = [
    {
      title: "Total Revenue",
      value: "$124,500",
      change: "+12.5%",
      trend: "up",
      icon: DollarSign,
    },
    {
      title: "Total Orders",
      value: "1,247",
      change: "+8.3%",
      trend: "up",
      icon: ShoppingCart,
    },
    {
      title: "Active Customers",
      value: "342",
      change: "+5.2%",
      trend: "up",
      icon: Users,
    },
    {
      title: "Inventory Items",
      value: "1,892",
      change: "-2.1%",
      trend: "down",
      icon: Package,
    },
  ]

  const recentOrders = [
    { id: "SO-1234", customer: "John Doe", amount: "$500.00", status: "Delivered", date: "2024-01-15" },
    { id: "SO-1233", customer: "Jane Smith", amount: "$350.00", status: "Shipped", date: "2024-01-14" },
    { id: "SO-1232", customer: "Bob Johnson", amount: "$200.00", status: "Processing", date: "2024-01-14" },
    { id: "SO-1231", customer: "Alice Lee", amount: "$1,200.00", status: "Pending", date: "2024-01-13" },
  ]

  const statusColors: Record<string, string> = {
    Delivered: "bg-green-100 text-green-700",
    Shipped: "bg-blue-100 text-blue-700",
    Processing: "bg-yellow-100 text-yellow-700",
    Pending: "bg-orange-100 text-orange-700",
  }

  return (
    <div className="space-y-6">
      {/* Welcome Section */}
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Dashboard</h1>
        <p className="text-muted-foreground">
          Welcome back, {user?.full_name || user?.email || "User"}! Here is your business overview.
        </p>
      </div>

      {/* Stats Grid */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {stats.map((stat) => {
          const Icon = stat.icon
          const TrendIcon = stat.trend === "up" ? TrendingUp : TrendingDown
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
                <p className="flex items-center gap-1 text-xs">
                  <TrendIcon className={cn(
                    "h-3 w-3",
                    stat.trend === "up" ? "text-green-600" : "text-red-600"
                  )} />
                  <span className={stat.trend === "up" ? "text-green-600" : "text-red-600"}>
                    {stat.change}
                  </span>
                  <span className="text-muted-foreground">from last month</span>
                </p>
              </CardContent>
            </Card>
          )
        })}
      </div>

      {/* Recent Orders */}
      <div className="grid gap-4 md:grid-cols-2">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <CardTitle>Recent Orders</CardTitle>
            <Link href="/sales/orders">
              <Button variant="ghost" size="sm" className="gap-1">
                View all
                <ArrowRight className="h-3 w-3" />
              </Button>
            </Link>
          </CardHeader>
          <CardContent>
            <div className="space-y-4">
              {recentOrders.map((order) => (
                <div
                  key={order.id}
                  className="flex items-center justify-between border-b pb-3 last:border-0 last:pb-0"
                >
                  <div>
                    <p className="font-medium">{order.id}</p>
                    <p className="text-sm text-muted-foreground">{order.customer}</p>
                  </div>
                  <div className="text-right">
                    <p className="font-medium">{order.amount}</p>
                    <span className={cn(
                      "inline-block rounded-full px-2 py-0.5 text-xs font-medium",
                      statusColors[order.status] || "bg-gray-100 text-gray-700"
                    )}>
                      {order.status}
                    </span>
                  </div>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>

        {/* Low Stock Alerts */}
        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <CardTitle>Low Stock Alerts</CardTitle>
            <Link href="/inventory">
              <Button variant="ghost" size="sm" className="gap-1">
                View all
                <ArrowRight className="h-3 w-3" />
              </Button>
            </Link>
          </CardHeader>
          <CardContent>
            <div className="flex h-48 items-center justify-center text-muted-foreground">
              <p>No low stock alerts</p>
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  )
}
