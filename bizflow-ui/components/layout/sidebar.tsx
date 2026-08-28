"use client"

import Link from "next/link"
import { usePathname } from "next/navigation"
import type { Route } from "next"
import { cn } from "@/lib/utils"
import { useAppStore } from "@/stores"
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
  ChevronLeft,
  ChevronRight,
} from "lucide-react"
import { Button } from "@/components/ui/button"
import { Separator } from "@/components/ui/separator"
import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from "@/components/ui/tooltip"

interface NavItemData {
  name: string
  href: Route<string>
  icon: React.ComponentType<{ className?: string }>
  badge?: string
}

const primaryNav: NavItemData[] = [
  { name: "Dashboard", href: "/dashboard", icon: LayoutDashboard },
]

const orgNav: NavItemData[] = [
  { name: "Organization", href: "/organization", icon: Building2 },
]

const coreWorkspaces: NavItemData[] = [
  { name: "Sales", href: "/sales", icon: ShoppingCart },
  { name: "Customers", href: "/crm", icon: Users },
  { name: "Catalog", href: "/catalog", icon: Package },
  { name: "Inventory", href: "/inventory", icon: Warehouse },
  { name: "Finance", href: "/finance", icon: Wallet },
  { name: "Reports", href: "/analytics", icon: BarChart3 },
  { name: "AI Assistant", href: "/ai", icon: Bot, badge: "AI" },
]

const operationsNav: NavItemData[] = [
  { name: "Purchasing", href: "/purchasing", icon: Truck },
  { name: "Billing", href: "/billing", icon: CreditCard },
  { name: "Access", href: "/access", icon: Shield },
  { name: "Audit", href: "/audit", icon: Activity },
  { name: "Integrations", href: "/integrations", icon: Plug },
]

const bottomNav: NavItemData[] = [
  { name: "Settings", href: "/settings", icon: Settings },
]

interface SidebarProps {
  className?: string
}

export function Sidebar({ className }: SidebarProps) {
  const pathname = usePathname()
  const { sidebarOpen, toggleSidebar } = useAppStore()

  const isActive = (href: string) => {
    if (href === "/dashboard") return pathname === href
    return pathname.startsWith(href)
  }

  return (
    <aside
      className={cn(
        "fixed inset-y-0 left-0 z-50 flex flex-col border-r bg-card/95 backdrop-blur-md transition-all duration-300 ease-in-out shadow-xs",
        sidebarOpen ? "w-64" : "w-20",
        className
      )}
    >
      {/* Brand Header */}
      <div className="flex h-16 items-center justify-between border-b px-4 shrink-0">
        <Link
          href="/dashboard"
          className="flex items-center gap-3 overflow-hidden no-underline hover:no-underline"
        >
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-primary text-primary-foreground shadow-xs shrink-0">
            <Building2 className="h-5.5 w-5.5" />
          </div>
          <div
            className={cn(
              "flex flex-col transition-opacity duration-300",
              sidebarOpen ? "opacity-100" : "opacity-0 w-0 hidden"
            )}
          >
            <span className="text-base font-semibold text-foreground leading-none">
              BizFlow
            </span>
            <span className="text-[12px] font-normal text-muted-foreground mt-1">
              Enterprise Operating System
            </span>
          </div>
        </Link>
        <Button
          variant="ghost"
          size="icon"
          onClick={toggleSidebar}
          className="h-8 w-8 shrink-0 hover:bg-accent hover:text-accent-foreground"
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
      <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-4">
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

          <Separator className="bg-border/60 my-2" />

          {/* Organization Block (Placed prominently at top) */}
          <div className="space-y-1">
            <SectionHeader title="Organization" isCollapsed={!sidebarOpen} />
            {orgNav.map((item) => (
              <NavItemRow
                key={item.href}
                item={item}
                isActive={isActive(item.href)}
                isCollapsed={!sidebarOpen}
              />
            ))}
          </div>

          <Separator className="bg-border/60 my-2" />

          {/* Core Workspaces */}
          <div className="space-y-1">
            <SectionHeader title="Core Workspaces" isCollapsed={!sidebarOpen} />
            {coreWorkspaces.map((item) => (
              <NavItemRow
                key={item.href}
                item={item}
                isActive={isActive(item.href)}
                isCollapsed={!sidebarOpen}
              />
            ))}
          </div>

          <Separator className="bg-border/60 my-2" />

          {/* Administration & Operations */}
          <div className="space-y-1">
            <SectionHeader title="More" isCollapsed={!sidebarOpen} />
            {operationsNav.map((item) => (
              <NavItemRow
                key={item.href}
                item={item}
                isActive={isActive(item.href)}
                isCollapsed={!sidebarOpen}
              />
            ))}
          </div>
        </TooltipProvider>
      </nav>

      {/* Bottom Navigation */}
      <div className="border-t p-3 bg-card shrink-0">
        <TooltipProvider delayDuration={150}>
          <div className="space-y-1">
            {bottomNav.map((item) => (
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
  )
}

interface SectionHeaderProps {
  title: string
  isCollapsed: boolean
}

function SectionHeader({ title, isCollapsed }: SectionHeaderProps) {
  if (isCollapsed) return null
  return (
    <p className="px-3 py-1 text-[12px] font-medium text-muted-foreground">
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

  if (isCollapsed) {
    return (
      <Tooltip>
        <TooltipTrigger asChild>
          <Link
            href={item.href}
            className={cn(
              // Facebook-style circular icon target: ~44px hit area,
              // 24px icon inside it (was h-10.5/h-5.5 — smaller, non-FB scale)
              "flex h-11 w-11 items-center justify-center rounded-lg transition-colors mx-auto no-underline hover:no-underline",
              isActive
                ? "bg-primary text-primary-foreground shadow-xs font-medium"
                : "text-muted-foreground hover:bg-accent hover:text-accent-foreground"
            )}
          >
            <Icon className="h-6 w-6 shrink-0" />
            <span className="sr-only">{item.name}</span>
          </Link>
        </TooltipTrigger>
        <TooltipContent
          side="right"
          // Always dark bg / pure white text regardless of app theme —
          // matches Facebook's tooltip, which never flips to a light
          // variant in light mode. Overrides the default theme-driven
          // TooltipContent colors explicitly.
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
    )
  }

  return (
    <Link
      href={item.href}
      className={cn(
        "group flex items-center justify-between rounded-lg px-3 py-2.5 text-[14px] font-medium transition-colors no-underline hover:no-underline",
        isActive
          ? "bg-primary text-primary-foreground shadow-xs"
          : "text-muted-foreground hover:bg-accent hover:text-accent-foreground"
      )}
    >
      <div className="flex items-center gap-3 min-w-0">
        <Icon className={cn("h-6 w-6 shrink-0 transition-colors", isActive ? "text-primary-foreground" : "text-muted-foreground group-hover:text-accent-foreground")} />
        <span className="truncate">{item.name}</span>
      </div>
      {item.badge && (
        <span
          className={cn(
            "rounded-md px-1.5 py-0.5 text-[11px] font-medium shrink-0",
            isActive
              ? "bg-primary-foreground/20 text-primary-foreground"
              : "bg-primary/10 text-primary"
          )}
        >
          {item.badge}
        </span>
      )}
    </Link>
  )
}