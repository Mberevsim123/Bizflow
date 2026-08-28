// ===== Category Types =====
export interface Category {
  id: string
  organization_id: string
  parent_id: string | null
  name: string
  slug: string
  description: string | null
  icon: string | null
  image_url: string | null
  is_active: boolean
  display_order: number
  metadata: Record<string, unknown> | null
  created_at: string
  updated_at: string
}

export interface CategoryTree extends Category {
  children: CategoryTree[]
  product_count?: number
}

// ===== Product Types =====
export interface Product {
  id: string
  organization_id: string
  category_id: string | null
  sku: string
  barcode: string | null
  name: string
  slug: string
  description: string | null
  short_description: string | null
  status: ProductStatus
  unit: string | null
  weight: number | null
  weight_unit: string | null
  dimensions: Record<string, number> | null
  is_taxable: boolean
  tax_rate: number | null
  is_virtual: boolean
  is_track_inventory: boolean
  min_stock_level: number | null
  max_stock_level: number | null
  reorder_point: number | null
  metadata: Record<string, unknown> | null
  created_at: string
  updated_at: string
  deleted_at: string | null
}

export interface ProductDetail extends Product {
  category: Category | null
  variants: ProductVariant[]
  images: ProductImage[]
  prices: PriceListEntry[]
}

export type ProductStatus = "draft" | "active" | "inactive" | "discontinued"

// ===== Product Variant Types =====
export interface ProductVariant {
  id: string
  product_id: string
  sku: string
  name: string
  attributes: Record<string, string>
  price_adjustment: number | null
  cost_price: number | null
  stock_quantity: number
  reserved_quantity: number
  low_stock_threshold: number | null
  weight: number | null
  image_url: string | null
  is_active: boolean
  metadata: Record<string, unknown> | null
  created_at: string
  updated_at: string
}

// ===== Product Image Types =====
export interface ProductImage {
  id: string
  product_id: string
  variant_id: string | null
  url: string
  alt_text: string | null
  is_primary: boolean
  display_order: number
  metadata: Record<string, unknown> | null
  created_at: string
}

// ===== Price List Types =====
export interface PriceList {
  id: string
  organization_id: string
  name: string
  slug: string
  description: string | null
  is_default: boolean
  currency: string
  tax_inclusive: boolean
  valid_from: string | null
  valid_to: string | null
  is_active: boolean
  metadata: Record<string, unknown> | null
  created_at: string
  updated_at: string
}

export interface PriceListDetail extends PriceList {
  entries: PriceListEntry[]
}

export interface PriceListEntry {
  id: string
  price_list_id: string
  product_id: string
  variant_id: string | null
  price: number
  compare_at_price: number | null
  cost_price: number | null
  min_quantity: number
  max_quantity: number | null
  is_active: boolean
  metadata: Record<string, unknown> | null
  created_at: string
  updated_at: string
}

export interface ProductPrice {
  product_id: string
  variant_id: string | null
  price: number
  compare_at_price: number | null
  min_quantity: number
  max_quantity: number | null
  currency: string
  tax_inclusive: boolean
  price_list_id: string
  price_list_name: string
}

// ===== Request Types =====
export interface CreateCategoryRequest {
  organization_id: string
  name: string
  slug?: string
  description?: string
  parent_id?: string
  display_order?: number
  icon?: string
  image_url?: string
  is_active?: boolean
  metadata?: Record<string, unknown>
}

export interface UpdateCategoryRequest {
  name?: string
  slug?: string
  description?: string
  parent_id?: string | null
  display_order?: number
  icon?: string
  image_url?: string
  is_active?: boolean
  metadata?: Record<string, unknown>
}

export interface CreateProductRequest {
  organization_id: string
  sku: string
  name: string
  slug?: string
  category_id?: string
  description?: string
  short_description?: string
  barcode?: string
  status?: ProductStatus
  unit?: string
  weight?: number
  weight_unit?: string
  dimensions?: Record<string, number>
  is_taxable?: boolean
  tax_rate?: number
  is_virtual?: boolean
  is_track_inventory?: boolean
  min_stock_level?: number
  max_stock_level?: number
  reorder_point?: number
  metadata?: Record<string, unknown>
}

export interface UpdateProductRequest {
  sku?: string
  name?: string
  slug?: string
  category_id?: string | null
  description?: string
  short_description?: string
  barcode?: string
  status?: ProductStatus
  unit?: string
  weight?: number
  weight_unit?: string
  dimensions?: Record<string, number>
  is_taxable?: boolean
  tax_rate?: number
  is_virtual?: boolean
  is_track_inventory?: boolean
  min_stock_level?: number
  max_stock_level?: number
  reorder_point?: number
  metadata?: Record<string, unknown>
}

export interface CreateVariantRequest {
  sku: string
  name: string
  attributes: Record<string, string>
  price_adjustment?: number
  cost_price?: number
  stock_quantity?: number
  reserved_quantity?: number
  low_stock_threshold?: number
  weight?: number
  image_url?: string
  is_active?: boolean
  metadata?: Record<string, unknown>
}

export interface UpdateVariantRequest {
  sku?: string
  name?: string
  attributes?: Record<string, string>
  price_adjustment?: number
  cost_price?: number
  stock_quantity?: number
  reserved_quantity?: number
  low_stock_threshold?: number
  weight?: number
  image_url?: string
  is_active?: boolean
  metadata?: Record<string, unknown>
}

export interface CreatePriceListRequest {
  organization_id: string
  name: string
  slug?: string
  description?: string
  is_default?: boolean
  currency?: string
  tax_inclusive?: boolean
  valid_from?: string
  valid_to?: string
  is_active?: boolean
  metadata?: Record<string, unknown>
}

export interface UpdatePriceListRequest {
  name?: string
  slug?: string
  description?: string
  is_default?: boolean
  currency?: string
  tax_inclusive?: boolean
  valid_from?: string
  valid_to?: string
  is_active?: boolean
  metadata?: Record<string, unknown>
}

export interface CreatePriceListEntryRequest {
  product_id: string
  variant_id?: string
  price: number
  compare_at_price?: number
  cost_price?: number
  min_quantity?: number
  max_quantity?: number
  is_active?: boolean
  metadata?: Record<string, unknown>
}

export interface UpdatePriceListEntryRequest {
  price?: number
  compare_at_price?: number
  cost_price?: number
  min_quantity?: number
  max_quantity?: number
  is_active?: boolean
  metadata?: Record<string, unknown>
}