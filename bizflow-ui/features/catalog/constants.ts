export const PRODUCT_STATUSES = [
    { value: "draft", label: "Draft" },
    { value: "active", label: "Active" },
    { value: "inactive", label: "Inactive" },
    { value: "discontinued", label: "Discontinued" },
  ] as const
  
  export const PRODUCT_STATUS_COLORS: Record<string, string> = {
    draft: "bg-gray-100 text-gray-700",
    active: "bg-green-100 text-green-700",
    inactive: "bg-yellow-100 text-yellow-700",
    discontinued: "bg-red-100 text-red-700",
  }
  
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
    LIST: "/catalog",
    CATEGORIES: "/catalog/categories",
    CATEGORY_DETAIL: (id: string) => `/catalog/categories/${id}`,
    CATEGORY_CREATE: "/catalog/categories/create",
    PRODUCTS: "/catalog/products",
    PRODUCT_DETAIL: (id: string) => `/catalog/products/${id}`,
    PRODUCT_CREATE: "/catalog/products/create",
    PRICE_LISTS: "/catalog/price-lists",
    PRICE_LIST_DETAIL: (id: string) => `/catalog/price-lists/${id}`,
    PRICE_LIST_CREATE: "/catalog/price-lists/create",
  }
  
  export const DEFAULT_PAGE_SIZE = 20
  export const MAX_PAGE_SIZE = 100