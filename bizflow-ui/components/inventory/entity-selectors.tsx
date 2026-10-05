"use client"

import { useMemo, useState } from "react"
import { Check, ChevronsUpDown, Loader2, Package, Warehouse } from "lucide-react"
import { useProducts, useProduct } from "@/features/catalog/hooks"
import type { Product, ProductVariant } from "@/features/catalog/types"
import { useWarehouses } from "@/features/organization/hooks"
import type { Warehouse as WarehouseType } from "@/features/organization/types"
import { useInvoices, useOrders as useSalesOrders, useFulfillments } from "@/features/sales/hooks"
import type { InvoiceResponse, OrderFulfillmentResponse, SalesOrderResponse } from "@/features/sales/types"
import {
  useOrders as usePurchaseOrders,
  useReceipts as usePurchaseReceipts,
  useReturns as usePurchaseReturns,
} from "@/features/purchasing/hooks"
import type { GoodsReceipt, PurchaseOrder, PurchaseReturn } from "@/features/purchasing/types"
import { useOrganizationStore } from "@/stores"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Popover, PopoverContent, PopoverTrigger } from "@/components/ui/popover"
import { cn } from "@/lib/utils"

type EntityOption = {
  value: string
  label: string
  description?: string
  meta?: string
}

interface EntityComboboxProps {
  value?: string | null
  onChange: (value: string | null) => void
  options: EntityOption[]
  placeholder: string
  searchPlaceholder: string
  emptyMessage: string
  loading?: boolean
  error?: boolean
  disabled?: boolean
  clearable?: boolean
  onSearchChange?: (query: string) => void
}

