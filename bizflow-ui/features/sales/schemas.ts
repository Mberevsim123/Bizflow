// features/sales/schemas.ts
/**
 * Sales module Zod schemas for form validation
 */

import { z } from "zod";
import {
  DiscountType,
  SalesOrderStatus,
  InvoiceStatus,
} from "./types";
import { DEFAULT_CURRENCY, VALIDATION_LIMITS } from "./constants";

// ============================================================================
// Common Schemas
// ============================================================================

export const addressSchema = z.object({
  line1: z.string().min(1, "Address line 1 is required"),
  line2: z.string().optional(),
  city: z.string().min(1, "City is required"),
  state: z.string().optional(),
  postal_code: z.string().min(1, "Postal code is required"),
  country: z.string().min(1, "Country is required"),
  phone: z.string().optional(),
  email: z.string().email("Invalid email").optional(),
});

export const quotationItemSchema = z.object({
  product_id: z.string().uuid("Invalid product ID"),
  variant_id: z.string().uuid("Invalid variant ID").nullable().optional(),
  quantity: z.number().int().positive("Quantity must be positive"),
  unit_price: z.number().positive("Unit price must be positive"),
  discount_type: z.nativeEnum(DiscountType).nullable().optional(),
  discount_value: z.number().min(0, "Discount cannot be negative").nullable().optional(),
  tax_rate: z.number().min(0, "Tax rate cannot be negative").max(100, "Tax rate cannot exceed 100%").nullable().optional(),
  metadata_: z.record(z.unknown()).nullable().optional(),
});

// ============================================================================
// Quotation Schemas
// ============================================================================

export const createQuotationSchema = z.object({
  customer_id: z.string().uuid("Please select a customer"),
  valid_until: z.string().datetime().nullable().optional(),
  currency: z.string().length(3, "Currency must be 3 characters").default(DEFAULT_CURRENCY),
  notes: z.string().max(VALIDATION_LIMITS.maxNotesLength, "Notes too long").nullable().optional(),
  terms: z.string().max(VALIDATION_LIMITS.maxTermsLength, "Terms too long").nullable().optional(),
  items: z.array(quotationItemSchema).min(1, "At least one item is required"),
  metadata_: z.record(z.unknown()).nullable().optional(),
});

export const updateQuotationSchema = z.object({
  valid_until: z.string().datetime().nullable().optional(),
  notes: z.string().max(VALIDATION_LIMITS.maxNotesLength, "Notes too long").nullable().optional(),
  terms: z.string().max(VALIDATION_LIMITS.maxTermsLength, "Terms too long").nullable().optional(),
  metadata_: z.record(z.unknown()).nullable().optional(),
});

export const convertQuotationSchema = z.object({
  notes: z.string().max(VALIDATION_LIMITS.maxNotesLength, "Notes too long").nullable().optional(),
  shipping_address: addressSchema.nullable().optional(),
  billing_address: addressSchema.nullable().optional(),
  shipping_method: z.string().max(VALIDATION_LIMITS.maxShippingMethodLength, "Shipping method too long").nullable().optional(),
});

// ============================================================================
// Order Schemas
// ============================================================================

export const orderItemSchema = z.object({
  product_id: z.string().uuid("Invalid product ID"),
  variant_id: z.string().uuid("Invalid variant ID").nullable().optional(),
  quantity: z.number().int().positive("Quantity must be positive"),
  unit_price: z.number().positive("Unit price must be positive"),
  discount_type: z.nativeEnum(DiscountType).nullable().optional(),
  discount_value: z.number().min(0, "Discount cannot be negative").nullable().optional(),
  tax_rate: z.number().min(0, "Tax rate cannot be negative").max(100, "Tax rate cannot exceed 100%").nullable().optional(),
  metadata_: z.record(z.unknown()).nullable().optional(),
});

