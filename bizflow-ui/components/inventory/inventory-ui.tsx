"use client"

import type { ElementType, ReactNode } from "react"
import { Skeleton } from "@/components/ui/skeleton"
import {
  EnterpriseEmptyState,
  EnterpriseErrorState,
  EnterpriseMetric,
  EnterprisePageHeader,
  EnterpriseSection,
  EnterpriseStatusBadge,
} from "@/components/shared/enterprise-ui"
import { cn, formatDate } from "@/lib/utils"

export const EMPTY_VALUE = "—"

export function formatInventoryLabel(value: string | null | undefined): string {
  if (!value) return EMPTY_VALUE
  return value
    .replace(/[_-]/g, " ")
    .replace(/\s+/g, " ")
    .trim()
    .replace(/\b\w/g, (character) => character.toUpperCase())
}

export function formatInventoryDate(value: string | null | undefined, fallback = EMPTY_VALUE): string {
  return formatDate(value) || fallback
}

export function formatInventoryNumber(value: number | null | undefined): string {
  if (value === null || value === undefined) return EMPTY_VALUE
  return value.toLocaleString()
}

export function InventoryStatusBadge({
  status,
  label,
}: {
  status: string
  label?: string
}) {
  return <EnterpriseStatusBadge status={status} label={label || formatInventoryLabel(status)} />
}

export function InventoryPageHeader({
  eyebrow = "Inventory",
  title,
  description,
  icon: Icon,
  actions,
}: {
  eyebrow?: string
  title: string
  description?: string
  icon: ElementType
  actions?: ReactNode
}) {
  return (
    <EnterprisePageHeader eyebrow={eyebrow} title={title} description={description} icon={Icon} actions={actions} />
  )
}

export function InventoryMetricCard({
  label,
  value,
  icon: Icon,
  description,
  tone = "default",
}: {
  label: string
  value: ReactNode
  icon: ElementType
  description?: string
  tone?: "default" | "warning" | "danger" | "success" | "info"
}) {
  return (
    <EnterpriseMetric label={label} value={value} icon={Icon} description={description} tone={tone} />
  )
}

export function InventorySectionCard({
  title,
  icon: Icon,
  action,
  children,
  className,
}: {
  title: string
  icon: ElementType
  action?: ReactNode
  children: ReactNode
  className?: string
}) {
  return (
    <EnterpriseSection
      title={title}
      icon={Icon}
      action={action}
      className={cn("rounded-md border bg-background p-4", className)}
    >
      {children}
    </EnterpriseSection>
  )
}

export function InventoryEmptyState({
  icon: Icon,
  title,
  description,
  action,
}: {
  icon: ElementType
  title: string
  description: string
  action?: ReactNode
}) {
  return (
    <EnterpriseEmptyState icon={Icon} title={title} description={description} action={action} />
  )
}

export function InventoryErrorState({
  title,
  onRetry,
}: {
  title: string
  onRetry: () => void
}) {
  return <EnterpriseErrorState title={title} onRetry={onRetry} />
}

export function InventoryListSkeleton() {
  return (
    <div className="space-y-5">
      <Skeleton className="h-24 w-full rounded-xl" />
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {Array.from({ length: 4 }).map((_, index) => (
          <Skeleton key={index} className="h-24 rounded-xl" />
        ))}
      </div>
      <Skeleton className="h-72 w-full rounded-xl" />
    </div>
  )
}
