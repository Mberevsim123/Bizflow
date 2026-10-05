"use client"

import { useMemo, useState } from "react"
import { Check, ChevronsUpDown, Loader2 } from "lucide-react"
import { useCustomers, useSuppliers } from "@/features/crm/hooks"
import { useInvoices } from "@/features/sales/hooks"
import {
  useOrders as usePurchaseOrders,
} from "@/features/purchasing/hooks"
import { useAccounts } from "@/features/finance/hooks"
import type { Account } from "@/features/finance/types"
import { useOrganizationStore } from "@/stores"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Popover, PopoverContent, PopoverTrigger } from "@/components/ui/popover"
import { cn } from "@/lib/utils"
import { labelize } from "./finance-ui"

type Option = {
  value: string
  label: string
  description?: string
  meta?: string
}

function EntityPicker({
  value,
  onChange,
  options,
  placeholder,
  searchPlaceholder,
  emptyMessage,
  loading,
  error,
  disabled,
}: {
  value?: string | null
  onChange: (value: string | null) => void
  options: Option[]
  placeholder: string
  searchPlaceholder: string
  emptyMessage: string
  loading?: boolean
  error?: boolean
  disabled?: boolean
}) {
  const [open, setOpen] = useState(false)
  const [query, setQuery] = useState("")
  const selected = options.find((option) => option.value === value)
  const normalized = query.trim().toLowerCase()
  const filtered = normalized
    ? options.filter((option) =>
        [option.label, option.description, option.meta]
          .filter(Boolean)
          .some((text) => text!.toLowerCase().includes(normalized))
      )
    : options

  return (
    <Popover open={open} onOpenChange={setOpen}>
      <PopoverTrigger asChild>
        <Button
          type="button"
          variant="outline"
          role="combobox"
          aria-expanded={open}
          disabled={disabled}
          className="h-auto min-h-10 w-full justify-between px-3 py-2 text-left font-normal"
        >
          {selected ? (
            <span className="min-w-0">
              <span className="block truncate text-sm font-medium">{selected.label}</span>
              {(selected.description || selected.meta) && (
                <span className="block truncate text-xs text-muted-foreground">
                  {[selected.description, selected.meta].filter(Boolean).join(" · ")}
                </span>
              )}
            </span>
          ) : (
            <span className="truncate text-muted-foreground">{placeholder}</span>
          )}
          <ChevronsUpDown className="ml-2 h-4 w-4 shrink-0 opacity-50" />
        </Button>
      </PopoverTrigger>
      <PopoverContent className="w-[var(--radix-popover-trigger-width)] p-2">
        <Input value={query} onChange={(event) => setQuery(event.target.value)} placeholder={searchPlaceholder} className="mb-2" />
        <div className="max-h-72 overflow-y-auto">
          {loading ? (
            <div className="flex items-center gap-2 px-2 py-6 text-sm text-muted-foreground">
              <Loader2 className="h-4 w-4 animate-spin" />
              Loading options...
            </div>
          ) : error ? (
            <div className="px-2 py-6 text-sm text-destructive">Unable to load options.</div>
          ) : filtered.length === 0 ? (
            <div className="px-2 py-6 text-sm text-muted-foreground">{emptyMessage}</div>
          ) : (
            <div className="space-y-1">
              {filtered.map((option) => (
                <button
                  key={option.value}
                  type="button"
                  onClick={() => {
                    onChange(option.value)
                    setOpen(false)
                    setQuery("")
                  }}
                  className="flex w-full items-start gap-2 rounded-sm px-2 py-2 text-left hover:bg-accent hover:text-accent-foreground"
                >
                  <Check className={cn("mt-0.5 h-4 w-4", option.value === value ? "opacity-100" : "opacity-0")} />
                  <span className="min-w-0">
                    <span className="block truncate text-sm font-medium">{option.label}</span>
                    {option.description && <span className="block truncate text-xs text-muted-foreground">{option.description}</span>}
                    {option.meta && <span className="block truncate text-xs text-muted-foreground">{option.meta}</span>}
                  </span>
                </button>
              ))}
            </div>
          )}
        </div>
      </PopoverContent>
    </Popover>
  )
}

function accountOption(account: Account): Option {
  return {
    value: account.id,
    label: `${account.code} ${account.name}`,
    description: labelize(account.account_type),
    meta: account.is_active ? "Active" : "Inactive",
  }
}

export function AccountSelector({
  value,
  onChange,
  disabled,
  placeholder = "Select account...",
}: {
  value?: string | null
  onChange: (value: string | null) => void
  disabled?: boolean
  placeholder?: string
}) {
  const { data, isLoading, isError } = useAccounts({ page: 1, page_size: 200, is_active: true })
  const options = useMemo(() => (data?.items || []).map(accountOption), [data?.items])

  return (
    <EntityPicker
      value={value}
      onChange={onChange}
      options={options}
      placeholder={placeholder}
      searchPlaceholder="Search account code or name..."
      emptyMessage="No active accounts found."
      loading={isLoading}
      error={isError}
      disabled={disabled}
    />
  )
}

