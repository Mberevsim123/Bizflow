/**
 * Inventory Module - Type Definitions
 * Matches backend Pydantic schemas exactly
 */

// ===== Enums =====

export type InventoryMovementType =
  | "inbound"
  | "outbound"
  | "adjustment"
  | "transfer_in"
  | "transfer_out"
  | "return"
  | "count_adjustment"
  | "receipt"
  | "shipment"

export type InventoryMovementStatus =
  | "pending"
  | "approved"
  | "completed"
  | "rejected"
  | "cancelled"

export type StockReservationStatus =
  | "pending"
  | "confirmed"
  | "fulfilled"
  | "partially_fulfilled"
  | "cancelled"
  | "expired"

export type StockTransferStatus =
  | "pending"
  | "approved"
  | "shipped"
  | "received"
  | "completed"
  | "cancelled"

export type InventoryCountStatus =
  | "pending"
  | "in_progress"
  | "completed"
  | "cancelled"

export type AlertType =
  | "low_stock"
  | "out_of_stock"
  | "overstock"

// ===== Stock Balance Types =====

export interface StockBalance {
  id: string
  organization_id: string
  warehouse_id: string
  product_id: string
  variant_id: string | null
  quantity_on_hand: number
  quantity_reserved: number
  quantity_available: number
  quantity_ordered: number
  reorder_point: number | null
  max_stock_level: number | null
  safety_stock: number | null
  last_movement_at: string | null
  last_counted_at: string | null
  metadata: Record<string, unknown> | null
  created_at: string
  updated_at: string
  // Nested fields (from backend)
  warehouse_name?: string
  product_name?: string
  product_sku?: string
  variant_name?: string
  variant_attributes?: Record<string, string>
}

// ===== Inventory Movement Types =====

export interface InventoryMovementItem {
  id: string
  movement_id: string
  product_id: string
  variant_id: string | null
  quantity: number
  quantity_before: number
  quantity_after: number
  unit_cost: number | null
  total_cost: number | null
  metadata: Record<string, unknown> | null
  created_at: string
  // Nested fields
  product_name?: string
  product_sku?: string
  variant_name?: string
}

export interface InventoryMovement {
  id: string
  organization_id: string
  warehouse_id: string
  movement_type: InventoryMovementType
  reference_type: string | null
  reference_id: string | null
  status: InventoryMovementStatus
  description: string | null
  movement_date: string
  created_by: string | null
  approved_by: string | null
  approved_at: string | null
  metadata: Record<string, unknown> | null
  created_at: string
  updated_at: string
  // Nested fields
  warehouse_name?: string
  created_by_name?: string
  approved_by_name?: string
  items: InventoryMovementItem[]
}

// ===== Stock Reservation Types =====

export interface StockReservation {
  id: string
  organization_id: string
  warehouse_id: string
  product_id: string
  variant_id: string | null
  reference_type: string
  reference_id: string
  reference_item_id: string | null
  quantity: number
  quantity_fulfilled: number
  status: StockReservationStatus
  expires_at: string | null
  metadata: Record<string, unknown> | null
  created_at: string
  updated_at: string
  // Nested fields
  warehouse_name?: string
  product_name?: string
  product_sku?: string
  variant_name?: string
  remaining_quantity?: number
}

// ===== Stock Transfer Types =====

export interface StockTransferItem {
  id: string
  transfer_id: string
  product_id: string
  variant_id: string | null
  quantity_requested: number
  quantity_shipped: number
  quantity_received: number
  unit_cost: number | null
  total_cost: number | null
  metadata: Record<string, unknown> | null
  created_at: string
  updated_at: string
  // Nested fields
  product_name?: string
  product_sku?: string
  variant_name?: string
  remaining_to_ship?: number
  remaining_to_receive?: number
}

export interface StockTransfer {
  id: string
  organization_id: string
  source_warehouse_id: string
  destination_warehouse_id: string
  transfer_number: string
  status: StockTransferStatus
  description: string | null
  requested_by: string | null
  approved_by: string | null
  approved_at: string | null
  shipped_at: string | null
  received_at: string | null
  expected_delivery_date: string | null
  metadata: Record<string, unknown> | null
  created_at: string
  updated_at: string
  // Nested fields
  source_warehouse_name?: string
  destination_warehouse_name?: string
  requested_by_name?: string
  approved_by_name?: string
  items: StockTransferItem[]
}

