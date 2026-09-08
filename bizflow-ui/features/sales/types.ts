// features/sales/types.ts
/**
 * Sales module TypeScript types
 * Based on backend Pydantic schemas
 */

// ============================================================================
// Enums - Must match backend exactly
// ============================================================================

export enum SalesQuotationStatus {
  DRAFT = "draft",
  SENT = "sent",
  VIEWED = "viewed",
  UNDER_REVIEW = "under_review",
  APPROVED = "approved",
  CONVERTED = "converted",
  EXPIRED = "expired",
  CANCELLED = "cancelled",
  REJECTED = "rejected",
}

export enum SalesOrderStatus {
  DRAFT = "draft",
  CONFIRMED = "confirmed",
  PROCESSING = "processing",
  PARTIALLY_SHIPPED = "partially_shipped",
  SHIPPED = "shipped",
  PARTIALLY_INVOICED = "partially_invoiced",
  INVOICED = "invoiced",
  COMPLETED = "completed",
  CANCELLED = "cancelled",
  ON_HOLD = "on_hold",
}

export enum InvoiceStatus {
  DRAFT = "draft",
  SENT = "sent",
  PARTIALLY_PAID = "partially_paid",
  PAID = "paid",
  OVERDUE = "overdue",
  CANCELLED = "cancelled",
  VOID = "void",
}

export enum FulfillmentStatus {
  PENDING = "pending",
  PROCESSING = "processing",
  SHIPPED = "shipped",
  DELIVERED = "delivered",
  CANCELLED = "cancelled",
  PARTIALLY_SHIPPED = "partially_shipped",
  FAILED = "failed",
}

export enum DiscountType {
  PERCENTAGE = "percentage",
  FIXED = "fixed",
}

export enum TaxCalculationType {
  INCLUSIVE = "inclusive",
  EXCLUSIVE = "exclusive",
}

// ============================================================================
// Common Types
// ============================================================================

export interface Address {
  line1: string;
  line2?: string;
  city: string;
  state?: string;
  postal_code?: string;
  country: string;
  phone?: string;
  email?: string;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
}

// ============================================================================
// Quotation Types
// ============================================================================

export interface SalesQuotationItemCreate {
  product_id: string;
  variant_id?: string | null;
  quantity: number;
  unit_price: number;
  discount_type?: DiscountType | null;
  discount_value?: number | null;
  tax_rate?: number | null;
  metadata_?: Record<string, unknown> | null;
}

export interface SalesQuotationItemResponse {
  id: string;
  quotation_id: string;
  product_id: string;
  variant_id: string | null;
  quantity: number;
  unit_price: number;
  discount_type: DiscountType | null;
  discount_value: number | null;
  tax_rate: number | null;
  subtotal: number;
  discount_amount: number;
  tax_amount: number;
  total: number;
  metadata_: Record<string, unknown> | null;
  created_at: string;
  updated_at: string;
  product_name?: string | null;
  product_sku?: string | null;
  variant_name?: string | null;
}

export interface SalesQuotationResponse {
  id: string;
  organization_id: string;
  customer_id: string;
  quotation_number: string;
  status: SalesQuotationStatus;
  valid_until: string | null;
  currency: string;
  exchange_rate: number | null;
  subtotal: number;
  tax_total: number;
  discount_total: number;
  total: number;
  notes: string | null;
  terms: string | null;
  created_by: string | null;
  approved_by: string | null;
  approved_at: string | null;
  converted_order_id: string | null;
  metadata_: Record<string, unknown> | null;
  created_at: string;
  updated_at: string;
  customer_name?: string | null;
  items: SalesQuotationItemResponse[];
  created_by_name?: string | null;
  approved_by_name?: string | null;
  is_expired?: boolean | null;
}

export interface SalesQuotationCreateRequest {
  customer_id: string;
  valid_until?: string | null;
  currency?: string;
  notes?: string | null;
  terms?: string | null;
  items: SalesQuotationItemCreate[];
  metadata_?: Record<string, unknown> | null;
}

export interface SalesQuotationUpdateRequest {
  valid_until?: string | null;
  notes?: string | null;
  terms?: string | null;
  metadata_?: Record<string, unknown> | null;
}

