"use client"

import { usePathname } from "next/navigation"
import Link from "next/link"
import type { Route } from "next"
import { ChevronRight, Home } from "lucide-react"
import { cn } from "@/lib/utils"

interface BreadcrumbItem {
  label: string
  href: Route<string>
  active?: boolean
}

const routeLabels: Record<string, string> = {
  dashboard: "Dashboard",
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
  purchasing: "Purchasing",
  requisitions: "Purchase Requisitions",
  receipts: "Goods Receipts",
  billing: "Billing",
  plans: "Plans",
  subscriptions: "Subscriptions",
  ai: "AI Assistant",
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
}

interface BreadcrumbProps {
  className?: string
  items?: BreadcrumbItem[]
}

export function Breadcrumb({ className, items }: BreadcrumbProps) {
  const pathname = usePathname()

  if (items) {
    return (
      <nav
        className={cn("flex items-center text-[14px] font-normal", className)}
        aria-label="Breadcrumb"
      >
        <ol className="flex flex-wrap items-center gap-1.5">
          {items.map((item, index) => (
            <li
              key={`${item.href}-${item.label}-${index}`}
              className="flex items-center gap-1.5"
            >
              {index > 0 && (
                <ChevronRight
                  className="h-4 w-4 text-muted-foreground/60 shrink-0"
                  aria-hidden="true"
                />
              )}

              {item.active ? (
                <span className="font-semibold text-foreground px-1.5 py-0.5 rounded-md">
                  {item.label}
                </span>
              ) : (
                <Link
                  href={item.href}
                  className="text-muted-foreground hover:text-foreground transition-colors px-1.5 py-0.5 rounded-md"
                >
                  {item.label}
                </Link>
              )}
            </li>
          ))}
        </ol>
      </nav>
    )
  }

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

    let label = routeLabels[segment] || segment

    if (/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(segment)) {
      label = `#${segment.slice(0, 6)}...`
    } else if (label === segment) {
      label = segment.charAt(0).toUpperCase() + segment.slice(1).replace(/-/g, " ")
    }

    const isLast = i === pathSegments.length - 1

    breadcrumbs.push({
      label,
      href: currentPath as Route<string>,
      active: isLast,
    })
  }

  return (
    <nav
      className={cn("flex items-center text-[14px] font-normal", className)}
      aria-label="Breadcrumb"
    >
      <ol className="flex flex-wrap items-center gap-1.5">
        {breadcrumbs.map((item, index) => (
          <li
            key={`${item.href}-${item.label}-${index}`}
            className="flex items-center gap-1.5"
          >
            {index > 0 && (
              <ChevronRight
                className="h-4 w-4 text-muted-foreground/60 shrink-0"
                aria-hidden="true"
              />
            )}

            {index === 0 ? (
              <Link
                href={item.href}
                className="flex items-center gap-1 text-muted-foreground hover:text-foreground transition-colors p-1 rounded-md"
                aria-label="Home"
              >
                <Home className="h-4 w-4" />
              </Link>
            ) : item.active ? (
              <span className="font-semibold text-foreground px-1 py-0.5 rounded-md text-[14px]">
                {item.label}
              </span>
            ) : (
              <Link
                href={item.href}
                className="text-muted-foreground hover:text-foreground transition-colors px-1 py-0.5 rounded-md"
              >
                {item.label}
              </Link>
            )}
          </li>
        ))}
      </ol>
    </nav>
  )
}