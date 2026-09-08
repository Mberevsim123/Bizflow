"use client"

import Link from "next/link"
import { usePathname } from "next/navigation"
import type { Route } from "next"
import { cn } from "@/lib/utils"
import {
  LayoutDashboard,
  ShoppingCart,
  Users,
  Warehouse,
  Bot,
} from "lucide-react"

interface MobileNavItemData {
  name: string
  href: Route<string>
  icon: React.ComponentType<{ className?: string }>
  badge?: string
}

const mobileNavItems: MobileNavItemData[] = [
  { name: "Overview", href: "/dashboard", icon: LayoutDashboard },
  { name: "Sales", href: "/sales", icon: ShoppingCart },
  { name: "CRM", href: "/crm", icon: Users },
  { name: "Inventory", href: "/inventory", icon: Warehouse },
  { name: "AI", href: "/ai", icon: Bot, badge: "AI" },
]

interface MobileNavProps {
  className?: string
}

export function MobileNav({ className }: MobileNavProps) {
  const pathname = usePathname()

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
      {/* Subtle top gradient line for depth separation */}
      <div className="absolute inset-x-0 top-0 h-px bg-gradient-to-r from-transparent via-border/60 to-transparent" />

      <div
        className="flex h-16 items-center justify-around bg-card/95 backdrop-blur-xl supports-backdrop-filter:bg-card/80 px-1.5 shadow-[0_-8px_30px_rgba(0,0,0,0.04)] dark:shadow-[0_-8px_30px_rgba(0,0,0,0.15)]"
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
                "group relative flex flex-1 flex-col items-center justify-center gap-1 py-2 mx-0.5 rounded-2xl transition-all duration-200 ease-out",
                "min-h-[48px] [-webkit-tap-highlight-color:transparent]",
                "active:scale-95",
                active
                  ? "text-primary"
                  : "text-muted-foreground"
              )}
            >
              {/* Active background pill */}
              {active && (
                <span className="absolute inset-0 rounded-2xl bg-primary/10 transition-all duration-300 ease-out" />
              )}

              <div className="relative flex items-center justify-center">
                <Icon
                  className={cn(
                    "h-[22px] w-[22px] transition-all duration-200",
                    active
                      ? "text-primary scale-110"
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