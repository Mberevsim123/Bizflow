"use client"

import { useState } from "react"
import Link from "next/link"
import { usePathname, useRouter } from "next/navigation"
import type { Route } from "next"
import { Check, ChevronDown, Building2, Plus, Building, Settings, UserCircle } from "lucide-react"
import { useQueryClient } from "@tanstack/react-query"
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
import { useOrganizationStore, usePermissionStore } from "@/stores"
import { Skeleton } from "@/components/ui/skeleton"
import { orgKeys } from "@/features/organization/constants"
import { useAuthStore } from "@/stores/auth.store"
import * as organizationApi from "@/features/organization/api"

interface OrganizationSelectorProps {
  className?: string
  showCreate?: boolean
}

export function OrganizationSelector({
  className,
  showCreate = true,
}: OrganizationSelectorProps) {
  const { organizations, currentOrganization, contextMode, isLoading, setCurrentOrganization, enterPersonalContext } =
    useOrganizationStore()
  const [open, setOpen] = useState(false)
  const [switchingOrgId, setSwitchingOrgId] = useState<string | null>(null)
  const queryClient = useQueryClient()
  const router = useRouter()
  const pathname = usePathname()
  const clearPermissions = useAuthStore((state) => state.setPermissions)
  const clearStoredPermissions = usePermissionStore((state) => state.clearUserPermissions)

  if (isLoading) {
    return <Skeleton className={cn("h-9 w-44 rounded-md", className)} />
  }

  const isPersonalContext = contextMode === "personal" || !currentOrganization
  const displayName = isPersonalContext ? "Personal" : currentOrganization?.name || "Select Business"

  const switchOrganization = async (organization: NonNullable<typeof currentOrganization>) => {
    if (organization.id === currentOrganization?.id) return

    const previousOrganization = currentOrganization
    setSwitchingOrgId(organization.id)

    try {
      await queryClient.cancelQueries()
      setCurrentOrganization(organization)
      clearPermissions([])
      clearStoredPermissions()

      const confirmedOrganization = await queryClient.fetchQuery({
        queryKey: orgKeys.detail(organization.id),
        queryFn: () => organizationApi.getOrganization(organization.id),
      })

      setCurrentOrganization(confirmedOrganization)
      queryClient.removeQueries({ queryKey: orgKeys.all })
      queryClient.invalidateQueries()
      setOpen(false)

      if (pathname !== "/organization") {
        router.push("/dashboard" as Route)
      } else {
        router.refresh()
      }
    } catch {
      setCurrentOrganization(previousOrganization)
    } finally {
      setSwitchingOrgId(null)
    }
  }

  const switchToPersonal = async () => {
    if (isPersonalContext) return

    await queryClient.cancelQueries()
    enterPersonalContext()
    clearPermissions([])
    clearStoredPermissions()
    queryClient.invalidateQueries()
    setOpen(false)

    if (pathname !== "/dashboard") {
      router.push("/dashboard" as Route)
    } else {
      router.refresh()
    }
  }

  return (
    <DropdownMenu open={open} onOpenChange={setOpen}>
      <DropdownMenuTrigger asChild>
        <Button
          variant="outline"
          size="sm"
          className={cn(
            "h-9 max-w-[210px] gap-2.5 rounded-md border-border bg-background px-3 transition-colors hover:bg-accent md:max-w-[240px]",
            open && "border-primary/50 ring-2 ring-primary/15",
            className
          )}
          aria-label="Switch active organization workspace"
          disabled={!!switchingOrgId}
        >
          <div className="flex h-5 w-5 items-center justify-center rounded bg-primary/10 text-primary shrink-0">
            {isPersonalContext ? <UserCircle className="h-3.5 w-3.5" /> : <Building2 className="h-3.5 w-3.5" />}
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

      <DropdownMenuContent align="end" className="max-h-[420px] w-72 overflow-y-auto rounded-md border-border p-2 shadow-md">
        <DropdownMenuLabel className="px-2.5 py-1.5">
          <div className="flex items-center gap-2 text-[12px] font-medium text-muted-foreground">
            <Building className="h-4 w-4 text-primary" />
            <span>Switch Context</span>
          </div>
        </DropdownMenuLabel>
        
        <DropdownMenuSeparator className="my-1 bg-border/60" />

        <DropdownMenuGroup className="space-y-0.5">
          <DropdownMenuItem
            onClick={switchToPersonal}
            disabled={!!switchingOrgId}
            className={cn(
              "flex cursor-pointer items-center justify-between gap-3 rounded-sm px-2.5 py-2 transition-colors",
              isPersonalContext
                ? "bg-primary/10 text-primary font-medium"
                : "hover:bg-accent focus:bg-accent text-foreground"
            )}
          >
            <div className="flex items-center gap-2.5 min-w-0 flex-1">
              <div
                className={cn(
                  "flex h-6.5 w-6.5 items-center justify-center rounded shrink-0",
                  isPersonalContext
                    ? "bg-primary text-primary-foreground"
                    : "bg-muted text-muted-foreground"
                )}
              >
                <UserCircle className="h-4 w-4" />
              </div>
              <div className="flex flex-col min-w-0 flex-1">
                <span className="truncate text-[14px] font-medium">Personal</span>
                <span className="text-[12px] font-normal text-muted-foreground truncate">
                  Customer mode
                </span>
              </div>
            </div>

            {isPersonalContext && (
              <Check className="h-4 w-4 text-primary shrink-0" />
            )}
          </DropdownMenuItem>

          {organizations.length > 0 && <DropdownMenuSeparator className="my-1 bg-border/60" />}

          {organizations.map((org) => {
            const isActive = !isPersonalContext && currentOrganization?.id === org.id
            return (
              <DropdownMenuItem
                key={org.id}
                onClick={() => switchOrganization(org)}
                disabled={!!switchingOrgId}
                className={cn(
                  "flex cursor-pointer items-center justify-between gap-3 rounded-sm px-2.5 py-2 transition-colors",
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
                        ? "bg-primary text-primary-foreground"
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
            <p className="text-[14px] font-semibold text-foreground">No businesses found</p>
            <p className="text-[12px] font-normal text-muted-foreground mt-0.5">
              You can keep using BizFlow in Personal mode.
            </p>
          </div>
        )}

        {showCreate && (
          <>
            <DropdownMenuSeparator className="my-1.5 bg-border/60" />
            <DropdownMenuItem asChild>
              <Link
                href={"/organization/create" as Route}
                className="flex cursor-pointer items-center gap-2 rounded-sm px-2.5 py-2 text-[14px] font-medium text-primary hover:bg-primary/10 focus:bg-primary/10"
              >
                <Plus className="h-4 w-4" />
                <span>Create Business</span>
              </Link>
            </DropdownMenuItem>
          </>
        )}

        {currentOrganization && (
          <>
            <DropdownMenuSeparator className="my-1 bg-border/60" />
            <DropdownMenuItem asChild>
              <Link
                href={`/organization/${currentOrganization.id}` as Route}
                className="flex cursor-pointer items-center gap-2 rounded-sm px-2.5 py-2 text-[14px] font-medium text-foreground hover:bg-accent focus:bg-accent"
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
