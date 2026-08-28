// ===== Requisition Types =====
export type RequisitionStatus = "draft" | "pending_approval" | "approved" | "rejected" | "converted" | "cancelled"

export interface PurchaseRequisition {
  id: string
  organization_id: string
  requisition_number: string
  status: RequisitionStatus
  title: string
  description: string | null
  department: string | null
  requested_by: string | null
  approved_by: string | null
  approved_at: string | null
  converted_order_id: string | null
  priority: string
  required_date: string | null
  notes: string | null
  metadata: Record<string, unknown> | null
  created_at: string
  updated_at: string
  items: PurchaseRequisitionItem[]
  requested_by_name?: string
  approved_by_name?: string
}

export interface PurchaseRequisitionItem {
  id: string
  requisition_id: string
  product_id: string
  variant_id: string | null
  quantity: number
  unit_price: number | null
  total: number | null
  notes: string | null
  metadata: Record<string, unknown> | null
  created_at: string
  updated_at: string
  product_name?: string
  product_sku?: string
  variant_name?: string
}

// ===== Purchase Order Types =====
export type PurchaseOrderStatus = "draft" | "pending_approval" | "approved" | "sent" | "acknowledged" | "partially_received" | "received" | "cancelled" | "closed"
export type PurchaseOrderType = "standard" | "drop_ship" | "consignment" | "service"

export interface PurchaseOrder {
  id: string
  organization_id: string
  supplier_id: string
  order_number: string
  status: PurchaseOrderStatus
  order_type: PurchaseOrderType
  order_date: string
  expected_delivery_date: string | null
  currency: string
  exchange_rate: number | null
  subtotal: number
  tax_total: number
  discount_total: number
  total: number
  shipping_address: Record<string, unknown> | null
  billing_address: Record<string, unknown> | null
  shipping_method: string | null
  payment_terms: string | null
  notes: string | null
  created_by: string | null
  approved_by: string | null
  approved_at: string | null
  received_by: string | null
  received_at: string | null
  metadata: Record<string, unknown> | null
  created_at: string
  updated_at: string
  items: PurchaseOrderItem[]
  supplier_name?: string
  is_fully_received?: boolean
}

export interface PurchaseOrderItem {
  id: string
  order_id: string
  product_id: string
  variant_id: string | null
  quantity: number
  quantity_received: number
  quantity_returned: number
  unit_price: number
  discount_type: string | null
  discount_value: number | null
  tax_rate: number | null
  subtotal: number
  discount_amount: number
  tax_amount: number
  total: number
  metadata: Record<string, unknown> | null
  created_at: string
  updated_at: string
  product_name?: string
  product_sku?: string
  variant_name?: string
  remaining_to_receive?: number
}

// ===== Receipt Types =====
export type ReceiptStatus = "pending" | "in_progress" | "completed" | "cancelled" | "partially_received"

export interface GoodsReceipt {
  id: string
  organization_id: string
  order_id: string
  warehouse_id: string
  receipt_number: string
  status: ReceiptStatus
  receipt_date: string
  notes: string | null
  received_by: string | null
  metadata: Record<string, unknown> | null
  created_at: string
  updated_at: string
  items: GoodsReceiptItem[]
  warehouse_name?: string
  received_by_name?: string
}

export interface GoodsReceiptItem {
  id: string
  receipt_id: string
  order_item_id: string
  product_id: string
  variant_id: string | null
  quantity: number
  unit_price: number
  total: number
  notes: string | null
  metadata: Record<string, unknown> | null
  created_at: string
  product_name?: string
  product_sku?: string
  variant_name?: string
}

// ===== Return Types =====
export type ReturnStatus = "pending" | "approved" | "rejected" | "returned" | "credited" | "cancelled"

export interface PurchaseReturn {
  id: string
  organization_id: string
  order_id: string
  supplier_id: string
  return_number: string
  status: ReturnStatus
  return_date: string
  reason: string
  notes: string | null
  created_by: string | null
  approved_by: string | null
  approved_at: string | null
  credited_at: string | null
  metadata: Record<string, unknown> | null
  created_at: string
  updated_at: string
  items: PurchaseReturnItem[]
  supplier_name?: string
}

export interface PurchaseReturnItem {
  id: string
  return_id: string
  order_item_id: string
  product_id: string
  variant_id: string | null
  quantity: number
  unit_price: number
  total: number
  reason: string | null
  metadata: Record<string, unknown> | null
  created_at: string
  product_name?: string
  product_sku?: string
  variant_name?: string
}

// ===== Request Types =====
export interface CreateRequisitionRequest {
  title: string
  description?: string
  department?: string
  priority?: string
  required_date?: string
  notes?: string
  items: Array<{
    product_id: string
    variant_id?: string
    quantity: number
    unit_price?: number
    notes?: string
    metadata?: Record<string, unknown>
  }>
  metadata?: Record<string, unknown>
}

export interface UpdateRequisitionRequest {
  title?: string
  description?: string
  department?: string
  priority?: string
  required_date?: string
  notes?: string
  metadata?: Record<string, unknown>
}

export interface CreateOrderRequest {
  supplier_id: string
  order_type?: PurchaseOrderType
  expected_delivery_date?: string
  currency?: string
  shipping_address?: Record<string, unknown>
  billing_address?: Record<string, unknown>
  shipping_method?: string
  payment_terms?: string
  notes?: string
  items: Array<{
    product_id: string
    variant_id?: string
    quantity: number
    unit_price: number
    discount_type?: string
    discount_value?: number
    tax_rate?: number
    metadata?: Record<string, unknown>
  }>
  metadata?: Record<string, unknown>
}

export interface UpdateOrderRequest {
  expected_delivery_date?: string
  shipping_address?: Record<string, unknown>
  billing_address?: Record<string, unknown>
  shipping_method?: string
  payment_terms?: string
  notes?: string
  metadata?: Record<string, unknown>
}

export interface CreateReceiptRequest {
  warehouse_id: string
  receipt_date?: string
  notes?: string
  items: Array<{
    order_item_id: string
    product_id: string
    variant_id?: string
    quantity: number
    unit_price: number
    notes?: string
    metadata?: Record<string, unknown>
  }>
  metadata?: Record<string, unknown>
}

export interface CreateReturnRequest {
  reason: string
  return_date?: string
  notes?: string
  items: Array<{
    order_item_id: string
    product_id: string
    variant_id?: string
    quantity: number
    unit_price: number
    reason?: string
    metadata?: Record<string, unknown>
  }>
  metadata?: Record<string, unknown>
}