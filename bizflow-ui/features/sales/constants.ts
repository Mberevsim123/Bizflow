// features/sales/constants.ts
/**
 * Sales module constants
 */

import {
  SalesQuotationStatus,
  SalesOrderStatus,
  InvoiceStatus,
  FulfillmentStatus,
} from "./types";
import type { Route } from "next";

const salesRoute = (path: string) => path as Route;

// ============================================================================
// Status Options
// ============================================================================

export const QUOTATION_STATUS_OPTIONS = [
  { value: SalesQuotationStatus.DRAFT, label: "Draft" },
  { value: SalesQuotationStatus.SENT, label: "Sent" },
  { value: SalesQuotationStatus.VIEWED, label: "Viewed" },
  { value: SalesQuotationStatus.UNDER_REVIEW, label: "Under Review" },
  { value: SalesQuotationStatus.APPROVED, label: "Approved" },
  { value: SalesQuotationStatus.CONVERTED, label: "Converted" },
  { value: SalesQuotationStatus.EXPIRED, label: "Expired" },
  { value: SalesQuotationStatus.CANCELLED, label: "Cancelled" },
  { value: SalesQuotationStatus.REJECTED, label: "Rejected" },
];

export const ORDER_STATUS_OPTIONS = [
  { value: SalesOrderStatus.DRAFT, label: "Draft" },
  { value: SalesOrderStatus.CONFIRMED, label: "Confirmed" },
  { value: SalesOrderStatus.PROCESSING, label: "Processing" },
  { value: SalesOrderStatus.PARTIALLY_SHIPPED, label: "Partially Shipped" },
  { value: SalesOrderStatus.SHIPPED, label: "Shipped" },
  { value: SalesOrderStatus.PARTIALLY_INVOICED, label: "Partially Invoiced" },
  { value: SalesOrderStatus.INVOICED, label: "Invoiced" },
  { value: SalesOrderStatus.COMPLETED, label: "Completed" },
  { value: SalesOrderStatus.CANCELLED, label: "Cancelled" },
  { value: SalesOrderStatus.ON_HOLD, label: "On Hold" },
];

export const INVOICE_STATUS_OPTIONS = [
  { value: InvoiceStatus.DRAFT, label: "Draft" },
  { value: InvoiceStatus.SENT, label: "Sent" },
  { value: InvoiceStatus.PARTIALLY_PAID, label: "Partially Paid" },
  { value: InvoiceStatus.PAID, label: "Paid" },
  { value: InvoiceStatus.OVERDUE, label: "Overdue" },
  { value: InvoiceStatus.CANCELLED, label: "Cancelled" },
  { value: InvoiceStatus.VOID, label: "Void" },
];

export const FULFILLMENT_STATUS_OPTIONS = [
  { value: FulfillmentStatus.PENDING, label: "Pending" },
  { value: FulfillmentStatus.PROCESSING, label: "Processing" },
  { value: FulfillmentStatus.SHIPPED, label: "Shipped" },
  { value: FulfillmentStatus.DELIVERED, label: "Delivered" },
  { value: FulfillmentStatus.CANCELLED, label: "Cancelled" },
  { value: FulfillmentStatus.PARTIALLY_SHIPPED, label: "Partially Shipped" },
  { value: FulfillmentStatus.FAILED, label: "Failed" },
];

export const QUOTATION_STATUSES = QUOTATION_STATUS_OPTIONS;
export const ORDER_STATUSES = ORDER_STATUS_OPTIONS;
export const INVOICE_STATUSES = INVOICE_STATUS_OPTIONS;

// ============================================================================
// Status Color Maps - Tailwind classes
// ============================================================================

export const QUOTATION_STATUS_COLORS: Record<SalesQuotationStatus, string> = {
  [SalesQuotationStatus.DRAFT]: "bg-gray-100 text-gray-800",
  [SalesQuotationStatus.SENT]: "bg-blue-100 text-blue-800",
  [SalesQuotationStatus.VIEWED]: "bg-indigo-100 text-indigo-800",
  [SalesQuotationStatus.UNDER_REVIEW]: "bg-yellow-100 text-yellow-800",
  [SalesQuotationStatus.APPROVED]: "bg-green-100 text-green-800",
  [SalesQuotationStatus.CONVERTED]: "bg-purple-100 text-purple-800",
  [SalesQuotationStatus.EXPIRED]: "bg-red-100 text-red-800",
  [SalesQuotationStatus.CANCELLED]: "bg-gray-200 text-gray-600",
  [SalesQuotationStatus.REJECTED]: "bg-red-200 text-red-800",
};

