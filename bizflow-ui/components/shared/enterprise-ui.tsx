"use client"

import type { ElementType, ReactNode } from "react"
import { AlertTriangle, Loader2, RefreshCw } from "lucide-react"

import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { cn } from "@/lib/utils"

const statusToneClasses: Record<string, string> = {
  active: "border-emerald-500/30 bg-emerald-500/10 text-emerald-700 dark:text-emerald-300",
  approved: "border-blue-500/30 bg-blue-500/10 text-blue-700 dark:text-blue-300",
  completed: "border-emerald-500/30 bg-emerald-500/10 text-emerald-700 dark:text-emerald-300",
  confirmed: "border-blue-500/30 bg-blue-500/10 text-blue-700 dark:text-blue-300",
  fulfilled: "border-emerald-500/30 bg-emerald-500/10 text-emerald-700 dark:text-emerald-300",
  in_progress: "border-blue-500/30 bg-blue-500/10 text-blue-700 dark:text-blue-300",
  low_stock: "border-amber-500/30 bg-amber-500/10 text-amber-700 dark:text-amber-300",
  matched: "border-emerald-500/30 bg-emerald-500/10 text-emerald-700 dark:text-emerald-300",
  needs_review: "border-amber-500/30 bg-amber-500/10 text-amber-700 dark:text-amber-300",
  out_of_stock: "border-rose-500/30 bg-rose-500/10 text-rose-700 dark:text-rose-300",
  overdue: "border-rose-500/30 bg-rose-500/10 text-rose-700 dark:text-rose-300",
  overstock: "border-violet-500/30 bg-violet-500/10 text-violet-700 dark:text-violet-300",
  overstocked: "border-violet-500/30 bg-violet-500/10 text-violet-700 dark:text-violet-300",
  paid: "border-emerald-500/30 bg-emerald-500/10 text-emerald-700 dark:text-emerald-300",
  partially_fulfilled: "border-violet-500/30 bg-violet-500/10 text-violet-700 dark:text-violet-300",
  pending: "border-amber-500/30 bg-amber-500/10 text-amber-700 dark:text-amber-300",
  received: "border-emerald-500/30 bg-emerald-500/10 text-emerald-700 dark:text-emerald-300",
  rejected: "border-rose-500/30 bg-rose-500/10 text-rose-700 dark:text-rose-300",
  resolved: "border-emerald-500/30 bg-emerald-500/10 text-emerald-700 dark:text-emerald-300",
  shipped: "border-indigo-500/30 bg-indigo-500/10 text-indigo-700 dark:text-indigo-300",
  unresolved: "border-rose-500/30 bg-rose-500/10 text-rose-700 dark:text-rose-300",
  cancelled: "border-slate-500/30 bg-slate-500/10 text-slate-700 dark:text-slate-300",
  expired: "border-slate-500/30 bg-slate-500/10 text-slate-700 dark:text-slate-300",
}

export function EnterprisePage({
  children,
  className,
}: {
  children: ReactNode
  className?: string
}) {
  return <div className={cn("bf-page", className)}>{children}</div>
}

export function EnterprisePageHeader({
  eyebrow,
  title,
  description,
  icon: Icon,
  actions,
  className,
}: {
  eyebrow?: string
  title: string
  description?: string
  icon?: ElementType
  actions?: ReactNode
  className?: string
}) {
  return (
    <header className={cn("bf-page-header", className)}>
      <div className="flex min-w-0 gap-3">
        {Icon && (
          <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-md border bg-background">
            <Icon className="h-4.5 w-4.5 text-muted-foreground" />
          </span>
        )}
        <div className="min-w-0 space-y-1">
          {eyebrow && <p className="text-xs font-medium uppercase tracking-normal text-muted-foreground">{eyebrow}</p>}
          <h1 className="break-words text-2xl font-semibold leading-tight text-foreground">{title}</h1>
          {description && <p className="max-w-3xl text-sm leading-6 text-muted-foreground">{description}</p>}
        </div>
      </div>
      {actions && <div className="flex shrink-0 flex-wrap gap-2 md:justify-end">{actions}</div>}
    </header>
  )
}

export function EnterpriseToolbar({
  children,
  className,
}: {
  children: ReactNode
  className?: string
}) {
  return <div className={cn("bf-toolbar", className)}>{children}</div>
}

