"use client"

import { useState } from "react"
import Link from "next/link"
import { useRouter } from "next/navigation"
import { Package, Edit, Trash2, MoreHorizontal, Search, Sparkles, Eye } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Checkbox } from "@/components/ui/checkbox"
import { Skeleton } from "@/components/ui/skeleton"
import {
  EnterpriseEmptyState,
  EnterpriseErrorState,
  EnterpriseSection,
  EnterpriseStatusBadge,
  EnterpriseTableSurface,
  EnterpriseToolbar,
} from "@/components/shared/enterprise-ui"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table"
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
import { useProducts, useDeleteProduct } from "@/features/catalog/hooks"
import { PRODUCT_STATUSES, CATALOG_ROUTES } from "@/features/catalog/constants"
import { useCategories } from "@/features/catalog/hooks"
import { useAgentAction, type AgentAnalysisResult } from "@/features/ai"
import { cn } from "@/lib/utils"
import { useDebounce, useToast } from "@/hooks"

interface ProductListProps {
  organizationId: string
  className?: string
}

function ProductAnalysisColumn({ title, items }: { title: string; items: unknown }) {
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
    <div>
      <h4 className="text-xs font-semibold uppercase tracking-normal text-muted-foreground">{title}</h4>
      {normalizedItems.length > 0 ? (
        <ul className="mt-2 space-y-1 text-sm text-muted-foreground">
          {normalizedItems.map((item, index) => (
            <li key={`${title}-${index}`}>{item}</li>
          ))}
        </ul>
      ) : (
        <p className="mt-2 text-sm text-muted-foreground">—</p>
      )}
    </div>
  )
}

