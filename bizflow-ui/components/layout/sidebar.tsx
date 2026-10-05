"use client"

import Link from "next/link"
import { usePathname } from "next/navigation"
import type { Route } from "next"
import { useEffect } from "react"
import { cn } from "@/lib/utils"
import { useAppStore, useOrganizationStore } from "@/stores"
import {
  LayoutDashboard,
  ShoppingCart,
  Users,
  Package,
  Warehouse,
  Wallet,
  Bot,
  Settings,
  Building2,
  BarChart3,
  Shield,
  Activity,
  Plug,
  CreditCard,
  Truck,
  Store,
  PackageSearch,
  ReceiptText,
  RotateCcw,
  Bell,
  UserCircle,
  ChevronLeft,
  ChevronRight,
  X,
} from "lucide-react"
import { Button } from "@/components/ui/button"
import { Separator } from "@/components/ui/separator"
import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from "@/components/ui/tooltip"
import { usePermissions } from "@/hooks/use-permissions"

interface NavItemData {
  name: string
  href: Route<string>
  icon: React.ComponentType<{ className?: string }>
  badge?: string
  permissions?: string[]
}

const route = (path: string) => path as Route<string>

const primaryNav: NavItemData[] = [
  { name: "Dashboard", href: "/dashboard", icon: LayoutDashboard },
]

const customerNav: NavItemData[] = [
  { name: "Marketplace", href: route("/marketplace"), icon: Store },
  { name: "Businesses", href: route("/businesses"), icon: Building2 },
  { name: "Products", href: route("/products"), icon: PackageSearch },
  { name: "Cart", href: route("/cart"), icon: ShoppingCart },
  { name: "Orders", href: route("/orders"), icon: ReceiptText },
  { name: "Returns", href: route("/returns"), icon: RotateCcw },
  { name: "Notifications", href: route("/notifications"), icon: Bell },
  { name: "Profile", href: route("/profile"), icon: UserCircle },
]

const orgNav: NavItemData[] = [
  { name: "Organization", href: "/organization", icon: Building2, permissions: ["org.organization.read", "organization.tenant.read"] },
]

const coreWorkspaces: NavItemData[] = [
  { name: "Sales", href: "/sales", icon: ShoppingCart, permissions: ["sales.summary.read", "sales.order.read"] },
  { name: "Customers", href: "/crm", icon: Users, permissions: ["crm.customer.read", "crm.lead.read", "crm.pipeline.read"] },
  { name: "Catalog", href: "/catalog", icon: Package, permissions: ["catalog.product.read", "catalog.category.read"] },
  { name: "Inventory", href: "/inventory", icon: Warehouse, permissions: ["inventory.stock.read", "inventory.movement.read"] },
  { name: "Finance", href: "/finance", icon: Wallet, permissions: ["finance.account.read", "finance.report.read"] },
  { name: "Analytics", href: "/analytics", icon: BarChart3, permissions: ["analytics.data.read", "analytics.dashboard.read"] },
  { name: "Bflow Assistant", href: "/ai", icon: Bot, permissions: ["ai.assistant.use", "ai.conversation.read"] },
]

const operationsNav: NavItemData[] = [
  { name: "Purchasing", href: "/purchasing", icon: Truck, permissions: ["purchasing.summary.read", "purchasing.order.read"] },
  { name: "Billing", href: "/billing", icon: CreditCard, permissions: ["billing.summary.read", "billing.invoice.read"] },
  { name: "Payments", href: route("/payments"), icon: Wallet, permissions: ["payments.transaction.read", "payments.config.read"] },
  { name: "Access", href: "/access", icon: Shield, permissions: ["access.role.read", "access.permission.read"] },
  { name: "Audit", href: "/audit", icon: Activity, permissions: ["audit.log.read"] },
  { name: "Integrations", href: "/integrations", icon: Plug, permissions: ["integrations.integration.read", "integrations.webhook.read"] },
]

const bottomNav: NavItemData[] = [
  { name: "Settings", href: "/settings", icon: Settings, permissions: ["org.organization.update", "organization.tenant.update"] },
]

interface SidebarProps {
  className?: string
}

