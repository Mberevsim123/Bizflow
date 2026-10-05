"use client"

import type React from "react"
import type { LucideIcon } from "lucide-react"
import { STATUS_TONES } from "@/features/finance/constants"
import {
  EnterpriseEmptyState,
  EnterpriseLoading,
  EnterpriseMetric,
  EnterprisePageHeader,
  EnterpriseSection,
} from "@/components/shared/enterprise-ui"
import { cn } from "@/lib/utils"

export function formatMoney(value?: number | null) {
  return new Intl.NumberFormat(undefined, {
    style: "currency",
    currency: "USD",
    maximumFractionDigits: 2,
  }).format(Number(value || 0))
}

export function formatDate(value?: string | null) {
  if (!value) return "Not set"
  return new Intl.DateTimeFormat(undefined, { dateStyle: "medium" }).format(new Date(value))
}

export function labelize(value?: string | null) {
  if (!value) return "Not set"
  return value
    .split("_")
    .map((part) => part.charAt(0).toUpperCase() + part.slice(1))
    .join(" ")
}

export function toIsoDateTime(value: string) {
  return new Date(value).toISOString()
}

export function localDateTimeValue(date = new Date()) {
  const offset = date.getTimezoneOffset()
  const local = new Date(date.getTime() - offset * 60000)
  return local.toISOString().slice(0, 16)
}

export function FinanceStatusBadge({ status }: { status?: string | null }) {
  return (
    <span className={cn("inline-flex whitespace-nowrap rounded-sm border px-1.5 py-0 text-[11px] font-medium capitalize", status ? STATUS_TONES[status] : undefined)}>
      {labelize(status)}
    </span>
  )
}

export function FinancePageHeader({
  title,
  description,
  icon: Icon,
  actions,
}: {
  title: string
  description: string
  icon: LucideIcon
  actions?: React.ReactNode
}) {
  return (
    <EnterprisePageHeader title={title} description={description} icon={Icon} actions={actions} />
  )
}

export function FinanceMetricCard({
  label,
  value,
  icon: Icon,
  tone = "default",
}: {
  label: string
  value: string
  icon: LucideIcon
  tone?: "default" | "success" | "warning" | "danger" | "info"
}) {
  return (
    <EnterpriseMetric label={label} value={value} icon={Icon} tone={tone} />
  )
}

export function FinanceSectionCard({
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
    <EnterpriseSection title={title} description={description} className={cn("rounded-md border bg-background p-4", className)}>
      {children}
    </EnterpriseSection>
  )
}

export function FinanceLoading({ label = "Loading finance data..." }: { label?: string }) {
  return <EnterpriseLoading label={label} />
}

export function FinanceEmptyState({ title, description }: { title: string; description: string }) {
  return <EnterpriseEmptyState title={title} description={description} />
}