export function ProductList({ organizationId, className }: ProductListProps) {
  const router = useRouter()
  const { toast } = useToast()
  const [page, setPage] = useState(1)
  const [deleteId, setDeleteId] = useState<string | null>(null)
  const [status, setStatus] = useState<string>("all")
  const [categoryId, setCategoryId] = useState<string>("all")
  const [search, setSearch] = useState("")
  const [selectedProductIds, setSelectedProductIds] = useState<Set<string>>(new Set())
  const [selectionAnalysis, setSelectionAnalysis] = useState<AgentAnalysisResult | null>(null)
  const debouncedSearch = useDebounce(search, 300)
  const pageSize = 20

  const { data: productsData, isLoading, isError, refetch } = useProducts(
    organizationId,
    page,
    pageSize,
    status === "all" ? undefined : status,
    categoryId === "all" ? undefined : categoryId,
    debouncedSearch || undefined
  )
  const { data: categoriesData } = useCategories(organizationId, 1, 100)
  const deleteMutation = useDeleteProduct()
  const analyzeSelectedMutation = useAgentAction()

  const products = productsData?.items || []
  const totalPages = productsData?.pages || 1
  const categories = categoriesData?.items || []
  const selectedCount = selectedProductIds.size

  const handleDelete = () => {
    if (deleteId) {
      deleteMutation.mutate(deleteId, {
        onSuccess: () => setDeleteId(null),
      })
    }
  }

  const toggleSelectedProduct = (productId: string, checked: boolean) => {
    setSelectedProductIds((current) => {
      const next = new Set(current)
      if (checked) {
        next.add(productId)
      } else {
        next.delete(productId)
      }
      return next
    })
  }

  const handleAnalyzeSelected = async () => {
    const selectedIds = Array.from(selectedProductIds)

    if (selectedIds.length === 0) {
      toast.error("Select products first", "Choose one or more products to analyze.")
      return
    }

    try {
      const response = await analyzeSelectedMutation.mutateAsync({
        context: {
          domain: "catalog",
          resource: "product",
          action: "analyze_selected",
          route: "/catalog/products",
          routeId: "catalog.products",
          selectedResourceIds: selectedIds,
        },
        input: {
          selected_product_ids: selectedIds,
          visible_filters: {
            status: status === "all" ? null : status,
            category_id: categoryId === "all" ? null : categoryId,
            search: debouncedSearch || null,
          },
        },
        prompt: [
          "Analyze the selected catalog products using their IDs.",
          "Return JSON only using this exact contract:",
          '{"status":"success","type":"analysis","resource":"product","summary":"...","data":{"patterns":[],"risks":[],"next_actions":[]},"recommendations":[]}',
          "Use selected IDs as references only. Backend tools must retrieve authoritative product records.",
        ].join("\n"),
      })

      if (response.result.type !== "analysis") {
        toast.error("AI analysis unavailable", response.result.message || "The agent did not return selected product analysis.")
        return
      }

      setSelectionAnalysis(response.result)
      toast.success("Selected products analyzed")
    } catch (error) {
      toast.error("AI analysis failed", error)
    }
  }

  if (isLoading) {
    return (
      <div className={cn("space-y-4", className)}>
        <div className="flex gap-3">
          <Skeleton className="h-10 flex-1" />
          <Skeleton className="h-10 w-36" />
          <Skeleton className="h-10 w-36" />
        </div>
        <Skeleton className="h-80 w-full" />
      </div>
    )
  }

  if (isError) {
    return <EnterpriseErrorState title="Failed to load products" onRetry={() => refetch()} />
  }

  return (
    <div className={cn("space-y-4", className)}>
      <EnterpriseToolbar>
        <div className="relative flex-1">
          <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
          <Input
            placeholder="Search products..."
            className="pl-9"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </div>
        <Select
          value={status}
          onValueChange={(value) => {
            setStatus(value)
            setPage(1)
          }}
        >
          <SelectTrigger className="w-full sm:w-36">
            <SelectValue placeholder="All Status" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">All Status</SelectItem>
            {PRODUCT_STATUSES.map((s) => (
              <SelectItem key={s.value} value={s.value}>
                {s.label}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
        <Select
          value={categoryId}
          onValueChange={(value) => {
            setCategoryId(value)
            setPage(1)
          }}
        >
          <SelectTrigger className="w-full sm:w-44">
            <SelectValue placeholder="All Categories" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">All Categories</SelectItem>
            {categories.map((cat) => (
              <SelectItem key={cat.id} value={cat.id}>
                {cat.name}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
        <Button
          type="button"
          variant="outline"
          onClick={handleAnalyzeSelected}
          disabled={selectedCount === 0 || analyzeSelectedMutation.isPending}
          loading={analyzeSelectedMutation.isPending}
        >
          <Sparkles className="mr-2 h-4 w-4" />
          {analyzeSelectedMutation.isPending ? "Analyzing..." : `Analyze Selected${selectedCount > 0 ? ` (${selectedCount})` : ""}`}
        </Button>
      </EnterpriseToolbar>

      {selectionAnalysis && (
        <EnterpriseSection className="rounded-md border bg-background p-4">
          <div className="space-y-3">
            <div className="flex items-center gap-2">
              <Sparkles className="h-4 w-4 text-primary" />
              <h3 className="text-sm font-semibold">Selected Product Analysis</h3>
            </div>
            {selectionAnalysis.summary && (
              <p className="text-sm text-muted-foreground">{selectionAnalysis.summary}</p>
            )}
            <div className="grid gap-3 md:grid-cols-3">
              <ProductAnalysisColumn title="Patterns" items={selectionAnalysis.data.patterns} />
              <ProductAnalysisColumn title="Risks" items={selectionAnalysis.data.risks} />
              <ProductAnalysisColumn title="Next Actions" items={selectionAnalysis.data.next_actions} />
            </div>
          </div>
        </EnterpriseSection>
      )}

      {products.length === 0 ? (
        <EnterpriseEmptyState
          icon={Package}
          title="No products found"
          description={search || status !== "all" || categoryId !== "all" ? "Try adjusting your filters." : "Create the first product in this catalog."}
          action={
            !search && status === "all" && categoryId === "all" ? (
              <Button asChild>
                <Link href={CATALOG_ROUTES.PRODUCT_CREATE}>Create Product</Link>
              </Button>
            ) : undefined
          }
        />
      ) : (
        <>
          <EnterpriseTableSurface>
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead className="w-10">
                    <span className="sr-only">Select</span>
                  </TableHead>
                  <TableHead>Product</TableHead>
                  <TableHead>Status</TableHead>
                  <TableHead>Category</TableHead>
                  <TableHead>Type</TableHead>
                  <TableHead>Inventory</TableHead>
                  <TableHead className="text-right">Actions</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {products.map((product) => (
                  <TableRow
                    key={product.id}
                    className="cursor-pointer"
                    onClick={() => router.push(CATALOG_ROUTES.PRODUCT_DETAIL(product.id))}
                  >
                    <TableCell onClick={(event) => event.stopPropagation()}>
                      <Checkbox
                        checked={selectedProductIds.has(product.id)}
                        aria-label={`Select ${product.name}`}
                        onCheckedChange={(checked) => toggleSelectedProduct(product.id, checked === true)}
                      />
                    </TableCell>
                    <TableCell>
                      <div className="min-w-0">
                        <p className="font-medium text-foreground">{product.name}</p>
                        <p className="font-mono text-xs text-muted-foreground">{product.sku}</p>
                      </div>
                    </TableCell>
                    <TableCell>
                      <EnterpriseStatusBadge status={product.status} />
                    </TableCell>
                    <TableCell className="text-muted-foreground">{product.category?.name || "Uncategorized"}</TableCell>
                    <TableCell className="capitalize text-muted-foreground">{product.product_type}</TableCell>
                    <TableCell>
                      <EnterpriseStatusBadge status={product.is_track_inventory ? "active" : "inactive"} label={product.is_track_inventory ? "Tracked" : "Not Tracked"} />
                    </TableCell>
                    <TableCell className="text-right" onClick={(event) => event.stopPropagation()}>
                      <DropdownMenu>
                        <DropdownMenuTrigger asChild>
                          <Button variant="ghost" size="icon" aria-label={`Actions for ${product.name}`}>
                            <MoreHorizontal className="h-4 w-4" />
                          </Button>
                        </DropdownMenuTrigger>
                        <DropdownMenuContent align="end">
                          <DropdownMenuItem onClick={() => router.push(CATALOG_ROUTES.PRODUCT_DETAIL(product.id))}>
                            <Eye className="mr-2 h-4 w-4" />
                            View Details
                          </DropdownMenuItem>
                          <DropdownMenuItem onClick={() => router.push(CATALOG_ROUTES.PRODUCT_EDIT(product.id))}>
                            <Edit className="mr-2 h-4 w-4" />
                            Edit
                          </DropdownMenuItem>
                          <DropdownMenuItem className="text-destructive" onClick={() => setDeleteId(product.id)}>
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

          {totalPages > 1 && (
            <div className="flex items-center justify-between gap-2 border-t pt-3">
              <span className="text-sm text-muted-foreground">
                Page {page} of {totalPages}
              </span>
              <div className="flex gap-2">
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => setPage(page - 1)}
                  disabled={page <= 1}
                >
                  Previous
                </Button>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => setPage(page + 1)}
                  disabled={page >= totalPages}
                >
                  Next
                </Button>
              </div>
            </div>
          )}
        </>
      )}

      <AlertDialog open={!!deleteId} onOpenChange={() => setDeleteId(null)}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Delete Product</AlertDialogTitle>
            <AlertDialogDescription>
              This action cannot be undone. This will permanently delete the product.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancel</AlertDialogCancel>
            <AlertDialogAction
              onClick={handleDelete}
              className="bg-destructive text-destructive-foreground hover:bg-destructive/90"
            >
              {deleteMutation.isPending ? "Deleting..." : "Delete"}
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  )
}
