"use client"

import { useRouter } from "next/navigation"
import { Shield, Users, Key, ArrowRight } from "lucide-react"
import { useRoles, usePermissions } from "@/features/access/hooks"
import { PermissionGuard } from "./permission-guard"
import { ACCESS_PERMISSIONS } from "@/features/access/constants"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Button } from "@/components/ui/button"
import { Skeleton } from "@/components/ui/skeleton"
import { Badge } from "@/components/ui/badge"
import { cn } from "@/lib/utils"

interface AccessDashboardProps {
  className?: string
}

export function AccessDashboard({ className }: AccessDashboardProps) {
  const router = useRouter()

  const { data: rolesData, isLoading: rolesLoading } = useRoles({
    include_system_roles: true,
    active_only: false,
  })

  const { data: permissionsData, isLoading: permissionsLoading } = usePermissions({
    limit: 1,
  })

  const stats = {
    totalRoles: rolesData?.total || 0,
    organizationRoles: rolesData?.items?.filter((r) => r.role_type === "organization").length || 0,
    systemRoles: rolesData?.items?.filter((r) => r.role_type === "system").length || 0,
    totalPermissions: permissionsData?.total || 0,
  }

  const isLoading = rolesLoading || permissionsLoading

  if (isLoading) {
    return (
      <div className={cn("space-y-6", className)}>
        <Skeleton className="h-10 w-48" />
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {Array.from({ length: 4 }).map((_, i) => (
            <Skeleton key={i} className="h-32 w-full" />
          ))}
        </div>
      </div>
    )
  }

  return (
    <div className={cn("space-y-6", className)}>
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">Access Control</h1>
          <p className="text-muted-foreground">Manage roles, permissions, and user access</p>
        </div>
        <PermissionGuard permission={ACCESS_PERMISSIONS.ROLE_CREATE}>
          <Button onClick={() => router.push("/access/roles/create")}>
            <Shield className="h-4 w-4 mr-2" />
            Create Role
          </Button>
        </PermissionGuard>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Total Roles</CardTitle>
            <Shield className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{stats.totalRoles}</div>
            <p className="text-xs text-muted-foreground">
              {stats.organizationRoles} organization, {stats.systemRoles} system
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Permissions</CardTitle>
            <Key className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{stats.totalPermissions}</div>
            <p className="text-xs text-muted-foreground">Available capabilities</p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Assignments</CardTitle>
            <Users className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">-</div>
            <p className="text-xs text-muted-foreground">User role assignments</p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Security</CardTitle>
            <Shield className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">-</div>
            <p className="text-xs text-muted-foreground">Protected resources</p>
          </CardContent>
        </Card>
      </div>

      <div className="grid gap-4 sm:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Roles</CardTitle>
            <CardDescription>Manage organization roles and permissions</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="flex flex-wrap gap-2">
              <Badge variant="outline">{stats.totalRoles} roles</Badge>
              <Badge variant="outline">{stats.organizationRoles} custom</Badge>
            </div>
            <Button
              variant="outline"
              className="mt-4 w-full"
              onClick={() => router.push("/access/roles")}
            >
              View All Roles
              <ArrowRight className="h-4 w-4 ml-2" />
            </Button>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-base">Permissions</CardTitle>
            <CardDescription>View all available permissions</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="flex flex-wrap gap-2">
              <Badge variant="outline">{stats.totalPermissions} permissions</Badge>
              <Badge variant="outline">14 modules</Badge>
            </div>
            <Button
              variant="outline"
              className="mt-4 w-full"
              onClick={() => router.push("/access/permissions")}
            >
              View All Permissions
              <ArrowRight className="h-4 w-4 ml-2" />
            </Button>
          </CardContent>
        </Card>
      </div>
    </div>
  )
}