export const ORDER_STATUS_COLORS: Record<SalesOrderStatus, string> = {
  [SalesOrderStatus.DRAFT]: "bg-gray-100 text-gray-800",
  [SalesOrderStatus.CONFIRMED]: "bg-blue-100 text-blue-800",
  [SalesOrderStatus.PROCESSING]: "bg-yellow-100 text-yellow-800",
  [SalesOrderStatus.PARTIALLY_SHIPPED]: "bg-indigo-100 text-indigo-800",
  [SalesOrderStatus.SHIPPED]: "bg-purple-100 text-purple-800",
  [SalesOrderStatus.PARTIALLY_INVOICED]: "bg-orange-100 text-orange-800",
  [SalesOrderStatus.INVOICED]: "bg-green-100 text-green-800",
  [SalesOrderStatus.COMPLETED]: "bg-emerald-100 text-emerald-800",
  [SalesOrderStatus.CANCELLED]: "bg-red-100 text-red-800",
  [SalesOrderStatus.ON_HOLD]: "bg-gray-200 text-gray-600",
};

export const INVOICE_STATUS_COLORS: Record<InvoiceStatus, string> = {
  [InvoiceStatus.DRAFT]: "bg-gray-100 text-gray-800",
  [InvoiceStatus.SENT]: "bg-blue-100 text-blue-800",
  [InvoiceStatus.PARTIALLY_PAID]: "bg-yellow-100 text-yellow-800",
  [InvoiceStatus.PAID]: "bg-green-100 text-green-800",
  [InvoiceStatus.OVERDUE]: "bg-red-100 text-red-800",
  [InvoiceStatus.CANCELLED]: "bg-gray-200 text-gray-600",
  [InvoiceStatus.VOID]: "bg-gray-300 text-gray-700",
};

export const FULFILLMENT_STATUS_COLORS: Record<FulfillmentStatus, string> = {
  [FulfillmentStatus.PENDING]: "bg-gray-100 text-gray-800",
  [FulfillmentStatus.PROCESSING]: "bg-yellow-100 text-yellow-800",
  [FulfillmentStatus.SHIPPED]: "bg-blue-100 text-blue-800",
  [FulfillmentStatus.DELIVERED]: "bg-green-100 text-green-800",
  [FulfillmentStatus.CANCELLED]: "bg-red-100 text-red-800",
  [FulfillmentStatus.PARTIALLY_SHIPPED]: "bg-indigo-100 text-indigo-800",
  [FulfillmentStatus.FAILED]: "bg-red-200 text-red-800",
};

// ============================================================================
// Default Values
// ============================================================================

export const DEFAULT_CURRENCY = "USD";
export const DEFAULT_PAGE_SIZE = 20;
export const DEFAULT_PAGE = 1;

// ============================================================================
// Validation Limits
// ============================================================================

export const VALIDATION_LIMITS = {
  maxNotesLength: 1000,
  maxTermsLength: 1000,
  maxShippingMethodLength: 100,
  maxTrackingNumberLength: 100,
  minQuantity: 1,
  minUnitPrice: 0.01,
  minTaxRate: 0,
  maxTaxRate: 100,
  minDiscountValue: 0,
} as const;

// ============================================================================
// Navigation & Routes
// ============================================================================

export const SALES_ROUTES = {
  ROOT: salesRoute("/sales"),
  QUOTATIONS: salesRoute("/sales/quotations"),
  NEW_QUOTATION: salesRoute("/sales/quotations/create"),
  QUOTATION_CREATE: salesRoute("/sales/quotations/create"),
  QUOTATION_DETAIL: (id: string) => salesRoute(`/sales/quotations/${id}`),
  ORDERS: salesRoute("/sales/orders"),
  NEW_ORDER: salesRoute("/sales/orders/create"),
  ORDER_CREATE: salesRoute("/sales/orders/create"),
  ORDER_DETAIL: (id: string) => salesRoute(`/sales/orders/${id}`),
  INVOICES: salesRoute("/sales/invoices"),
  INVOICE_DETAIL: (id: string) => salesRoute(`/sales/invoices/${id}`),
  CUSTOMERS: salesRoute("/sales/customers"),
  FULFILLMENTS: salesRoute("/sales/fulfillments"),
  FULFILLMENT_DETAIL: (id: string) => salesRoute(`/sales/fulfillments/${id}`),
} as const;
