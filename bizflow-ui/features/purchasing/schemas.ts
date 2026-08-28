import { z } from "zod"

// ===== Requisition Schemas =====
export const requisitionItemSchema = z.object({
  product_id: z.string().uuid("Invalid product ID"),
  variant_id: z.string().uuid("Invalid variant ID").optional().nullable(),
  quantity: z.number().int().min(1, "Quantity must be positive"),
  unit_price: z.number().min(0).optional().nullable(),
  notes: z.string().optional().nullable(),
  metadata: z.record(z.unknown()).optional(),
})

export const createRequisitionSchema = z.object({
  title: z.string().min(1, "Title is required"),
  description: z.string().optional().nullable(),
  department: z.string().optional().nullable(),
  priority: z.string().default("medium"),
  required_date: z.string().optional().nullable(),
  notes: z.string().optional().nullable(),
  items: z.array(requisitionItemSchema).min(1, "At least one item is required"),
  metadata: z.record(z.unknown()).optional(),
})

export type CreateRequisitionFormValues = z.infer<typeof createRequisitionSchema>

export const updateRequisitionSchema = createRequisitionSchema
  .omit({ items: true })
  .partial()

export type UpdateRequisitionFormValues = z.infer<typeof updateRequisitionSchema>

// ===== Order Schemas =====
export const orderItemSchema = z.object({
  product_id: z.string().uuid("Invalid product ID"),
  variant_id: z.string().uuid("Invalid variant ID").optional().nullable(),
  quantity: z.number().int().min(1, "Quantity must be positive"),
  unit_price: z.number().min(0, "Unit price must be positive"),
  discount_type: z.enum(["percentage", "fixed"]).optional().nullable(),
  discount_value: z.number().min(0).optional().nullable(),
  tax_rate: z.number().min(0).max(100).optional().nullable(),
  metadata: z.record(z.unknown()).optional(),
})

export const createOrderSchema = z.object({
  supplier_id: z.string().uuid("Invalid supplier ID"),
  order_type: z.enum(["standard", "drop_ship", "consignment", "service"]).default("standard"),
  expected_delivery_date: z.string().optional().nullable(),
  currency: z.string().length(3).default("USD"),
  shipping_address: z.record(z.unknown()).optional().nullable(),
  billing_address: z.record(z.unknown()).optional().nullable(),
  shipping_method: z.string().optional().nullable(),
  payment_terms: z.string().optional().nullable(),
  notes: z.string().optional().nullable(),
  items: z.array(orderItemSchema).min(1, "At least one item is required"),
  metadata: z.record(z.unknown()).optional(),
})

export type CreateOrderFormValues = z.infer<typeof createOrderSchema>

export const updateOrderSchema = createOrderSchema
  .omit({ supplier_id: true, items: true, order_type: true })
  .partial()

export type UpdateOrderFormValues = z.infer<typeof updateOrderSchema>

// ===== Receipt Schemas =====
export const receiptItemSchema = z.object({
  order_item_id: z.string().uuid("Invalid order item ID"),
  product_id: z.string().uuid("Invalid product ID"),
  variant_id: z.string().uuid("Invalid variant ID").optional().nullable(),
  quantity: z.number().int().min(1, "Quantity must be positive"),
  unit_price: z.number().min(0, "Unit price must be positive"),
  notes: z.string().optional().nullable(),
  metadata: z.record(z.unknown()).optional(),
})

export const createReceiptSchema = z.object({
  warehouse_id: z.string().uuid("Invalid warehouse ID"),
  receipt_date: z.string().optional().nullable(),
  notes: z.string().optional().nullable(),
  items: z.array(receiptItemSchema).min(1, "At least one item is required"),
  metadata: z.record(z.unknown()).optional(),
})

export type CreateReceiptFormValues = z.infer<typeof createReceiptSchema>

// ===== Return Schemas =====
export const returnItemSchema = z.object({
  order_item_id: z.string().uuid("Invalid order item ID"),
  product_id: z.string().uuid("Invalid product ID"),
  variant_id: z.string().uuid("Invalid variant ID").optional().nullable(),
  quantity: z.number().int().min(1, "Quantity must be positive"),
  unit_price: z.number().min(0, "Unit price must be positive"),
  reason: z.string().optional().nullable(),
  metadata: z.record(z.unknown()).optional(),
})

export const createReturnSchema = z.object({
  reason: z.string().min(1, "Return reason is required"),
  return_date: z.string().optional().nullable(),
  notes: z.string().optional().nullable(),
  items: z.array(returnItemSchema).min(1, "At least one item is required"),
  metadata: z.record(z.unknown()).optional(),
})

export type CreateReturnFormValues = z.infer<typeof createReturnSchema>