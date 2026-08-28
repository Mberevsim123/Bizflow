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
  { name: "AI Assistant", href: "/ai", icon: Bot, badge: "AI" },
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
        "fixed bottom-0 left-0 right-0 z-50 flex h-16 items-center justify-around border-t border-border/70 bg-card/95 backdrop-blur-md supports-backdrop-filter:bg-card/80 px-2 lg:hidden shadow-lg pb-safe",
        className
      )}
    >
      {mobileNavItems.map((item) => {
        const Icon = item.icon
        const active = isActive(item.href)

        return (
          <Link
            key={item.href}
            href={item.href}
            className={cn(
              "relative flex flex-1 flex-col items-center justify-center gap-1 py-1 text-[12px] font-medium transition-colors active:scale-95",
              active
                ? "text-primary font-semibold"
                : "text-muted-foreground hover:text-foreground"
            )}
          >
            {active && (
              <span className="absolute -top-3.5 h-1 w-8 rounded-full bg-primary" />
            )}

            <div className="relative">
              <Icon
                className={cn(
                  "h-5 w-5 transition-transform duration-200",
                  active ? "text-primary" : "text-muted-foreground"
                )}
              />
              {item.badge && (
                <span className="absolute -top-1 -right-2 flex h-3.5 px-1 items-center justify-center rounded-full bg-primary text-[10px] font-medium text-primary-foreground uppercase shadow-2xs">
                  {item.badge}
                </span>
              )}
            </div>

            <span className="truncate">{item.name}</span>
          </Link>
        )
      })}
    </nav>
  )
}