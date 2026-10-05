"use client"

import Link from "next/link"
import type { Route } from "next"
import { Building2, PackageSearch, Plus, ReceiptText, RotateCcw, ShoppingCart } from "lucide-react"
import { useAuthStore, useOrganizationStore } from "@/stores"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"

const customerActions = [
  {
    title: "Explore marketplace",
    description: "Discover businesses and products on BizFlow.",
    href: "/marketplace",
    icon: Building2,
  },
  {
    title: "Browse products",
    description: "Search customer-visible products from participating businesses.",
    href: "/products",
    icon: PackageSearch,
  },
  {
    title: "Track orders",
    description: "Review purchases, fulfillment status, and payment progress.",
    href: "/orders",
    icon: ReceiptText,
  },
] as const

export function CustomerDashboard() {
  const user = useAuthStore((state) => state.user)
  const organizations = useOrganizationStore((state) => state.organizations)

  return (
    <div className="mx-auto w-full max-w-7xl space-y-6">
      <div className="flex flex-col gap-4 md:flex-row md:items-end md:justify-between">
        <div>
          <p className="text-sm font-medium text-muted-foreground">Personal</p>
          <h1 className="mt-2 text-3xl font-semibold tracking-tight">
            Welcome, {user?.full_name || user?.email || "there"}
          </h1>
          <p className="mt-2 max-w-2xl text-sm text-muted-foreground">
            Discover businesses, browse products, place orders, and manage your customer activity.
          </p>
        </div>
        <Button asChild variant="outline" className="w-full gap-2 md:w-auto">
          <Link href={"/organization/create" as Route}>
            <Plus className="h-4 w-4" />
            Create Business
          </Link>
        </Button>
      </div>

      <div className="grid gap-4 md:grid-cols-3">
        {customerActions.map((action) => {
          const Icon = action.icon
          return (
            <Link
              key={action.href}
              href={action.href as Route}
              className="rounded-md border bg-card p-4 text-card-foreground transition-colors hover:border-primary/40 hover:bg-muted/40"
            >
              <div className="flex items-start gap-3">
                <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-md bg-muted">
                  <Icon className="h-5 w-5 text-muted-foreground" />
                </span>
                <span className="min-w-0">
                  <span className="block font-medium">{action.title}</span>
                  <span className="mt-1 block text-sm text-muted-foreground">{action.description}</span>
                </span>
              </div>
            </Link>
          )
        })}
      </div>

      <div className="grid gap-4 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <CardHeader>
            <CardTitle>Recent Purchases</CardTitle>
            <CardDescription>Your customer orders will appear here.</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="flex min-h-44 flex-col items-center justify-center rounded-md border border-dashed px-4 text-center">
              <ShoppingCart className="h-8 w-8 text-muted-foreground" />
              <p className="mt-3 font-medium">No purchases yet</p>
              <p className="mt-1 max-w-md text-sm text-muted-foreground">
                Discover businesses and products on BizFlow when you are ready to buy.
              </p>
              <Button asChild className="mt-4">
                <Link href={"/marketplace" as Route}>Explore Marketplace</Link>
              </Button>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Business Access</CardTitle>
            <CardDescription>
              {organizations.length
                ? "Switch into a business workspace when you want to operate a business."
                : "Creating a business is optional."}
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            <Button asChild variant="outline" className="w-full justify-start gap-2">
              <Link href={"/organization" as Route}>
                <Building2 className="h-4 w-4" />
                My Businesses
              </Link>
            </Button>
            <Button asChild variant="outline" className="w-full justify-start gap-2">
              <Link href={"/returns" as Route}>
                <RotateCcw className="h-4 w-4" />
                Returns
              </Link>
            </Button>
          </CardContent>
        </Card>
      </div>
    </div>
  )
}