export function CustomerSelector({
  value,
  onChange,
  disabled,
}: {
  value?: string | null
  onChange: (value: string | null) => void
  disabled?: boolean
}) {
  const organizationId = useOrganizationStore((state) => state.currentOrganization?.id || "")
  const { data, isLoading, isError } = useCustomers(organizationId, { limit: 100, offset: 0, status: "ACTIVE" }, { enabled: Boolean(organizationId) })
  const options = useMemo(
    () =>
      (data?.items || []).map((customer) => ({
        value: customer.id,
        label: customer.display_name,
        description: customer.company_name || customer.email || undefined,
        meta: customer.status,
      })),
    [data?.items]
  )

  return (
    <EntityPicker
      value={value}
      onChange={onChange}
      options={options}
      placeholder="Select customer..."
      searchPlaceholder="Search customers..."
      emptyMessage="No active customers found."
      loading={isLoading}
      error={isError}
      disabled={disabled || !organizationId}
    />
  )
}

export function SupplierSelector({
  value,
  onChange,
  disabled,
}: {
  value?: string | null
  onChange: (value: string | null) => void
  disabled?: boolean
}) {
  const organizationId = useOrganizationStore((state) => state.currentOrganization?.id || "")
  const { data, isLoading, isError } = useSuppliers(organizationId, { limit: 100, offset: 0, status: "ACTIVE" }, { enabled: Boolean(organizationId) })
  const options = useMemo(
    () =>
      (data?.items || []).map((supplier) => ({
        value: supplier.id,
        label: supplier.display_name || supplier.company_name,
        description: supplier.company_name,
        meta: supplier.status,
      })),
    [data?.items]
  )

  return (
    <EntityPicker
      value={value}
      onChange={onChange}
      options={options}
      placeholder="Select supplier..."
      searchPlaceholder="Search suppliers..."
      emptyMessage="No active suppliers found."
      loading={isLoading}
      error={isError}
      disabled={disabled || !organizationId}
    />
  )
}

export function InvoiceSelector({
  customerId,
  value,
  onChange,
  disabled,
}: {
  customerId?: string | null
  value?: string | null
  onChange: (value: string | null) => void
  disabled?: boolean
}) {
  const { data, isLoading, isError } = useInvoices(
    { limit: 100, customer_id: customerId || undefined },
    { enabled: !disabled }
  )
  const options = useMemo(
    () =>
      (data?.items || []).map((invoice) => ({
        value: invoice.id,
        label: invoice.invoice_number,
        description: invoice.customer_name || undefined,
        meta: `${invoice.currency} ${invoice.balance_due.toLocaleString()}`,
      })),
    [data?.items]
  )

  return (
    <EntityPicker
      value={value}
      onChange={onChange}
      options={options}
      placeholder="Optional invoice..."
      searchPlaceholder="Search invoices..."
      emptyMessage="No invoices found."
      loading={isLoading}
      error={isError}
      disabled={disabled}
    />
  )
}

export function PurchaseOrderSelector({
  supplierId,
  value,
  onChange,
  disabled,
}: {
  supplierId?: string | null
  value?: string | null
  onChange: (value: string | null) => void
  disabled?: boolean
}) {
  const { data, isLoading, isError } = usePurchaseOrders(
    { page_size: 100, supplier_id: supplierId || undefined },
    { enabled: !disabled }
  )
  const options = useMemo(
    () =>
      (data?.items || []).map((order) => ({
        value: order.id,
        label: order.order_number,
        description: order.supplier_name || undefined,
        meta: `${order.currency} ${order.total.toLocaleString()}`,
      })),
    [data?.items]
  )

  return (
    <EntityPicker
      value={value}
      onChange={onChange}
      options={options}
      placeholder="Optional purchase order..."
      searchPlaceholder="Search purchase orders..."
      emptyMessage="No purchase orders found."
      loading={isLoading}
      error={isError}
      disabled={disabled}
    />
  )
}

export function FinanceReferenceSelector({
  referenceType,
  value,
  onChange,
  disabled,
}: {
  referenceType?: string | null
  value?: string | null
  onChange: (value: string | null) => void
  disabled?: boolean
}) {
  const invoices = useInvoices({ limit: 100 }, { enabled: referenceType === "invoice" && !disabled })
  const purchaseOrders = usePurchaseOrders({ page_size: 100 }, { enabled: referenceType === "purchase_order" && !disabled })

  const state = (() => {
    if (referenceType === "invoice") {
      return {
        loading: invoices.isLoading,
        error: invoices.isError,
        options: (invoices.data?.items || []).map((invoice) => ({
          value: invoice.id,
          label: invoice.invoice_number,
          description: invoice.customer_name || undefined,
          meta: `${invoice.currency} ${invoice.total.toLocaleString()}`,
        })),
      }
    }
    if (referenceType === "purchase_order") {
      return {
        loading: purchaseOrders.isLoading,
        error: purchaseOrders.isError,
        options: (purchaseOrders.data?.items || []).map((order) => ({
          value: order.id,
          label: order.order_number,
          description: order.supplier_name || undefined,
          meta: `${order.currency} ${order.total.toLocaleString()}`,
        })),
      }
    }
    return { loading: false, error: false, options: [] }
  })()

  return (
    <EntityPicker
      value={value}
      onChange={onChange}
      options={state.options}
      placeholder={referenceType ? "Select reference..." : "Select reference type first"}
      searchPlaceholder="Search references..."
      emptyMessage="No references found."
      loading={state.loading}
      error={state.error}
      disabled={disabled || !referenceType}
    />
  )
}