export const createOrderSchema = z.object({
  customer_id: z.string().uuid("Please select a customer"),
  order_date: z.string().datetime().nullable().optional(),
  currency: z.string().length(3, "Currency must be 3 characters").default(DEFAULT_CURRENCY),
  shipping_address: addressSchema.nullable().optional(),
  billing_address: addressSchema.nullable().optional(),
  shipping_method: z.string().max(VALIDATION_LIMITS.maxShippingMethodLength, "Shipping method too long").nullable().optional(),
  notes: z.string().max(VALIDATION_LIMITS.maxNotesLength, "Notes too long").nullable().optional(),
  items: z.array(orderItemSchema).min(1, "At least one item is required"),
  metadata_: z.record(z.unknown()).nullable().optional(),
});

export const updateOrderSchema = z.object({
  shipping_address: addressSchema.nullable().optional(),
  billing_address: addressSchema.nullable().optional(),
  shipping_method: z.string().max(VALIDATION_LIMITS.maxShippingMethodLength, "Shipping method too long").nullable().optional(),
  notes: z.string().max(VALIDATION_LIMITS.maxNotesLength, "Notes too long").nullable().optional(),
  metadata_: z.record(z.unknown()).nullable().optional(),
});

export const updateOrderStatusSchema = z.object({
  status: z.nativeEnum(SalesOrderStatus, {
    errorMap: () => ({ message: "Please select a valid status" }),
  }),
  notes: z.string().max(500, "Notes too long").nullable().optional(),
});

// ============================================================================
// Invoice Schemas
// ============================================================================

export const createInvoiceSchema = z.object({
  order_id: z.string().uuid("Invalid order ID"),
  due_date: z.string().datetime().nullable().optional(),
  notes: z.string().max(VALIDATION_LIMITS.maxNotesLength, "Notes too long").nullable().optional(),
});

export const updateInvoiceSchema = z.object({
  due_date: z.string().datetime().nullable().optional(),
  notes: z.string().max(VALIDATION_LIMITS.maxNotesLength, "Notes too long").nullable().optional(),
  status: z.nativeEnum(InvoiceStatus).nullable().optional(),
});

// ============================================================================
// Fulfillment Schemas
// ============================================================================

export const fulfillmentItemSchema = z.object({
  order_item_id: z.string().uuid("Invalid order item"),
  product_id: z.string().uuid("Invalid product ID"),
  variant_id: z.string().uuid("Invalid variant ID").nullable().optional(),
  quantity: z.number().int().positive("Quantity must be positive"),
  metadata_: z.record(z.unknown()).nullable().optional(),
});

export const createFulfillmentSchema = z.object({
  warehouse_id: z.string().uuid("Please select a warehouse"),
  shipping_method: z.string().max(VALIDATION_LIMITS.maxShippingMethodLength, "Shipping method too long").nullable().optional(),
  notes: z.string().max(VALIDATION_LIMITS.maxNotesLength, "Notes too long").nullable().optional(),
  items: z.array(fulfillmentItemSchema).min(1, "At least one item is required"),
  metadata_: z.record(z.unknown()).nullable().optional(),
});

// ============================================================================
// Type inference exports
// ============================================================================

export type CreateQuotationFormData = z.infer<typeof createQuotationSchema>;
export type CreateQuotationFormValues = CreateQuotationFormData;
export type UpdateQuotationFormData = z.infer<typeof updateQuotationSchema>;
export type ConvertQuotationFormData = z.infer<typeof convertQuotationSchema>;
export type CreateOrderFormData = z.infer<typeof createOrderSchema>;
export type CreateOrderFormValues = CreateOrderFormData;
export type UpdateOrderFormData = z.infer<typeof updateOrderSchema>;
export type UpdateOrderStatusFormData = z.infer<typeof updateOrderStatusSchema>;
export type CreateInvoiceFormData = z.infer<typeof createInvoiceSchema>;
export type UpdateInvoiceFormData = z.infer<typeof updateInvoiceSchema>;
export type CreateFulfillmentFormData = z.infer<typeof createFulfillmentSchema>;