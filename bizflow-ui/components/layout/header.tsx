"use client"

import { useState, useEffect, useRef, useCallback } from "react"
import type { Route } from "next"
import { useRouter } from "next/navigation"
import { Menu, Search, Sparkles, X } from "lucide-react"
import { useAppStore } from "@/stores"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Separator } from "@/components/ui/separator"
import { OrganizationSelector } from "./organization-selector"
import { UserMenu } from "./user-menu"
import { Notifications } from "./notifications"
import { ThemeToggle } from "@/components/shared/theme-toggle"
import { cn } from "@/lib/utils"
import { ROUTES } from "@/lib/constants"

interface HeaderProps {
  className?: string
}

export function Header({ className }: HeaderProps) {
  const router = useRouter()
  const { toggleSidebar } = useAppStore()
  const [searchOpen, setSearchOpen] = useState(false)
  const [searchQuery, setSearchQuery] = useState("")
  const mobileSearchRef = useRef<HTMLInputElement>(null)

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault()
    if (searchQuery.trim()) {
      const searchPath = `/search?q=${encodeURIComponent(searchQuery)}` as Route
      router.push(searchPath)
      setSearchQuery("")
      setSearchOpen(false)
    }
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
        "sticky top-0 z-40 flex h-16 w-full items-center border-b bg-background/95 backdrop-blur-md supports-backdrop-filter:bg-background/60 transition-colors",
        className
      )}
    >
      <div className="flex w-full items-center justify-between gap-2 px-4 md:px-6 h-full max-w-[100vw]">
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
          <div className="hidden md:flex md:w-80 lg:w-96">
            <form onSubmit={handleSearch} className="relative w-full">
              <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground pointer-events-none" />
              <Input
                type="search"
                placeholder="Search transactions, customers, records..."
                className="h-9 w-full pl-9 pr-12 text-sm font-normal bg-muted/40 hover:bg-muted/60 focus:bg-background border-border/70 rounded-lg transition-all placeholder:text-muted-foreground/70"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
              />
              <kbd className="pointer-events-none absolute right-3 top-1/2 -translate-y-1/2 hidden select-none items-center gap-1 rounded border bg-muted px-1.5 py-0.5 text-[11px] font-medium text-muted-foreground lg:flex">
                ⌘K
              </kbd>
            </form>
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
                    placeholder="Search..."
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
          {/* Ask AI — Icon-only on mobile, full button on desktop */}
          <Button
            variant="outline"
            size="icon"
            className="sm:hidden h-10 w-10 rounded-lg border-primary/20 bg-primary/5 hover:bg-primary/10 text-primary transition-colors shadow-2xs"
            onClick={() => router.push(ROUTES.AI as Route)}
            aria-label="Ask AI"
          >
            <Sparkles className="h-4 w-4 fill-primary/20 text-primary" />
          </Button>

          <Button
            variant="outline"
            size="sm"
            className="hidden sm:flex items-center gap-2 h-9 px-3 rounded-lg border-primary/20 bg-primary/5 hover:bg-primary/10 text-primary transition-colors font-medium text-sm shadow-2xs"
            onClick={() => router.push(ROUTES.AI as Route)}
          >
            <Sparkles className="h-4 w-4 fill-primary/20 text-primary" />
            <span>Ask AI</span>
          </Button>

          <Separator orientation="vertical" className="hidden sm:block h-6 mx-0.5 bg-border/60" />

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