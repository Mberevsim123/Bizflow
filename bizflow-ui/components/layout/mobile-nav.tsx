"use client"

import Link from "next/link"
import { usePathname } from "next/navigation"
import type { Route } from "next"
import { cn } from "@/lib/utils"
import { useOrganizationStore } from "@/stores"
import { usePermissions } from "@/hooks/use-permissions"
import {
  LayoutDashboard,
  ShoppingCart,
  Users,
  Warehouse,
  Bot,
  Store,
  PackageSearch,
  ReceiptText,
  UserCircle,
} from "lucide-react"

interface MobileNavItemData {
  name: string
  href: Route<string>
  icon: React.ComponentType<{ className?: string }>
  badge?: string
  permissions?: string[]
}

const route = (path: string) => path as Route<string>

const businessMobileNavItems: MobileNavItemData[] = [
  { name: "Overview", href: "/dashboard", icon: LayoutDashboard },
  { name: "Sales", href: "/sales", icon: ShoppingCart, permissions: ["sales.summary.read", "sales.order.read"] },
  { name: "CRM", href: "/crm", icon: Users, permissions: ["crm.customer.read", "crm.lead.read", "crm.pipeline.read"] },
  { name: "Inventory", href: "/inventory", icon: Warehouse, permissions: ["inventory.stock.read", "inventory.movement.read"] },
  { name: "Bflow", href: "/ai", icon: Bot, permissions: ["ai.assistant.use", "ai.conversation.read"] },
]

const customerMobileNavItems: MobileNavItemData[] = [
  { name: "Home", href: "/dashboard", icon: LayoutDashboard },
  { name: "Market", href: route("/marketplace"), icon: Store },
  { name: "Products", href: route("/products"), icon: PackageSearch },
  { name: "Orders", href: route("/orders"), icon: ReceiptText },
  { name: "Profile", href: route("/profile"), icon: UserCircle },
]

interface MobileNavProps {
  className?: string
}

export function MobileNav({ className }: MobileNavProps) {
  const pathname = usePathname()
  const { contextMode, currentOrganization } = useOrganizationStore()
  const { canAny } = usePermissions()
  const isBusinessContext = contextMode === "business" && !!currentOrganization
  const mobileNavItems = isBusinessContext
    ? businessMobileNavItems.filter((item) => !item.permissions?.length || canAny(item.permissions))
    : customerMobileNavItems

  const isActive = (href: string) => {
    if (href === "/dashboard") return pathname === href
    return pathname.startsWith(href)
  }

  return (
    <nav
      className={cn(
        "fixed bottom-0 left-0 right-0 z-50 lg:hidden",
        className
      )}
    >
      <div className="absolute inset-x-0 top-0 h-px bg-border" />

      <div
        className="flex h-16 items-center justify-around bg-background px-1.5"
        style={{ paddingBottom: "env(safe-area-inset-bottom)" }}
      >
        {mobileNavItems.map((item) => {
          const Icon = item.icon
          const active = isActive(item.href)

          return (
            <Link
              key={item.href}
              href={item.href}
              className={cn(
                "group relative mx-0.5 flex min-h-[48px] flex-1 flex-col items-center justify-center gap-1 rounded-md py-2 transition-colors",
                "[-webkit-tap-highlight-color:transparent]",
                active
                  ? "text-primary"
                  : "text-muted-foreground"
              )}
            >
              {/* Active background pill */}
              {active && (
                <span className="absolute inset-1 rounded-md bg-primary/10" />
              )}

              <div className="relative flex items-center justify-center">
                <Icon
                  className={cn(
                    "h-5 w-5 transition-colors",
                    active
                      ? "text-primary"
                      : "text-muted-foreground group-active:text-foreground"
                  )}
                />
                {item.badge && (
                  <span className="absolute -top-2 -right-3 flex h-4 min-w-[16px] items-center justify-center rounded-full bg-primary px-1 text-[9px] font-bold text-primary-foreground shadow-sm ring-2 ring-card">
                    {item.badge}
                  </span>
                )}
              </div>

              <span
                className={cn(
                  "text-[11px] leading-none transition-colors duration-200 z-10",
                  active ? "font-semibold" : "font-medium"
                )}
              >
                {item.name}
              </span>
            </Link>
          )
        })}
      </div>
    </nav>
  )
}
