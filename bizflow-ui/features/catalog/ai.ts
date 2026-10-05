import { z } from "zod"

import { createProductSchema, type CreateProductFormValues } from "./schemas"
import type { Category } from "./types"

const productAIDraftSchema = createProductSchema.partial()

const PRODUCT_AI_DRAFT_FIELDS = [
  "sku",
  "name",
  "slug",
  "category_id",
  "description",
  "short_description",
  "barcode",
  "product_type",
  "brand",
  "manufacturer",
  "manufacturer_part_number",
  "gtin",
  "hs_code",
  "country_of_origin",
  "external_reference",
  "status",
  "unit",
  "weight",
  "weight_unit",
  "dimensions",
  "is_taxable",
  "tax_rate",
  "is_virtual",
  "is_track_inventory",
  "min_stock_level",
  "max_stock_level",
  "reorder_point",
  "metadata",
] as const satisfies ReadonlyArray<keyof CreateProductFormValues>

type ProductAIDraftField = (typeof PRODUCT_AI_DRAFT_FIELDS)[number]

export type ProductAIDraft = Partial<Pick<CreateProductFormValues, ProductAIDraftField>>

export interface ProductAIDraftInput {
  formValues: CreateProductFormValues
  categories: Category[]
}

export function buildProductAIDraftInput({
  formValues,
  categories,
}: ProductAIDraftInput): Record<string, unknown> {
  return {
    current_form: compactRecord(formValues as Record<string, unknown>),
    available_categories: categories.map((category) => ({
      id: category.id,
      name: category.name,
      parent_id: category.parent_id,
    })),
  }
}

export function validateProductAIDraft(value: Record<string, unknown>): ProductAIDraft {
  const normalized = normalizeProductAIDraft(value)
  const parsed = productAIDraftSchema.safeParse(normalized)

  if (!parsed.success) {
    throw new Error(formatZodError(parsed.error))
  }

  return compactRecord(parsed.data as Record<string, unknown>) as ProductAIDraft
}

function normalizeProductAIDraft(value: Record<string, unknown>): Record<string, unknown> {
  const draft: Record<string, unknown> = {}

  for (const field of PRODUCT_AI_DRAFT_FIELDS) {
    const candidate = value[field] ?? value[toCamelCase(field)]

    if (candidate !== undefined) {
      draft[field] = candidate
    }
  }

  return draft
}

function compactRecord(value: Record<string, unknown>): Record<string, unknown> {
  return Object.fromEntries(
    Object.entries(value).filter(([, entry]) => {
      if (entry === undefined || entry === null) return false
      if (typeof entry === "string" && entry.trim() === "") return false
      if (Array.isArray(entry) && entry.length === 0) return false
      if (typeof entry === "object" && Object.keys(entry).length === 0) return false
      return true
    })
  )
}

function toCamelCase(value: string): string {
  return value.replace(/_([a-z])/g, (_, character: string) => character.toUpperCase())
}

function formatZodError(error: z.ZodError): string {
  return error.issues
    .map((issue) => {
      const path = issue.path.join(".") || "draft"
      return `${path}: ${issue.message}`
    })
    .join("; ")
}
