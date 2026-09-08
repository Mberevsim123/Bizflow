import { z } from 'zod';
import { PurchaseOrderType } from './types';

// Helper for HTML input empty string coercion
const emptyToNull = z.literal('').transform(() => null);

// ===== Requisition Schemas =====

export const requisitionItemSchema = z.object({
  product_id: z.string().uuid('Invalid product ID'),
  variant_id: z.string().uuid('Invalid variant ID').or(emptyToNull).optional().nullable(),
  quantity: z.number().int().positive('Quantity must be greater than 0'),
  unit_price: z.number().min(0, 'Price must be 0 or greater').optional().nullable(),
  notes: z.string().max(500, 'Notes cannot exceed 500 characters').or(emptyToNull).optional().nullable(),
  metadata_: z.record(z.unknown()).optional().nullable(),
});

export const createRequisitionSchema = z.object({
  title: z.string().min(1, 'Title is required').max(255, 'Title cannot exceed 255 characters'),
  description: z.string().max(1000, 'Description cannot exceed 1000 characters').or(emptyToNull).optional().nullable(),
  department: z.string().max(100, 'Department cannot exceed 100 characters').or(emptyToNull).optional().nullable(),
  priority: z.enum(['low', 'medium', 'high', 'urgent']).default('medium'),
  required_date: z.string().or(emptyToNull).optional().nullable(),
  notes: z.string().max(500, 'Notes cannot exceed 500 characters').or(emptyToNull).optional().nullable(),
  items: z.array(requisitionItemSchema).min(1, 'At least one item is required'),
  metadata_: z.record(z.unknown()).optional().nullable(),
});

export const updateRequisitionSchema = createRequisitionSchema.partial();

// ===== Purchase Order Schemas =====

export const orderItemSchema = z.object({
  product_id: z.string().uuid('Invalid product ID'),
  variant_id: z.string().uuid('Invalid variant ID').or(emptyToNull).optional().nullable(),
  quantity: z.number().int().positive('Quantity must be greater than 0'),
  unit_price: z.number().min(0, 'Unit price must be 0 or greater'),
  discount_type: z.enum(['percentage', 'fixed']).or(emptyToNull).optional().nullable(),
  discount_value: z.number().min(0).optional().nullable(),
  tax_rate: z.number().min(0).max(100, 'Tax rate cannot exceed 100%').optional().nullable(),
  metadata_: z.record(z.unknown()).optional().nullable(),
});

export const createOrderSchema = z.object({
  supplier_id: z.string().uuid('Please select a valid supplier'),
  order_type: z.nativeEnum(PurchaseOrderType).default(PurchaseOrderType.STANDARD),
  expected_delivery_date: z.string().or(emptyToNull).optional().nullable(),
  currency: z.string().length(3, 'Currency code must be exactly 3 characters').default('USD'),
  shipping_address: z.record(z.unknown()).optional().nullable(),
  billing_address: z.record(z.unknown()).optional().nullable(),
  shipping_method: z.string().max(100).or(emptyToNull).optional().nullable(),
  payment_terms: z.string().max(100).or(emptyToNull).optional().nullable(),
  notes: z.string().max(1000).or(emptyToNull).optional().nullable(),
  items: z.array(orderItemSchema).min(1, 'At least one order item is required'),
  metadata_: z.record(z.unknown()).optional().nullable(),
});

export const updateOrderSchema = z.object({
  expected_delivery_date: z.string().or(emptyToNull).optional().nullable(),
  shipping_address: z.record(z.unknown()).optional().nullable(),
  billing_address: z.record(z.unknown()).optional().nullable(),
  shipping_method: z.string().max(100).or(emptyToNull).optional().nullable(),
  payment_terms: z.string().max(100).or(emptyToNull).optional().nullable(),
  notes: z.string().max(1000).or(emptyToNull).optional().nullable(),
  metadata_: z.record(z.unknown()).optional().nullable(),
});

export const convertRequisitionSchema = z.object({
  supplier_id: z.string().uuid('Please select a supplier'),
  notes: z.string().max(1000).or(emptyToNull).optional().nullable(),
  expected_delivery_date: z.string().or(emptyToNull).optional().nullable(),
});

// ===== Goods Receipt Schemas =====

export const receiptItemSchema = z.object({
  order_item_id: z.string().uuid('Invalid order item ID'),
  product_id: z.string().uuid('Invalid product ID'),
  variant_id: z.string().uuid('Invalid variant ID').or(emptyToNull).optional().nullable(),
  quantity: z.number().int().positive('Quantity received must be at least 1'),
  unit_price: z.number().min(0, 'Unit price must be 0 or greater'),
  notes: z.string().max(500).or(emptyToNull).optional().nullable(),
  metadata_: z.record(z.unknown()).optional().nullable(),
});

export const createReceiptSchema = z.object({
  warehouse_id: z.string().uuid('Please select a destination warehouse'),
  receipt_date: z.string().or(emptyToNull).optional().nullable(),
  notes: z.string().max(1000).or(emptyToNull).optional().nullable(),
  items: z.array(receiptItemSchema).min(1, 'At least one item must be received'),
  metadata_: z.record(z.unknown()).optional().nullable(),
});

// ===== Purchase Return Schemas =====

export const returnItemSchema = z.object({
  order_item_id: z.string().uuid('Invalid order item ID'),
  product_id: z.string().uuid('Invalid product ID'),
  variant_id: z.string().uuid('Invalid variant ID').or(emptyToNull).optional().nullable(),
  quantity: z.number().int().positive('Quantity returned must be at least 1'),
  unit_price: z.number().min(0, 'Unit price must be 0 or greater'),
  reason: z.string().max(500).or(emptyToNull).optional().nullable(),
  metadata_: z.record(z.unknown()).optional().nullable(),
});

export const createReturnSchema = z.object({
  reason: z.string().min(1, 'Reason is required').max(255, 'Reason cannot exceed 255 characters'),
  return_date: z.string().or(emptyToNull).optional().nullable(),
  notes: z.string().max(1000).or(emptyToNull).optional().nullable(),
  items: z.array(returnItemSchema).min(1, 'At least one item must be returned'),
  metadata_: z.record(z.unknown()).optional().nullable(),
});

// ===== Type Exports (Infer Output Types for Form Values) =====

export type RequisitionItemInput = z.input<typeof requisitionItemSchema>;
export type CreateRequisitionInput = z.input<typeof createRequisitionSchema>;
export type UpdateRequisitionInput = z.input<typeof updateRequisitionSchema>;

export type OrderItemInput = z.input<typeof orderItemSchema>;
export type CreateOrderInput = z.input<typeof createOrderSchema>;
export type UpdateOrderInput = z.input<typeof updateOrderSchema>;

export type ConvertRequisitionInput = z.input<typeof convertRequisitionSchema>;
export type CreateReceiptInput = z.input<typeof createReceiptSchema>;
export type CreateReturnInput = z.input<typeof createReturnSchema>;