import { z } from "zod"

// ===== Category Schemas =====
export const createCategorySchema = z.object({
  organization_id: z.string().uuid("Invalid organization ID"),
  name: z.string().min(2, "Category name must be at least 2 characters"),
  slug: z.string().min(2, "Slug must be at least 2 characters").optional(),
  description: z.string().optional(),
  parent_id: z.string().uuid("Invalid parent category ID").optional().nullable(),
  display_order: z.number().int().min(0).default(0),
  icon: z.string().optional(),
  image_url: z.string().url("Invalid URL").optional().or(z.literal("")),
  is_active: z.boolean().default(true),
  metadata: z.record(z.unknown()).optional(),
})

export type CreateCategoryFormValues = z.infer<typeof createCategorySchema>

export const updateCategorySchema = createCategorySchema
  .omit({ organization_id: true })
  .partial()
  .extend({
    parent_id: z.string().uuid("Invalid parent category ID").optional().nullable(),
  })

export type UpdateCategoryFormValues = z.infer<typeof updateCategorySchema>

// ===== Product Schemas =====
export const createProductSchema = z.object({
  organization_id: z.string().uuid("Invalid organization ID"),
  sku: z.string().min(1, "SKU is required"),
  name: z.string().min(2, "Product name must be at least 2 characters"),
  slug: z.string().min(2, "Slug must be at least 2 characters").optional(),
  category_id: z.string().uuid("Invalid category ID").optional().nullable(),
  description: z.string().optional(),
  short_description: z.string().optional(),
  barcode: z.string().optional(),
  status: z.enum(["draft", "active", "inactive", "discontinued"]).default("draft"),
  unit: z.string().optional(),
  weight: z.number().min(0).optional(),
  weight_unit: z.string().optional(),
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

export type CreateProductFormValues = z.infer<typeof createProductSchema>

export const updateProductSchema = createProductSchema
  .omit({ organization_id: true })
  .partial()

export type UpdateProductFormValues = z.infer<typeof updateProductSchema>

// ===== Variant Schemas =====
export const createVariantSchema = z.object({
  sku: z.string().min(1, "SKU is required"),
  name: z.string().min(2, "Variant name must be at least 2 characters"),
  attributes: z.record(z.string()),
  price_adjustment: z.number().optional(),
  cost_price: z.number().min(0).optional(),
  stock_quantity: z.number().int().min(0).default(0),
  reserved_quantity: z.number().int().min(0).default(0),
  low_stock_threshold: z.number().int().min(0).optional(),
  weight: z.number().min(0).optional(),
  image_url: z.string().url("Invalid URL").optional().or(z.literal("")),
  is_active: z.boolean().default(true),
  metadata: z.record(z.unknown()).optional(),
})

export type CreateVariantFormValues = z.infer<typeof createVariantSchema>

export const updateVariantSchema = createVariantSchema.partial()

export type UpdateVariantFormValues = z.infer<typeof updateVariantSchema>

// ===== Price List Schemas =====
export const createPriceListSchema = z.object({
  organization_id: z.string().uuid("Invalid organization ID"),
  name: z.string().min(2, "Price list name must be at least 2 characters"),
  slug: z.string().min(2, "Slug must be at least 2 characters").optional(),
  description: z.string().optional(),
  is_default: z.boolean().default(false),
  currency: z.string().length(3, "Currency code must be 3 characters").default("USD"),
  tax_inclusive: z.boolean().default(false),
  valid_from: z.string().datetime().optional().nullable(),
  valid_to: z.string().datetime().optional().nullable(),
  is_active: z.boolean().default(true),
  metadata: z.record(z.unknown()).optional(),
})

export type CreatePriceListFormValues = z.infer<typeof createPriceListSchema>

export const updatePriceListSchema = createPriceListSchema
  .omit({ organization_id: true })
  .partial()

export type UpdatePriceListFormValues = z.infer<typeof updatePriceListSchema>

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

export type CreatePriceListEntryFormValues = z.infer<typeof createPriceListEntrySchema>

export const updatePriceListEntrySchema = createPriceListEntrySchema
  .omit({ product_id: true, variant_id: true })
  .partial()

export type UpdatePriceListEntryFormValues = z.infer<typeof updatePriceListEntrySchema>