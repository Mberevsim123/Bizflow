// features/sales/hooks.ts
/**
 * Sales module React Query hooks
 * Compatible with @tanstack/react-query v5
 */

import {
  useQuery,
  useMutation,
  useQueryClient,
  type UseQueryOptions,
  type UseMutationOptions,
  type QueryKey,
} from "@tanstack/react-query";
import { salesApi } from "./api";
import type {
  SalesQuotationResponse,
  SalesQuotationCreateRequest,
  SalesQuotationConvertRequest,
  SalesOrderResponse,
  SalesOrderDetailResponse,
  SalesOrderCreateRequest,
  SalesOrderStatusUpdateRequest,
  InvoiceResponse,
  InvoiceCreateRequest,
  InvoiceUpdateRequest,
  OrderFulfillmentResponse,
  OrderFulfillmentCreateRequest,
  QuotationQueryParams,
  OrderQueryParams,
  InvoiceQueryParams,
  FulfillmentQueryParams,
  PaginatedResponse,
  OrderSummary,
} from "./types";

// ============================================================================
// Query Keys
// ============================================================================

export const salesKeys = {
  all: ["sales"] as const,
  quotations: {
    all: () => [...salesKeys.all, "quotations"] as const,
    lists: () => [...salesKeys.quotations.all(), "list"] as const,
    list: (params?: QuotationQueryParams) =>
      [...salesKeys.quotations.lists(), params] as const,
    details: () => [...salesKeys.quotations.all(), "detail"] as const,
    detail: (id: string) => [...salesKeys.quotations.details(), id] as const,
  },
  orders: {
    all: () => [...salesKeys.all, "orders"] as const,
    lists: () => [...salesKeys.orders.all(), "list"] as const,
    list: (params?: OrderQueryParams) =>
      [...salesKeys.orders.lists(), params] as const,
    details: () => [...salesKeys.orders.all(), "detail"] as const,
    detail: (id: string) => [...salesKeys.orders.details(), id] as const,
    summary: () => [...salesKeys.orders.all(), "summary"] as const,
  },
  invoices: {
    all: () => [...salesKeys.all, "invoices"] as const,
    lists: () => [...salesKeys.invoices.all(), "list"] as const,
    list: (params?: InvoiceQueryParams) =>
      [...salesKeys.invoices.lists(), params] as const,
    details: () => [...salesKeys.invoices.all(), "detail"] as const,
    detail: (id: string) => [...salesKeys.invoices.details(), id] as const,
  },
  fulfillments: {
    all: () => [...salesKeys.all, "fulfillments"] as const,
    lists: () => [...salesKeys.fulfillments.all(), "list"] as const,
    list: (params?: FulfillmentQueryParams) =>
      [...salesKeys.fulfillments.lists(), params] as const,
  },
};

// ============================================================================
// Helper to safely call onSuccess
//
// Derived directly from UseMutationOptions["onSuccess"] instead of a
// hand-maintained signature, so this stays correct across
// @tanstack/react-query version bumps that change the callback's arity
// (e.g. v5.6x adding a 4th argument) without needing a manual update here.
// ============================================================================

function callOnSuccess<TData, TVariables, TContext>(
  onSuccess: UseMutationOptions<TData, Error, TVariables, TContext>["onSuccess"],
  ...args: Parameters<
    NonNullable<UseMutationOptions<TData, Error, TVariables, TContext>["onSuccess"]>
  >
): void {
  onSuccess?.(...args);
}

// ============================================================================
// Quotation Hooks
// ============================================================================

export const useQuotations = (
  params?: QuotationQueryParams,
  options?: Omit<
    UseQueryOptions<PaginatedResponse<SalesQuotationResponse>, Error, PaginatedResponse<SalesQuotationResponse>, QueryKey>,
    "queryKey" | "queryFn"
  >
) => {
  return useQuery({
    queryKey: salesKeys.quotations.list(params),
    queryFn: () => salesApi.quotations.getList(params || {}),
    ...options,
  });
};

export const useCreateQuotation = (
  options?: UseMutationOptions<
    SalesQuotationResponse,
    Error,
    SalesQuotationCreateRequest
  >
) => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: salesApi.quotations.create,
    onSuccess: (...args) => {
      queryClient.invalidateQueries({
        queryKey: salesKeys.quotations.lists(),
      });
      callOnSuccess(options?.onSuccess, ...args);
    },
    ...options,
  });
};

export const useConvertQuotation = (
  options?: UseMutationOptions<
    { quotation: SalesQuotationResponse; order: SalesOrderResponse },
    Error,
    { quotationId: string; data: SalesQuotationConvertRequest }
  >
) => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ quotationId, data }) =>
      salesApi.quotations.convert(quotationId, data),
    onSuccess: (...args) => {
      queryClient.invalidateQueries({
        queryKey: salesKeys.quotations.lists(),
      });
      queryClient.invalidateQueries({
        queryKey: salesKeys.orders.lists(),
      });
      callOnSuccess(options?.onSuccess, ...args);
    },
    ...options,
  });
};

