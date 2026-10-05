"use client"

import { useState, useEffect, useRef, useCallback } from "react"
import type { Route } from "next"
import { usePathname, useRouter } from "next/navigation"
import { Bot, Menu, Search, X } from "lucide-react"
import { useAppStore, useOrganizationStore } from "@/stores"
import { usePermissions } from "@/hooks/use-permissions"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Separator } from "@/components/ui/separator"
import { OrganizationSelector } from "./organization-selector"
import { UserMenu } from "./user-menu"
import { Notifications } from "./notifications"
import { ThemeToggle } from "@/components/shared/theme-toggle"
import { cn } from "@/lib/utils"
import { buildAIHrefFromPath } from "@/features/ai/context"

interface HeaderProps {
  className?: string
}

interface ShellSearchItem {
  label: string
  description: string
  href: Route
  keywords: string[]
  permissions?: string[]
  context: "business" | "personal" | "all"
}

const shellSearchItems: ShellSearchItem[] = [
  { label: "Dashboard", description: "Workspace overview", href: "/dashboard", keywords: ["home", "overview"], context: "all" },
  { label: "Sales", description: "Orders, quotations, invoices, fulfillment", href: "/sales", keywords: ["orders", "quotations", "invoices"], permissions: ["sales.summary.read", "sales.order.read"], context: "business" },
  { label: "Customers", description: "CRM customers, leads, opportunities", href: "/crm", keywords: ["crm", "leads", "contacts", "opportunities"], permissions: ["crm.customer.read", "crm.lead.read", "crm.pipeline.read"], context: "business" },
  { label: "Catalog", description: "Products, categories, price lists", href: "/catalog", keywords: ["products", "categories", "price lists"], permissions: ["catalog.product.read", "catalog.category.read"], context: "business" },
  { label: "Inventory", description: "Stock, movements, transfers, counts", href: "/inventory", keywords: ["stock", "warehouse", "movement", "transfer"], permissions: ["inventory.stock.read", "inventory.movement.read"], context: "business" },
  { label: "Purchasing", description: "Purchase orders and requisitions", href: "/purchasing", keywords: ["procurement", "suppliers", "requisitions"], permissions: ["purchasing.summary.read", "purchasing.order.read"], context: "business" },
  { label: "Finance", description: "Accounts, payables, receivables", href: "/finance", keywords: ["accounting", "payables", "receivables"], permissions: ["finance.account.read", "finance.report.read"], context: "business" },
  { label: "Analytics", description: "Reports and dashboards", href: "/analytics", keywords: ["reports", "dashboards", "metrics"], permissions: ["analytics.data.read", "analytics.dashboard.read"], context: "business" },
  { label: "Billing", description: "Plans, subscriptions, invoices", href: "/billing", keywords: ["subscriptions", "plans", "invoices"], permissions: ["billing.summary.read", "billing.invoice.read"], context: "business" },
  { label: "Payments", description: "Transactions, refunds, reconciliation", href: "/payments", keywords: ["transactions", "refunds", "reconciliation"], permissions: ["payments.transaction.read", "payments.config.read"], context: "business" },
  { label: "Organization", description: "Business profile, members, warehouses", href: "/organization", keywords: ["business", "members", "warehouses"], permissions: ["org.organization.read", "organization.tenant.read"], context: "business" },
  { label: "Access", description: "Roles and permissions", href: "/access", keywords: ["roles", "permissions", "security"], permissions: ["access.role.read", "access.permission.read"], context: "business" },
  { label: "Audit", description: "Operational audit logs", href: "/audit", keywords: ["logs", "activity", "compliance"], permissions: ["audit.log.read"], context: "business" },
  { label: "Integrations", description: "Connections and webhooks", href: "/integrations", keywords: ["webhooks", "connections"], permissions: ["integrations.integration.read", "integrations.webhook.read"], context: "business" },
  { label: "Bflow Assistant", description: "Global assistant workspace", href: "/ai", keywords: ["ai", "assistant", "bflow"], permissions: ["ai.assistant.use", "ai.conversation.read"], context: "business" },
  { label: "Marketplace", description: "Browse businesses and products", href: "/marketplace", keywords: ["market", "store"], context: "personal" },
  { label: "Products", description: "Marketplace product catalog", href: "/products", keywords: ["catalog", "items"], context: "personal" },
  { label: "Orders", description: "Customer order history", href: "/orders", keywords: ["purchases"], context: "personal" },
  { label: "Profile", description: "Account profile", href: "/profile", keywords: ["account", "user"], context: "personal" },
]

