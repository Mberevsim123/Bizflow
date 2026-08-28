"use client"

import { useRouter } from "next/navigation"
import { Building2, Users, Warehouse, GitBranch, Settings, Plus, ArrowRight, TrendingUp, Calendar } from "lucide-react"
import { format } from "date-fns"
import { useOrganization } from "@/features/organization/hooks"
import { ORGANIZATION_ROUTES } from "@/features/organization/constants"
import { PermissionGuard } from "@/components/access/permission-guard"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { Skeleton } from "@/components/ui/skeleton"
import { cn } from "@/lib/utils"

interface OrganizationDashboardProps {
  organizationId: string
  className?: string
}

const STATUS_COLORS: Record<string, string> = {
  active: "bg-green-500/10 text-green-700 border-green-200",
  inactive: "bg-gray-500/10 text-gray-700 border-gray-200",
  suspended: "bg-yellow-500/10 text-yellow-700 border-yellow-200",
  trial: "bg-blue-500/10 text-blue-700 border-blue-200",
  cancelled: "bg-red-500/10 text-red-700 border-red-200",
}

export function OrganizationDashboard({ organizationId, className }: OrganizationDashboardProps) {
  const router = useRouter()
  const { data: org, isLoading, error } = useOrganization(organizationId)

  if (isLoading) {
    return (
      <div className={cn("space-y-6", className)}>
        <Skeleton className="h-10 w-48" />
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {Array.from({ length: 4 }).map((_, index) => (
            <Skeleton key={index} className="h-32 w-full" />
          ))}
        </div>
        <div className="grid gap-4 md:grid-cols-2">
          <Skeleton className="h-64 w-full" />
          <Skeleton className="h-64 w-full" />
        </div>
      </div>
    )
  }

  if (error || !org) {
    return (
      <Card className={cn("p-8 text-center", className)}>
        <Building2 className="mx-auto h-12 w-12 text-muted-foreground/50" />
        <p className="mt-4 text-destructive">Failed to load organization</p>
        <p className="text-sm text-muted-foreground">{error?.message || "Organization not found"}</p>
        <Button variant="outline" onClick={() => router.push(ORGANIZATION_ROUTES.LIST)} className="mt-4">
          Back to Organizations
        </Button>
      </Card>
    )
  }

  const memberCount = org.memberships?.length || 0
  const branchCount = org.branches?.length || 0
  const warehouseCount = org.warehouses?.length || 0

  return (
    <div className={cn("space-y-6", className)}>
      {/* Header */}
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <div className="flex items-center gap-3">
            <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-primary/10">
              <Building2 className="h-6 w-6 text-primary" />
            </div>
            <div>
              <h1 className="text-2xl font-bold">{org.name}</h1>
              <div className="flex items-center gap-2 text-sm">
                <span className="text-muted-foreground">{org.slug}</span>
                <Badge className={STATUS_COLORS[org.status] || ""}>{org.status}</Badge>
              </div>
            </div>
          </div>
          {org.description && <p className="mt-2 text-muted-foreground">{org.description}</p>}
        </div>
        <div className="flex gap-2">
          <PermissionGuard permission="organization.tenant.update">
            <Button variant="outline" onClick={() => router.push(ORGANIZATION_ROUTES.EDIT(org.id))}>
              <Settings className="mr-2 h-4 w-4" />
              Settings
            </Button>
          </PermissionGuard>
          <PermissionGuard permission="organization.tenant.create">
            <Button onClick={() => router.push(ORGANIZATION_ROUTES.CREATE)}>
              <Plus className="mr-2 h-4 w-4" />
              New Organization
            </Button>
          </PermissionGuard>
        </div>
      </div>

      {/* Stats Grid */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Members</CardTitle>
            <Users className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{memberCount}</div>
            <p className="text-xs text-muted-foreground">Active organization members</p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Branches</CardTitle>
            <GitBranch className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{branchCount}</div>
            <p className="text-xs text-muted-foreground">Operating locations</p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Warehouses</CardTitle>
            <Warehouse className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{warehouseCount}</div>
            <p className="text-xs text-muted-foreground">Inventory facilities</p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Plan</CardTitle>
            <TrendingUp className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold capitalize">{org.subscription_plan || "Free"}</div>
            <p className="text-xs text-muted-foreground">
              {org.subscription_expires_at
                ? `Expires ${format(new Date(org.subscription_expires_at), "MMM d, yyyy")}`
                : "No expiration"}
            </p>
          </CardContent>
        </Card>
      </div>

      {/* Quick Actions */}
      <div className="grid gap-4 md:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Quick Actions</CardTitle>
            <CardDescription>Common tasks for this organization</CardDescription>
          </CardHeader>
          <CardContent className="space-y-2">
            <PermissionGuard permission="org.member.manage">
              <Button
                variant="outline"
                className="w-full justify-start gap-2"
                onClick={() => router.push(`${ORGANIZATION_ROUTES.DETAIL(org.id)}?tab=members`)}
              >
                <Users className="h-4 w-4" />
                Invite Members
                <ArrowRight className="ml-auto h-4 w-4" />
              </Button>
            </PermissionGuard>

            <PermissionGuard permission="org.branch.create">
              <Button
                variant="outline"
                className="w-full justify-start gap-2"
                onClick={() => router.push(`${ORGANIZATION_ROUTES.DETAIL(org.id)}?tab=branches`)}
              >
                <GitBranch className="h-4 w-4" />
                Add Branch
                <ArrowRight className="ml-auto h-4 w-4" />
              </Button>
            </PermissionGuard>

            <PermissionGuard permission="org.warehouse.create">
              <Button
                variant="outline"
                className="w-full justify-start gap-2"
                onClick={() => router.push(`${ORGANIZATION_ROUTES.DETAIL(org.id)}?tab=warehouses`)}
              >
                <Warehouse className="h-4 w-4" />
                Create Warehouse
                <ArrowRight className="ml-auto h-4 w-4" />
              </Button>
            </PermissionGuard>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-base">Organization Info</CardTitle>
            <CardDescription>Key details about your organization</CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            <div className="flex justify-between text-sm">
              <span className="text-muted-foreground">Created</span>
              <span>{format(new Date(org.created_at), "MMM d, yyyy")}</span>
            </div>
            <div className="flex justify-between text-sm">
              <span className="text-muted-foreground">Last Updated</span>
              <span>{format(new Date(org.updated_at), "MMM d, yyyy")}</span>
            </div>
            <div className="flex justify-between text-sm">
              <span className="text-muted-foreground">Status</span>
              <Badge className={STATUS_COLORS[org.status] || ""}>{org.status}</Badge>
            </div>
            <div className="flex justify-between text-sm">
              <span className="text-muted-foreground">Total Members</span>
              <span>{memberCount}</span>
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  )
}