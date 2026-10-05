/**
 * Inventory Module - Zod Validation Schemas
 * Matches backend Pydantic schemas exactly
 */

import { z } from "zod"
import {
  MOVEMENT_TYPES,
  MOVEMENT_STATUSES,
  RESERVATION_STATUSES,
  TRANSFER_STATUSES,
  COUNT_STATUSES,
  ALERT_TYPES,
} from "./constants"

// ===== Shared Schemas =====

export const movementTypeSchema = z.enum(MOVEMENT_TYPES.map((t) => t.value) as [string, ...string[]])
export const movementStatusSchema = z.enum(MOVEMENT_STATUSES.map((s) => s.value) as [string, ...string[]])
export const reservationStatusSchema = z.enum(RESERVATION_STATUSES.map((s) => s.value) as [string, ...string[]])
export const transferStatusSchema = z.enum(TRANSFER_STATUSES.map((s) => s.value) as [string, ...string[]])
export const countStatusSchema = z.enum(COUNT_STATUSES.map((s) => s.value) as [string, ...string[]])
export const alertTypeSchema = z.enum(ALERT_TYPES.map((a) => a.value) as [string, ...string[]])

const optionalDateTimeSchema = z
  .union([
    z.string().refine((value) => !Number.isNaN(Date.parse(value)), "Invalid date/time"),
    z.literal(""),
  ])
  .nullable()
  .optional()
  .transform((value) => (value === "" ? null : value))

const optionalUuidSchema = (message: string) =>
  z
    .union([z.string().uuid(message), z.literal("")])
    .nullable()
    .optional()
    .transform((value) => (value === "" ? null : value))

// ===== Stock Adjustment Schema =====

export const stockAdjustmentSchema = z.object({
  warehouse_id: z.string().uuid("Invalid warehouse ID"),
  product_id: z.string().uuid("Invalid product ID"),
  variant_id: optionalUuidSchema("Invalid variant ID"),
  quantity: z.number().int("Quantity must be a whole number"),
  reason: z.string().min(1, "Reason is required"),
  reference_type: z.string().optional().nullable(),
  reference_id: optionalUuidSchema("Invalid reference ID"),
  metadata: z.record(z.unknown()).nullable().optional(),
})

export type StockAdjustmentFormValues = z.infer<typeof stockAdjustmentSchema>

// ===== Movement Schemas =====

export const movementItemSchema = z.object({
  product_id: z.string().uuid("Invalid product ID"),
  variant_id: optionalUuidSchema("Invalid variant ID"),
  quantity: z.number().int().min(1, "Quantity must be positive"),
  unit_cost: z.number().min(0, "Unit cost must be non-negative").nullable().optional(),
  metadata: z.record(z.unknown()).nullable().optional(),
})

export const createMovementSchema = z
  .object({
    warehouse_id: z.string().uuid("Invalid warehouse ID"),
    movement_type: movementTypeSchema,
    reference_type: z.string().nullable().optional(),
    reference_id: optionalUuidSchema("Invalid reference ID"),
    description: z.string().nullable().optional(),
    movement_date: optionalDateTimeSchema,
    items: z.array(movementItemSchema).min(1, "At least one item is required"),
    metadata: z.record(z.unknown()).nullable().optional(),
  })
  .refine((data) => data.items.length > 0, {
    message: "At least one item is required",
    path: ["items"],
  })

export type CreateMovementFormValues = z.infer<typeof createMovementSchema>

// ===== Reservation Schemas =====

export const createReservationSchema = z.object({
  warehouse_id: z.string().uuid("Invalid warehouse ID"),
  product_id: z.string().uuid("Invalid product ID"),
  variant_id: optionalUuidSchema("Invalid variant ID"),
  reference_type: z.string().min(1, "Reference type is required"),
  reference_id: z.string().uuid("Invalid reference ID"),
  reference_item_id: optionalUuidSchema("Invalid reference item ID"),
  quantity: z.number().int().min(1, "Quantity must be positive"),
  expires_at: optionalDateTimeSchema,
  metadata: z.record(z.unknown()).nullable().optional(),
})

export type CreateReservationFormValues = z.infer<typeof createReservationSchema>

// ===== Transfer Schemas =====

export const transferItemSchema = z.object({
  product_id: z.string().uuid("Invalid product ID"),
  variant_id: optionalUuidSchema("Invalid variant ID"),
  quantity_requested: z.number().int().min(1, "Quantity must be positive"),
  unit_cost: z.number().min(0, "Unit cost must be non-negative").nullable().optional(),
  metadata: z.record(z.unknown()).nullable().optional(),
})

export const createTransferSchema = z
  .object({
    source_warehouse_id: z.string().uuid("Invalid warehouse ID"),
    destination_warehouse_id: z.string().uuid("Invalid warehouse ID"),
    description: z.string().nullable().optional(),
    expected_delivery_date: optionalDateTimeSchema,
    items: z.array(transferItemSchema).min(1, "At least one item is required"),
    metadata: z.record(z.unknown()).nullable().optional(),
  })
  .refine((data) => data.source_warehouse_id !== data.destination_warehouse_id, {
    message: "Source and destination warehouses must be different",
    path: ["destination_warehouse_id"],
  })
  .refine((data) => data.items.length > 0, {
    message: "At least one item is required",
    path: ["items"],
  })

export type CreateTransferFormValues = z.infer<typeof createTransferSchema>

// ===== Count Schemas =====

export const countItemSchema = z.object({
  product_id: z.string().uuid("Invalid product ID"),
  variant_id: optionalUuidSchema("Invalid variant ID"),
  system_quantity: z.number().int().min(0).default(0),
  notes: z.string().nullable().optional(),
  metadata: z.record(z.unknown()).nullable().optional(),
})

export const createCountSchema = z
  .object({
    warehouse_id: z.string().uuid("Invalid warehouse ID"),
    count_type: z.string().default("full").optional(),
    description: z.string().nullable().optional(),
    scheduled_date: optionalDateTimeSchema,
    items: z.array(countItemSchema).min(1, "At least one item is required"),
    metadata: z.record(z.unknown()).nullable().optional(),
  })
  .refine((data) => data.items.length > 0, {
    message: "At least one item is required",
    path: ["items"],
  })

export type CreateCountFormValues = z.infer<typeof createCountSchema>

// ===== Record Count Schema =====

export const recordCountItemSchema = z.object({
  product_id: z.string().uuid("Invalid product ID"),
  variant_id: optionalUuidSchema("Invalid variant ID"),
  counted_quantity: z.number().int().min(0, "Counted quantity must be non-negative"),
  notes: z.string().nullable().optional(),
})

export const recordCountSchema = z
  .object({
    items: z.array(recordCountItemSchema).min(1, "At least one item is required"),
  })
  .refine((data) => data.items.length > 0, {
    message: "At least one item is required",
    path: ["items"],
  })

export type RecordCountFormValues = z.infer<typeof recordCountSchema>