export interface SalesQuotationConvertRequest {
  notes?: string | null;
  shipping_address?: Address | null;
  billing_address?: Address | null;
  shipping_method?: string | null;
}

// ============================================================================
// Order Types
// ============================================================================

export interface SalesOrderItemCreate {
  product_id: string;
  variant_id?: string | null;
  quantity: number;
  unit_price: number;
  discount_type?: DiscountType | null;
  discount_value?: number | null;
  tax_rate?: number | null;
  metadata_?: Record<string, unknown> | null;
}

export interface SalesOrderItemResponse {
  id: string;
  order_id: string;
  product_id: string;
  variant_id: string | null;
  quantity: number;
  quantity_shipped: number;
  quantity_invoiced: number;
  unit_price: number;
  discount_type: DiscountType | null;
  discount_value: number | null;
  tax_rate: number | null;
  subtotal: number;
  discount_amount: number;
  tax_amount: number;
  total: number;
  metadata_: Record<string, unknown> | null;
  created_at: string;
  updated_at: string;
  product_name?: string | null;
  product_sku?: string | null;
  variant_name?: string | null;
  remaining_to_ship?: number | null;
  remaining_to_invoice?: number | null;
}

export interface SalesOrderResponse {
  id: string;
  organization_id: string;
  customer_id: string;
  order_number: string;
  status: SalesOrderStatus;
  order_date: string;
  currency: string;
  exchange_rate: number | null;
  subtotal: number;
  tax_total: number;
  discount_total: number;
  total: number;
  paid_amount: number;
  balance_due: number;
  shipping_address: Address | null;
  billing_address: Address | null;
  shipping_method: string | null;
  tracking_number: string | null;
  notes: string | null;
  created_by: string | null;
  approved_by: string | null;
  approved_at: string | null;
  metadata_: Record<string, unknown> | null;
  created_at: string;
  updated_at: string;
  customer_name?: string | null;
  items: SalesOrderItemResponse[];
  created_by_name?: string | null;
  approved_by_name?: string | null;
  is_fully_paid?: boolean | null;
  is_fully_shipped?: boolean | null;
}

export interface SalesOrderDetailResponse extends SalesOrderResponse {
  invoices: InvoiceResponse[];
  fulfillments: OrderFulfillmentResponse[];
}

export interface SalesOrderCreateRequest {
  customer_id: string;
  order_date?: string | null;
  currency?: string;
  shipping_address?: Address | null;
  billing_address?: Address | null;
  shipping_method?: string | null;
  notes?: string | null;
  items: SalesOrderItemCreate[];
  metadata_?: Record<string, unknown> | null;
}

export interface SalesOrderUpdateRequest {
  shipping_address?: Address | null;
  billing_address?: Address | null;
  shipping_method?: string | null;
  notes?: string | null;
  metadata_?: Record<string, unknown> | null;
}

export interface SalesOrderStatusUpdateRequest {
  status: SalesOrderStatus;
  notes?: string | null;
}

// ============================================================================
// Invoice Types
// ============================================================================

export interface InvoiceItemCreate {
  product_id: string;
  variant_id?: string | null;
  quantity: number;
  unit_price: number;
  discount_type?: DiscountType | null;
  discount_value?: number | null;
  tax_rate?: number | null;
  metadata_?: Record<string, unknown> | null;
}

export interface InvoiceItemResponse {
  id: string;
  invoice_id: string;
  product_id: string;
  variant_id: string | null;
  quantity: number;
  unit_price: number;
  discount_type: DiscountType | null;
  discount_value: number | null;
  tax_rate: number | null;
  subtotal: number;
  discount_amount: number;
  tax_amount: number;
  total: number;
  metadata_: Record<string, unknown> | null;
  created_at: string;
  updated_at: string;
  product_name?: string | null;
  product_sku?: string | null;
  variant_name?: string | null;
}

