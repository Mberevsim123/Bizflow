import { apiClient } from "@/lib/api-client"
import type {
  Category,
  CategoryTree,
  Product,
  ProductDetail,
  ProductVariant,
  ProductImage,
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
} from "./types"
import type { PaginatedResponse } from "@/types/api.types"

const BASE_PATH = "/catalog"

// ===== Category API Calls =====

export async function createCategory(data: CreateCategoryRequest): Promise<Category> {
  const response = await apiClient.post(`${BASE_PATH}/categories`, data)
  return response.data.data
}

export async function getCategoryTree(organizationId: string): Promise<CategoryTree[]> {
  const response = await apiClient.get(`${BASE_PATH}/categories/tree`, {
    params: { organization_id: organizationId },
  })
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
    params: {
      organization_id: organizationId,
      page,
      page_size: pageSize,
      include_inactive: includeInactive,
      parent_id: parentId,
    },
  })
  return response.data.data
}

export async function updateCategory(id: string, data: UpdateCategoryRequest): Promise<Category> {
  const response = await apiClient.patch(`${BASE_PATH}/categories/${id}`, data)
  return response.data.data
}

export async function deleteCategory(id: string): Promise<void> {
  await apiClient.delete(`${BASE_PATH}/categories/${id}`)
}

// ===== Product API Calls =====

export async function createProduct(data: CreateProductRequest): Promise<Product> {
  const response = await apiClient.post(`${BASE_PATH}/products`, data)
  return response.data.data
}

export async function getProducts(
  organizationId: string,
  page: number = 1,
  pageSize: number = 20,
  status?: string,
  categoryId?: string,
  search?: string
): Promise<PaginatedResponse<Product>> {
  const response = await apiClient.get(`${BASE_PATH}/products`, {
    params: {
      organization_id: organizationId,
      page,
      page_size: pageSize,
      status,
      category_id: categoryId,
      search,
    },
  })
  return response.data.data
}

export async function getProduct(id: string): Promise<ProductDetail> {
  const response = await apiClient.get(`${BASE_PATH}/products/${id}`)
  return response.data.data
}

export async function updateProduct(id: string, data: UpdateProductRequest): Promise<Product> {
  const response = await apiClient.patch(`${BASE_PATH}/products/${id}`, data)
  return response.data.data
}

export async function deleteProduct(id: string): Promise<void> {
  await apiClient.delete(`${BASE_PATH}/products/${id}`)
}

// ===== Variant API Calls =====

export async function createVariant(productId: string, data: CreateVariantRequest): Promise<ProductVariant> {
  const response = await apiClient.post(`${BASE_PATH}/products/${productId}/variants`, data)
  return response.data.data
}

export async function updateVariant(id: string, data: UpdateVariantRequest): Promise<ProductVariant> {
  const response = await apiClient.patch(`${BASE_PATH}/variants/${id}`, data)
  return response.data.data
}

export async function deleteVariant(id: string): Promise<void> {
  await apiClient.delete(`${BASE_PATH}/variants/${id}`)
}

// ===== Price List API Calls =====

export async function createPriceList(data: CreatePriceListRequest): Promise<PriceList> {
  const response = await apiClient.post(`${BASE_PATH}/price-lists`, data)
  return response.data.data
}

export async function getPriceLists(
  organizationId: string,
  page: number = 1,
  pageSize: number = 20,
  includeInactive: boolean = false
): Promise<PaginatedResponse<PriceList>> {
  const response = await apiClient.get(`${BASE_PATH}/price-lists`, {
    params: {
      organization_id: organizationId,
      page,
      page_size: pageSize,
      include_inactive: includeInactive,
    },
  })
  return response.data.data
}

export async function getPriceList(id: string): Promise<PriceListDetail> {
  const response = await apiClient.get(`${BASE_PATH}/price-lists/${id}`)
  return response.data.data
}

export async function updatePriceList(id: string, data: UpdatePriceListRequest): Promise<PriceList> {
  const response = await apiClient.patch(`${BASE_PATH}/price-lists/${id}`, data)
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
  const response = await apiClient.post(`${BASE_PATH}/price-lists/${priceListId}/entries`, data)
  return response.data.data
}

export async function getProductPrices(
  productId: string,
  organizationId: string,
  variantId?: string
): Promise<ProductPrice[]> {
  const response = await apiClient.get(`${BASE_PATH}/products/${productId}/prices`, {
    params: {
      organization_id: organizationId,
      variant_id: variantId,
    },
  })
  return response.data.data
}

export async function updatePriceListEntry(
  id: string,
  data: UpdatePriceListEntryRequest
): Promise<PriceListEntry> {
  const response = await apiClient.patch(`${BASE_PATH}/price-list-entries/${id}`, data)
  return response.data.data
}

export async function deletePriceListEntry(id: string): Promise<void> {
  await apiClient.delete(`${BASE_PATH}/price-list-entries/${id}`)
}