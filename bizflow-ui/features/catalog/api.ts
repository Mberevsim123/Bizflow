import { apiClient } from "@/lib/api-client"
import { useOrganizationStore } from "@/stores"
import type {
  Category,
  CategoryTree,
  Product,
  ProductDetail,
  ProductVariant,
  PriceList,
  PriceListDetail,
  PriceListEntry,
  ProductPrice,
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
  ProductListParams,
} from "./types"
import type { PaginatedResponse } from "@/lib/api-types"

const BASE_PATH = "/catalog"

type CatalogPayload = object

function currentOrganizationId(): string {
  const organizationId = useOrganizationStore.getState().currentOrganization?.id
  if (!organizationId) {
    throw new Error("Select an organization before changing catalog records.")
  }
  return organizationId
}

function stripBlankValues<T extends CatalogPayload>(data: T): Partial<T> {
  return Object.fromEntries(
    Object.entries(data).filter(([, value]) => {
      if (value === undefined) return false
      if (typeof value === "string" && value.trim() === "") return false
      if (value && typeof value === "object" && !Array.isArray(value) && Object.keys(value).length === 0) return false
      return true
    })
  ) as Partial<T>
}

function withOrganization<T extends CatalogPayload>(data: T): Partial<T> & { organization_id: string } {
  return {
    ...stripBlankValues(data),
    organization_id: currentOrganizationId(),
  }
}

function paramsWithoutBlankValues(data: Record<string, unknown>): Record<string, unknown> {
  return stripBlankValues(data)
}

// ===== Category API Calls =====

export async function createCategory(data: CreateCategoryRequest): Promise<Category> {
  const response = await apiClient.post(`${BASE_PATH}/categories`, withOrganization(data))
  return response.data.data
}

export async function getCategoryTree(): Promise<CategoryTree[]> {
  const response = await apiClient.get(`${BASE_PATH}/categories/tree`)
  return response.data.data
}

export async function getCategory(id: string): Promise<Category> {
  const response = await apiClient.get(`${BASE_PATH}/categories/${id}`)
  return response.data.data
}

export async function getCategories(
  organizationId: string,
  page: number = 1,
  pageSize: number = 20,
  includeInactive: boolean = false,
  parentId?: string
): Promise<PaginatedResponse<Category>> {
  const response = await apiClient.get(`${BASE_PATH}/categories`, {
    params: paramsWithoutBlankValues({
      page,
      page_size: pageSize,
      include_inactive: includeInactive,
      parent_id: parentId,
    }),
  })
  return response.data.data
}

export async function updateCategory(id: string, data: UpdateCategoryRequest): Promise<Category> {
  const response = await apiClient.patch(`${BASE_PATH}/categories/${id}`, stripBlankValues(data))
  return response.data.data
}

export async function deleteCategory(id: string): Promise<void> {
  await apiClient.delete(`${BASE_PATH}/categories/${id}`)
}

// ===== Product API Calls =====

export async function createProduct(data: CreateProductRequest): Promise<Product> {
  const response = await apiClient.post(`${BASE_PATH}/products`, withOrganization(data))
  return response.data.data
}

export async function getProducts(params: ProductListParams = {}): Promise<PaginatedResponse<Product>> {
  const { page = 1, pageSize = 20, status, categoryId, search } = params
  const response = await apiClient.get(`${BASE_PATH}/products`, {
    params: paramsWithoutBlankValues({
      page,
      page_size: pageSize,
      status,
      category_id: categoryId,
      search,
    }),
  })
  return response.data.data
}

export async function getProduct(id: string): Promise<ProductDetail> {
  const response = await apiClient.get(`${BASE_PATH}/products/${id}`)
  return response.data.data
}

export async function updateProduct(id: string, data: UpdateProductRequest): Promise<Product> {
  const response = await apiClient.patch(`${BASE_PATH}/products/${id}`, stripBlankValues(data))
  return response.data.data
}

export async function deleteProduct(id: string): Promise<void> {
  await apiClient.delete(`${BASE_PATH}/products/${id}`)
}

// ===== Variant API Calls =====

export async function createVariant(productId: string, data: CreateVariantRequest): Promise<ProductVariant> {
  const response = await apiClient.post(`${BASE_PATH}/products/${productId}/variants`, stripBlankValues(data))
  return response.data.data
}

export async function updateVariant(id: string, data: UpdateVariantRequest): Promise<ProductVariant> {
  const response = await apiClient.patch(`${BASE_PATH}/variants/${id}`, stripBlankValues(data))
  return response.data.data
}

export async function deleteVariant(id: string): Promise<void> {
  await apiClient.delete(`${BASE_PATH}/variants/${id}`)
}

// ===== Price List API Calls =====

export async function createPriceList(data: CreatePriceListRequest): Promise<PriceList> {
  const response = await apiClient.post(`${BASE_PATH}/price-lists`, withOrganization(data))
  return response.data.data
}

export async function getPriceLists(
  organizationId: string,
  page: number = 1,
  pageSize: number = 20,
  includeInactive: boolean = false
): Promise<PaginatedResponse<PriceList>> {
  const response = await apiClient.get(`${BASE_PATH}/price-lists`, {
    params: paramsWithoutBlankValues({
      page,
      page_size: pageSize,
      include_inactive: includeInactive,
    }),
  })
  return response.data.data
}

export async function getPriceList(id: string): Promise<PriceListDetail> {
  const response = await apiClient.get(`${BASE_PATH}/price-lists/${id}`)
  return response.data.data
}

export async function updatePriceList(id: string, data: UpdatePriceListRequest): Promise<PriceList> {
  const response = await apiClient.patch(`${BASE_PATH}/price-lists/${id}`, stripBlankValues(data))
  return response.data.data
}

export async function deletePriceList(id: string): Promise<void> {
  await apiClient.delete(`${BASE_PATH}/price-lists/${id}`)
}

// ===== Price List Entry API Calls =====

export async function createPriceListEntry(
  priceListId: string,
  data: CreatePriceListEntryRequest
): Promise<PriceListEntry> {
  const response = await apiClient.post(`${BASE_PATH}/price-lists/${priceListId}/entries`, stripBlankValues(data))
  return response.data.data
}

export async function getPriceListEntries(
  priceListId: string,
  page: number = 1,
  pageSize: number = 50,
  includeInactive: boolean = true
): Promise<PaginatedResponse<PriceListEntry>> {
  const response = await apiClient.get(`${BASE_PATH}/price-lists/${priceListId}/entries`, {
    params: paramsWithoutBlankValues({
      page,
      page_size: pageSize,
      include_inactive: includeInactive,
    }),
  })
  return response.data.data
}

export async function getProductPrices(
  productId: string,
  variantId?: string
): Promise<ProductPrice[]> {
  const response = await apiClient.get(`${BASE_PATH}/products/${productId}/prices`, {
    params: paramsWithoutBlankValues({
      variant_id: variantId,
    }),
  })
  return response.data.data
}

export async function updatePriceListEntry(
  id: string,
  data: UpdatePriceListEntryRequest
): Promise<PriceListEntry> {
  const response = await apiClient.patch(`${BASE_PATH}/price-list-entries/${id}`, stripBlankValues(data))
  return response.data.data
}

export async function deletePriceListEntry(id: string): Promise<void> {
  await apiClient.delete(`${BASE_PATH}/price-list-entries/${id}`)
}