export function Header({ className }: HeaderProps) {
  const router = useRouter()
  const pathname = usePathname()
  const { toggleSidebar } = useAppStore()
  const { contextMode, currentOrganization } = useOrganizationStore()
  const { canAny } = usePermissions()
  const [searchOpen, setSearchOpen] = useState(false)
  const [searchQuery, setSearchQuery] = useState("")
  const mobileSearchRef = useRef<HTMLInputElement>(null)
  const searchContainerRef = useRef<HTMLDivElement>(null)
  const isBusinessContext = contextMode === "business" && !!currentOrganization
  const searchPlaceholder = isBusinessContext
    ? "Search transactions, customers, records..."
    : "Search businesses and products..."
  const askAIHref = buildAIHrefFromPath(pathname)
  const visibleSearchItems = shellSearchItems
    .filter((item) => item.context === "all" || item.context === (isBusinessContext ? "business" : "personal"))
    .filter((item) => !item.permissions?.length || canAny(item.permissions))
  const filteredSearchItems = visibleSearchItems
    .filter((item) => {
      const query = searchQuery.trim().toLowerCase()
      if (!query) return true
      return [item.label, item.description, ...item.keywords].some((value) => value.toLowerCase().includes(query))
    })
    .slice(0, 8)

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault()
    const target = filteredSearchItems[0]
    if (target) {
      router.push(target.href)
      setSearchQuery("")
      setSearchOpen(false)
    }
  }

  const navigateToSearchItem = (href: Route) => {
    router.push(href)
    setSearchQuery("")
    setSearchOpen(false)
  }

  const closeSearch = useCallback(() => {
    setSearchOpen(false)
    setSearchQuery("")
  }, [])

  // Keyboard shortcuts: Cmd/Ctrl+K to open, Escape to close
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key === "k") {
        e.preventDefault()
        setSearchOpen(true)
      }
      if (e.key === "Escape" && searchOpen) {
        closeSearch()
      }
    }
    document.addEventListener("keydown", handleKeyDown)
    return () => document.removeEventListener("keydown", handleKeyDown)
  }, [searchOpen, closeSearch])

  useEffect(() => {
    const handlePointerDown = (event: PointerEvent) => {
      if (!searchContainerRef.current?.contains(event.target as Node)) {
        setSearchOpen(false)
      }
    }
    document.addEventListener("pointerdown", handlePointerDown)
    return () => document.removeEventListener("pointerdown", handlePointerDown)
  }, [])

  // Auto-focus mobile search input when opened
  useEffect(() => {
    if (searchOpen && mobileSearchRef.current) {
      const timer = setTimeout(() => mobileSearchRef.current?.focus(), 50)
      return () => clearTimeout(timer)
    }
  }, [searchOpen])

  return (
    <header
      className={cn(
        "sticky top-0 z-40 flex h-14 w-full items-center border-b bg-background transition-colors",
        className
      )}
    >
      <div className="flex h-full w-full max-w-[100vw] items-center justify-between gap-2 px-4 md:px-6">
        {/* Left Section: Mobile Menu Trigger & Search */}
        <div className="flex items-center gap-2 flex-1 min-w-0">
          {/* Mobile Menu Button */}
          <Button
            variant="ghost"
            size="icon"
            className={cn(
              "lg:hidden h-10 w-10 shrink-0 text-muted-foreground hover:text-foreground transition-colors",
              searchOpen && "hidden"
            )}
            onClick={toggleSidebar}
            aria-label="Toggle Navigation Menu"
          >
            <Menu className="h-5 w-5" />
          </Button>

          {/* Desktop Search Bar */}
          <div ref={searchContainerRef} className="relative hidden md:flex md:w-80 lg:w-96">
            <form onSubmit={handleSearch} className="relative w-full">
              <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground pointer-events-none" />
              <Input
                type="search"
                placeholder={searchPlaceholder}
                className="h-9 w-full rounded-md border-border bg-[hsl(var(--bf-surface-subtle))] pl-9 pr-12 text-sm font-normal transition-colors placeholder:text-muted-foreground/70 hover:bg-muted/60 focus:bg-background"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                onFocus={() => setSearchOpen(true)}
              />
              <kbd className="pointer-events-none absolute right-3 top-1/2 -translate-y-1/2 hidden select-none items-center gap-1 rounded border bg-muted px-1.5 py-0.5 text-[11px] font-medium text-muted-foreground lg:flex">
                ⌘K
              </kbd>
            </form>
            {searchOpen && (
              <div className="absolute left-0 top-10 z-50 w-full overflow-hidden rounded-md border bg-popover shadow-md">
                <div className="border-b px-3 py-2 text-xs font-medium text-muted-foreground">
                  Navigate
                </div>
                <div className="max-h-80 overflow-y-auto p-1">
                  {filteredSearchItems.length > 0 ? (
                    filteredSearchItems.map((item) => (
                      <button
                        key={item.href}
                        type="button"
                        onClick={() => navigateToSearchItem(item.href)}
                        className="flex w-full flex-col rounded-sm px-2.5 py-2 text-left transition-colors hover:bg-accent focus-visible:bg-accent focus-visible:outline-none"
                      >
                        <span className="text-sm font-medium text-foreground">{item.label}</span>
                        <span className="mt-0.5 text-xs text-muted-foreground">{item.description}</span>
                      </button>
                    ))
                  ) : (
                    <div className="px-3 py-6 text-center text-sm text-muted-foreground">
                      No matching workspace
                    </div>
                  )}
                </div>
              </div>
            )}
          </div>

          {/* Mobile Search */}
          <div className="flex md:hidden flex-1 min-w-0">
            {searchOpen ? (
              <form 
                onSubmit={handleSearch} 
                className="relative w-full flex items-center gap-2 transition-all duration-200 ease-out"
              >
                <div className="relative flex-1 min-w-0">
                  <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground pointer-events-none" />
                  <Input
                    ref={mobileSearchRef}
                    type="search"
                    placeholder={isBusinessContext ? "Search..." : "Search marketplace..."}
                    className="h-10 w-full pl-9 pr-8 text-sm bg-muted/50 hover:bg-muted/70 focus:bg-background border-border focus:border-primary/50 rounded-lg transition-colors"
                    value={searchQuery}
                    onChange={(e) => setSearchQuery(e.target.value)}
                  />
                  {searchQuery && (
                    <button
                      type="button"
                      onClick={() => setSearchQuery("")}
                      className="absolute right-2.5 top-1/2 -translate-y-1/2 text-muted-foreground hover:text-foreground p-0.5 rounded-md hover:bg-muted transition-colors"
                    >
                      <X className="h-3.5 w-3.5" />
                    </button>
                  )}
                </div>
                <Button
                  type="button"
                  variant="ghost"
                  size="sm"
                  onClick={closeSearch}
                  className="px-2.5 text-sm font-medium shrink-0 h-10 hover:bg-muted transition-colors"
                >
                  Cancel
                </Button>
                {filteredSearchItems.length > 0 && (
                  <div className="absolute left-0 right-0 top-12 z-50 rounded-md border bg-popover p-1 shadow-md">
                    {filteredSearchItems.slice(0, 5).map((item) => (
                      <button
                        key={item.href}
                        type="button"
                        onClick={() => navigateToSearchItem(item.href)}
                        className="flex w-full flex-col rounded-sm px-2.5 py-2 text-left hover:bg-accent"
                      >
                        <span className="text-sm font-medium">{item.label}</span>
                        <span className="text-xs text-muted-foreground">{item.description}</span>
                      </button>
                    ))}
                  </div>
                )}
              </form>
            ) : (
              <Button
                variant="ghost"
                size="icon"
                onClick={() => setSearchOpen(true)}
                className="h-10 w-10 text-muted-foreground hover:text-foreground transition-colors"
                aria-label="Open Search"
              >
                <Search className="h-5 w-5" />
              </Button>
            )}
          </div>
        </div>

        {/* Right Section: Actions & Context */}
        <div 
          className={cn(
            "flex items-center justify-end gap-1 sm:gap-1.5 shrink-0 transition-opacity duration-200",
            searchOpen ? "opacity-0 pointer-events-none hidden md:flex md:opacity-100 md:pointer-events-auto" : "opacity-100"
          )}
        >
          {isBusinessContext && (
            <>
              <Button
                variant="ghost"
                size="icon"
                className="h-10 w-10 text-muted-foreground transition-colors hover:text-foreground sm:hidden"
                onClick={() => router.push(askAIHref)}
                aria-label="Open Bflow Assistant"
              >
                <Bot className="h-4 w-4" />
              </Button>

              <Button
                variant="ghost"
                size="sm"
                className="hidden h-9 items-center gap-2 px-2.5 text-sm font-medium text-muted-foreground transition-colors hover:text-foreground sm:flex"
                onClick={() => router.push(askAIHref)}
              >
                <Bot className="h-4 w-4" />
                <span>Bflow Assistant</span>
              </Button>

              <Separator orientation="vertical" className="hidden sm:block h-6 mx-0.5 bg-border/60" />
            </>
          )}

          {/* Organization Selector — Hidden on mobile to save space */}
          <div className="hidden sm:flex">
            <OrganizationSelector />
          </div>

          <div className="flex items-center gap-0.5 sm:gap-1">
            <ThemeToggle />
            <Notifications />
          </div>

          <Separator orientation="vertical" className="h-6 mx-0.5 bg-border/60" />

          <UserMenu />
        </div>
      </div>
    </header>
  )
}