export function Sidebar({ className }: SidebarProps) {
  const pathname = usePathname()
  const { sidebarOpen, toggleSidebar } = useAppStore()
  const { contextMode, currentOrganization } = useOrganizationStore()
  const { canAny } = usePermissions()
  const isBusinessContext = contextMode === "business" && !!currentOrganization

  const hasNavAccess = (item: NavItemData) => {
    if (!item.permissions?.length) return true
    return canAny(item.permissions)
  }

  const visibleOrgNav = orgNav.filter(hasNavAccess)
  const visibleCoreWorkspaces = coreWorkspaces.filter(hasNavAccess)
  const visibleOperationsNav = operationsNav.filter(hasNavAccess)
  const visibleBottomNav = isBusinessContext ? bottomNav.filter(hasNavAccess) : []

  const isActive = (href: string) => {
    if (href === "/dashboard") return pathname === href
    return pathname.startsWith(href)
  }

  // Auto-close mobile drawer on navigation
  useEffect(() => {
    if (typeof window !== "undefined" && window.innerWidth < 768 && sidebarOpen) {
      toggleSidebar()
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [pathname])

  // Lock body scroll when mobile drawer is open
  useEffect(() => {
    const updateOverflow = () => {
      if (typeof window !== "undefined" && window.innerWidth < 768 && sidebarOpen) {
        document.body.style.overflow = "hidden"
      } else {
        document.body.style.overflow = ""
      }
    }
    updateOverflow()
    window.addEventListener("resize", updateOverflow)
    return () => {
      window.removeEventListener("resize", updateOverflow)
      document.body.style.overflow = ""
    }
  }, [sidebarOpen])

  return (
    <>
      {/* Mobile Backdrop */}
      <div
        className={cn(
          "fixed inset-0 z-[45] bg-black/50 backdrop-blur-sm transition-opacity duration-300 md:hidden",
          sidebarOpen ? "opacity-100 pointer-events-auto" : "opacity-0 pointer-events-none"
        )}
        onClick={toggleSidebar}
        aria-hidden="true"
      />

      <aside
        className={cn(
          "fixed inset-y-0 left-0 z-50 flex flex-col border-r bg-[hsl(var(--bf-sidebar))] transition-all duration-200 ease-in-out",
          // Mobile: drawer slides in from left
          "max-md:w-[280px] max-md:-translate-x-full max-md:shadow-2xl",
          sidebarOpen && "max-md:translate-x-0",
          // Desktop: always visible, toggle width
          "md:translate-x-0",
          sidebarOpen ? "md:w-64" : "md:w-[4.75rem]",
          className
        )}
      >
        {/* Brand Header */}
        <div className="flex h-14 shrink-0 items-center justify-between border-b px-3">
          <Link
            href="/dashboard"
            className="flex items-center gap-3 overflow-hidden no-underline hover:no-underline"
          >
            <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-md border bg-background text-primary">
              <Building2 className="h-4.5 w-4.5" />
            </div>
            <div
              className={cn(
                "flex flex-col transition-opacity duration-300",
                sidebarOpen ? "md:opacity-100" : "md:opacity-0 md:w-0 md:hidden",
                "opacity-100"
              )}
            >
              <span className="text-sm font-semibold leading-none text-foreground">
                BizFlow
              </span>
              <span className="mt-1 text-[11px] font-normal leading-none text-muted-foreground">
                {isBusinessContext ? "Business Workspace" : "Customer Mode"}
              </span>
            </div>
          </Link>

          {/* Mobile Close Button */}
          <Button
            variant="ghost"
            size="icon"
            onClick={toggleSidebar}
            className="h-8 w-8 shrink-0 hover:bg-accent hover:text-accent-foreground md:hidden"
            aria-label="Close menu"
          >
            <X className="h-4 w-4" />
          </Button>

          {/* Desktop Collapse Toggle */}
          <Button
            variant="ghost"
            size="icon"
            onClick={toggleSidebar}
            className="h-8 w-8 shrink-0 hover:bg-accent hover:text-accent-foreground hidden md:flex"
            aria-label={sidebarOpen ? "Collapse sidebar" : "Expand sidebar"}
          >
            {sidebarOpen ? (
              <ChevronLeft className="h-4 w-4" />
            ) : (
              <ChevronRight className="h-4 w-4" />
            )}
          </Button>
        </div>

        {/* Main Navigation Scroll Area */}
        <nav className="flex-1 space-y-3 overflow-y-auto px-2.5 py-3">
          <TooltipProvider delayDuration={150}>
            {/* Executive Overview */}
            <div className="space-y-1">
              {primaryNav.map((item) => (
                <NavItemRow
                  key={item.href}
                  item={item}
                  isActive={isActive(item.href)}
                  isCollapsed={!sidebarOpen}
                />
              ))}
            </div>

            <Separator className="my-2 bg-border" />

            {/* Customer or Organization Block */}
            <div className="space-y-1">
              <SectionHeader title={isBusinessContext ? "Organization" : "Customer"} isCollapsed={!sidebarOpen} />
              {(isBusinessContext ? visibleOrgNav : customerNav).map((item) => (
                <NavItemRow key={item.href} item={item} isActive={isActive(item.href)} isCollapsed={!sidebarOpen} />
              ))}
            </div>

            {isBusinessContext && (
              <>
                <Separator className="my-2 bg-border" />

                {/* Core Workspaces */}
                <div className="space-y-1">
                  <SectionHeader title="Workspaces" isCollapsed={!sidebarOpen} />
                  {visibleCoreWorkspaces.map((item) => (
                    <NavItemRow
                      key={item.href}
                      item={item}
                      isActive={isActive(item.href)}
                      isCollapsed={!sidebarOpen}
                    />
                  ))}
                </div>

                <Separator className="my-2 bg-border" />

                {/* Administration & Operations */}
                <div className="space-y-1">
                  <SectionHeader title="Operations" isCollapsed={!sidebarOpen} />
                  {visibleOperationsNav.map((item) => (
                    <NavItemRow
                      key={item.href}
                      item={item}
                      isActive={isActive(item.href)}
                      isCollapsed={!sidebarOpen}
                    />
                  ))}
                </div>
              </>
            )}
          </TooltipProvider>
        </nav>

        {/* Bottom Navigation */}
        <div className="shrink-0 border-t bg-[hsl(var(--bf-sidebar))] p-2.5">
          <TooltipProvider delayDuration={150}>
            <div className="space-y-1">
              {visibleBottomNav.map((item) => (
                <NavItemRow
                  key={item.href}
                  item={item}
                  isActive={isActive(item.href)}
                  isCollapsed={!sidebarOpen}
                />
              ))}
            </div>
          </TooltipProvider>
        </div>
      </aside>
    </>
  )
}

interface SectionHeaderProps {
  title: string
  isCollapsed: boolean
}

function SectionHeader({ title, isCollapsed }: SectionHeaderProps) {
  if (isCollapsed) return null
  return (
    <p className="px-2.5 py-1 text-[11px] font-semibold uppercase tracking-normal text-muted-foreground">
      {title}
    </p>
  )
}

interface NavItemRowProps {
  item: NavItemData
  isActive: boolean
  isCollapsed: boolean
}

function NavItemRow({ item, isActive, isCollapsed }: NavItemRowProps) {
  const Icon = item.icon

  return (
    <>
      {/* Collapsed: icon-only with tooltip — desktop only */}
      <div className={cn("hidden", isCollapsed && "md:block")}>
        <Tooltip>
          <TooltipTrigger asChild>
            <Link
              href={item.href}
              className={cn(
                "mx-auto flex h-10 w-10 items-center justify-center rounded-md no-underline transition-colors hover:no-underline",
                isActive
                  ? "bg-primary/10 text-primary font-medium"
                  : "text-muted-foreground hover:bg-background hover:text-foreground"
              )}
            >
              <Icon className="h-5 w-5 shrink-0" />
              <span className="sr-only">{item.name}</span>
            </Link>
          </TooltipTrigger>
          <TooltipContent
            side="right"
            className="bg-neutral-900 dark:bg-neutral-800 text-white border-neutral-800 dark:border-neutral-700 font-semibold text-sm px-3 py-1.5"
          >
            {item.name}
            {item.badge && (
              <span className="ml-1.5 rounded-full bg-white/20 px-1.5 py-0.5 text-xs font-semibold text-white">
                {item.badge}
              </span>
            )}
          </TooltipContent>
        </Tooltip>
      </div>

      {/* Expanded: icon + text — mobile + desktop expanded */}
      <div className={cn(isCollapsed && "md:hidden")}>
        <Link
          href={item.href}
          className={cn(
            "group flex items-center justify-between rounded-md px-2.5 py-2 text-sm font-medium no-underline transition-colors hover:no-underline",
            isActive
              ? "bg-primary/10 text-primary"
              : "text-muted-foreground hover:bg-background hover:text-foreground"
          )}
        >
          <div className="flex items-center gap-3 min-w-0">
            <Icon
              className={cn(
                "h-5 w-5 shrink-0 transition-colors",
                isActive
                  ? "text-primary"
                  : "text-muted-foreground group-hover:text-foreground"
              )}
            />
            <span className="truncate">{item.name}</span>
          </div>
          {item.badge && (
            <span
              className={cn(
                "rounded-md px-1.5 py-0.5 text-[11px] font-medium shrink-0",
                isActive
                  ? "bg-primary/10 text-primary"
                  : "bg-primary/10 text-primary"
              )}
            >
              {item.badge}
            </span>
          )}
        </Link>
      </div>
    </>
  )
}