// NOTE: mirrors useOrder exactly. Assumes salesApi.quotations.getById exists
// with this signature — unverified against the real API client.
export const useQuotation = (
  quotationId: string,
  options?: Omit<
    UseQueryOptions<SalesQuotationResponse, Error, SalesQuotationResponse, QueryKey>,
    "queryKey" | "queryFn" | "enabled"
  >
) => {
  return useQuery({
    queryKey: salesKeys.quotations.detail(quotationId),
    queryFn: () => salesApi.quotations.getById(quotationId),
    enabled: !!quotationId,
    ...options,
  });
};

export const useDeleteQuotation = (
  options?: UseMutationOptions<void, Error, string>
) => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (quotationId: string) => salesApi.quotations.delete(quotationId),
    onSuccess: (...args) => {
      queryClient.invalidateQueries({
        queryKey: salesKeys.quotations.lists(),
      });
      callOnSuccess(options?.onSuccess, ...args);
    },
    ...options,
  });
};

// ============================================================================
// Order Hooks
// ============================================================================

export const useOrders = (
  params?: OrderQueryParams,
  options?: Omit<
    UseQueryOptions<PaginatedResponse<SalesOrderResponse>, Error, PaginatedResponse<SalesOrderResponse>, QueryKey>,
    "queryKey" | "queryFn"
  >
) => {
  return useQuery({
    queryKey: salesKeys.orders.list(params),
    queryFn: () => salesApi.orders.getList(params || {}),
    ...options,
  });
};

export const useOrder = (
  orderId: string,
  options?: Omit<
    UseQueryOptions<SalesOrderDetailResponse, Error, SalesOrderDetailResponse, QueryKey>,
    "queryKey" | "queryFn" | "enabled"
  >
) => {
  return useQuery({
    queryKey: salesKeys.orders.detail(orderId),
    queryFn: () => salesApi.orders.getById(orderId),
    enabled: !!orderId,
    ...options,
  });
};

export const useCreateOrder = (
  options?: UseMutationOptions<
    SalesOrderResponse,
    Error,
    SalesOrderCreateRequest
  >
) => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: salesApi.orders.create,
    onSuccess: (...args) => {
      queryClient.invalidateQueries({
        queryKey: salesKeys.orders.lists(),
      });
      queryClient.invalidateQueries({
        queryKey: salesKeys.orders.summary(),
      });
      callOnSuccess(options?.onSuccess, ...args);
    },
    ...options,
  });
};

export const useUpdateOrderStatus = (
  options?: UseMutationOptions<
    SalesOrderResponse,
    Error,
    { orderId: string; data: SalesOrderStatusUpdateRequest }
  >
) => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ orderId, data }) =>
      salesApi.orders.updateStatus(orderId, data),
    onSuccess: (...args) => {
      const [, variables] = args;
      queryClient.invalidateQueries({
        queryKey: salesKeys.orders.detail(variables.orderId),
      });
      queryClient.invalidateQueries({
        queryKey: salesKeys.orders.lists(),
      });
      queryClient.invalidateQueries({
        queryKey: salesKeys.orders.summary(),
      });
      callOnSuccess(options?.onSuccess, ...args);
    },
    ...options,
  });
};

export const useDeleteOrder = (
  options?: UseMutationOptions<void, Error, string>
) => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (orderId: string) => salesApi.orders.delete(orderId),
    onSuccess: (...args) => {
      queryClient.invalidateQueries({ queryKey: salesKeys.orders.lists() });
      queryClient.invalidateQueries({ queryKey: salesKeys.orders.summary() });
      callOnSuccess(options?.onSuccess, ...args);
    },
    ...options,
  });
};

export const useOrderSummary = (
  options?: Omit<
    UseQueryOptions<OrderSummary, Error, OrderSummary, QueryKey>,
    "queryKey" | "queryFn" | "staleTime"
  >
) => {
  return useQuery({
    queryKey: salesKeys.orders.summary(),
    queryFn: () => salesApi.orders.getSummary(),
    staleTime: 5 * 60 * 1000,
    ...options,
  });
};

// ============================================================================
// Invoice Hooks
// ============================================================================

export const useInvoices = (
  params?: InvoiceQueryParams,
  options?: Omit<
    UseQueryOptions<PaginatedResponse<InvoiceResponse>, Error, PaginatedResponse<InvoiceResponse>, QueryKey>,
    "queryKey" | "queryFn"
  >
) => {
  return useQuery({
    queryKey: salesKeys.invoices.list(params),
    queryFn: () => salesApi.invoices.getList(params || {}),
    ...options,
  });
};

export const useInvoice = (
  invoiceId: string,
  options?: Omit<
    UseQueryOptions<InvoiceResponse, Error, InvoiceResponse, QueryKey>,
    "queryKey" | "queryFn" | "enabled"
  >
) => {
  return useQuery({
    queryKey: salesKeys.invoices.detail(invoiceId),
    queryFn: () => salesApi.invoices.getById(invoiceId),
    enabled: !!invoiceId,
    ...options,
  });
};

