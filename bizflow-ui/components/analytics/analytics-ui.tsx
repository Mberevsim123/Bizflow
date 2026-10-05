"use client"

import type { LucideIcon } from "lucide-react"
import { BarChart3 } from "lucide-react"
import { Badge } from "@/components/ui/badge"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Skeleton } from "@/components/ui/skeleton"
import { STATUS_TONES } from "@/features/analytics/constants"
import { cn } from "@/lib/utils"

export function formatMetric(value: number | string | null | undefined, unit?: string) {
  if (value === null || value === undefined || value === "") return "0"
  const numeric = typeof value === "number" ? value : Number(value)
  if (Number.isNaN(numeric)) return String(value)
  if (unit === "currency") {
    return new Intl.NumberFormat("en-US", { style: "currency", currency: "USD", maximumFractionDigits: 0 }).format(numeric)
  }
  if (unit === "percentage") return `${numeric.toFixed(1)}%`
  return new Intl.NumberFormat("en-US", { maximumFractionDigits: 2 }).format(numeric)
}

export function formatDate(value?: string | null) {
  if (!value) return "Not set"
  return new Intl.DateTimeFormat("en-US", { month: "short", day: "numeric", year: "numeric" }).format(new Date(value))
}

export function AnalyticsPageHeader({
  title,
  description,
  icon: Icon = BarChart3,
  actions,
}: {
  title: string
  description: string
  icon?: LucideIcon
  actions?: React.ReactNode
}) {
  return (
    <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
      <div className="flex items-start gap-3">
        <div className="flex h-11 w-11 items-center justify-center rounded-md bg-primary/10">
          <Icon className="h-5 w-5 text-primary" />
        </div>
        <div>
          <h1 className="text-2xl font-semibold tracking-normal">{title}</h1>
          <p className="mt-1 max-w-3xl text-sm text-muted-foreground">{description}</p>
        </div>
      </div>
      {actions ? <div className="flex flex-wrap gap-2">{actions}</div> : null}
    </div>
  )
}

export function AnalyticsMetricCard({
  label,
  value,
  detail,
  icon: Icon,
  tone = "default",
}: {
  label: string
  value: string
  detail?: string
  icon: LucideIcon
  tone?: "default" | "success" | "warning" | "danger" | "info"
}) {
  const toneClass = {
    default: "bg-muted text-muted-foreground",
    success: "bg-emerald-50 text-emerald-700",
    warning: "bg-amber-50 text-amber-700",
    danger: "bg-rose-50 text-rose-700",
    info: "bg-sky-50 text-sky-700",
  }[tone]

  return (
    <Card>
      <CardContent className="flex min-h-32 flex-col justify-between p-4">
        <div className="flex items-center justify-between gap-3">
          <p className="text-sm font-medium text-muted-foreground">{label}</p>
          <span className={cn("flex h-9 w-9 items-center justify-center rounded-md", toneClass)}>
            <Icon className="h-4 w-4" />
          </span>
        </div>
        <div>
          <div className="text-2xl font-semibold tracking-normal">{value}</div>
          {detail ? <p className="mt-1 text-xs text-muted-foreground">{detail}</p> : null}
        </div>
      </CardContent>
    </Card>
  )
}

export function AnalyticsSectionCard({
  title,
  description,
  children,
  className,
}: {
  title: string
  description?: string
  children: React.ReactNode
  className?: string
}) {
  return (
    <Card className={className}>
      <CardHeader>
        <CardTitle className="text-base">{title}</CardTitle>
        {description ? <CardDescription>{description}</CardDescription> : null}
      </CardHeader>
      <CardContent>{children}</CardContent>
    </Card>
  )
}

export function AnalyticsStatusBadge({ status }: { status: string }) {
  return (
    <Badge variant="outline" className={cn("capitalize", STATUS_TONES[status] || "border-border")}>
      {status.replaceAll("_", " ")}
    </Badge>
  )
}

export function AnalyticsLoading() {
  return (
    <div className="space-y-6">
      <Skeleton className="h-16 w-full" />
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {Array.from({ length: 4 }).map((_, index) => (
          <Skeleton key={index} className="h-32 w-full" />
        ))}
      </div>
      <Skeleton className="h-80 w-full" />
    </div>
  )
}

export function AnalyticsEmptyState({ title, description }: { title: string; description: string }) {
  return (
    <div className="rounded-md border border-dashed p-8 text-center">
      <p className="font-medium">{title}</p>
      <p className="mt-1 text-sm text-muted-foreground">{description}</p>
    </div>
  )
}
