"use client"

import { useParams, useRouter } from "next/navigation"
import { ArrowLeft, Building2, Users, Warehouse, GitBranch, Settings, Plus } from "lucide-react"
import { useOrganization } from "@/features/organization/hooks"
import { ORGANIZATION_ROUTES } from "@/features/organization/constants"
import { PermissionGuard } from "@/components/access/permission-guard"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { Skeleton } from "@/components/ui/skeleton"
import { cn } from "@/lib/utils"

export default function OrganizationDetailPage() {
  const params = useParams()
  const router = useRouter()
  const organizationId = params?.id as string

  const { data: rawData, isLoading, error } = useOrganization(organizationId)

  // Safely extract organization entity from envelope ({ data: { ... } } vs { ... })
  const org = (rawData as any)?.data || rawData

  if (isLoading) {
    return (
      <div className="container mx-auto py-6 space-y-6">
        <Skeleton className="h-10 w-32" />
        <Skeleton className="h-48 w-full" />
        <Skeleton className="h-64 w-full" />
      </div>
    )
  }

  if (error || !org || !org.id) {
    return (
      <div className="container mx-auto py-6 text-center">
        <p className="text-destructive">Failed to load organization</p>
        <p className="text-sm text-muted-foreground mt-1">
          {(error as Error)?.message || "Organization not found"}
        </p>
        <Button
          variant="outline"
          onClick={() => router.push(ORGANIZATION_ROUTES.LIST)}
          className="mt-4"
        >
          Back to Organizations
        </Button>
      </div>
    )
  }

  const memberCount = org.memberships?.length ?? org.members_count ?? 0
  const branchCount = org.branches?.length ?? org.branches_count ?? 0
  const warehouseCount = org.warehouses?.length ?? org.warehouses_count ?? 0

  return (
    <div className="container mx-auto py-6 space-y-6">
      {/* Header */}
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex items-center gap-4">
          <Button
            variant="outline"
            size="icon"
            onClick={() => router.push(ORGANIZATION_ROUTES.LIST)}
          >
            <ArrowLeft className="h-4 w-4" />
          </Button>
          <div>
            <h1 className="text-2xl font-bold">{org.name}</h1>
            <div className="flex items-center gap-2 text-sm">
              <span className="text-muted-foreground">{org.slug}</span>
              {org.status && (
                <Badge variant={org.status === "active" ? "default" : "secondary"}>
                  {org.status}
                </Badge>
              )}
            </div>
          </div>
        </div>
        <div className="flex gap-2">
          <PermissionGuard permission="organization.tenant.update">
            <Button
              variant="outline"
              onClick={() => router.push(ORGANIZATION_ROUTES.EDIT(org.id))}
            >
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
            <p className="text-xs text-muted-foreground">Active members</p>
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
            <Building2 className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold capitalize">
              {org.subscription_plan || "Free"}
            </div>
            <p className="text-xs text-muted-foreground">Current subscription</p>
          </CardContent>
        </Card>
      </div>

      {/* Description */}
      {org.description && (
        <Card>
          <CardHeader>
            <CardTitle>About</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-muted-foreground">{org.description}</p>
          </CardContent>
        </Card>
      )}

      {/* Quick Links */}
      <div className="grid gap-4 sm:grid-cols-3">
        <Card
          className="cursor-pointer transition-colors hover:bg-accent/50"
          onClick={() => router.push(ORGANIZATION_ROUTES.MEMBERS(org.id))}
        >
          <CardHeader>
            <CardTitle className="text-base flex items-center gap-2">
              <Users className="h-4 w-4" />
              Members
            </CardTitle>
            <CardDescription>Manage organization members</CardDescription>
          </CardHeader>
        </Card>

        <Card
          className="cursor-pointer transition-colors hover:bg-accent/50"
          onClick={() => router.push(ORGANIZATION_ROUTES.BRANCHES(org.id))}
        >
          <CardHeader>
            <CardTitle className="text-base flex items-center gap-2">
              <GitBranch className="h-4 w-4" />
              Branches
            </CardTitle>
            <CardDescription>Manage organization branches</CardDescription>
          </CardHeader>
        </Card>

        <Card
          className="cursor-pointer transition-colors hover:bg-accent/50"
          onClick={() => router.push(ORGANIZATION_ROUTES.WAREHOUSES(org.id))}
        >
          <CardHeader>
            <CardTitle className="text-base flex items-center gap-2">
              <Warehouse className="h-4 w-4" />
              Warehouses
            </CardTitle>
            <CardDescription>Manage organization warehouses</CardDescription>
          </CardHeader>
        </Card>
      </div>
    </div>
  )
}