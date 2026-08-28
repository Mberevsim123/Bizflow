/**
 * Inventory Module - Helper Functions
 */

import type {
  InventoryMovementType,
  InventoryMovementStatus,
  StockReservationStatus,
  StockTransferStatus,
  InventoryCountStatus,
  AlertType,
} from "@/features/inventory/types"
import {
  MOVEMENT_TYPES,
  MOVEMENT_STATUSES,
  RESERVATION_STATUSES,
  TRANSFER_STATUSES,
  COUNT_STATUSES,
  ALERT_TYPES,
} from "@/features/inventory/constants"

export function getMovementTypeLabel(type: InventoryMovementType): string {
  const found = MOVEMENT_TYPES.find((t) => t.value === type)
  return found?.label || type
}

export function getMovementStatusLabel(status: InventoryMovementStatus): string {
  const found = MOVEMENT_STATUSES.find((s) => s.value === status)
  return found?.label || status
}

export function getReservationStatusLabel(status: StockReservationStatus): string {
  const found = RESERVATION_STATUSES.find((s) => s.value === status)
  return found?.label || status
}

export function getTransferStatusLabel(status: StockTransferStatus): string {
  const found = TRANSFER_STATUSES.find((s) => s.value === status)
  return found?.label || status
}

export function getCountStatusLabel(status: InventoryCountStatus): string {
  const found = COUNT_STATUSES.find((s) => s.value === status)
  return found?.label || status
}

export function getAlertTypeLabel(type: AlertType): string {
  const found = ALERT_TYPES.find((a) => a.value === type)
  return found?.label || type
}

export function getStockStatus(
  quantityOnHand: number,
  reorderPoint: number | null,
  safetyStock: number | null
): "in_stock" | "low_stock" | "out_of_stock" {
  if (quantityOnHand <= 0) return "out_of_stock"
  if (reorderPoint !== null && quantityOnHand <= reorderPoint) return "low_stock"
  if (safetyStock !== null && quantityOnHand <= safetyStock) return "low_stock"
  return "in_stock"
}

export function getStockStatusLabel(status: "in_stock" | "low_stock" | "out_of_stock"): string {
  const labels = {
    in_stock: "In Stock",
    low_stock: "Low Stock",
    out_of_stock: "Out of Stock",
  }
  return labels[status]
}

export function getStockStatusColor(
  status: "in_stock" | "low_stock" | "out_of_stock"
): string {
  const colors = {
    in_stock: "bg-green-50 text-green-700 border-green-200",
    low_stock: "bg-yellow-50 text-yellow-700 border-yellow-200",
    out_of_stock: "bg-red-50 text-red-700 border-red-200",
  }
  return colors[status]
}

export function formatQuantity(quantity: number): string {
  return new Intl.NumberFormat("en-US").format(quantity)
}

export function getTotalCost(unitCost: number | null, quantity: number): number | null {
  if (unitCost === null || unitCost === undefined) return null
  return unitCost * quantity
}