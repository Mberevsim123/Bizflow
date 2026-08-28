import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { useRouter } from "next/navigation"
import { useToast } from "@/hooks"
import * as api from "./api"
import type {
  CreateCategoryRequest,
  UpdateCategoryRequest,
  CreateProductRequest,
  UpdateProductRequest,
  CreateVariantRequest,
  UpdateVariantRequest,
  CreatePriceListRequest,
  UpdatePriceListRequest,
  CreatePriceListEntryRequest,
  UpdatePriceListEntryRequest,
} from "./types"

// ===== Query Keys =====
export const catalogKeys = {
  all: ["catalog"] as const,
  categories: {
    all: ["catalog", "categories"] as const,
    tree: (organizationId: string) => [...catalogKeys.categories.all, "tree", organizationId] as const,
    lists: () => [...catalogKeys.categories.all, "list"] as const,
    list: (organizationId: string, page: number, pageSize: number, includeInactive: boolean, parentId?: string) =>
      [...catalogKeys.categories.lists(), organizationId, page, pageSize, includeInactive, parentId] as const,
    detail: (id: string) => [...catalogKeys.categories.all, "detail", id] as const,
  },
  products: {
    all: ["catalog", "products"] as const,
    lists: () => [...catalogKeys.products.all, "list"] as const,
    list: (organizationId: string, page: number, pageSize: number, status?: string, categoryId?: string, search?: string) =>
      [...catalogKeys.products.lists(), organizationId, page, pageSize, status, categoryId, search] as const,
    detail: (id: string) => [...catalogKeys.products.all, "detail", id] as const,
  },
  variants: {
    all: ["catalog", "variants"] as const,
    detail: (id: string) => [...catalogKeys.variants.all, "detail", id] as const,
  },
  priceLists: {
    all: ["catalog", "price-lists"] as const,
    lists: () => [...catalogKeys.priceLists.all, "list"] as const,
    list: (organizationId: string, page: number, pageSize: number, includeInactive: boolean) =>
      [...catalogKeys.priceLists.lists(), organizationId, page, pageSize, includeInactive] as const,
    detail: (id: string) => [...catalogKeys.priceLists.all, "detail", id] as const,
  },
  prices: {
    product: (productId: string, organizationId: string, variantId?: string) =>
      ["catalog", "prices", productId, organizationId, variantId] as const,
  },
}

// ===== Category Hooks =====

export function useCategoryTree(organizationId: string) {
  return useQuery({
    queryKey: catalogKeys.categories.tree(organizationId),
    queryFn: () => api.getCategoryTree(organizationId),
    enabled: !!organizationId,
  })
}

export function useCategories(
  organizationId: string,
  page: number = 1,
  pageSize: number = 20,
  includeInactive: boolean = false,
  parentId?: string
) {
  return useQuery({
    queryKey: catalogKeys.categories.list(organizationId, page, pageSize, includeInactive, parentId),
    queryFn: () => api.getCategories(organizationId, page, pageSize, includeInactive, parentId),
    enabled: !!organizationId,
  })
}

export function useCreateCategory() {
  const queryClient = useQueryClient()
  const { toast } = useToast()
  const router = useRouter()

  return useMutation({
    mutationFn: api.createCategory,
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: catalogKeys.categories.all })
      toast.success("Category created", `Category "${data.name}" has been created successfully`)
      router.push(`/catalog/categories/${data.id ?? ''}`)
    },
    onError: (error: Error) => {
      toast.error("Failed to create category", error.message)
    },
  })
}

export function useUpdateCategory() {
  const queryClient = useQueryClient()
  const { toast } = useToast()

  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: UpdateCategoryRequest }) =>
      api.updateCategory(id, data),
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: catalogKeys.categories.detail(data.id) })
      queryClient.invalidateQueries({ queryKey: catalogKeys.categories.all })
      toast.success("Category updated", `Category "${data.name}" has been updated successfully`)
    },
    onError: (error: Error) => {
      toast.error("Failed to update category", error.message)
    },
  })
}

export function useDeleteCategory() {
  const queryClient = useQueryClient()
  const { toast } = useToast()
  const router = useRouter()

  return useMutation({
    mutationFn: api.deleteCategory,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: catalogKeys.categories.all })
      toast.success("Category deleted", "Category has been deleted successfully")
      router.push("/catalog/categories")
    },
    onError: (error: Error) => {
      toast.error("Failed to delete category", error.message)
    },
  })
}

// ===== Product Hooks =====

export function useProducts(
  organizationId: string,
  page: number = 1,
  pageSize: number = 20,
  status?: string,
  categoryId?: string,
  search?: string
) {
  return useQuery({
    queryKey: catalogKeys.products.list(organizationId, page, pageSize, status, categoryId, search),
    queryFn: () => api.getProducts(organizationId, page, pageSize, status, categoryId, search),
    enabled: !!organizationId,
  })
}

export function useProduct(id: string) {
  return useQuery({
    queryKey: catalogKeys.products.detail(id),
    queryFn: () => api.getProduct(id),
    enabled: !!id,
  })
}

export function useCreateProduct() {
  const queryClient = useQueryClient()
  const { toast } = useToast()
  const router = useRouter()

  return useMutation({
    mutationFn: api.createProduct,
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: catalogKeys.products.all })
      toast.success("Product created", `Product "${data.name}" has been created successfully`)
      router.push(`/catalog/products/${data.id}`)
    },
    onError: (error: Error) => {
      toast.error("Failed to create product", error.message)
    },
  })
}

