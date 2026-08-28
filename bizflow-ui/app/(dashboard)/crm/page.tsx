"use client"

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Users, Building2, UserPlus, TrendingUp, Package, DollarSign } from "lucide-react"
import Link from "next/link"
import { Button } from "@/components/ui/button"
import { CRM_ROUTES } from "@/features/crm/constants"

export default function CRMPage() {
  const stats = [
    {
      title: "Total Customers",
      value: "0",
      icon: Users,
      href: CRM_ROUTES.CUSTOMERS,
    },
    {
      title: "Suppliers",
      value: "0",
      icon: Building2,
      href: CRM_ROUTES.SUPPLIERS,
    },
    {
      title: "Leads",
      value: "0",
      icon: UserPlus,
      href: CRM_ROUTES.LEADS,
    },
    {
      title: "Opportunities",
      value: "0",
      icon: TrendingUp,
      href: CRM_ROUTES.OPPORTUNITIES,
    },
  ]

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">CRM</h1>
        <p className="text-muted-foreground">
          Manage your customers, suppliers, leads, and opportunities.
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
            <CardTitle>Customers</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-sm text-muted-foreground">
              Manage your customer relationships.
            </p>
            <Button className="mt-4" asChild>
              <Link href={CRM_ROUTES.CUSTOMERS}>View Customers</Link>
            </Button>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Leads</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-sm text-muted-foreground">
              Track and convert leads into customers.
            </p>
            <Button className="mt-4" variant="outline" asChild>
              <Link href={CRM_ROUTES.LEADS}>View Leads</Link>
            </Button>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Opportunities</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-sm text-muted-foreground">
              Manage your sales pipeline.
            </p>
            <Button className="mt-4" variant="outline" asChild>
              <Link href={CRM_ROUTES.OPPORTUNITIES}>View Opportunities</Link>
            </Button>
          </CardContent>
        </Card>
      </div>
    </div>
  )
}