// features/sales/api.ts
/**
 * Sales module API client
 */

import { apiClient } from "@/lib/api-client";
import type {
  SalesQuotationResponse,
  SalesQuotationCreateRequest,
  SalesQuotationUpdateRequest,
  SalesQuotationConvertRequest,
  SalesOrderResponse,
  SalesOrderDetailResponse,
  SalesOrderCreateRequest,
  SalesOrderUpdateRequest,
  SalesOrderStatusUpdateRequest,
  InvoiceResponse,
  InvoiceDetailResponse,
  InvoiceCreateRequest,
  InvoiceUpdateRequest,
  OrderFulfillmentResponse,
  OrderFulfillmentCreateRequest,
  FulfillmentShipRequest,
  QuotationQueryParams,
  OrderQueryParams,
  InvoiceQueryParams,
  PaginatedResponse,
  OrderSummary,
  PaymentResponse,
} from "./types";

// ============================================================================
// Quotation APIs
// ============================================================================

export const quotationApi = {
  create: async (data: SalesQuotationCreateRequest): Promise<SalesQuotationResponse> => {
    const response = await apiClient.post<{ data: SalesQuotationResponse }>(
      "/sales/quotations",
      data
    );
    return response.data.data;
  },

  getList: async (params: QuotationQueryParams = {}): Promise<PaginatedResponse<SalesQuotationResponse>> => {
    const response = await apiClient.get<{ data: PaginatedResponse<SalesQuotationResponse> }>(
      "/sales/quotations",
      { params }
    );
    return response.data.data;
  },

  getById: async (quotationId: string): Promise<SalesQuotationResponse> => {
    const response = await apiClient.get<{ data: SalesQuotationResponse }>(
      `/sales/quotations/${quotationId}`
    );
    return response.data.data;
  },

  update: async (
    quotationId: string,
    data: SalesQuotationUpdateRequest
  ): Promise<SalesQuotationResponse> => {
    const response = await apiClient.patch<{ data: SalesQuotationResponse }>(
      `/sales/quotations/${quotationId}`,
      data
    );
    return response.data.data;
  },

  delete: async (quotationId: string): Promise<void> => {
    await apiClient.delete(`/sales/quotations/${quotationId}`);
  },

  convert: async (
    quotationId: string,
    data: SalesQuotationConvertRequest
  ): Promise<{ quotation: SalesQuotationResponse; order: SalesOrderResponse }> => {
    const response = await apiClient.post<{
      data: { quotation: SalesQuotationResponse; order: SalesOrderResponse };
    }>(`/sales/quotations/${quotationId}/convert`, data);
    return response.data.data;
  },
};

// ============================================================================
// Order APIs
// ============================================================================

export const orderApi = {
  create: async (data: SalesOrderCreateRequest): Promise<SalesOrderResponse> => {
    const response = await apiClient.post<{ data: SalesOrderResponse }>(
      "/sales/orders",
      data
    );
    return response.data.data;
  },

  getList: async (params: OrderQueryParams = {}): Promise<PaginatedResponse<SalesOrderResponse>> => {
    const response = await apiClient.get<{ data: PaginatedResponse<SalesOrderResponse> }>(
      "/sales/orders",
      { params }
    );
    return response.data.data;
  },

  getById: async (orderId: string): Promise<SalesOrderDetailResponse> => {
    const response = await apiClient.get<{ data: SalesOrderDetailResponse }>(
      `/sales/orders/${orderId}`
    );
    return response.data.data;
  },

  update: async (
    orderId: string,
    data: SalesOrderUpdateRequest
  ): Promise<SalesOrderResponse> => {
    const response = await apiClient.patch<{ data: SalesOrderResponse }>(
      `/sales/orders/${orderId}`,
      data
    );
    return response.data.data;
  },

  updateStatus: async (
    orderId: string,
    data: SalesOrderStatusUpdateRequest
  ): Promise<SalesOrderResponse> => {
    const response = await apiClient.patch<{ data: SalesOrderResponse }>(
      `/sales/orders/${orderId}/status`,
      data
    );
    return response.data.data;
  },

  delete: async (orderId: string): Promise<void> => {
    await apiClient.delete(`/sales/orders/${orderId}`);
  },

  getSummary: async (): Promise<OrderSummary> => {
    const response = await apiClient.get<{ data: OrderSummary }>(
      "/sales/summary/orders"
    );
    return response.data.data;
  },
};