export function useUpdateProduct() {
  const queryClient = useQueryClient()
  const { toast } = useToast()

  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: UpdateProductRequest }) =>
      api.updateProduct(id, data),
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: catalogKeys.products.detail(data.id) })
      queryClient.invalidateQueries({ queryKey: catalogKeys.products.all })
      toast.success("Product updated", `Product "${data.name}" has been updated successfully`)
    },
    onError: (error: Error) => {
      toast.error("Failed to update product", error.message)
    },
  })
}

export function useDeleteProduct() {
  const queryClient = useQueryClient()
  const { toast } = useToast()
  const router = useRouter()

  return useMutation({
    mutationFn: api.deleteProduct,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: catalogKeys.products.all })
      toast.success("Product deleted", "Product has been deleted successfully")
      router.push("/catalog/products")
    },
    onError: (error: Error) => {
      toast.error("Failed to delete product", error.message)
    },
  })
}

// ===== Variant Hooks =====

export function useCreateVariant(productId: string) {
  const queryClient = useQueryClient()
  const { toast } = useToast()

  return useMutation({
    mutationFn: (data: CreateVariantRequest) => api.createVariant(productId, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: catalogKeys.products.detail(productId) })
      toast.success("Variant created", "Product variant has been created successfully")
    },
    onError: (error: Error) => {
      toast.error("Failed to create variant", error.message)
    },
  })
}

export function useUpdateVariant() {
  const queryClient = useQueryClient()
  const { toast } = useToast()

  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: UpdateVariantRequest }) =>
      api.updateVariant(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: catalogKeys.variants.all })
      toast.success("Variant updated", "Product variant has been updated successfully")
    },
    onError: (error: Error) => {
      toast.error("Failed to update variant", error.message)
    },
  })
}

export function useDeleteVariant() {
  const queryClient = useQueryClient()
  const { toast } = useToast()

  return useMutation({
    mutationFn: api.deleteVariant,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: catalogKeys.variants.all })
      toast.success("Variant deleted", "Product variant has been deleted successfully")
    },
    onError: (error: Error) => {
      toast.error("Failed to delete variant", error.message)
    },
  })
}

// ===== Price List Hooks =====

export function usePriceLists(
  organizationId: string,
  page: number = 1,
  pageSize: number = 20,
  includeInactive: boolean = false
) {
  return useQuery({
    queryKey: catalogKeys.priceLists.list(organizationId, page, pageSize, includeInactive),
    queryFn: () => api.getPriceLists(organizationId, page, pageSize, includeInactive),
    enabled: !!organizationId,
  })
}

export function usePriceList(id: string) {
  return useQuery({
    queryKey: catalogKeys.priceLists.detail(id),
    queryFn: () => api.getPriceList(id),
    enabled: !!id,
  })
}

export function useCreatePriceList() {
  const queryClient = useQueryClient()
  const { toast } = useToast()
  const router = useRouter()

  return useMutation({
    mutationFn: api.createPriceList,
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: catalogKeys.priceLists.all })
      toast.success("Price list created", `Price list "${data.name}" has been created successfully`)
      router.push(`/catalog/price-lists/${data.id}`)
    },
    onError: (error: Error) => {
      toast.error("Failed to create price list", error.message)
    },
  })
}

export function useUpdatePriceList() {
  const queryClient = useQueryClient()
  const { toast } = useToast()

  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: UpdatePriceListRequest }) =>
      api.updatePriceList(id, data),
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: catalogKeys.priceLists.detail(data.id) })
      queryClient.invalidateQueries({ queryKey: catalogKeys.priceLists.all })
      toast.success("Price list updated", `Price list "${data.name}" has been updated successfully`)
    },
    onError: (error: Error) => {
      toast.error("Failed to update price list", error.message)
    },
  })
}

export function useDeletePriceList() {
  const queryClient = useQueryClient()
  const { toast } = useToast()
  const router = useRouter()

  return useMutation({
    mutationFn: api.deletePriceList,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: catalogKeys.priceLists.all })
      toast.success("Price list deleted", "Price list has been deleted successfully")
      router.push("/catalog/price-lists")
    },
    onError: (error: Error) => {
      toast.error("Failed to delete price list", error.message)
    },
  })
}

// ===== Price List Entry Hooks =====

export function useCreatePriceListEntry(priceListId: string) {
  const queryClient = useQueryClient()
  const { toast } = useToast()

  return useMutation({
    mutationFn: (data: CreatePriceListEntryRequest) => api.createPriceListEntry(priceListId, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: catalogKeys.priceLists.detail(priceListId) })
      toast.success("Product added", "Product has been added to the price list")
    },
    onError: (error: Error) => {
      toast.error("Failed to add product", error.message)
    },
  })
}

export function useUpdatePriceListEntry() {
  const queryClient = useQueryClient()
  const { toast } = useToast()

  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: UpdatePriceListEntryRequest }) =>
      api.updatePriceListEntry(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: catalogKeys.priceLists.all })
      toast.success("Price list entry updated", "Price list entry has been updated successfully")
    },
    onError: (error: Error) => {
      toast.error("Failed to update price list entry", error.message)
    },
  })
}

export function useDeletePriceListEntry() {
  const queryClient = useQueryClient()
  const { toast } = useToast()

  return useMutation({
    mutationFn: api.deletePriceListEntry,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: catalogKeys.priceLists.all })
      toast.success("Price list entry deleted", "Price list entry has been deleted successfully")
    },
    onError: (error: Error) => {
      toast.error("Failed to delete price list entry", error.message)
    },
  })
}

export function useProductPrices(productId: string, organizationId: string, variantId?: string) {
  return useQuery({
    queryKey: catalogKeys.prices.product(productId, organizationId, variantId),
    queryFn: () => api.getProductPrices(productId, organizationId, variantId),
    enabled: !!productId && !!organizationId,
  })
}