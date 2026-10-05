import type { Route } from "next"

export const PRODUCT_STATUSES = [
    { value: "draft", label: "Draft" },
    { value: "active", label: "Active" },
    { value: "inactive", label: "Inactive" },
    { value: "discontinued", label: "Discontinued" },
  ] as const
  
export const PRODUCT_STATUS_COLORS: Record<string, string> = {
  draft: "bg-slate-500/10 text-slate-700 border-slate-500/20 dark:text-slate-300",
  active: "bg-emerald-500/10 text-emerald-700 border-emerald-500/20 dark:text-emerald-300",
  inactive: "bg-amber-500/10 text-amber-700 border-amber-500/20 dark:text-amber-300",
  discontinued: "bg-rose-500/10 text-rose-700 border-rose-500/20 dark:text-rose-300",
}

export const PRODUCT_TYPES = [
  { value: "physical", label: "Physical" },
  { value: "service", label: "Service" },
  { value: "digital", label: "Digital" },
  { value: "bundle", label: "Bundle" },
  { value: "component", label: "Component" },
] as const
  
  export const WEIGHT_UNITS = [
    { value: "kg", label: "Kilogram (kg)" },
    { value: "g", label: "Gram (g)" },
    { value: "lb", label: "Pound (lb)" },
    { value: "oz", label: "Ounce (oz)" },
  ] as const
  
  export const CURRENCIES = [
    { value: "USD", label: "US Dollar ($)" },
    { value: "EUR", label: "Euro (€)" },
    { value: "GBP", label: "British Pound (£)" },
    { value: "NGN", label: "Nigerian Naira (₦)" },
    { value: "KES", label: "Kenyan Shilling (KSh)" },
    { value: "ZAR", label: "South African Rand (R)" },
    { value: "GHS", label: "Ghanaian Cedi (GH₵)" },
  ] as const
  
export const CATALOG_ROUTES = {
  LIST: "/catalog" as Route,
  CATEGORIES: "/catalog/categories" as Route,
  CATEGORY_DETAIL: (id: string) => `/catalog/categories/${id}` as Route,
  CATEGORY_EDIT: (id: string) => `/catalog/categories/${id}/edit` as Route,
  CATEGORY_CREATE: "/catalog/categories/create" as Route,
  CATEGORY_CREATE_CHILD: (parentId: string) => `/catalog/categories/create?parent=${parentId}` as Route,
  PRODUCTS: "/catalog/products" as Route,
  PRODUCT_DETAIL: (id: string) => `/catalog/products/${id}` as Route,
  PRODUCT_EDIT: (id: string) => `/catalog/products/${id}/edit` as Route,
  PRODUCT_CREATE: "/catalog/products/create" as Route,
  VARIANT_CREATE: (productId: string) => `/catalog/products/${productId}/variants/create` as Route,
  VARIANT_EDIT: (variantId: string, productId: string) =>
    `/catalog/variants/${variantId}/edit?product=${productId}` as Route,
  PRICE_LISTS: "/catalog/price-lists" as Route,
  PRICE_LIST_DETAIL: (id: string) => `/catalog/price-lists/${id}` as Route,
  PRICE_LIST_EDIT: (id: string) => `/catalog/price-lists/${id}/edit` as Route,
  PRICE_LIST_CREATE: "/catalog/price-lists/create" as Route,
}
  
  export const DEFAULT_PAGE_SIZE = 20
  export const MAX_PAGE_SIZE = 100
