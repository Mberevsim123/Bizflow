// ===== Requisition Status =====
export const REQUISITION_STATUSES = [
  { value: "draft", label: "Draft" },
  { value: "pending_approval", label: "Pending Approval" },
  { value: "approved", label: "Approved" },
  { value: "rejected", label: "Rejected" },
  { value: "converted", label: "Converted" },
  { value: "cancelled", label: "Cancelled" },
] as const

export const REQUISITION_STATUS_COLORS: Record<string, string> = {
  draft: "bg-gray-100 text-gray-700",
  pending_approval: "bg-yellow-100 text-yellow-700",
  approved: "bg-blue-100 text-blue-700",
  rejected: "bg-red-100 text-red-700",
  converted: "bg-green-100 text-green-700",
  cancelled: "bg-gray-100 text-gray-700",
}

// ===== Purchase Order Status =====
export const PURCHASE_ORDER_STATUSES = [
  { value: "draft", label: "Draft" },
  { value: "pending_approval", label: "Pending Approval" },
  { value: "approved", label: "Approved" },
  { value: "sent", label: "Sent" },
  { value: "acknowledged", label: "Acknowledged" },
  { value: "partially_received", label: "Partially Received" },
  { value: "received", label: "Received" },
  { value: "cancelled", label: "Cancelled" },
  { value: "closed", label: "Closed" },
] as const

export const PURCHASE_ORDER_STATUS_COLORS: Record<string, string> = {
  draft: "bg-gray-100 text-gray-700",
  pending_approval: "bg-yellow-100 text-yellow-700",
  approved: "bg-blue-100 text-blue-700",
  sent: "bg-indigo-100 text-indigo-700",
  acknowledged: "bg-purple-100 text-purple-700",
  partially_received: "bg-orange-100 text-orange-700",
  received: "bg-green-100 text-green-700",
  cancelled: "bg-red-100 text-red-700",
  closed: "bg-gray-100 text-gray-700",
}

// ===== Purchase Order Types =====
export const PURCHASE_ORDER_TYPES = [
  { value: "standard", label: "Standard" },
  { value: "drop_ship", label: "Drop Ship" },
  { value: "consignment", label: "Consignment" },
  { value: "service", label: "Service" },
] as const

// ===== Receipt Status =====
export const RECEIPT_STATUSES = [
  { value: "pending", label: "Pending" },
  { value: "in_progress", label: "In Progress" },
  { value: "completed", label: "Completed" },
  { value: "cancelled", label: "Cancelled" },
  { value: "partially_received", label: "Partially Received" },
] as const

export const RECEIPT_STATUS_COLORS: Record<string, string> = {
  pending: "bg-yellow-100 text-yellow-700",
  in_progress: "bg-blue-100 text-blue-700",
  completed: "bg-green-100 text-green-700",
  cancelled: "bg-gray-100 text-gray-700",
  partially_received: "bg-orange-100 text-orange-700",
}

// ===== Return Status =====
export const RETURN_STATUSES = [
  { value: "pending", label: "Pending" },
  { value: "approved", label: "Approved" },
  { value: "rejected", label: "Rejected" },
  { value: "returned", label: "Returned" },
  { value: "credited", label: "Credited" },
  { value: "cancelled", label: "Cancelled" },
] as const

export const RETURN_STATUS_COLORS: Record<string, string> = {
  pending: "bg-yellow-100 text-yellow-700",
  approved: "bg-blue-100 text-blue-700",
  rejected: "bg-red-100 text-red-700",
  returned: "bg-green-100 text-green-700",
  credited: "bg-purple-100 text-purple-700",
  cancelled: "bg-gray-100 text-gray-700",
}

// ===== Priority Levels =====
export const PRIORITY_LEVELS = [
  { value: "low", label: "Low" },
  { value: "medium", label: "Medium" },
  { value: "high", label: "High" },
  { value: "urgent", label: "Urgent" },
] as const

export const PRIORITY_COLORS: Record<string, string> = {
  low: "bg-gray-100 text-gray-700",
  medium: "bg-blue-100 text-blue-700",
  high: "bg-yellow-100 text-yellow-700",
  urgent: "bg-red-100 text-red-700",
}

import type { Route } from 'next';

export const PURCHASING_ROUTES = {
  LIST: '/purchasing' as Route,
  REQUISITIONS: '/purchasing/requisitions' as Route,
  REQUISITION_DETAIL: (id: string) => `/purchasing/requisitions/${id}` as Route,
  REQUISITION_CREATE: '/purchasing/requisitions/create' as Route,
  ORDERS: '/purchasing/orders' as Route,
  ORDER_DETAIL: (id: string) => `/purchasing/orders/${id}` as Route,
  ORDER_CREATE: '/purchasing/orders/create' as Route,
  RECEIPTS: '/purchasing/receipts' as Route,
  RETURNS: '/purchasing/returns' as Route,
} as const;