export function EnterpriseSection({
  title,
  description,
  icon: Icon,
  action,
  children,
  className,
}: {
  title?: string
  description?: string
  icon?: ElementType
  action?: ReactNode
  children: ReactNode
  className?: string
}) {
  return (
    <section className={cn("bf-section", className)}>
      {(title || description || action) && (
        <div className="mb-3 flex flex-col gap-2 sm:flex-row sm:items-start sm:justify-between">
          <div className="min-w-0">
            {title && (
              <h2 className="bf-section-title flex items-center gap-2">
                {Icon && <Icon className="h-4 w-4 text-muted-foreground" />}
                {title}
              </h2>
            )}
            {description && <p className="mt-1 text-sm text-muted-foreground">{description}</p>}
          </div>
          {action && <div className="flex shrink-0 flex-wrap gap-2">{action}</div>}
        </div>
      )}
      {children}
    </section>
  )
}

export function EnterpriseTableSurface({
  children,
  className,
}: {
  children: ReactNode
  className?: string
}) {
  return <div className={cn("bf-table-surface", className)}>{children}</div>
}

export function EnterpriseMetric({
  label,
  value,
  icon: Icon,
  description,
  tone = "default",
}: {
  label: string
  value: ReactNode
  icon?: ElementType
  description?: string
  tone?: "default" | "warning" | "danger" | "success" | "info"
}) {
  const toneClass = {
    default: "text-foreground",
    warning: "text-amber-700 dark:text-amber-300",
    danger: "text-rose-700 dark:text-rose-300",
    success: "text-emerald-700 dark:text-emerald-300",
    info: "text-blue-700 dark:text-blue-300",
  }[tone]

  return (
    <div className="rounded-md border bg-background p-4">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <p className="text-xs font-medium uppercase tracking-normal text-muted-foreground">{label}</p>
          <div className={cn("mt-2 truncate text-2xl font-semibold", toneClass)}>{value}</div>
          {description && <p className="mt-1 text-xs text-muted-foreground">{description}</p>}
        </div>
        {Icon && <Icon className="h-4 w-4 shrink-0 text-muted-foreground" />}
      </div>
    </div>
  )
}

export function EnterpriseStatusBadge({
  status,
  label,
  className,
}: {
  status: string
  label?: string
  className?: string
}) {
  const key = status.toLowerCase()
  return (
    <Badge
      variant="outline"
      className={cn("whitespace-nowrap rounded-sm px-1.5 py-0 text-[11px] font-medium", statusToneClasses[key] || statusToneClasses.cancelled, className)}
    >
      {label || labelize(status)}
    </Badge>
  )
}

export function EnterpriseEmptyState({
  icon: Icon,
  title,
  description,
  action,
}: {
  icon?: ElementType
  title: string
  description: string
  action?: ReactNode
}) {
  return (
    <div className="flex min-h-44 flex-col items-center justify-center border border-dashed bg-background p-6 text-center">
      {Icon && <Icon className="h-7 w-7 text-muted-foreground/60" />}
      <h3 className="mt-3 text-sm font-semibold">{title}</h3>
      <p className="mt-1 max-w-md text-sm text-muted-foreground">{description}</p>
      {action && <div className="mt-4">{action}</div>}
    </div>
  )
}

export function EnterpriseErrorState({
  title,
  onRetry,
}: {
  title: string
  onRetry: () => void
}) {
  return (
    <div className="border border-destructive/20 bg-destructive/5 p-6 text-center">
      <AlertTriangle className="mx-auto h-7 w-7 text-destructive" />
      <p className="mt-3 text-sm font-medium text-destructive">{title}</p>
      <Button variant="outline" onClick={onRetry} className="mt-4">
        <RefreshCw className="mr-2 h-4 w-4" />
        Retry
      </Button>
    </div>
  )
}

export function EnterpriseLoading({
  label = "Loading data...",
}: {
  label?: string
}) {
  return (
    <div className="flex min-h-60 items-center justify-center border bg-background text-sm text-muted-foreground">
      <Loader2 className="mr-2 h-4 w-4 animate-spin" />
      {label}
    </div>
  )
}

export function labelize(value?: string | null) {
  if (!value) return "Not set"
  return value
    .replace(/[_-]/g, " ")
    .replace(/\s+/g, " ")
    .trim()
    .replace(/\b\w/g, (character) => character.toUpperCase())
}
