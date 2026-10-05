"use client"

import { usePathname } from "next/navigation"
import Link from "next/link"
import type { Route } from "next"
import { ChevronRight, Home, MoreHorizontal } from "lucide-react"
import { cn } from "@/lib/utils"

interface BreadcrumbItem {
  label: string
  href: Route<string>
  active?: boolean
}

const routeLabels: Record<string, string> = {
  dashboard: "Dashboard",
  marketplace: "Marketplace",
  businesses: "Businesses",
  cart: "Cart",
  returns: "Returns",
  notifications: "Notifications",
  sales: "Sales",
  orders: "Orders",
  quotations: "Quotations",
  invoices: "Invoices",
  crm: "CRM",
  customers: "Customers",
  suppliers: "Suppliers",
  leads: "Leads",
  opportunities: "Opportunities",
  catalog: "Catalog",
  products: "Products",
  categories: "Categories",
  "price-lists": "Price Lists",
  inventory: "Inventory",
  movements: "Stock Movements",
  transfers: "Warehouse Transfers",
  counts: "Stock Audits",
  finance: "Finance",
  accounts: "Chart of Accounts",
  "journal-entries": "Journal Entries",
  receivables: "Accounts Receivable",
  payables: "Accounts Payable",
  periods: "Financial Periods",
  "trial-balance": "Trial Balance",
  purchasing: "Purchasing",
  requisitions: "Purchase Requisitions",
  receipts: "Goods Receipts",
  billing: "Billing",
  plans: "Plans",
  subscriptions: "Subscriptions",
  ai: "Bflow Assistant",
  analytics: "Analytics",
  reports: "Reports",
  dashboards: "Dashboards",
  audit: "Audit",
  integrations: "Integrations",
  webhooks: "Webhooks",
  organization: "Organization",
  access: "Access",
  roles: "Roles",
  permissions: "Permissions",
  settings: "Settings",
  profile: "Profile",
  create: "Create",
  edit: "Edit",
  view: "View",
}

interface BreadcrumbProps {
  className?: string
  items?: BreadcrumbItem[]
  /** Collapse middle items on mobile when auto-generated breadcrumbs exceed this count. Default: 4 */
  mobileCollapseThreshold?: number
}

function formatSegment(segment: string): string {
  if (/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(segment)) {
    return `#${segment.slice(0, 6)}…`
  }
  if (/^\d+$/.test(segment)) {
    return `#${segment}`
  }
  const known = routeLabels[segment]
  if (known) return known
  return segment.charAt(0).toUpperCase() + segment.slice(1).replace(/-/g, " ")
}

function buildBreadcrumbs(pathname: string): BreadcrumbItem[] {
  const segments = pathname.split("/").filter(Boolean)
  const pathSegments = segments[0] === "dashboard" ? segments.slice(1) : segments

  const breadcrumbs: BreadcrumbItem[] = [
    {
      label: "Home",
      href: "/dashboard" as Route<string>,
      active: pathname === "/dashboard",
    },
  ]

  let currentPath = segments[0] === "dashboard" ? "/dashboard" : ""

  for (let i = 0; i < pathSegments.length; i++) {
    const segment = pathSegments[i]
    currentPath += `/${segment}`

    const isLast = i === pathSegments.length - 1

    breadcrumbs.push({
      label: formatSegment(segment),
      href: currentPath as Route<string>,
      active: isLast,
    })
  }

  return breadcrumbs
}

export function Breadcrumb({
  className,
  items,
  mobileCollapseThreshold = 4,
}: BreadcrumbProps) {
  const pathname = usePathname()
  const breadcrumbs = items ?? buildBreadcrumbs(pathname)

  const shouldCollapseMobile =
    !items && breadcrumbs.length > mobileCollapseThreshold

  // Build display list: on mobile with long auto-trails, collapse middle into "…"
  const displayItems = shouldCollapseMobile
    ? [
        breadcrumbs[0],
        breadcrumbs[1],
        { label: "…", href: "#" as Route<string>, active: false },
        breadcrumbs[breadcrumbs.length - 1],
      ]
    : breadcrumbs

  return (
    <nav
      className={cn(
        "flex items-center w-full",
        className
      )}
      aria-label="Breadcrumb"
    >
      <ol className="flex items-center gap-1 min-w-0">
        {displayItems.map((item, index) => {
          const isFirst = index === 0
          const isEllipsis = item.label === "…"

          return (
            <li
              key={`${item.href}-${item.label}-${index}`}
              className="flex items-center gap-1 shrink-0"
            >
              {/* Separator */}
              {!isFirst && (
                <ChevronRight
                  className="h-3.5 w-3.5 text-muted-foreground/40 shrink-0 mx-0.5"
                  aria-hidden="true"
                />
              )}

              {/* Item */}
              {isFirst ? (
                <Link
                  href={item.href}
                  className={cn(
                    "flex items-center justify-center h-8 w-8 rounded-lg",
                    "text-muted-foreground hover:text-foreground hover:bg-accent transition-colors",
                    item.active && "text-primary bg-primary/5 hover:bg-primary/10"
                  )}
                  aria-label="Home"
                  aria-current={item.active ? "page" : undefined}
                >
                  <Home className="h-4 w-4" />
                </Link>
              ) : isEllipsis ? (
                <span className="flex items-center justify-center h-8 w-8 text-muted-foreground/60">
                  <MoreHorizontal className="h-4 w-4" />
                </span>
              ) : item.active ? (
                <span
                  className={cn(
                    "px-2 py-1 rounded-md text-sm font-semibold text-foreground",
                    "max-w-[140px] sm:max-w-[200px] truncate block"
                  )}
                  aria-current="page"
                >
                  {item.label}
                </span>
              ) : (
                <Link
                  href={item.href}
                  className={cn(
                    "px-2 py-1 rounded-md text-sm text-muted-foreground hover:text-foreground hover:bg-accent transition-colors",
                    "max-w-[140px] sm:max-w-[200px] truncate block"
                  )}
                >
                  {item.label}
                </Link>
              )}
            </li>
          )
        })}
      </ol>
    </nav>
  )
}
