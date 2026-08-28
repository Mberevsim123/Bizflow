"use client"

import { useState } from "react"
import Link from "next/link"
import type { Route } from "next"
import { Check, ChevronDown, Building2, Plus, Building, Settings } from "lucide-react"
import { cn } from "@/lib/utils"
import { Button } from "@/components/ui/button"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
  DropdownMenuGroup,
} from "@/components/ui/dropdown-menu"
import { useOrganizationStore } from "@/stores"
import { Skeleton } from "@/components/ui/skeleton"
import { PermissionGuard } from "@/components/access/permission-guard"

interface OrganizationSelectorProps {
  className?: string
  showCreate?: boolean
}

export function OrganizationSelector({
  className,
  showCreate = true,
}: OrganizationSelectorProps) {
  const { organizations, currentOrganization, isLoading, setCurrentOrganization } =
    useOrganizationStore()
  const [open, setOpen] = useState(false)

  if (isLoading) {
    return <Skeleton className={cn("h-9.5 w-44 rounded-lg", className)} />
  }

  if (!currentOrganization && organizations.length === 0) {
    return (
      <PermissionGuard permission="organization.tenant.create">
        <Button
          asChild
          variant="outline"
          size="sm"
          className={cn(
            "gap-2 h-9 px-3 rounded-lg border-primary/30 text-primary font-medium text-[14px] hover:bg-primary/10 shadow-2xs",
            className
          )}
        >
          <Link href={"/organization/create" as Route}>
            <Plus className="h-4 w-4" />
            <span className="hidden sm:inline">Create Organization</span>
          </Link>
        </Button>
      </PermissionGuard>
    )
  }

  const displayName = currentOrganization?.name || "Select Organization"

  return (
    <DropdownMenu open={open} onOpenChange={setOpen}>
      <DropdownMenuTrigger asChild>
        <Button
          variant="outline"
          size="sm"
          className={cn(
            "gap-2.5 h-9.5 px-3 max-w-[210px] md:max-w-[240px] rounded-lg border-border/70 bg-card hover:bg-accent/60 transition-all duration-200 shadow-2xs",
            open && "ring-2 ring-primary/20 border-primary/50",
            className
          )}
          aria-label="Switch Active Organization Workspace"
        >
          <div className="flex h-5 w-5 items-center justify-center rounded bg-primary/10 text-primary shrink-0">
            <Building2 className="h-3.5 w-3.5" />
          </div>
          <span className="truncate text-[14px] font-medium text-foreground">
            {displayName}
          </span>
          <ChevronDown
            className={cn(
              "h-4 w-4 shrink-0 text-muted-foreground transition-transform duration-200 ml-auto",
              open && "rotate-180"
            )}
          />
        </Button>
      </DropdownMenuTrigger>

      <DropdownMenuContent align="end" className="w-72 max-h-[420px] overflow-y-auto p-2 shadow-lg rounded-xl border-border/80">
        <DropdownMenuLabel className="px-2.5 py-1.5">
          <div className="flex items-center gap-2 text-[12px] font-medium text-muted-foreground">
            <Building className="h-4 w-4 text-primary" />
            <span>Switch Organization</span>
          </div>
        </DropdownMenuLabel>
        
        <DropdownMenuSeparator className="my-1 bg-border/60" />

        <DropdownMenuGroup className="space-y-0.5">
          {organizations.map((org) => {
            const isActive = currentOrganization?.id === org.id
            return (
              <DropdownMenuItem
                key={org.id}
                onClick={() => setCurrentOrganization(org)}
                className={cn(
                  "flex items-center justify-between gap-3 py-2 px-2.5 cursor-pointer rounded-lg transition-colors",
                  isActive
                    ? "bg-primary/10 text-primary font-medium"
                    : "hover:bg-accent focus:bg-accent text-foreground"
                )}
              >
                <div className="flex items-center gap-2.5 min-w-0 flex-1">
                  <div
                    className={cn(
                      "flex h-6.5 w-6.5 items-center justify-center rounded shrink-0 text-[11px] font-medium",
                      isActive
                        ? "bg-primary text-primary-foreground shadow-2xs"
                        : "bg-muted text-muted-foreground"
                    )}
                  >
                    {org.name.substring(0, 2).toUpperCase()}
                  </div>
                  <div className="flex flex-col min-w-0 flex-1">
                    <span className="truncate text-[14px] font-medium">
                      {org.name}
                    </span>
                    {org.slug && (
                      <span className="text-[12px] font-normal text-muted-foreground truncate">
                        {org.slug}
                      </span>
                    )}
                  </div>
                </div>

                {isActive && (
                  <Check className="h-4 w-4 text-primary shrink-0" />
                )}
              </DropdownMenuItem>
            )
          })}
        </DropdownMenuGroup>

        {organizations.length === 0 && (
          <div className="py-6 text-center px-4">
            <Building2 className="h-8 w-8 mx-auto text-muted-foreground/40 mb-2" />
            <p className="text-[14px] font-semibold text-foreground">No organizations found</p>
            <p className="text-[12px] font-normal text-muted-foreground mt-0.5">
              Create your first organization to get started
            </p>
          </div>
        )}

        {showCreate && (
          <PermissionGuard permission="organization.tenant.create">
            <DropdownMenuSeparator className="my-1.5 bg-border/60" />
            <DropdownMenuItem asChild>
              <Link
                href={"/organization/create" as Route}
                className="flex items-center gap-2 py-2 px-2.5 text-[14px] font-medium rounded-lg text-primary hover:bg-primary/10 focus:bg-primary/10 cursor-pointer"
              >
                <Plus className="h-4 w-4" />
                <span>Create New Organization</span>
              </Link>
            </DropdownMenuItem>
          </PermissionGuard>
        )}

        {currentOrganization && (
          <>
            <DropdownMenuSeparator className="my-1 bg-border/60" />
            <DropdownMenuItem asChild>
              <Link
                href={`/organization/${currentOrganization.id}` as Route}
                className="flex items-center gap-2 py-2 px-2.5 text-[14px] font-medium rounded-lg text-foreground hover:bg-accent focus:bg-accent cursor-pointer"
              >
                <Settings className="h-4 w-4 text-muted-foreground" />
                <span>Organization Settings</span>
              </Link>
            </DropdownMenuItem>
          </>
        )}
      </DropdownMenuContent>
    </DropdownMenu>
  )
}