// ============================================================================
// Invoice APIs
// ============================================================================

export const invoiceApi = {
  createFromOrder: async (data: InvoiceCreateRequest): Promise<InvoiceResponse> => {
    const response = await apiClient.post<{ data: InvoiceResponse }>(
      `/sales/orders/${data.order_id}/invoice`,
      data
    );
    return response.data.data;
  },

  getList: async (params: InvoiceQueryParams = {}): Promise<PaginatedResponse<InvoiceResponse>> => {
    const response = await apiClient.get<{ data: PaginatedResponse<InvoiceResponse> }>(
      "/sales/invoices",
      { params }
    );
    return response.data.data;
  },

  getById: async (invoiceId: string): Promise<InvoiceResponse> => {
    const response = await apiClient.get<{ data: InvoiceResponse }>(
      `/sales/invoices/${invoiceId}`
    );
    return response.data.data;
  },

  update: async (invoiceId: string, data: InvoiceUpdateRequest): Promise<InvoiceResponse> => {
    const response = await apiClient.patch<{ data: InvoiceResponse }>(
      `/sales/invoices/${invoiceId}`,
      data
    );
    return response.data.data;
  },

  delete: async (invoiceId: string): Promise<void> => {
    await apiClient.delete(`/sales/invoices/${invoiceId}`);
  },

  recordPayment: async (invoiceId: string, amount: number): Promise<InvoiceResponse> => {
    const response = await apiClient.post<{ data: InvoiceResponse }>(
      `/sales/invoices/${invoiceId}/payment`,
      null,
      { params: { amount } }
    );
    return response.data.data;
  },
};

// ============================================================================
// Fulfillment APIs
// ============================================================================

export const fulfillmentApi = {
  create: async (
    orderId: string,
    data: OrderFulfillmentCreateRequest
  ): Promise<OrderFulfillmentResponse> => {
    const response = await apiClient.post<{ data: OrderFulfillmentResponse }>(
      `/sales/orders/${orderId}/fulfill`,
      data
    );
    return response.data.data;
  },

  getList: async (params?: any): Promise<PaginatedResponse<OrderFulfillmentResponse>> => {
    const response = await apiClient.get<{ data: PaginatedResponse<OrderFulfillmentResponse> }>(
      "/sales/fulfillments",
      { params }
    );
    return response.data.data;
  },

  getById: async (fulfillmentId: string): Promise<OrderFulfillmentResponse> => {
    const response = await apiClient.get<{ data: OrderFulfillmentResponse }>(
      `/sales/fulfillments/${fulfillmentId}`
    );
    return response.data.data;
  },

  ship: async (
    fulfillmentId: string,
    trackingNumber?: string | null
  ): Promise<OrderFulfillmentResponse> => {
    const response = await apiClient.post<{ data: OrderFulfillmentResponse }>(
      `/sales/fulfillments/${fulfillmentId}/ship`,
      null,
      { params: { tracking_number: trackingNumber } }
    );
    return response.data.data;
  },

  deliver: async (fulfillmentId: string): Promise<OrderFulfillmentResponse> => {
    const response = await apiClient.post<{ data: OrderFulfillmentResponse }>(
      `/sales/fulfillments/${fulfillmentId}/deliver`
    );
    return response.data.data;
  },
};

// ============================================================================
// Combined export
// ============================================================================

export const salesApi = {
  quotations: quotationApi,
  orders: orderApi,
  invoices: invoiceApi,
  fulfillments: fulfillmentApi,
};