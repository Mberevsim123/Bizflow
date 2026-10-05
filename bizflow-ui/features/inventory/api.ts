/**
 * Inventory Module - API Client
 * Maps to backend routes exactly
 */

import { apiClient } from "@/lib/api-client"
import type {
  StockBalance,
  InventoryMovement,
  StockReservation,
  StockTransfer,
  InventoryCount,
  LowStockAlert,
  StockAdjustmentRequest,
  StockAdjustmentResponse,
  CreateMovementRequest,
  CreateReservationRequest,
  FulfillReservationRequest,
  CreateTransferRequest,
  TransferShipRequest,
  TransferReceiveRequest,
  CreateCountRequest,
  RecordCountItemRequest,
  CompleteCountRequest,
} from "./types"
import type { PaginatedResponse } from "@/lib/api-types"

const BASE_PATH = "/inventory"

// ===== Stock Balance API Calls =====

export async function getStockBalances(params: {
  organization_id: string
  page?: number
  page_size?: number
  warehouse_id?: string
  product_id?: string
  low_stock_only?: boolean
}): Promise<PaginatedResponse<StockBalance>> {
  const response = await apiClient.get(`${BASE_PATH}/balances`, { params })
  return response.data.data
}

export async function adjustStock(data: StockAdjustmentRequest): Promise<StockAdjustmentResponse> {
  const response = await apiClient.post(`${BASE_PATH}/adjust`, data)
  return response.data.data
}

// ===== Movement API Calls =====

export async function createMovement(data: CreateMovementRequest): Promise<InventoryMovement> {
  const response = await apiClient.post(`${BASE_PATH}/movements`, data)
  return response.data.data
}

export async function getMovements(params: {
  organization_id: string
  page?: number
  page_size?: number
  movement_type?: string
  status?: string
  warehouse_id?: string
  start_date?: string
  end_date?: string
}): Promise<PaginatedResponse<InventoryMovement>> {
  const response = await apiClient.get(`${BASE_PATH}/movements`, { params })
  return response.data.data
}

export async function approveMovement(movementId: string): Promise<InventoryMovement> {
  const response = await apiClient.post(`${BASE_PATH}/movements/${movementId}/approve`, {})
  return response.data.data
}

export async function rejectMovement(movementId: string, reason: string): Promise<InventoryMovement> {
  const response = await apiClient.post(`${BASE_PATH}/movements/${movementId}/reject`, { reason })
  return response.data.data
}

// ===== Reservation API Calls =====

export async function createReservation(data: CreateReservationRequest): Promise<StockReservation> {
  const response = await apiClient.post(`${BASE_PATH}/reservations`, data)
  return response.data.data
}

export async function getReservations(params: {
  organization_id: string
  page?: number
  page_size?: number
  status?: string
}): Promise<PaginatedResponse<StockReservation>> {
  const response = await apiClient.get(`${BASE_PATH}/reservations`, { params })
  return response.data.data
}

export async function fulfillReservation(
  reservationId: string,
  data: FulfillReservationRequest
): Promise<StockReservation> {
  const response = await apiClient.post(`${BASE_PATH}/reservations/${reservationId}/fulfill`, data)
  return response.data.data
}

export async function cancelReservation(reservationId: string): Promise<StockReservation> {
  const response = await apiClient.post(`${BASE_PATH}/reservations/${reservationId}/cancel`)
  return response.data.data
}

// ===== Transfer API Calls =====

export async function createTransfer(data: CreateTransferRequest): Promise<StockTransfer> {
  const response = await apiClient.post(`${BASE_PATH}/transfers`, data)
  return response.data.data
}

export async function getTransfers(params: {
  organization_id: string
  page?: number
  page_size?: number
  status?: string
  source_warehouse_id?: string
  destination_warehouse_id?: string
}): Promise<PaginatedResponse<StockTransfer>> {
  const response = await apiClient.get(`${BASE_PATH}/transfers`, { params })
  return response.data.data
}

export async function approveTransfer(transferId: string): Promise<StockTransfer> {
  const response = await apiClient.post(`${BASE_PATH}/transfers/${transferId}/approve`, {})
  return response.data.data
}

export async function shipTransfer(transferId: string, data?: TransferShipRequest): Promise<StockTransfer> {
  const response = await apiClient.post(`${BASE_PATH}/transfers/${transferId}/ship`, data || {})
  return response.data.data
}

export async function receiveTransfer(transferId: string, data?: TransferReceiveRequest): Promise<StockTransfer> {
  const response = await apiClient.post(`${BASE_PATH}/transfers/${transferId}/receive`, data || {})
  return response.data.data
}

// ===== Count API Calls =====

export async function createCount(data: CreateCountRequest): Promise<InventoryCount> {
  const response = await apiClient.post(`${BASE_PATH}/counts`, data)
  return response.data.data
}

export async function getCounts(params: {
  organization_id: string
  page?: number
  page_size?: number
  status?: string
  warehouse_id?: string
}): Promise<PaginatedResponse<InventoryCount>> {
  const response = await apiClient.get(`${BASE_PATH}/counts`, { params })
  return response.data.data
}

export async function startCount(countId: string): Promise<InventoryCount> {
  const response = await apiClient.post(`${BASE_PATH}/counts/${countId}/start`, {})
  return response.data.data
}

export async function recordCountItems(
  countId: string,
  items: RecordCountItemRequest[]
): Promise<InventoryCount> {
  const response = await apiClient.post(`${BASE_PATH}/counts/${countId}/items`, items)
  return response.data.data
}

export async function completeCount(countId: string, data: CompleteCountRequest): Promise<InventoryCount> {
  const response = await apiClient.post(`${BASE_PATH}/counts/${countId}/complete`, {
    apply_adjustments: data.apply_adjustments ?? true,
    items: data.items,
  })
  return response.data.data
}

// ===== Alert API Calls =====

export async function getAlerts(params: {
  organization_id: string
  page?: number
  page_size?: number
  unresolved_only?: boolean
}): Promise<PaginatedResponse<LowStockAlert>> {
  const response = await apiClient.get(`${BASE_PATH}/alerts`, { params })
  return response.data.data
}

export async function resolveAlert(alertId: string): Promise<LowStockAlert> {
  const response = await apiClient.post(`${BASE_PATH}/alerts/${alertId}/resolve`, {})
  return response.data.data
}