// ===== Inventory Count Types =====

export interface InventoryCountItem {
  id: string
  count_id: string
  product_id: string
  variant_id: string | null
  system_quantity: number
  counted_quantity: number | null
  difference: number | null
  adjustment_quantity: number | null
  notes: string | null
  counted_by: string | null
  counted_at: string | null
  verified_by: string | null
  verified_at: string | null
  metadata: Record<string, unknown> | null
  created_at: string
  updated_at: string
  // Nested fields
  product_name?: string
  product_sku?: string
  variant_name?: string
  counted_by_name?: string
  verified_by_name?: string
}

export interface InventoryCount {
  id: string
  organization_id: string
  warehouse_id: string
  count_number: string
  status: InventoryCountStatus
  count_type: string
  description: string | null
  scheduled_date: string | null
  started_at: string | null
  completed_at: string | null
  created_by: string | null
  completed_by: string | null
  adjustments_made: boolean
  metadata: Record<string, unknown> | null
  created_at: string
  updated_at: string
  // Nested fields
  warehouse_name?: string
  created_by_name?: string
  completed_by_name?: string
  items: InventoryCountItem[]
}

// ===== Low Stock Alert Types =====

export interface LowStockAlert {
  id: string
  organization_id: string
  warehouse_id: string
  product_id: string
  variant_id: string | null
  current_quantity: number
  threshold_quantity: number
  alert_type: AlertType | string
  message: string | null
  is_resolved: boolean
  resolved_at: string | null
  resolved_by: string | null
  metadata: Record<string, unknown> | null
  created_at: string
  updated_at: string
  // Nested fields
  warehouse_name?: string
  product_name?: string
  product_sku?: string
  variant_name?: string
  resolved_by_name?: string
}

// ===== Request Types =====

export interface StockAdjustmentRequest {
  warehouse_id: string
  product_id: string
  variant_id?: string | null
  quantity: number
  reason: string
  reference_type?: string | null
  reference_id?: string | null
  metadata?: Record<string, unknown> | null
}

export interface StockAdjustmentResponse {
  balance: StockBalance
  movement: InventoryMovement
}

export interface MovementItemRequest {
  product_id: string
  variant_id?: string | null
  quantity: number
  unit_cost?: number | null
  metadata?: Record<string, unknown> | null
}

export interface CreateMovementRequest {
  warehouse_id: string
  movement_type: InventoryMovementType
  reference_type?: string | null
  reference_id?: string | null
  description?: string | null
  movement_date?: string | null
  items: MovementItemRequest[]
  metadata?: Record<string, unknown> | null
}

export interface CreateReservationRequest {
  warehouse_id: string
  product_id: string
  variant_id?: string | null
  reference_type: string
  reference_id: string
  reference_item_id?: string | null
  quantity: number
  expires_at?: string | null
  metadata?: Record<string, unknown> | null
}

export interface FulfillReservationRequest {
  quantity: number
}

export interface TransferItemRequest {
  product_id: string
  variant_id?: string | null
  quantity_requested: number
  unit_cost?: number | null
  metadata?: Record<string, unknown> | null
}

export interface CreateTransferRequest {
  source_warehouse_id: string
  destination_warehouse_id: string
  description?: string | null
  expected_delivery_date?: string | null
  items: TransferItemRequest[]
  metadata?: Record<string, unknown> | null
}

export interface TransferShipItemRequest {
  item_id: string
  quantity: number
}

export interface TransferShipRequest {
  items?: TransferShipItemRequest[] | null
}

export interface TransferReceiveRequest {
  items?: TransferShipItemRequest[] | null
}

export interface CountItemRequest {
  product_id: string
  variant_id?: string | null
  system_quantity?: number
  notes?: string | null
  metadata?: Record<string, unknown> | null
}

export interface CreateCountRequest {
  warehouse_id: string
  count_type?: string
  description?: string | null
  scheduled_date?: string | null
  items: CountItemRequest[]
  metadata?: Record<string, unknown> | null
}

export interface RecordCountItemRequest {
  product_id: string
  variant_id?: string | null
  counted_quantity: number
  notes?: string | null
}

export interface CompleteCountRequest {
  completed_by: string
  apply_adjustments?: boolean
  items: RecordCountItemRequest[]
}