function EntityCombobox({
  value,
  onChange,
  options,
  placeholder,
  searchPlaceholder,
  emptyMessage,
  loading = false,
  error = false,
  disabled = false,
  clearable = true,
  onSearchChange,
}: EntityComboboxProps) {
  const [open, setOpen] = useState(false)
  const [query, setQuery] = useState("")
  const selected = options.find((option) => option.value === value)
  const normalizedQuery = query.trim().toLowerCase()
  const filteredOptions = normalizedQuery
    ? options.filter((option) =>
        [option.label, option.description, option.meta]
          .filter(Boolean)
          .some((text) => text!.toLowerCase().includes(normalizedQuery))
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
            <span className="text-muted-foreground">{placeholder}</span>
          )}
          <ChevronsUpDown className="ml-2 h-4 w-4 shrink-0 opacity-50" />
        </Button>
      </PopoverTrigger>
      <PopoverContent className="w-[var(--radix-popover-trigger-width)] p-2">
        <Input
          value={query}
          onChange={(event) => {
            setQuery(event.target.value)
            onSearchChange?.(event.target.value)
          }}
          placeholder={searchPlaceholder}
          className="mb-2"
        />
        <div className="max-h-72 overflow-y-auto">
          {loading ? (
            <div className="flex items-center gap-2 px-2 py-6 text-sm text-muted-foreground">
              <Loader2 className="h-4 w-4 animate-spin" />
              Loading options...
            </div>
          ) : error ? (
            <div className="px-2 py-6 text-sm text-destructive">Unable to load options.</div>
          ) : filteredOptions.length === 0 ? (
            <div className="px-2 py-6 text-sm text-muted-foreground">{emptyMessage}</div>
          ) : (
            <div className="space-y-1">
              {clearable && value && (
                <button
                  type="button"
                  onClick={() => {
                    onChange(null)
                    setOpen(false)
                  }}
                  className="w-full rounded-sm px-2 py-2 text-left text-sm text-muted-foreground hover:bg-accent hover:text-accent-foreground"
                >
                  Clear selection
                </button>
              )}
              {filteredOptions.map((option) => (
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
                    {option.description && (
                      <span className="block truncate text-xs text-muted-foreground">{option.description}</span>
                    )}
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

function warehouseOption(warehouse: WarehouseType): EntityOption {
  return {
    value: warehouse.id,
    label: warehouse.name,
    description: [warehouse.city, warehouse.state].filter(Boolean).join(", ") || warehouse.type,
    meta: `Code: ${warehouse.code}`,
  }
}

function productOption(product: Product): EntityOption {
  return {
    value: product.id,
    label: product.name,
    description: `SKU: ${product.sku}`,
    meta: [product.brand, product.category?.name, product.status].filter(Boolean).join(" · "),
  }
}

function variantOption(variant: ProductVariant): EntityOption {
  const attributes = Object.values(variant.attributes || {}).filter(Boolean).join(" / ")
  return {
    value: variant.id,
    label: attributes || variant.name,
    description: `SKU: ${variant.sku}`,
    meta: variant.is_active ? "Active variant" : "Inactive variant",
  }
}

function salesOrderOption(order: SalesOrderResponse): EntityOption {
  return {
    value: order.id,
    label: order.order_number,
    description: order.customer_name || "Sales order",
    meta: `${order.currency} ${order.total.toLocaleString()}`,
  }
}

function purchaseOrderOption(order: PurchaseOrder): EntityOption {
  return {
    value: order.id,
    label: order.order_number,
    description: order.supplier_name || "Purchase order",
    meta: `${order.currency} ${order.total.toLocaleString()}`,
  }
}

function receiptOption(receipt: GoodsReceipt): EntityOption {
  return {
    value: receipt.id,
    label: receipt.receipt_number,
    description: receipt.warehouse_name || "Goods receipt",
    meta: receipt.status,
  }
}

function shipmentOption(fulfillment: OrderFulfillmentResponse): EntityOption {
  return {
    value: fulfillment.id,
    label: fulfillment.fulfillment_number,
    description: fulfillment.warehouse_name || "Shipment",
    meta: fulfillment.status,
  }
}

function returnOption(purchaseReturn: PurchaseReturn): EntityOption {
  return {
    value: purchaseReturn.id,
    label: purchaseReturn.return_number,
    description: purchaseReturn.supplier_name || "Purchase return",
    meta: purchaseReturn.status,
  }
}

function invoiceOption(invoice: InvoiceResponse): EntityOption {
  return {
    value: invoice.id,
    label: invoice.invoice_number,
    description: invoice.customer_name || "Invoice",
    meta: `${invoice.currency} ${invoice.total.toLocaleString()}`,
  }
}

export function WarehouseSelector({
  value,
  onChange,
  disabled,
}: {
  value?: string | null
  onChange: (value: string | null) => void
  disabled?: boolean
}) {
  const organizationId = useOrganizationStore((state) => state.currentOrganization?.id || "")
  const { data, isLoading, isError } = useWarehouses(organizationId, 1, 100)
  const options = useMemo(
    () => (data?.items || []).filter((warehouse) => warehouse.is_active).map(warehouseOption),
    [data?.items]
  )

  return (
    <EntityCombobox
      value={value}
      onChange={onChange}
      options={options}
      placeholder="Search warehouses..."
      searchPlaceholder="Search by name, city, or code..."
      emptyMessage="No active warehouses found."
      loading={isLoading}
      error={isError}
      disabled={disabled || !organizationId}
      clearable={false}
    />
  )
}

export function ProductSelector({
  value,
  onChange,
  disabled,
}: {
  value?: string | null
  onChange: (value: string | null) => void
  disabled?: boolean
}) {
  const [search, setSearch] = useState("")
  const organizationId = useOrganizationStore((state) => state.currentOrganization?.id || "")
  const { data, isLoading, isError } = useProducts(organizationId, 1, 100, "active", undefined, search)
  const options = useMemo(() => (data?.items || []).map(productOption), [data?.items])

  return (
    <EntityCombobox
      value={value}
      onChange={onChange}
      options={options}
      placeholder="Search products..."
      searchPlaceholder="Search by name, SKU, barcode, or GTIN..."
      emptyMessage="No active products found."
      loading={isLoading}
      error={isError}
      disabled={disabled || !organizationId}
      clearable={false}
      onSearchChange={setSearch}
    />
  )
}

export function VariantSelector({
  productId,
  value,
  onChange,
  disabled,
}: {
  productId?: string | null
  value?: string | null
  onChange: (value: string | null) => void
  disabled?: boolean
}) {
  const { data: product, isLoading, isError } = useProduct(productId || "")
  const options = useMemo(
    () => (product?.variants || []).filter((variant) => variant.is_active).map(variantOption),
    [product?.variants]
  )

  if (!productId) {
    return (
      <Button type="button" variant="outline" disabled className="h-10 w-full justify-start font-normal text-muted-foreground">
        <Package className="mr-2 h-4 w-4" />
        Select product first
      </Button>
    )
  }

  if (!isLoading && options.length === 0) {
    return (
      <Button type="button" variant="outline" disabled className="h-10 w-full justify-start font-normal text-muted-foreground">
        <Warehouse className="mr-2 h-4 w-4" />
        Default product
      </Button>
    )
  }

  return (
    <EntityCombobox
      value={value}
      onChange={onChange}
      options={options}
      placeholder="Select variant..."
      searchPlaceholder="Search variants..."
      emptyMessage="No variants found."
      loading={isLoading}
      error={isError}
      disabled={disabled}
    />
  )
}

export function ReferenceSelector({
  referenceType,
  value,
  onChange,
  disabled,
  required = false,
}: {
  referenceType?: string | null
  value?: string | null
  onChange: (value: string | null) => void
  disabled?: boolean
  required?: boolean
}) {
  const [search, setSearch] = useState("")
  const enabled = Boolean(referenceType)

  const salesOrders = useSalesOrders(
    { limit: 50, search },
    { enabled: enabled && referenceType === "sales_order" }
  )
  const purchaseOrders = usePurchaseOrders(
    { page_size: 50, search },
    { enabled: enabled && referenceType === "purchase_order" }
  )
  const receipts = usePurchaseReceipts(
    { page_size: 50 },
    { enabled: enabled && referenceType === "receipt" }
  )
  const fulfillments = useFulfillments(
    { limit: 50 },
    { enabled: enabled && referenceType === "shipment" }
  )
  const returns = usePurchaseReturns(
    { page_size: 50 },
    { enabled: enabled && referenceType === "return" }
  )
  const invoices = useInvoices(
    { limit: 50, search },
    { enabled: enabled && referenceType === "invoice" }
  )

  const state = (() => {
    switch (referenceType) {
      case "sales_order":
        return {
          options: (salesOrders.data?.items || []).map(salesOrderOption),
          loading: salesOrders.isLoading,
          error: salesOrders.isError,
        }
      case "purchase_order":
        return {
          options: (purchaseOrders.data?.items || []).map(purchaseOrderOption),
          loading: purchaseOrders.isLoading,
          error: purchaseOrders.isError,
        }
      case "receipt":
        return {
          options: (receipts.data?.items || []).map(receiptOption),
          loading: receipts.isLoading,
          error: receipts.isError,
        }
      case "shipment":
        return {
          options: (fulfillments.data?.items || []).map(shipmentOption),
          loading: fulfillments.isLoading,
          error: fulfillments.isError,
        }
      case "return":
        return {
          options: (returns.data?.items || []).map(returnOption),
          loading: returns.isLoading,
          error: returns.isError,
        }
      case "invoice":
        return {
          options: (invoices.data?.items || []).map(invoiceOption),
          loading: invoices.isLoading,
          error: invoices.isError,
        }
      default:
        return {
          options: [],
          loading: false,
          error: false,
        }
    }
  })()

  return (
    <EntityCombobox
      value={value}
      onChange={onChange}
      options={state.options}
      placeholder={referenceType ? "Search references..." : "Select reference type first"}
      searchPlaceholder="Search by document number or party..."
      emptyMessage={referenceType ? "No matching references found." : "Select a reference type first."}
      loading={state.loading}
      error={state.error}
      disabled={disabled || !enabled}
      clearable={!required}
      onSearchChange={setSearch}
    />
  )
}
