"use client"

import { useMemo, useState, type ElementType, type ReactNode } from "react"
import Link from "next/link"
import { useParams, useRouter } from "next/navigation"
import {
  ArrowLeft,
  Barcode,
  Boxes,
  CheckCircle2,
  Clipboard,
  DollarSign,
  Edit,
  FileText,
  Layers,
  MoreHorizontal,
  Package,
  Plus,
  Scale,
  ShieldCheck,
  Sparkles,
  Tags,
  Trash2,
  Warehouse,
} from "lucide-react"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import { Skeleton } from "@/components/ui/skeleton"
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table"
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from "@/components/ui/tooltip"
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from "@/components/ui/alert-dialog"
import {
  EnterpriseEmptyState,
  EnterpriseErrorState,
  EnterpriseMetric,
  EnterprisePage,
  EnterprisePageHeader,
  EnterpriseSection,
  EnterpriseStatusBadge,
  EnterpriseTableSurface,
} from "@/components/shared/enterprise-ui"
import { useToast } from "@/hooks"
import { INVENTORY_ROUTES } from "@/features/inventory/constants"
import { useStockBalances } from "@/features/inventory/hooks"
import { useProduct, useDeleteProduct, useDeleteVariant, useProductPrices } from "@/features/catalog/hooks"
import { CATALOG_ROUTES } from "@/features/catalog/constants"
import type { DecimalValue, ProductPrice, ProductStatus, ProductType, ProductVariant } from "@/features/catalog/types"
import type { StockBalance } from "@/features/inventory/types"
import { useAgentAction, type AgentAnalysisResult } from "@/features/ai"
import { useOrganizationStore } from "@/stores"
import { formatDate, cn } from "@/lib/utils"

type InventoryStatus = "not_tracked" | "no_records" | "out_of_stock" | "low_stock" | "overstocked" | "in_stock"

type FieldValue = string | number | null | undefined

const EMPTY_VALUE = "—"

const productTypeLabels: Record<ProductType, string> = {
  physical: "Physical",
  service: "Service",
  digital: "Digital",
  bundle: "Bundle",
  component: "Component",
}

const statusLabels: Record<ProductStatus, string> = {
  draft: "Draft",
  active: "Active",
  inactive: "Inactive",
  discontinued: "Discontinued",
}

const inventoryStatusLabels: Record<InventoryStatus, string> = {
  not_tracked: "Not Tracked",
  no_records: "No Records",
  out_of_stock: "Out of Stock",
  low_stock: "Low Stock",
  overstocked: "Overstocked",
  in_stock: "In Stock",
}

function toFiniteNumber(value: DecimalValue | number | null | undefined): number | null {
  if (value === null || value === undefined || value === "") return null
  const numberValue = typeof value === "number" ? value : Number(value)
  return Number.isFinite(numberValue) ? numberValue : null
}