export interface InvoiceResponse {
  id: string;
  organization_id: string;
  customer_id: string;
  order_id: string | null;
  invoice_number: string;
  status: InvoiceStatus;
  invoice_date: string;
  due_date: string | null;
  currency: string;
  exchange_rate: number | null;
  subtotal: number;
  tax_total: number;
  discount_total: number;
  total: number;
  paid_amount: number;
  balance_due: number;
  notes: string | null;
  created_by: string | null;
  metadata_: Record<string, unknown> | null;
  created_at: string;
  updated_at: string;
  customer_name?: string | null;
  order_number?: string | null;
  items: InvoiceItemResponse[];
  created_by_name?: string | null;
  is_overdue?: boolean | null;
}

export interface InvoiceDetailResponse extends InvoiceResponse {
  payments: PaymentResponse[];
}

export interface InvoiceCreateRequest {
  order_id: string;
  due_date?: string | null;
  notes?: string | null;
}

export interface InvoiceUpdateRequest {
  due_date?: string | null;
  notes?: string | null;
  status?: InvoiceStatus | null;
}

// ============================================================================
// Fulfillment Types
// ============================================================================

export interface FulfillmentItemCreate {
  order_item_id: string;
  product_id: string;
  variant_id?: string | null;
  quantity: number;
  metadata_?: Record<string, unknown> | null;
}

export interface FulfillmentItemResponse {
  id: string;
  fulfillment_id: string;
  order_item_id: string;
  product_id: string;
  variant_id: string | null;
  quantity: number;
  metadata_: Record<string, unknown> | null;
  created_at: string;
  product_name?: string | null;
  product_sku?: string | null;
  variant_name?: string | null;
}

export interface OrderFulfillmentResponse {
  id: string;
  organization_id: string;
  order_id: string;
  warehouse_id: string;
  fulfillment_number: string;
  status: FulfillmentStatus;
  shipping_method: string | null;
  tracking_number: string | null;
  shipping_cost: number | null;
  shipped_at: string | null;
  delivered_at: string | null;
  notes: string | null;
  created_by: string | null;
  metadata_: Record<string, unknown> | null;
  created_at: string;
  updated_at: string;
  warehouse_name?: string | null;
  items: FulfillmentItemResponse[];
  created_by_name?: string | null;
}

export interface OrderFulfillmentCreateRequest {
  warehouse_id: string;
  shipping_method?: string | null;
  notes?: string | null;
  items: FulfillmentItemCreate[];
  metadata_?: Record<string, unknown> | null;
}

export interface FulfillmentShipRequest {
  tracking_number?: string | null;
  items?: Array<Record<string, unknown>> | null;
}

// ============================================================================
// Payment Types
// ============================================================================

export interface PaymentResponse {
  id: string;
  organization_id: string;
  subscription_id: string | null;
  invoice_id: string | null;
  customer_id: string;
  payment_number: string;
  amount: number;
  method: string;
  status: string;
  transaction_id: string | null;
  payment_date: string;
  notes: string | null;
  metadata_: Record<string, unknown> | null;
  created_at: string;
  updated_at: string;
  invoice_number?: string | null;
  customer_name?: string | null;
}

// ============================================================================
// Query Parameters
// ============================================================================

export interface QuotationQueryParams {
  status?: SalesQuotationStatus;
  customer_id?: string;
  start_date?: string;
  end_date?: string;
  search?: string;
  page?: number;
  limit?: number;
  offset?: number;
}

export interface OrderQueryParams {
  status?: SalesOrderStatus;
  customer_id?: string;
  start_date?: string;
  end_date?: string;
  search?: string;
  page?: number;
  limit?: number;
  offset?: number;
}

export interface InvoiceQueryParams {
  status?: InvoiceStatus;
  customer_id?: string;
  order_id?: string;
  start_date?: string;
  end_date?: string;
  search?: string;
  page?: number;
  limit?: number;
  offset?: number;
}

export interface FulfillmentQueryParams {
  status?: FulfillmentStatus;
  order_id?: string;
  warehouse_id?: string;
  start_date?: string;
  end_date?: string;
  search?: string;
  page?: number;
  limit?: number;
  offset?: number;
}

// ============================================================================
// Summary Types
// ============================================================================

export interface OrderSummary {
  total_orders?: number;
  total_revenue?: number;
  average_order_value?: number;
  orders_by_status?: Record<string, number>;
}