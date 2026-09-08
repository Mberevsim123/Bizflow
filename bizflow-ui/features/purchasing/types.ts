import type { QueryParams } from '@/lib/api-types';

export enum RequisitionStatus {
  DRAFT = 'draft',
  PENDING_APPROVAL = 'pending_approval',
  APPROVED = 'approved',
  REJECTED = 'rejected',
  CONVERTED = 'converted',
  CANCELLED = 'cancelled',
}

export enum PurchaseOrderStatus {
  DRAFT = 'draft',
  PENDING_APPROVAL = 'pending_approval',
  APPROVED = 'approved',
  SENT = 'sent',
  ACKNOWLEDGED = 'acknowledged',
  PARTIALLY_RECEIVED = 'partially_received',
  RECEIVED = 'received',
  CLOSED = 'closed',
  CANCELLED = 'cancelled',
}

export enum PurchaseOrderType {
  STANDARD = 'standard',
  BLANKET = 'blanket',
  CONTRACT = 'contract',
}

export enum ReceiptStatus {
  DRAFT = 'draft',
  COMPLETED = 'completed',
  CANCELLED = 'cancelled',
}

export enum ReturnStatus {
  PENDING = 'pending',
  APPROVED = 'approved',
  CREDITED = 'credited',
  REJECTED = 'rejected',
}

// Entity Models
export interface PurchaseRequisitionItem {
  id: string;
  requisition_id: string;
  product_id: string;
  variant_id?: string | null;
  quantity: number;
  unit_price?: number | null;
  total?: number | null;
  notes?: string | null;
  metadata_?: Record<string, unknown> | null;
  created_at: string;
  updated_at: string;
  product_name?: string | null;
  product_sku?: string | null;
  variant_name?: string | null;
}

export interface PurchaseRequisition {
  id: string;
  organization_id: string;
  requisition_number: string;
  status: RequisitionStatus;
  title: string;
  description?: string | null;
  department?: string | null;
  requested_by?: string | null;
  approved_by?: string | null;
  approved_at?: string | null;
  converted_order_id?: string | null;
  priority: string;
  required_date?: string | null;
  notes?: string | null;
  metadata_?: Record<string, unknown> | null;
  created_at: string;
  updated_at: string;
  items: PurchaseRequisitionItem[];
  requested_by_name?: string | null;
  approved_by_name?: string | null;
}

export interface PurchaseOrderItem {
  id: string;
  order_id: string;
  product_id: string;
  variant_id?: string | null;
  quantity: number;
  quantity_received: number;
  quantity_returned: number;
  unit_price: number;
  discount_type?: 'percentage' | 'fixed' | null;
  discount_value?: number | null;
  tax_rate?: number | null;
  subtotal: number;
  discount_amount: number;
  tax_amount: number;
  total: number;
  metadata_?: Record<string, unknown> | null;
  created_at: string;
  updated_at: string;
  product_name?: string | null;
  product_sku?: string | null;
  variant_name?: string | null;
  remaining_to_receive?: number | null;
}

export interface PurchaseOrder {
  id: string;
  organization_id: string;
  supplier_id: string;
  order_number: string;
  status: PurchaseOrderStatus;
  order_type: PurchaseOrderType;
  order_date: string;
  expected_delivery_date?: string | null;
  currency: string;
  exchange_rate?: number | null;
  subtotal: number;
  tax_total: number;
  discount_total: number;
  total: number;
  shipping_address?: Record<string, unknown> | null;
  billing_address?: Record<string, unknown> | null;
  shipping_method?: string | null;
  payment_terms?: string | null;
  notes?: string | null;
  created_by?: string | null;
  approved_by?: string | null;
  approved_at?: string | null;
  received_by?: string | null;
  received_at?: string | null;
  metadata_?: Record<string, unknown> | null;
  created_at: string;
  updated_at: string;
  supplier_name?: string | null;
  items: PurchaseOrderItem[];
  created_by_name?: string | null;
  approved_by_name?: string | null;
  received_by_name?: string | null;
  is_fully_received?: boolean | null;
}

export interface GoodsReceiptItem {
  id: string;
  receipt_id: string;
  order_item_id: string;
  product_id: string;
  variant_id?: string | null;
  quantity: number;
  unit_price: number;
  total: number;
  notes?: string | null;
  metadata_?: Record<string, unknown> | null;
  created_at: string;
  product_name?: string | null;
  product_sku?: string | null;
  variant_name?: string | null;
}

export interface GoodsReceipt {
  id: string;
  organization_id: string;
  order_id: string;
  warehouse_id: string;
  receipt_number: string;
  status: ReceiptStatus;
  receipt_date: string;
  notes?: string | null;
  received_by?: string | null;
  metadata_?: Record<string, unknown> | null;
  created_at: string;
  updated_at: string;
  warehouse_name?: string | null;
  items: GoodsReceiptItem[];
  received_by_name?: string | null;
}

export interface PurchaseReturnItem {
  id: string;
  return_id: string;
  order_item_id: string;
  product_id: string;
  variant_id?: string | null;
  quantity: number;
  unit_price: number;
  total: number;
  reason?: string | null;
  metadata_?: Record<string, unknown> | null;
  created_at: string;
  product_name?: string | null;
  product_sku?: string | null;
  variant_name?: string | null;
}

export interface PurchaseReturn {
  id: string;
  organization_id: string;
  order_id: string;
  supplier_id: string;
  return_number: string;
  status: ReturnStatus;
  return_date: string;
  reason: string;
  notes?: string | null;
  created_by?: string | null;
  approved_by?: string | null;
  approved_at?: string | null;
  credited_at?: string | null;
  metadata_?: Record<string, unknown> | null;
  created_at: string;
  updated_at: string;
  supplier_name?: string | null;
  items: PurchaseReturnItem[];
  created_by_name?: string | null;
  approved_by_name?: string | null;
}

export interface PurchaseOrderDetail extends PurchaseOrder {
  receipts: GoodsReceipt[];
  returns: PurchaseReturn[];
}

export interface PurchasingSummary {
  total_requisitions: number;
  total_orders: number;
  total_purchase_value: number;
  pending_approvals: number;
  overdue_orders: number;
  by_status: Array<{ status: string; count: number; total_value: number }>;
}

// Request Filter Types
export interface RequisitionFilterParams extends QueryParams {
  status?: string;
  requested_by?: string;
  priority?: string;
  start_date?: string;
  end_date?: string;
  search?: string;
}

export interface OrderFilterParams extends QueryParams {
  status?: string;
  supplier_id?: string;
  start_date?: string;
  end_date?: string;
  search?: string;
}

export interface ReceiptFilterParams extends QueryParams {
  status?: string;
  order_id?: string;
  warehouse_id?: string;
  start_date?: string;
  end_date?: string;
}

export interface ReturnFilterParams extends QueryParams {
  status?: string;
  supplier_id?: string;
  order_id?: string;
  start_date?: string;
  end_date?: string;
}

export interface ConvertRequisitionPayload {
  supplier_id: string;
  notes?: string;
  expected_delivery_date?: string;
}
