import type { PaginatedResponse } from "@/lib/api-types"
import type { PaymentInitializationResult, PaymentMethod, PaymentProviderCode, PaymentTransaction, PaymentVerificationResult } from "@/features/payments/types"

export type MarketplaceBusiness = {
  id: string
  name: string
  slug: string
  description: string | null
  logo_url: string | null
}

export type MarketplaceProductImage = {
  id: string
  url: string
  alt_text: string | null
  is_primary: boolean
  display_order: number
}

export type MarketplaceVariant = {
  id: string
  product_id: string
  name: string
  sku: string
  attributes: Record<string, unknown>
  image_url: string | null
  price: string | number | null
  compare_at_price: string | number | null
  currency: string
  available_quantity: number | null
  in_stock: boolean
  is_active: boolean
}

export type MarketplaceProduct = {
  id: string
  organization_id: string
  business_name: string
  business_slug: string
  category_id: string | null
  category_name: string | null
  name: string
  slug: string
  sku: string
  product_type: string
  short_description: string | null
  description: string | null
  brand: string | null
  status: string
  primary_image_url: string | null
  price: string | number | null
  compare_at_price: string | number | null
  currency: string
  available_quantity: number | null
  in_stock: boolean
  published_at: string | null
  images: MarketplaceProductImage[]
  variants: MarketplaceVariant[]
}

export type MarketplaceOrderItemCreate = {
  product_id: string
  variant_id?: string | null
  quantity: number
}

export type MarketplaceOrderCreate = {
  organization_id: string
  items: MarketplaceOrderItemCreate[]
  currency?: string
  shipping_address?: Record<string, unknown> | null
  billing_address?: Record<string, unknown> | null
  shipping_method?: string | null
  notes?: string | null
}

export type MarketplaceCheckoutCreate = MarketplaceOrderCreate & {
  payment_method: PaymentMethod
  provider?: PaymentProviderCode | null
  callback_url?: string | null
}

export type MarketplaceOrderItem = {
  id: string
  product_id: string
  variant_id: string | null
  product_name: string | null
  product_sku: string | null
  variant_name: string | null
  quantity: number
  unit_price: string | number
  subtotal: string | number
  tax_amount: string | number
  discount_amount: string | number
  total: string | number
}

export type MarketplaceOrder = {
  id: string
  organization_id: string
  business_name: string | null
  order_number: string
  status: string
  order_date: string
  currency: string
  subtotal: string | number
  tax_total: string | number
  discount_total: string | number
  total: string | number
  paid_amount: string | number
  balance_due: string | number
  shipping_address: Record<string, unknown> | null
  billing_address: Record<string, unknown> | null
  shipping_method: string | null
  tracking_number: string | null
  notes: string | null
  items: MarketplaceOrderItem[]
  created_at: string
  updated_at: string
}

export type MarketplaceCheckout = {
  order: MarketplaceOrder
  payment: PaymentTransaction
  initialization: PaymentInitializationResult
}

export type MarketplacePaymentVerification = {
  order: MarketplaceOrder
  payment: PaymentTransaction
  verification: PaymentVerificationResult
}

export type MarketplaceListParams = {
  page?: number
  pageSize?: number
  search?: string
  organizationId?: string
  categoryId?: string
}

export type MarketplacePage<T> = PaginatedResponse<T>
