/**
 * Inventory Module - Constants
 */

import type { Route } from "next"
import type {
  InventoryMovementType,
  InventoryMovementStatus,
  StockReservationStatus,
  StockTransferStatus,
  InventoryCountStatus,
  AlertType,
} from "./types"

// ===== Movement Types =====
export const MOVEMENT_TYPES: readonly { value: InventoryMovementType; label: string }[] = [
  { value: "inbound", label: "Inbound" },
  { value: "outbound", label: "Outbound" },
  { value: "adjustment", label: "Adjustment" },
  { value: "transfer_in", label: "Transfer In" },
  { value: "transfer_out", label: "Transfer Out" },
  { value: "return", label: "Return" },
  { value: "count_adjustment", label: "Count Adjustment" },
  { value: "receipt", label: "Receipt" },
  { value: "shipment", label: "Shipment" },
] as const

// ===== Movement Statuses =====
export const MOVEMENT_STATUSES: readonly { value: InventoryMovementStatus; label: string }[] = [
  { value: "pending", label: "Pending" },
  { value: "approved", label: "Approved" },
  { value: "completed", label: "Completed" },
  { value: "rejected", label: "Rejected" },
  { value: "cancelled", label: "Cancelled" },
] as const

export const MOVEMENT_STATUS_COLORS: Record<InventoryMovementStatus, string> = {
  pending: "bg-yellow-50 text-yellow-700 border-yellow-200",
  approved: "bg-blue-50 text-blue-700 border-blue-200",
  completed: "bg-green-50 text-green-700 border-green-200",
  rejected: "bg-red-50 text-red-700 border-red-200",
  cancelled: "bg-gray-50 text-gray-700 border-gray-200",
}

// ===== Reservation Statuses =====
export const RESERVATION_STATUSES: readonly { value: StockReservationStatus; label: string }[] = [
  { value: "pending", label: "Pending" },
  { value: "confirmed", label: "Confirmed" },
  { value: "fulfilled", label: "Fulfilled" },
  { value: "partially_fulfilled", label: "Partially Fulfilled" },
  { value: "cancelled", label: "Cancelled" },
  { value: "expired", label: "Expired" },
] as const

export const RESERVATION_STATUS_COLORS: Record<StockReservationStatus, string> = {
  pending: "bg-yellow-50 text-yellow-700 border-yellow-200",
  confirmed: "bg-blue-50 text-blue-700 border-blue-200",
  fulfilled: "bg-green-50 text-green-700 border-green-200",
  partially_fulfilled: "bg-purple-50 text-purple-700 border-purple-200",
  cancelled: "bg-gray-50 text-gray-700 border-gray-200",
  expired: "bg-red-50 text-red-700 border-red-200",
}

// ===== Transfer Statuses =====
export const TRANSFER_STATUSES: readonly { value: StockTransferStatus; label: string }[] = [
  { value: "pending", label: "Pending" },
  { value: "approved", label: "Approved" },
  { value: "shipped", label: "Shipped" },
  { value: "received", label: "Received" },
  { value: "completed", label: "Completed" },
  { value: "cancelled", label: "Cancelled" },
] as const

export const TRANSFER_STATUS_COLORS: Record<StockTransferStatus, string> = {
  pending: "bg-yellow-50 text-yellow-700 border-yellow-200",
  approved: "bg-blue-50 text-blue-700 border-blue-200",
  shipped: "bg-purple-50 text-purple-700 border-purple-200",
  received: "bg-green-50 text-green-700 border-green-200",
  completed: "bg-green-50 text-green-700 border-green-200",
  cancelled: "bg-gray-50 text-gray-700 border-gray-200",
}

// ===== Count Statuses =====
export const COUNT_STATUSES: readonly { value: InventoryCountStatus; label: string }[] = [
  { value: "pending", label: "Pending" },
  { value: "in_progress", label: "In Progress" },
  { value: "completed", label: "Completed" },
  { value: "cancelled", label: "Cancelled" },
] as const

export const COUNT_STATUS_COLORS: Record<InventoryCountStatus, string> = {
  pending: "bg-yellow-50 text-yellow-700 border-yellow-200",
  in_progress: "bg-blue-50 text-blue-700 border-blue-200",
  completed: "bg-green-50 text-green-700 border-green-200",
  cancelled: "bg-gray-50 text-gray-700 border-gray-200",
}

// ===== Alert Types =====
export const ALERT_TYPES: readonly { value: AlertType; label: string }[] = [
  { value: "low_stock", label: "Low Stock" },
  { value: "out_of_stock", label: "Out of Stock" },
  { value: "overstock", label: "Overstock" },
] as const

export const ALERT_STATUS_COLORS: Record<string, string> = {
  unresolved: "bg-red-50 text-red-700 border-red-200",
  resolved: "bg-green-50 text-green-700 border-green-200",
}

// ===== Routes =====
export const INVENTORY_ROUTES = {
  LIST: "/inventory" as Route,
  BALANCES: "/inventory/balances" as Route,
  BALANCES_ADJUST: "/inventory/balances/adjust" as Route,
  MOVEMENTS: "/inventory/movements" as Route,
  MOVEMENTS_CREATE: "/inventory/movements/create" as Route,
  RESERVATIONS: "/inventory/reservations" as Route,
  RESERVATIONS_CREATE: "/inventory/reservations/create" as Route,
  TRANSFERS: "/inventory/transfers" as Route,
  TRANSFERS_CREATE: "/inventory/transfers/create" as Route,
  COUNTS: "/inventory/counts" as Route,
  COUNTS_CREATE: "/inventory/counts/create" as Route,
  ALERTS: "/inventory/alerts" as Route,
} as const

// ===== Query Keys =====
export const inventoryKeys = {
  all: ["inventory"] as const,
  balances: {
    all: ["inventory", "balances"] as const,
    lists: () => [...inventoryKeys.balances.all, "list"] as const,
    list: (params: Record<string, unknown>) =>
      [...inventoryKeys.balances.lists(), params] as const,
  },
  movements: {
    all: ["inventory", "movements"] as const,
    lists: () => [...inventoryKeys.movements.all, "list"] as const,
    list: (params: Record<string, unknown>) =>
      [...inventoryKeys.movements.lists(), params] as const,
  },
  reservations: {
    all: ["inventory", "reservations"] as const,
    lists: () => [...inventoryKeys.reservations.all, "list"] as const,
    list: (params: Record<string, unknown>) =>
      [...inventoryKeys.reservations.lists(), params] as const,
  },
  transfers: {
    all: ["inventory", "transfers"] as const,
    lists: () => [...inventoryKeys.transfers.all, "list"] as const,
    list: (params: Record<string, unknown>) =>
      [...inventoryKeys.transfers.lists(), params] as const,
  },
  counts: {
    all: ["inventory", "counts"] as const,
    lists: () => [...inventoryKeys.counts.all, "list"] as const,
    list: (params: Record<string, unknown>) =>
      [...inventoryKeys.counts.lists(), params] as const,
  },
  alerts: {
    all: ["inventory", "alerts"] as const,
    lists: () => [...inventoryKeys.alerts.all, "list"] as const,
    list: (params: Record<string, unknown>) =>
      [...inventoryKeys.alerts.lists(), params] as const,
  },
} as const
