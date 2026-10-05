import {
  movementItemSchema,
  movementTypeSchema,
  transferItemSchema,
  type CreateMovementFormValues,
  type CreateTransferFormValues,
} from "./schemas"
import { z } from "zod"

export type InventoryMovementDraft = Partial<CreateMovementFormValues>
export type InventoryTransferDraft = Partial<CreateTransferFormValues>

const inventoryMovementDraftSchema = z
  .object({
    warehouse_id: z.string().uuid(),
    movement_type: movementTypeSchema,
    reference_type: z.string().nullable(),
    reference_id: z.string().uuid().nullable(),
    description: z.string().nullable(),
    movement_date: z.string().nullable(),
    items: z.array(movementItemSchema),
    metadata: z.record(z.unknown()).nullable(),
  })
  .partial()

const inventoryTransferDraftSchema = z
  .object({
    source_warehouse_id: z.string().uuid(),
    destination_warehouse_id: z.string().uuid(),
    description: z.string().nullable(),
    expected_delivery_date: z.string().nullable(),
    items: z.array(transferItemSchema),
    metadata: z.record(z.unknown()).nullable(),
  })
  .partial()

export function validateInventoryMovementDraft(value: Record<string, unknown>): InventoryMovementDraft {
  return validateDraft(value, inventoryMovementDraftSchema) as InventoryMovementDraft
}

export function validateInventoryTransferDraft(value: Record<string, unknown>): InventoryTransferDraft {
  return validateDraft(value, inventoryTransferDraftSchema) as InventoryTransferDraft
}

function validateDraft(value: Record<string, unknown>, schema: { safeParse: (input: unknown) => { success: boolean; data?: unknown } }) {
  const compacted = compactDraft(value)
  const parsed = schema.safeParse(compacted)

  if (!parsed.success || !parsed.data || typeof parsed.data !== "object") {
    return {}
  }

  return parsed.data as Record<string, unknown>
}

function compactDraft(value: Record<string, unknown>) {
  return Object.fromEntries(
    Object.entries(value).filter(([, entry]) => entry !== undefined)
  )
}
