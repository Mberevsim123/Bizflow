// Shared HTTP transport contracts.
// Feature-specific DTOs must stay in their owning feature module.

export interface APIResponse<T> {
  success: boolean
  data: T
  message: string | null
}

export interface ErrorResponse {
  success: false
  error: string
  message: string
  details: Record<string, unknown> | null
}

export interface PaginatedResponse<T> {
  items: T[]
  total: number
  page: number
  page_size: number
  pages: number
  has_next?: boolean
  has_prev?: boolean
}

export interface PaginationParams {
  page?: number
  page_size?: number
}

export interface QueryParams extends PaginationParams {
  search?: string
  sort_by?: string
  sort_order?: "asc" | "desc"
  [key: string]: unknown
}
