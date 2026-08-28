import { apiClient } from "@/lib/api-client"
import type {
  PurchaseRequisition,
  PurchaseOrder,
  GoodsReceipt,
  PurchaseReturn,
  CreateRequisitionRequest,
  UpdateRequisitionRequest,
  CreateOrderRequest,
  UpdateOrderRequest,
  CreateReceiptRequest,
  CreateReturnRequest,
} from "./types"
import type { PaginatedResponse } from "@/types/api.types"

const BASE_PATH = "/purchasing"

// ===== Requisition API Calls =====

export async function createRequisition(data: CreateRequisitionRequest): Promise<PurchaseRequisition> {
  const response = await apiClient.post(`${BASE_PATH}/requisitions`, data)
  return response.data.data
}

export async function getRequisitions(
  organizationId: string,
  page: number = 1,
  pageSize: number = 20,
  status?: string,
  requestedBy?: string,
  priority?: string,
  search?: string
): Promise<PaginatedResponse<PurchaseRequisition>> {
  const response = await apiClient.get(`${BASE_PATH}/requisitions`, {
    params: {
      organization_id: organizationId,
      page,
      page_size: pageSize,
      status,
      requested_by: requestedBy,
      priority,
      search,
    },
  })
  return response.data.data
}

export async function getRequisition(id: string): Promise<PurchaseRequisition> {
  const response = await apiClient.get(`${BASE_PATH}/requisitions/${id}`)
  return response.data.data
}

export async function updateRequisition(id: string, data: UpdateRequisitionRequest): Promise<PurchaseRequisition> {
  const response = await apiClient.patch(`${BASE_PATH}/requisitions/${id}`, data)
  return response.data.data
}

export async function approveRequisition(id: string, approvedBy: string): Promise<PurchaseRequisition> {
  const response = await apiClient.post(`${BASE_PATH}/requisitions/${id}/approve`, { approved_by: approvedBy })
  return response.data.data
}

export async function convertRequisitionToOrder(requisitionId: string, supplierId: string): Promise<{ requisition: PurchaseRequisition; order: PurchaseOrder }> {
  const response = await apiClient.post(`${BASE_PATH}/requisitions/${requisitionId}/convert`, { supplier_id: supplierId })
  return response.data.data
}

// ===== Order API Calls =====

export async function createOrder(data: CreateOrderRequest): Promise<PurchaseOrder> {
  const response = await apiClient.post(`${BASE_PATH}/orders`, data)
  return response.data.data
}

export async function getOrders(
  organizationId: string,
  page: number = 1,
  pageSize: number = 20,
  status?: string,
  supplierId?: string,
  startDate?: string,
  endDate?: string,
  search?: string
): Promise<PaginatedResponse<PurchaseOrder>> {
  const response = await apiClient.get(`${BASE_PATH}/orders`, {
    params: {
      organization_id: organizationId,
      page,
      page_size: pageSize,
      status,
      supplier_id: supplierId,
      start_date: startDate,
      end_date: endDate,
      search,
    },
  })
  return response.data.data
}

export async function getOrder(id: string): Promise<PurchaseOrder> {
  const response = await apiClient.get(`${BASE_PATH}/orders/${id}`)
  return response.data.data
}

export async function updateOrder(id: string, data: UpdateOrderRequest): Promise<PurchaseOrder> {
  const response = await apiClient.patch(`${BASE_PATH}/orders/${id}`, data)
  return response.data.data
}

export async function approveOrder(id: string, approvedBy: string): Promise<PurchaseOrder> {
  const response = await apiClient.post(`${BASE_PATH}/orders/${id}/approve`, { approved_by: approvedBy })
  return response.data.data
}

export async function sendOrder(id: string): Promise<PurchaseOrder> {
  const response = await apiClient.post(`${BASE_PATH}/orders/${id}/send`)
  return response.data.data
}

export async function acknowledgeOrder(id: string): Promise<PurchaseOrder> {
  const response = await apiClient.post(`${BASE_PATH}/orders/${id}/acknowledge`)
  return response.data.data
}

export async function cancelOrder(id: string): Promise<PurchaseOrder> {
  const response = await apiClient.post(`${BASE_PATH}/orders/${id}/cancel`)
  return response.data.data
}

// ===== Receipt API Calls =====

export async function createReceipt(orderId: string, data: CreateReceiptRequest): Promise<GoodsReceipt> {
  const response = await apiClient.post(`${BASE_PATH}/orders/${orderId}/receipts`, data)
  return response.data.data
}

export async function getReceipts(
  organizationId: string,
  page: number = 1,
  pageSize: number = 20,
  status?: string,
  orderId?: string,
  warehouseId?: string
): Promise<PaginatedResponse<GoodsReceipt>> {
  const response = await apiClient.get(`${BASE_PATH}/receipts`, {
    params: {
      organization_id: organizationId,
      page,
      page_size: pageSize,
      status,
      order_id: orderId,
      warehouse_id: warehouseId,
    },
  })
  return response.data.data
}

export async function getReceipt(id: string): Promise<GoodsReceipt> {
  const response = await apiClient.get(`${BASE_PATH}/receipts/${id}`)
  return response.data.data
}

// ===== Return API Calls =====

export async function createReturn(orderId: string, data: CreateReturnRequest): Promise<PurchaseReturn> {
  const response = await apiClient.post(`${BASE_PATH}/orders/${orderId}/returns`, data)
  return response.data.data
}

export async function getReturns(
  organizationId: string,
  page: number = 1,
  pageSize: number = 20,
  status?: string,
  supplierId?: string,
  orderId?: string
): Promise<PaginatedResponse<PurchaseReturn>> {
  const response = await apiClient.get(`${BASE_PATH}/returns`, {
    params: {
      organization_id: organizationId,
      page,
      page_size: pageSize,
      status,
      supplier_id: supplierId,
      order_id: orderId,
    },
  })
  return response.data.data
}

export async function approveReturn(id: string, approvedBy: string): Promise<PurchaseReturn> {
  const response = await apiClient.post(`${BASE_PATH}/returns/${id}/approve`, { approved_by: approvedBy })
  return response.data.data
}

export async function creditReturn(id: string): Promise<PurchaseReturn> {
  const response = await apiClient.post(`${BASE_PATH}/returns/${id}/credit`)
  return response.data.data
}