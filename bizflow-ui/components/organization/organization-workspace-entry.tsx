"use client"

import { useRouter } from "next/navigation"
import {
  ArrowRight,
  Building2,
  GitBranch,
  Pencil,
  ShieldCheck,
  UserPlus,
  Warehouse,
} from "lucide-react"
import { PermissionGuard } from "@/components/access/permission-guard"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { ORGANIZATION_ROUTES } from "@/features/organization/constants"
import { useOrganizationStore } from "@/stores"

export function OrganizationWorkspaceEntry() {
  const router = useRouter()
  const currentOrganization = useOrganizationStore((state) => state.currentOrganization)

  if (!currentOrganization?.id) {
    return null
  }

  const organizationId = currentOrganization.id
  const shortcuts = [
    {
      title: "Members",
      description: "Invite users, review status, and manage roles.",
      icon: UserPlus,
      href: ORGANIZATION_ROUTES.MEMBERS(organizationId),
      permission: "org.member.manage",
    },
    {
      title: "Roles",
      description: "Review permissions and organization role design.",
      icon: ShieldCheck,
      href: ORGANIZATION_ROUTES.ROLES(organizationId),
      permission: "access.role.read",
    },
    {
      title: "Branches",
      description: "Maintain operating locations and headquarters.",
      icon: GitBranch,
      href: ORGANIZATION_ROUTES.BRANCHES(organizationId),
      permission: "org.branch.read",
    },
    {
      title: "Warehouses",
      description: "Manage fulfillment and storage locations.",
      icon: Warehouse,
      href: ORGANIZATION_ROUTES.WAREHOUSES(organizationId),
      permission: "org.warehouse.read",
    },
  ]

  return (
    <Card className="overflow-hidden border-primary/20 bg-primary/[0.02]">
      <CardHeader className="border-b bg-background/80">
        <div className="flex flex-col gap-4 lg:flex-row lg:items-start lg:justify-between">
          <div className="flex items-start gap-3">
            <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-md bg-primary/10">
              <Building2 className="h-5 w-5 text-primary" />
            </div>
            <div className="min-w-0">
              <div className="flex flex-wrap items-center gap-2">
                <CardTitle className="text-xl">{currentOrganization.name}</CardTitle>
                <Badge variant="outline">Active tenant</Badge>
                <Badge variant={currentOrganization.status === "active" ? "default" : "secondary"}>
                  {currentOrganization.status}
                </Badge>
              </div>
              <p className="mt-1 max-w-3xl text-sm text-muted-foreground">
                Workspace operations are scoped to this active organization only.
              </p>
            </div>
          </div>
          <div className="flex flex-wrap gap-2">
            <Button
              variant="outline"
              onClick={() => router.push(ORGANIZATION_ROUTES.DETAIL(organizationId))}
              className="gap-2"
            >
              Open workspace
              <ArrowRight className="h-4 w-4" />
            </Button>
            <PermissionGuard permission="org.organization.update">
              <Button
                onClick={() => router.push(ORGANIZATION_ROUTES.EDIT(organizationId))}
                className="gap-2"
              >
                <Pencil className="h-4 w-4" />
                Settings
              </Button>
            </PermissionGuard>
          </div>
        </div>
      </CardHeader>
      <CardContent className="grid gap-3 p-4 sm:grid-cols-2 xl:grid-cols-4">
        {shortcuts.map((item) => {
          const Icon = item.icon
          const shortcut = (
            <button
              key={item.title}
              type="button"
              onClick={() => router.push(item.href)}
              className="flex min-h-32 w-full flex-col items-start justify-between rounded-md border bg-background p-4 text-left transition-colors hover:border-primary/40 hover:bg-accent/40"
            >
              <span className="flex h-9 w-9 items-center justify-center rounded-md bg-muted">
                <Icon className="h-4 w-4 text-muted-foreground" />
              </span>
              <span>
                <span className="block font-medium">{item.title}</span>
                <span className="mt-1 block text-sm text-muted-foreground">{item.description}</span>
              </span>
            </button>
          )

          return (
            <PermissionGuard key={item.title} permission={item.permission} fallback={null}>
              {shortcut}
            </PermissionGuard>
          )
        })}
      </CardContent>
    </Card>
  )
}