function formatMoney(value: DecimalValue | null | undefined, currency = "NGN"): string {
  const amount = toFiniteNumber(value)
  if (amount === null) return EMPTY_VALUE

  return new Intl.NumberFormat(currency === "NGN" ? "en-NG" : "en-US", {
    style: "currency",
    currency,
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(amount)
}

function formatPercent(value: number | null | undefined): string {
  if (value === null || value === undefined || !Number.isFinite(Number(value))) return EMPTY_VALUE
  return `${Number(value).toLocaleString(undefined, { maximumFractionDigits: 2 })}%`
}

function formatText(value: FieldValue): string {
  if (value === null || value === undefined) return EMPTY_VALUE
  const stringValue = String(value).trim()
  return stringValue.length > 0 ? stringValue : EMPTY_VALUE
}

function formatBool(value: boolean): string {
  return value ? "Yes" : "No"
}

function formatDateValue(value: string | null | undefined, fallback = EMPTY_VALUE): string {
  return formatDate(value) || fallback
}

function formatQuantityRange(minQuantity: number, maxQuantity: number | null): string {
  if (maxQuantity === null || maxQuantity === undefined) return `${minQuantity}+`
  return `${minQuantity}-${maxQuantity}`
}

function formatWeight(weight: number | null | undefined, unit: string | null | undefined): string {
  if (weight === null || weight === undefined) return EMPTY_VALUE
  return `${weight.toLocaleString(undefined, { maximumFractionDigits: 3 })}${unit ? ` ${unit}` : ""}`
}

function formatCountry(value: string | null | undefined): string {
  if (!value) return EMPTY_VALUE
  const countryCode = value.trim().toUpperCase()

  if (countryCode.length === 2 && typeof Intl.DisplayNames === "function") {
    try {
      const displayNames = new Intl.DisplayNames(["en"], { type: "region" })
      const countryName = displayNames.of(countryCode)
      if (countryName) return `${countryName} (${countryCode})`
    } catch {
      return value
    }
  }

  return value
}

function formatLabel(value: string): string {
  return value
    .replace(/[_-]/g, " ")
    .replace(/\s+/g, " ")
    .trim()
    .replace(/\b\w/g, (character) => character.toUpperCase())
}

function formatAttributeValue(key: string, value: string): string {
  const lowerKey = key.toLowerCase()
  if (lowerKey === "ram" || lowerKey === "storage" || lowerKey === "processor" || lowerKey === "color") {
    return value
  }
  return `${formatLabel(key)}: ${value}`
}

function getPrimaryPrice(prices: ProductPrice[] | undefined): ProductPrice | undefined {
  if (!prices || prices.length === 0) return undefined
  return prices.find((price) => price.min_quantity === 1) || prices[0]
}

function summarizeInventory(productTracked: boolean, balances: StockBalance[] | undefined) {
  const totals = (balances || []).reduce(
    (acc, balance) => ({
      onHand: acc.onHand + balance.quantity_on_hand,
      reserved: acc.reserved + balance.quantity_reserved,
      available: acc.available + balance.quantity_available,
      ordered: acc.ordered + balance.quantity_ordered,
    }),
    { onHand: 0, reserved: 0, available: 0, ordered: 0 }
  )

  const status: InventoryStatus = !productTracked
    ? "not_tracked"
    : !balances || balances.length === 0
      ? "no_records"
      : totals.available <= 0
        ? "out_of_stock"
        : balances.some((balance) => balance.reorder_point !== null && balance.quantity_available <= balance.reorder_point)
          ? "low_stock"
          : balances.some((balance) => balance.max_stock_level !== null && balance.quantity_on_hand > balance.max_stock_level)
            ? "overstocked"
            : "in_stock"

  return { ...totals, status }
}

function SectionCard({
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
    <EnterpriseSection title={title} icon={Icon} action={action} className={cn("border bg-background p-4", className)}>
      {children}
    </EnterpriseSection>
  )
}

function DetailField({
  label,
  value,
  mono = false,
}: {
  label: string
  value: ReactNode
  mono?: boolean
}) {
  return (
    <div className="min-w-0 space-y-1">
      <dt className="text-xs font-medium uppercase tracking-normal text-muted-foreground">{label}</dt>
      <dd className={cn("break-words text-sm font-medium text-foreground", mono && "font-mono text-xs")}>{value}</dd>
    </div>
  )
}

function CopyableValue({ label, value }: { label: string; value: string | null | undefined }) {
  const { toast } = useToast()
  const displayValue = formatText(value)
  const canCopy = displayValue !== EMPTY_VALUE

  const handleCopy = async () => {
    if (!canCopy) return
    await navigator.clipboard.writeText(displayValue)
    toast.success(`${label} copied`)
  }

  return (
    <div className="flex min-w-0 items-center gap-2">
      <span className="min-w-0 truncate font-mono text-xs">{displayValue}</span>
      {canCopy && (
        <Tooltip>
          <TooltipTrigger asChild>
            <Button
              type="button"
              variant="ghost"
              size="icon"
              className="h-7 w-7 shrink-0"
              aria-label={`Copy ${label}`}
              onClick={handleCopy}
            >
              <Clipboard className="h-3.5 w-3.5" />
            </Button>
          </TooltipTrigger>
          <TooltipContent>Copy {label}</TooltipContent>
        </Tooltip>
      )}
    </div>
  )
}

function StatusBadge({ status }: { status: ProductStatus }) {
  return <EnterpriseStatusBadge status={status} label={statusLabels[status]} />
}

function InventoryBadge({ status }: { status: InventoryStatus }) {
  return (
    <EnterpriseStatusBadge
      status={status === "in_stock" ? "active" : status}
      label={inventoryStatusLabels[status]}
    />
  )
}

function EmptyState({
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

function AnalysisList({ title, items }: { title: string; items: unknown }) {
  const normalizedItems = Array.isArray(items)
    ? items
        .map((item) => {
          if (typeof item === "string") return item
          if (item && typeof item === "object" && "label" in item && typeof item.label === "string") {
            return item.label
          }
          if (item && typeof item === "object" && "title" in item && typeof item.title === "string") {
            return item.title
          }
          return null
        })
        .filter((item): item is string => Boolean(item))
    : []

  return (
    <div className="rounded-lg border bg-background p-4">
      <h3 className="text-sm font-semibold">{title}</h3>
      {normalizedItems.length > 0 ? (
        <ul className="mt-3 space-y-2 text-sm text-muted-foreground">
          {normalizedItems.map((item, index) => (
            <li key={`${title}-${index}`} className="leading-5">
              {item}
            </li>
          ))}
        </ul>
      ) : (
        <p className="mt-3 text-sm text-muted-foreground">{EMPTY_VALUE}</p>
      )}
    </div>
  )
}

function ProductDetailSkeleton() {
  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
        <div className="space-y-3">
          <Skeleton className="h-5 w-32" />
          <Skeleton className="h-8 w-80 max-w-full" />
          <Skeleton className="h-5 w-56" />
        </div>
        <div className="flex gap-2">
          <Skeleton className="h-10 w-24" />
          <Skeleton className="h-10 w-10" />
        </div>
      </div>
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-5">
        {Array.from({ length: 5 }).map((_, index) => (
          <Skeleton key={index} className="h-24 rounded-xl" />
        ))}
      </div>
      <div className="grid gap-6 xl:grid-cols-12">
        <div className="space-y-6 xl:col-span-8">
          <Skeleton className="h-72 rounded-xl" />
          <Skeleton className="h-56 rounded-xl" />
          <Skeleton className="h-72 rounded-xl" />
        </div>
        <div className="space-y-6 xl:col-span-4">
          <Skeleton className="h-56 rounded-xl" />
          <Skeleton className="h-56 rounded-xl" />
          <Skeleton className="h-56 rounded-xl" />
        </div>
      </div>
    </div>
  )
}

export default function ProductDetailPage() {
  const params = useParams()
  const router = useRouter()
  const id = params.id as string
  const [showDeleteDialog, setShowDeleteDialog] = useState(false)
  const [variantToDelete, setVariantToDelete] = useState<ProductVariant | null>(null)
  const [productAnalysis, setProductAnalysis] = useState<AgentAnalysisResult | null>(null)
  const { currentOrganization } = useOrganizationStore()
  const { toast } = useToast()

  const { data: product, isLoading, isError, refetch } = useProduct(id)
  const { data: prices, isLoading: isLoadingPrices, isError: isPricesError, refetch: refetchPrices } = useProductPrices(
    id,
    currentOrganization?.id || "",
    undefined
  )
  const { data: stockBalances, isLoading: isLoadingStock, isError: isStockError, refetch: refetchStock } = useStockBalances({
    organization_id: currentOrganization?.id || "",
    page_size: 100,
    product_id: id,
  })
  const deleteProductMutation = useDeleteProduct()
  const deleteVariantMutation = useDeleteVariant(product?.id)
  const analyzeProductMutation = useAgentAction()

  const inventorySummary = useMemo(
    () => summarizeInventory(product?.is_track_inventory ?? false, stockBalances?.items),
    [product?.is_track_inventory, stockBalances?.items]
  )
  const variants = product?.variants || []
  const primaryPrice = getPrimaryPrice(prices)
  const defaultCurrency = primaryPrice?.currency || prices?.[0]?.currency || "NGN"

  const handleDeleteProduct = () => {
    deleteProductMutation.mutate(id, {
      onSuccess: () => {
        router.push(CATALOG_ROUTES.PRODUCTS)
      },
    })
  }

  const handleDeleteVariant = () => {
    if (!variantToDelete) return
    deleteVariantMutation.mutate(variantToDelete.id, {
      onSuccess: () => setVariantToDelete(null),
    })
  }

  const handleAnalyzeProduct = async () => {
    if (!product) return

    try {
      const response = await analyzeProductMutation.mutateAsync({
        context: {
          domain: "catalog",
          resource: "product",
          action: "analyze_detail",
          resourceId: product.id,
          route: `/catalog/products/${product.id}`,
          routeId: "catalog.products.detail",
        },
        input: {
          product_id: product.id,
          visible_context: {
            sku: product.sku,
            name: product.name,
            status: product.status,
            product_type: product.product_type,
            category: product.category?.name ?? null,
            brand: product.brand,
            is_track_inventory: product.is_track_inventory,
            inventory_status: inventorySummary.status,
            available_stock: inventorySummary.available,
            variant_count: variants.length,
            primary_price: primaryPrice?.price ?? null,
            currency: defaultCurrency,
          },
        },
        prompt: [
          "Analyze this catalog product detail workflow using the existing catalog agent.",
          "Return JSON only using this exact contract:",
          '{"status":"success","type":"analysis","resource":"product","summary":"...","data":{"strengths":[],"risks":[],"next_actions":[]},"recommendations":[]}',
          "Ground the analysis in the product_id and visible context.",
          "Do not invent prices, inventory records, category IDs, or unsupported actions.",
        ].join("\n"),
      })

      if (response.result.type !== "analysis") {
        toast.error("AI analysis unavailable", response.result.message || "The agent did not return product analysis.")
        return
      }

      setProductAnalysis(response.result)
      toast.success("AI analysis ready")
    } catch (error) {
      toast.error("AI analysis failed", error)
    }
  }

  if (isLoading) {
    return <ProductDetailSkeleton />
  }

  if (isError || !product) {
    return (
      <EnterprisePage>
        <EnterpriseErrorState title="Unable to load product" onRetry={() => refetch()} />
        <div>
          <Button variant="outline" asChild>
            <Link href={CATALOG_ROUTES.PRODUCTS}>Back to Products</Link>
          </Button>
        </div>
      </EnterprisePage>
    )
  }

  const stockRows = stockBalances?.items || []

  return (
    <TooltipProvider delayDuration={200}>
      <EnterprisePage>
        <EnterprisePageHeader
          eyebrow="Catalog Product"
          title={product.name}
          description={`${product.sku} · ${product.category?.name || "Uncategorized"}${product.brand ? ` · ${product.brand}` : ""}`}
          icon={Package}
          actions={
            <>
              <Button
                type="button"
                variant="outline"
                onClick={handleAnalyzeProduct}
                disabled={analyzeProductMutation.isPending}
                loading={analyzeProductMutation.isPending}
              >
                <Sparkles className="mr-2 h-4 w-4" />
                {analyzeProductMutation.isPending ? "Analyzing..." : "Analyze Product"}
              </Button>
              <Button asChild>
                <Link href={CATALOG_ROUTES.PRODUCT_EDIT(product.id)}>
                  <Edit className="mr-2 h-4 w-4" />
                  Edit Product
                </Link>
              </Button>
              <DropdownMenu>
                <DropdownMenuTrigger asChild>
                  <Button variant="outline" aria-label="Open product actions">
                    <MoreHorizontal className="mr-2 h-4 w-4" />
                    More
                  </Button>
                </DropdownMenuTrigger>
                <DropdownMenuContent align="end" className="w-48">
                  <DropdownMenuItem asChild>
                    <Link href={CATALOG_ROUTES.VARIANT_CREATE(product.id)}>
                      <Plus className="mr-2 h-4 w-4" />
                      Add Variant
                    </Link>
                  </DropdownMenuItem>
                  <DropdownMenuItem asChild>
                    <Link href={CATALOG_ROUTES.PRICE_LISTS}>
                      <DollarSign className="mr-2 h-4 w-4" />
                      Add Price
                    </Link>
                  </DropdownMenuItem>
                  <DropdownMenuItem asChild>
                    <Link href={INVENTORY_ROUTES.BALANCES}>
                      <Warehouse className="mr-2 h-4 w-4" />
                      Adjust Inventory
                    </Link>
                  </DropdownMenuItem>
                  <DropdownMenuSeparator />
                  <DropdownMenuItem className="text-destructive" onClick={() => setShowDeleteDialog(true)}>
                    <Trash2 className="mr-2 h-4 w-4" />
                    Delete Product
                  </DropdownMenuItem>
                </DropdownMenuContent>
              </DropdownMenu>
            </>
          }
        />

        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex flex-wrap items-center gap-2">
            <StatusBadge status={product.status} />
            <Badge variant="outline">{productTypeLabels[product.product_type]}</Badge>
            {product.is_track_inventory && (
              <EnterpriseStatusBadge status="active" label="Tracked Inventory" />
            )}
          </div>
          <Button
            variant="ghost"
            className="w-fit px-0"
            onClick={() => router.push(CATALOG_ROUTES.PRODUCTS)}
          >
            <ArrowLeft className="mr-2 h-4 w-4" />
            Back to Products
          </Button>
        </div>

        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-5">
          <EnterpriseMetric label="Selling Price" value={formatMoney(primaryPrice?.price, defaultCurrency)} icon={DollarSign} />
          <EnterpriseMetric label="Cost Price" value={formatMoney(primaryPrice?.cost_price, defaultCurrency)} icon={DollarSign} />
          <EnterpriseMetric
            label="Available Stock"
            value={product.is_track_inventory && !isLoadingStock ? inventorySummary.available.toLocaleString() : EMPTY_VALUE}
            icon={Warehouse}
          />
          <EnterpriseMetric label="Variants" value={variants.length.toLocaleString()} icon={Layers} />
          <EnterpriseMetric label="Inventory Status" value={<InventoryBadge status={inventorySummary.status} />} icon={Boxes} />
        </div>

        {productAnalysis && (
          <SectionCard title="Catalog Intelligence" icon={Sparkles}>
            <div className="space-y-4">
              {productAnalysis.summary && (
                <p className="text-sm leading-6 text-muted-foreground">{productAnalysis.summary}</p>
              )}
              <div className="grid gap-4 md:grid-cols-3">
                <AnalysisList title="Strengths" items={productAnalysis.data.strengths} />
                <AnalysisList title="Risks" items={productAnalysis.data.risks} />
                <AnalysisList title="Next Actions" items={productAnalysis.data.next_actions} />
              </div>
            </div>
          </SectionCard>
        )}

        <div className="grid gap-6 xl:grid-cols-12">
          <main className="space-y-6 xl:col-span-8">
            <SectionCard title="Product Overview" icon={Package}>
              <dl className="grid gap-4 sm:grid-cols-2">
                <DetailField label="Product Type" value={productTypeLabels[product.product_type]} />
                <DetailField label="Category" value={product.category?.name || "Uncategorized"} />
                <DetailField label="Brand" value={formatText(product.brand)} />
                <DetailField label="Manufacturer" value={formatText(product.manufacturer)} />
                <DetailField label="Unit" value={formatText(product.unit)} />
                <DetailField label="Barcode" value={formatText(product.barcode)} mono />
                <DetailField label="Weight" value={formatWeight(product.weight, product.weight_unit)} />
                <DetailField label="Virtual / Digital" value={product.is_virtual ? "Virtual" : "Physical fulfillment"} />
              </dl>
            </SectionCard>

            <SectionCard title="Description" icon={FileText}>
              {product.description || product.short_description ? (
                <div className="space-y-5">
                  <div>
                    <h3 className="text-sm font-semibold">Description</h3>
                    <p className="mt-2 max-w-3xl whitespace-pre-wrap text-sm leading-6 text-muted-foreground">
                      {product.description || EMPTY_VALUE}
                    </p>
                  </div>
                  <div>
                    <h3 className="text-sm font-semibold">Short Description</h3>
                    <p className="mt-2 max-w-3xl text-sm leading-6 text-muted-foreground">
                      {product.short_description || EMPTY_VALUE}
                    </p>
                  </div>
                </div>
              ) : (
                <EmptyState
                  icon={FileText}
                  title="No description available"
                  description="Add a customer-facing description and internal summary for this product."
                  action={
                    <Button variant="outline" size="sm" asChild>
                      <Link href={CATALOG_ROUTES.PRODUCT_EDIT(product.id)}>Edit Product</Link>
                    </Button>
                  }
                />
              )}
            </SectionCard>

            <SectionCard
              title="Variants"
              icon={Layers}
              action={
                <Button size="sm" asChild>
                  <Link href={CATALOG_ROUTES.VARIANT_CREATE(product.id)}>
                    <Plus className="mr-2 h-4 w-4" />
                    Add Variant
                  </Link>
                </Button>
              }
            >
              {variants.length === 0 ? (
                <EmptyState
                  icon={Layers}
                  title="No variants have been created for this product."
                  description="Create variants for sizes, colors, configurations, or sellable product options."
                  action={
                    <Button size="sm" asChild>
                      <Link href={CATALOG_ROUTES.VARIANT_CREATE(product.id)}>Add Variant</Link>
                    </Button>
                  }
                />
              ) : (
                <EnterpriseTableSurface>
                  <Table>
                    <TableHeader>
                      <TableRow>
                        <TableHead className="min-w-48">Variant</TableHead>
                        <TableHead>SKU</TableHead>
                        <TableHead className="min-w-56">Attributes</TableHead>
                        <TableHead>Price Adjustment</TableHead>
                        <TableHead>Cost</TableHead>
                        <TableHead>Weight</TableHead>
                        <TableHead>Status</TableHead>
                        <TableHead className="w-12 text-right">Actions</TableHead>
                      </TableRow>
                    </TableHeader>
                    <TableBody>
                      {variants.map((variant) => (
                        <TableRow key={variant.id}>
                          <TableCell className="font-medium">{variant.name}</TableCell>
                          <TableCell className="font-mono text-xs">{variant.sku}</TableCell>
                          <TableCell>
                            {Object.keys(variant.attributes || {}).length > 0 ? (
                              <div className="flex flex-wrap gap-1.5">
                                {Object.entries(variant.attributes).map(([key, value]) => (
                                  <Badge key={key} variant="outline" className="font-normal">
                                    {formatAttributeValue(key, value)}
                                  </Badge>
                                ))}
                              </div>
                            ) : (
                              EMPTY_VALUE
                            )}
                          </TableCell>
                          <TableCell>{formatMoney(variant.price_adjustment, defaultCurrency)}</TableCell>
                          <TableCell>{formatMoney(variant.cost_price, defaultCurrency)}</TableCell>
                          <TableCell>{formatWeight(variant.weight, product.weight_unit)}</TableCell>
                          <TableCell>
                          <EnterpriseStatusBadge status={variant.is_active ? "active" : "inactive"} label={variant.is_active ? "Active" : "Inactive"} />
                          </TableCell>
                          <TableCell className="text-right">
                            <DropdownMenu>
                              <DropdownMenuTrigger asChild>
                                <Button variant="ghost" size="icon" aria-label={`Actions for ${variant.name}`}>
                                  <MoreHorizontal className="h-4 w-4" />
                                </Button>
                              </DropdownMenuTrigger>
                              <DropdownMenuContent align="end">
                                <DropdownMenuItem asChild>
                                  <Link href={CATALOG_ROUTES.VARIANT_EDIT(variant.id, product.id)}>
                                    <Edit className="mr-2 h-4 w-4" />
                                    Edit
                                  </Link>
                                </DropdownMenuItem>
                                <DropdownMenuItem className="text-destructive" onClick={() => setVariantToDelete(variant)}>
                                  <Trash2 className="mr-2 h-4 w-4" />
                                  Delete
                                </DropdownMenuItem>
                              </DropdownMenuContent>
                            </DropdownMenu>
                          </TableCell>
                        </TableRow>
                      ))}
                    </TableBody>
                  </Table>
                </EnterpriseTableSurface>
              )}
            </SectionCard>

            <SectionCard title="Pricing" icon={DollarSign}>
              {isLoadingPrices ? (
                <div className="space-y-3">
                  {Array.from({ length: 3 }).map((_, index) => (
                    <Skeleton key={index} className="h-14 w-full" />
                  ))}
                </div>
              ) : isPricesError ? (
                <EnterpriseErrorState title="Unable to load product pricing" onRetry={() => refetchPrices()} />
              ) : !prices || prices.length === 0 ? (
                <EmptyState
                  icon={DollarSign}
                  title="No prices have been assigned to this product."
                  description="Add this product to a price list to make selling, compare-at, and cost values visible."
                  action={
                    <Button variant="outline" size="sm" asChild>
                      <Link href={CATALOG_ROUTES.PRICE_LISTS}>Add Price</Link>
                    </Button>
                  }
                />
              ) : (
                <EnterpriseTableSurface>
                  <Table>
                    <TableHeader>
                      <TableRow>
                        <TableHead className="min-w-44">Price List</TableHead>
                        <TableHead>Currency</TableHead>
                        <TableHead>Selling Price</TableHead>
                        <TableHead>Compare At</TableHead>
                        <TableHead>Cost</TableHead>
                        <TableHead>Quantity Range</TableHead>
                        <TableHead>Status</TableHead>
                      </TableRow>
                    </TableHeader>
                    <TableBody>
                      {prices.map((price) => (
                        <TableRow key={`${price.price_list_id}-${price.variant_id || "base"}-${price.min_quantity}`}>
                          <TableCell className="font-medium">{price.price_list_name}</TableCell>
                          <TableCell>{price.currency}</TableCell>
                          <TableCell>{formatMoney(price.price, price.currency)}</TableCell>
                          <TableCell>{formatMoney(price.compare_at_price, price.currency)}</TableCell>
                          <TableCell>{formatMoney(price.cost_price, price.currency)}</TableCell>
                          <TableCell>{formatQuantityRange(price.min_quantity, price.max_quantity)}</TableCell>
                          <TableCell>
                            <EnterpriseStatusBadge status="active" label="Active" />
                          </TableCell>
                        </TableRow>
                      ))}
                    </TableBody>
                  </Table>
                </EnterpriseTableSurface>
              )}
            </SectionCard>

            <SectionCard title="Inventory" icon={Warehouse}>
              {isLoadingStock ? (
                <div className="space-y-3">
                  <Skeleton className="h-20 w-full" />
                  <Skeleton className="h-20 w-full" />
                </div>
              ) : isStockError ? (
                <EnterpriseErrorState title="Unable to load inventory records" onRetry={() => refetchStock()} />
              ) : !product.is_track_inventory ? (
                <EmptyState
                  icon={Warehouse}
                  title="Inventory tracking is disabled."
                  description="This product is not configured for stock tracking."
                />
              ) : stockRows.length === 0 ? (
                <EmptyState
                  icon={Warehouse}
                  title="No inventory records are available."
                  description="Configure inventory balances before stock levels can be reported."
                  action={
                    <Button variant="outline" size="sm" asChild>
                      <Link href={INVENTORY_ROUTES.BALANCES}>Configure Inventory</Link>
                    </Button>
                  }
                />
              ) : (
                <div className="space-y-4">
                  <dl className="grid gap-4 sm:grid-cols-4">
                    <DetailField label="On Hand" value={inventorySummary.onHand.toLocaleString()} />
                    <DetailField label="Reserved" value={inventorySummary.reserved.toLocaleString()} />
                    <DetailField label="Available" value={inventorySummary.available.toLocaleString()} />
                    <DetailField label="Ordered" value={inventorySummary.ordered.toLocaleString()} />
                  </dl>
                  <EnterpriseTableSurface>
                    <Table>
                      <TableHeader>
                        <TableRow>
                          <TableHead>Warehouse</TableHead>
                          <TableHead>Variant</TableHead>
                          <TableHead>On Hand</TableHead>
                          <TableHead>Reserved</TableHead>
                          <TableHead>Available</TableHead>
                          <TableHead>Reorder Point</TableHead>
                          <TableHead>Maximum</TableHead>
                        </TableRow>
                      </TableHeader>
                      <TableBody>
                        {stockRows.map((balance) => (
                          <TableRow key={balance.id}>
                            <TableCell className="font-medium">{balance.warehouse_name || balance.warehouse_id}</TableCell>
                            <TableCell>{balance.variant_name || "Default product"}</TableCell>
                            <TableCell>{balance.quantity_on_hand.toLocaleString()}</TableCell>
                            <TableCell>{balance.quantity_reserved.toLocaleString()}</TableCell>
                            <TableCell>{balance.quantity_available.toLocaleString()}</TableCell>
                            <TableCell>{balance.reorder_point?.toLocaleString() || EMPTY_VALUE}</TableCell>
                            <TableCell>{balance.max_stock_level?.toLocaleString() || EMPTY_VALUE}</TableCell>
                          </TableRow>
                        ))}
                      </TableBody>
                    </Table>
                  </EnterpriseTableSurface>
                </div>
              )}
            </SectionCard>
          </main>

          <aside className="space-y-6 xl:col-span-4">
            <SectionCard title="Product Identity" icon={Barcode}>
              <dl className="space-y-4">
                <DetailField label="SKU" value={<CopyableValue label="SKU" value={product.sku} />} />
                <DetailField label="Barcode" value={<CopyableValue label="barcode" value={product.barcode} />} />
                <DetailField label="GTIN" value={<CopyableValue label="GTIN" value={product.gtin} />} />
                <DetailField label="Manufacturer Part Number" value={<CopyableValue label="MPN" value={product.manufacturer_part_number} />} />
                <DetailField label="External Reference" value={<CopyableValue label="external reference" value={product.external_reference} />} />
              </dl>
            </SectionCard>

            <SectionCard title="Classification" icon={Tags}>
              <dl className="grid gap-4">
                <DetailField label="Category" value={product.category?.name || "Uncategorized"} />
                <DetailField label="Product Type" value={productTypeLabels[product.product_type]} />
                <DetailField label="Brand" value={formatText(product.brand)} />
                <DetailField label="Manufacturer" value={formatText(product.manufacturer)} />
                <DetailField label="Country of Origin" value={formatCountry(product.country_of_origin)} />
                <DetailField label="HS Code" value={formatText(product.hs_code)} mono />
                <DetailField label="Unit" value={formatText(product.unit)} />
              </dl>
            </SectionCard>

            <SectionCard title="Inventory Policy" icon={Boxes}>
              <dl className="grid gap-4 sm:grid-cols-2 xl:grid-cols-1 2xl:grid-cols-2">
                <DetailField label="Tracked" value={formatBool(product.is_track_inventory)} />
                <DetailField label="Status" value={<InventoryBadge status={inventorySummary.status} />} />
                <DetailField label="Current Stock" value={product.is_track_inventory && !isLoadingStock ? inventorySummary.onHand.toLocaleString() : EMPTY_VALUE} />
                <DetailField label="Available" value={product.is_track_inventory && !isLoadingStock ? inventorySummary.available.toLocaleString() : EMPTY_VALUE} />
                <DetailField label="Reserved" value={product.is_track_inventory && !isLoadingStock ? inventorySummary.reserved.toLocaleString() : EMPTY_VALUE} />
                <DetailField label="Reorder Point" value={product.reorder_point?.toLocaleString() || EMPTY_VALUE} />
                <DetailField label="Minimum" value={product.min_stock_level?.toLocaleString() || EMPTY_VALUE} />
                <DetailField label="Maximum" value={product.max_stock_level?.toLocaleString() || EMPTY_VALUE} />
              </dl>
            </SectionCard>

            <SectionCard title="Tax & Compliance" icon={ShieldCheck}>
              <dl className="grid gap-4 sm:grid-cols-2 xl:grid-cols-1 2xl:grid-cols-2">
                <DetailField label="Taxable" value={formatBool(product.is_taxable)} />
                <DetailField label="Tax Rate" value={formatPercent(product.tax_rate)} />
                <DetailField label="HS Code" value={formatText(product.hs_code)} mono />
                <DetailField label="Country of Origin" value={formatCountry(product.country_of_origin)} />
                <DetailField label="Product Type" value={productTypeLabels[product.product_type]} />
                <DetailField label="Virtual / Digital" value={product.is_virtual ? "Yes" : "No"} />
              </dl>
            </SectionCard>

            <SectionCard title="Lifecycle" icon={CheckCircle2}>
              <dl className="grid gap-4 sm:grid-cols-2 xl:grid-cols-1 2xl:grid-cols-2">
                <DetailField label="Status" value={<StatusBadge status={product.status} />} />
                <DetailField label="Published" value={formatDateValue(product.published_at)} />
                <DetailField label="Discontinued" value={product.discontinued_at ? formatDateValue(product.discontinued_at) : "Not discontinued"} />
                <DetailField label="Created" value={formatDateValue(product.created_at)} />
                <DetailField label="Last Updated" value={formatDateValue(product.updated_at)} />
                <DetailField label="Deleted" value={product.deleted_at ? formatDateValue(product.deleted_at) : "Not deleted"} />
              </dl>
            </SectionCard>

            <SectionCard title="Physical Profile" icon={Scale}>
              <dl className="grid gap-4">
                <DetailField label="Weight" value={formatWeight(product.weight, product.weight_unit)} />
                <DetailField label="Dimensions" value={product.dimensions ? JSON.stringify(product.dimensions) : EMPTY_VALUE} />
              </dl>
            </SectionCard>
          </aside>
        </div>

        <AlertDialog open={showDeleteDialog} onOpenChange={setShowDeleteDialog}>
          <AlertDialogContent>
            <AlertDialogHeader>
              <AlertDialogTitle>Delete Product</AlertDialogTitle>
              <AlertDialogDescription>
                This action cannot be undone. This will permanently delete the product and all its variants.
              </AlertDialogDescription>
            </AlertDialogHeader>
            <AlertDialogFooter>
              <AlertDialogCancel>Cancel</AlertDialogCancel>
              <AlertDialogAction
                onClick={handleDeleteProduct}
                className="bg-destructive text-destructive-foreground hover:bg-destructive/90"
              >
                {deleteProductMutation.isPending ? "Deleting..." : "Delete"}
              </AlertDialogAction>
            </AlertDialogFooter>
          </AlertDialogContent>
        </AlertDialog>

        <AlertDialog open={!!variantToDelete} onOpenChange={() => setVariantToDelete(null)}>
          <AlertDialogContent>
            <AlertDialogHeader>
              <AlertDialogTitle>Delete Variant</AlertDialogTitle>
              <AlertDialogDescription>
                This action cannot be undone. This will permanently delete the variant
                {variantToDelete ? ` "${variantToDelete.name}"` : ""}.
              </AlertDialogDescription>
            </AlertDialogHeader>
            <AlertDialogFooter>
              <AlertDialogCancel>Cancel</AlertDialogCancel>
              <AlertDialogAction
                onClick={handleDeleteVariant}
                className="bg-destructive text-destructive-foreground hover:bg-destructive/90"
              >
                {deleteVariantMutation.isPending ? "Deleting..." : "Delete"}
              </AlertDialogAction>
            </AlertDialogFooter>
          </AlertDialogContent>
        </AlertDialog>
      </EnterprisePage>
    </TooltipProvider>
  )
}