export const useCreateInvoice = (
  options?: UseMutationOptions<
    InvoiceResponse,
    Error,
    InvoiceCreateRequest
  >
) => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: salesApi.invoices.createFromOrder,
    onSuccess: (...args) => {
      const [, variables] = args;
      queryClient.invalidateQueries({
        queryKey: salesKeys.invoices.lists(),
      });
      queryClient.invalidateQueries({
        queryKey: salesKeys.orders.detail(variables.order_id),
      });
      callOnSuccess(options?.onSuccess, ...args);
    },
    ...options,
  });
};

export const useUpdateInvoice = (
  options?: UseMutationOptions<
    InvoiceResponse,
    Error,
    { invoiceId: string; data: InvoiceUpdateRequest }
  >
) => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ invoiceId, data }) =>
      salesApi.invoices.update(invoiceId, data),
    onSuccess: (...args) => {
      const [, variables] = args;
      queryClient.invalidateQueries({
        queryKey: salesKeys.invoices.detail(variables.invoiceId),
      });
      queryClient.invalidateQueries({
        queryKey: salesKeys.invoices.lists(),
      });
      callOnSuccess(options?.onSuccess, ...args);
    },
    ...options,
  });
};

export const useRecordInvoicePayment = (
  options?: UseMutationOptions<
    InvoiceResponse,
    Error,
    { invoiceId: string; amount: number }
  >
) => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ invoiceId, amount }) =>
      salesApi.invoices.recordPayment(invoiceId, amount),
    onSuccess: (...args) => {
      const [data, variables] = args;
      queryClient.invalidateQueries({
        queryKey: salesKeys.invoices.detail(variables.invoiceId),
      });
      queryClient.invalidateQueries({
        queryKey: salesKeys.invoices.lists(),
      });
      if (data.order_id) {
        queryClient.invalidateQueries({
          queryKey: salesKeys.orders.detail(data.order_id),
        });
      }
      callOnSuccess(options?.onSuccess, ...args);
    },
    ...options,
  });
};

// ============================================================================
// Fulfillment Hooks
// ============================================================================

export const useFulfillments = (
  params?: FulfillmentQueryParams,
  options?: Omit<UseQueryOptions<PaginatedResponse<OrderFulfillmentResponse>, Error>, "queryKey" | "queryFn">
) => useQuery({
  queryKey: salesKeys.fulfillments.list(params),
  queryFn: () => salesApi.fulfillments.getList(params),
  ...options,
});

export const useFulfillment = (
  fulfillmentId: string,
  options?: Omit<UseQueryOptions<OrderFulfillmentResponse, Error>, "queryKey" | "queryFn" | "enabled">
) => useQuery({
  queryKey: [...salesKeys.fulfillments.all(), "detail", fulfillmentId],
  queryFn: () => salesApi.fulfillments.getById(fulfillmentId),
  enabled: !!fulfillmentId,
  ...options,
});

export const useCreateFulfillment = (
  options?: UseMutationOptions<
    OrderFulfillmentResponse,
    Error,
    { orderId: string; data: OrderFulfillmentCreateRequest }
  >
) => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ orderId, data }) =>
      salesApi.fulfillments.create(orderId, data),
    onSuccess: (...args) => {
      const [, variables] = args;
      queryClient.invalidateQueries({
        queryKey: salesKeys.orders.detail(variables.orderId),
      });
      queryClient.invalidateQueries({
        queryKey: salesKeys.orders.lists(),
      });
      callOnSuccess(options?.onSuccess, ...args);
    },
    ...options,
  });
};

export const useShipFulfillment = (
  options?: UseMutationOptions<
    OrderFulfillmentResponse,
    Error,
    { fulfillmentId: string; trackingNumber?: string | null }
  >
) => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ fulfillmentId, trackingNumber }) =>
      salesApi.fulfillments.ship(fulfillmentId, trackingNumber),
    onSuccess: (...args) => {
      const [data] = args;
      queryClient.invalidateQueries({
        queryKey: salesKeys.orders.detail(data.order_id),
      });
      queryClient.invalidateQueries({
        queryKey: salesKeys.orders.lists(),
      });
      callOnSuccess(options?.onSuccess, ...args);
    },
    ...options,
  });
};

export const useDeliverFulfillment = (
  options?: UseMutationOptions<
    OrderFulfillmentResponse,
    Error,
    { fulfillmentId: string }
  >
) => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ fulfillmentId }) =>
      salesApi.fulfillments.deliver(fulfillmentId),
    onSuccess: (...args) => {
      const [data] = args;
      queryClient.invalidateQueries({
        queryKey: salesKeys.orders.detail(data.order_id),
      });
      queryClient.invalidateQueries({
        queryKey: salesKeys.orders.lists(),
      });
      callOnSuccess(options?.onSuccess, ...args);
    },
    ...options,
  });
};