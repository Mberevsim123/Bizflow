import { apiClient } from "@/lib/api-client"
import type {
  MarketplaceBusiness,
  MarketplaceCheckout,
  MarketplaceCheckoutCreate,
  MarketplaceListParams,
  MarketplaceOrder,
  MarketplaceOrderCreate,
  MarketplacePage,
  MarketplaceProduct,
} from "./types"

const BASE_PATH = "/marketplace"

function params(data: MarketplaceListParams = {}) {
  return {
    page: data.page ?? 1,
    page_size: data.pageSize ?? 20,
    search: data.search || undefined,
    organization_id: data.organizationId || undefined,
    category_id: data.categoryId || undefined,
  }
}

export async function getMarketplaceBusinesses(
  query: MarketplaceListParams = {}
): Promise<MarketplacePage<MarketplaceBusiness>> {
  const response = await apiClient.get(`${BASE_PATH}/businesses`, { params: params(query) })
  return response.data.data
}

export async function getMarketplaceProducts(
  query: MarketplaceListParams = {}
): Promise<MarketplacePage<MarketplaceProduct>> {
  const response = await apiClient.get(`${BASE_PATH}/products`, { params: params(query) })
  return response.data.data
}

export async function getMarketplaceProduct(id: string): Promise<MarketplaceProduct> {
  const response = await apiClient.get(`${BASE_PATH}/products/${id}`)
  return response.data.data
}

export async function createMarketplaceOrder(data: MarketplaceOrderCreate): Promise<MarketplaceOrder> {
  const response = await apiClient.post(`${BASE_PATH}/orders`, data)
  return response.data.data
}

export async function createMarketplaceCheckout(data: MarketplaceCheckoutCreate): Promise<MarketplaceCheckout> {
  const response = await apiClient.post(`${BASE_PATH}/checkout`, data)
  return response.data.data
}

export async function getMarketplaceOrders(
  query: MarketplaceListParams = {}
): Promise<MarketplacePage<MarketplaceOrder>> {
  const response = await apiClient.get(`${BASE_PATH}/orders`, { params: params(query) })
  return response.data.data
}

export async function getMarketplaceOrder(id: string): Promise<MarketplaceOrder> {
  const response = await apiClient.get(`${BASE_PATH}/orders/${id}`)
  return response.data.data
}

export async function verifyMarketplaceOrderPayment(orderId: string, transactionId: string) {
  const response = await apiClient.post(`${BASE_PATH}/orders/${orderId}/payments/${transactionId}/verify`)
  return response.data.data
}
