"use client"

import type { Route } from "next"
import { useRouter } from "next/navigation"
import { User, Settings, LogOut, HelpCircle, CreditCard, ShieldCheck } from "lucide-react"
import { useAuthStore } from "@/stores"
import { getInitials } from "@/lib/utils"
import { Avatar, AvatarFallback } from "@/components/ui/avatar"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuGroup,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import { Button } from "@/components/ui/button"
import { clearAuth } from "@/lib/api-client"
import { ROUTES } from "@/lib/constants"

export function UserMenu() {
  const router = useRouter()
  const { user, logout } = useAuthStore()

  const handleLogout = () => {
    clearAuth()
    logout()
    router.push(ROUTES.LOGIN as Route)
  }

  const displayName = user?.full_name || user?.email || "Account Owner"
  const initials = getInitials(displayName)
  const userRole = user?.role || "Administrator"

  return (
    <DropdownMenu>
      <DropdownMenuTrigger asChild>
        <Button
          variant="ghost"
          size="icon"
          className="relative h-9 w-9 rounded-full ring-2 ring-primary/20 hover:ring-primary/40 transition-all"
          aria-label="User Account Menu"
        >
          <Avatar className="h-9 w-9">
            <AvatarFallback className="bg-primary/10 text-primary font-medium text-[13px]">
              {initials}
            </AvatarFallback>
          </Avatar>
        </Button>
      </DropdownMenuTrigger>
      
      <DropdownMenuContent align="end" className="w-64 p-2 shadow-lg rounded-xl border-border/80">
        <DropdownMenuLabel className="p-2 font-normal">
          <div className="flex items-center gap-3">
            <Avatar className="h-9 w-9 shrink-0">
              <AvatarFallback className="bg-primary text-primary-foreground font-semibold text-[13px] shadow-xs">
                {initials}
              </AvatarFallback>
            </Avatar>
            <div className="flex flex-col min-w-0">
              <p className="text-[14px] font-semibold text-foreground truncate">
                {displayName}
              </p>
              {user?.email && (
                <p className="text-[12px] font-normal text-muted-foreground truncate">
                  {user.email}
                </p>
              )}
              <div className="flex items-center gap-1 mt-0.5">
                <ShieldCheck className="h-3 w-3 text-emerald-500" />
                <span className="text-[11px] font-medium text-muted-foreground uppercase">
                  {userRole}
                </span>
              </div>
            </div>
          </div>
        </DropdownMenuLabel>
        
        <DropdownMenuSeparator className="my-1 bg-border/60" />

        <DropdownMenuGroup>
          <DropdownMenuItem
            onClick={() => router.push(ROUTES.PROFILE as Route)}
            className="cursor-pointer py-2 px-3 text-[14px] font-medium rounded-lg text-foreground hover:bg-accent focus:bg-accent"
          >
            <User className="mr-2.5 h-4 w-4 text-muted-foreground" />
            <span>Profile</span>
          </DropdownMenuItem>

          <DropdownMenuItem
            onClick={() => router.push(ROUTES.SETTINGS as Route)}
            className="cursor-pointer py-2 px-3 text-[14px] font-medium rounded-lg text-foreground hover:bg-accent focus:bg-accent"
          >
            <Settings className="mr-2.5 h-4 w-4 text-muted-foreground" />
            <span>Settings</span>
          </DropdownMenuItem>

          <DropdownMenuItem
            onClick={() => router.push(ROUTES.BILLING as Route)}
            className="cursor-pointer py-2 px-3 text-[14px] font-medium rounded-lg text-foreground hover:bg-accent focus:bg-accent"
          >
            <CreditCard className="mr-2.5 h-4 w-4 text-muted-foreground" />
            <span>Billing</span>
          </DropdownMenuItem>
        </DropdownMenuGroup>

        <DropdownMenuSeparator className="my-1 bg-border/60" />

        <DropdownMenuGroup>
          <DropdownMenuItem
            onClick={() => router.push("/support" as Route)}
            className="cursor-pointer py-2 px-3 text-[14px] font-medium rounded-lg text-foreground hover:bg-accent focus:bg-accent"
          >
            <HelpCircle className="mr-2.5 h-4 w-4 text-muted-foreground" />
            <span>Support</span>
          </DropdownMenuItem>
        </DropdownMenuGroup>

        <DropdownMenuSeparator className="my-1 bg-border/60" />

        <DropdownMenuItem
          onClick={handleLogout}
          className="cursor-pointer py-2 px-3 text-[14px] font-medium rounded-lg text-destructive focus:text-destructive focus:bg-destructive/10"
        >
          <LogOut className="mr-2.5 h-4 w-4 text-destructive" />
          <span>Logout</span>
        </DropdownMenuItem>
      </DropdownMenuContent>
    </DropdownMenu>
  )
}