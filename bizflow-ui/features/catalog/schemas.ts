import { z } from "zod"

const optionalText = (max?: number) => {
  const schema = max ? z.string().max(max) : z.string()
  return schema.optional().or(z.literal(""))
}

const optionalUrl = z.string().url("Invalid URL").optional().or(z.literal(""))

// ===== Category Schemas =====
export const createCategorySchema = z.object({
  name: z.string().min(2, "Category name must be at least 2 characters"),
  slug: z.string().min(2, "Slug must be at least 2 characters").optional().or(z.literal("")),
  description: optionalText(),
  parent_id: z.string().uuid("Invalid parent category ID").optional().nullable(),
  display_order: z.number().int().min(0).default(0),
  icon: optionalText(),
  image_url: optionalUrl,
  is_active: z.boolean().default(true),
  metadata: z.record(z.unknown()).optional(),
})

export type CreateCategoryFormValues = z.input<typeof createCategorySchema>
export type CreateCategorySubmitValues = z.output<typeof createCategorySchema>

export const updateCategorySchema = createCategorySchema
  .partial()
  .extend({
    parent_id: z.string().uuid("Invalid parent category ID").optional().nullable(),
  })

export type UpdateCategoryFormValues = z.input<typeof updateCategorySchema>
export type UpdateCategorySubmitValues = z.output<typeof updateCategorySchema>

// ===== Product Schemas =====
export const createProductSchema = z.object({
  sku: z.string().min(1, "SKU is required"),
  name: z.string().min(2, "Product name must be at least 2 characters"),
  slug: z.string().min(2, "Slug must be at least 2 characters").optional().or(z.literal("")),
  category_id: z.string().uuid("Invalid category ID").optional().nullable(),
  description: optionalText(),
  short_description: optionalText(),
  barcode: optionalText(),
  product_type: z.enum(["physical", "service", "digital", "bundle", "component"]).default("physical"),
  brand: optionalText(120),
  manufacturer: optionalText(120),
  manufacturer_part_number: optionalText(100),
  gtin: z.string().min(8).max(14).optional().or(z.literal("")),
  hs_code: optionalText(20),
  country_of_origin: z.string().length(2).optional().or(z.literal("")),
  external_reference: optionalText(100),
  status: z.enum(["draft", "active", "inactive", "discontinued"]).default("draft"),
  unit: optionalText(),
  weight: z.number().min(0).optional(),
  weight_unit: optionalText(),
  dimensions: z.record(z.number()).optional(),
  is_taxable: z.boolean().default(true),
  tax_rate: z.number().min(0).max(100).optional(),
  is_virtual: z.boolean().default(false),
  is_track_inventory: z.boolean().default(true),
  min_stock_level: z.number().int().min(0).optional(),
  max_stock_level: z.number().int().min(0).optional(),
  reorder_point: z.number().int().min(0).optional(),
  metadata: z.record(z.unknown()).optional(),
})

export type CreateProductFormValues = z.input<typeof createProductSchema>
export type CreateProductSubmitValues = z.output<typeof createProductSchema>

export const updateProductSchema = createProductSchema
  .partial()

export type UpdateProductFormValues = z.input<typeof updateProductSchema>
export type UpdateProductSubmitValues = z.output<typeof updateProductSchema>

// ===== Variant Schemas =====
export const createVariantSchema = z.object({
  sku: z.string().min(1, "SKU is required"),
  name: z.string().min(2, "Variant name must be at least 2 characters"),
  attributes: z.record(z.string()),
  price_adjustment: z.number().optional(),
  cost_price: z.number().min(0).optional(),
  weight: z.number().min(0).optional(),
  image_url: optionalUrl,
  is_active: z.boolean().default(true),
  metadata: z.record(z.unknown()).optional(),
})

export type CreateVariantFormValues = z.input<typeof createVariantSchema>
export type CreateVariantSubmitValues = z.output<typeof createVariantSchema>

export const updateVariantSchema = createVariantSchema.partial()

export type UpdateVariantFormValues = z.input<typeof updateVariantSchema>
export type UpdateVariantSubmitValues = z.output<typeof updateVariantSchema>

// ===== Price List Schemas =====
export const createPriceListSchema = z.object({
  name: z.string().min(2, "Price list name must be at least 2 characters"),
  slug: z.string().min(2, "Slug must be at least 2 characters").optional().or(z.literal("")),
  description: optionalText(),
  is_default: z.boolean().default(false),
  currency: z.string().length(3, "Currency code must be 3 characters").default("USD"),
  tax_inclusive: z.boolean().default(false),
  valid_from: optionalText().nullable(),
  valid_to: optionalText().nullable(),
  is_active: z.boolean().default(true),
  metadata: z.record(z.unknown()).optional(),
})

export type CreatePriceListFormValues = z.input<typeof createPriceListSchema>
export type CreatePriceListSubmitValues = z.output<typeof createPriceListSchema>

export const updatePriceListSchema = createPriceListSchema
  .partial()

export type UpdatePriceListFormValues = z.input<typeof updatePriceListSchema>
export type UpdatePriceListSubmitValues = z.output<typeof updatePriceListSchema>

// ===== Price List Entry Schemas =====
export const createPriceListEntrySchema = z.object({
  product_id: z.string().uuid("Invalid product ID"),
  variant_id: z.string().uuid("Invalid variant ID").optional().nullable(),
  price: z.number().min(0, "Price must be positive"),
  compare_at_price: z.number().min(0).optional(),
  cost_price: z.number().min(0).optional(),
  min_quantity: z.number().int().min(1).default(1),
  max_quantity: z.number().int().min(1).optional().nullable(),
  is_active: z.boolean().default(true),
  metadata: z.record(z.unknown()).optional(),
})

export type CreatePriceListEntryFormValues = z.input<typeof createPriceListEntrySchema>
export type CreatePriceListEntrySubmitValues = z.output<typeof createPriceListEntrySchema>

export const updatePriceListEntrySchema = createPriceListEntrySchema
  .omit({ product_id: true, variant_id: true })
  .partial()

export type UpdatePriceListEntryFormValues = z.input<typeof updatePriceListEntrySchema>
export type UpdatePriceListEntrySubmitValues = z.output<typeof updatePriceListEntrySchema>
