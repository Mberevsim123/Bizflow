import { create } from "zustand"
import { persist } from "zustand/middleware"
import type { MarketplaceProduct, MarketplaceVariant } from "@/features/marketplace/types"

export type CustomerCartItem = {
  productId: string
  organizationId: string
  businessName: string
  productName: string
  sku: string
  imageUrl: string | null
  currency: string
  unitPrice: string | number | null
  availableQuantity: number | null
  inStock: boolean
  variantId: string | null
  variantName: string | null
  quantity: number
}

type CustomerCartState = {
  items: CustomerCartItem[]
  addItem: (product: MarketplaceProduct, variant?: MarketplaceVariant | null, quantity?: number) => void
  updateQuantity: (productId: string, variantId: string | null, quantity: number) => void
  removeItem: (productId: string, variantId: string | null) => void
  clear: () => void
  itemCount: () => number
  subtotal: () => number
}

function itemKey(productId: string, variantId: string | null) {
  return `${productId}:${variantId || "base"}`
}

export const useCustomerCartStore = create<CustomerCartState>()(
  persist(
    (set, get) => ({
      items: [],

      addItem: (product, variant = null, quantity = 1) =>
        set((state) => {
          const key = itemKey(product.id, variant?.id || null)
          const existing = state.items.find((item) => itemKey(item.productId, item.variantId) === key)
          const unitPrice = variant?.price ?? product.price
          const nextQuantity = Math.max(1, quantity)
          if (existing) {
            return {
              items: state.items.map((item) =>
                itemKey(item.productId, item.variantId) === key
                  ? { ...item, quantity: item.quantity + nextQuantity }
                  : item
              ),
            }
          }
          return {
            items: [
              ...state.items,
              {
                productId: product.id,
                organizationId: product.organization_id,
                businessName: product.business_name,
                productName: product.name,
                sku: variant?.sku || product.sku,
                imageUrl: variant?.image_url || product.primary_image_url,
                currency: product.currency,
                unitPrice,
                availableQuantity: variant?.available_quantity ?? product.available_quantity,
                inStock: variant?.in_stock ?? product.in_stock,
                variantId: variant?.id || null,
                variantName: variant?.name || null,
                quantity: nextQuantity,
              },
            ],
          }
        }),

      updateQuantity: (productId, variantId, quantity) =>
        set((state) => ({
          items: state.items
            .map((item) => {
              if (itemKey(item.productId, item.variantId) !== itemKey(productId, variantId)) {
                return item
              }
              const requested = Math.max(1, quantity)
              const capped =
                item.availableQuantity === null
                  ? requested
                  : Math.min(requested, item.availableQuantity)
              return { ...item, quantity: capped }
            })
            .filter((item) => item.quantity > 0),
        })),

      removeItem: (productId, variantId) =>
        set((state) => ({
          items: state.items.filter((item) => itemKey(item.productId, item.variantId) !== itemKey(productId, variantId)),
        })),

      clear: () => set({ items: [] }),

      itemCount: () => get().items.reduce((total, item) => total + item.quantity, 0),

      subtotal: () =>
        get().items.reduce((total, item) => total + Number(item.unitPrice || 0) * item.quantity, 0),
    }),
    {
      name: "customer-cart-storage",
      partialize: (state) => ({ items: state.items }),
    }
  )
)
