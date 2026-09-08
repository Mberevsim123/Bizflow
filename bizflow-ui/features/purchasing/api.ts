import { apiClient } from '@/lib/api-client';
import type { APIResponse, PaginatedResponse } from '@/lib/api-types';
import type {
  ConvertRequisitionPayload,
  GoodsReceipt,
  OrderFilterParams,
  PurchaseOrder,
  PurchaseOrderDetail,
  PurchaseRequisition,
  PurchaseReturn,
  PurchasingSummary,
  ReceiptFilterParams,
  RequisitionFilterParams,
  ReturnFilterParams,
} from './types';
import type {
  CreateOrderInput,
  CreateReceiptInput,
  CreateRequisitionInput,
  CreateReturnInput,
  UpdateOrderInput,
  UpdateRequisitionInput,
} from './schemas';

export const purchasingApi = {
  // Requisitions
  getRequisitions: async (params?: RequisitionFilterParams): Promise<PaginatedResponse<PurchaseRequisition>> => {
    const response = await apiClient.get<APIResponse<PaginatedResponse<PurchaseRequisition>>>('/purchasing/requisitions', { params });
    return response.data.data;
  },

  getRequisition: async (id: string): Promise<PurchaseRequisition> => {
    const response = await apiClient.get<APIResponse<PurchaseRequisition>>(`/purchasing/requisitions/${id}`);
    return response.data.data;
  },

  createRequisition: async (payload: CreateRequisitionInput): Promise<PurchaseRequisition> => {
    const response = await apiClient.post<APIResponse<PurchaseRequisition>>('/purchasing/requisitions', payload);
    return response.data.data;
  },

  updateRequisition: async (id: string, payload: UpdateRequisitionInput): Promise<PurchaseRequisition> => {
    const response = await apiClient.patch<APIResponse<PurchaseRequisition>>(`/purchasing/requisitions/${id}`, payload);
    return response.data.data;
  },

  approveRequisition: async (id: string): Promise<PurchaseRequisition> => {
    const response = await apiClient.post<APIResponse<PurchaseRequisition>>(`/purchasing/requisitions/${id}/approve`);
    return response.data.data;
  },

  convertRequisition: async (id: string, payload: ConvertRequisitionPayload): Promise<{ requisition: PurchaseRequisition; order: PurchaseOrder }> => {
    const response = await apiClient.post<APIResponse<{ requisition: PurchaseRequisition; order: PurchaseOrder }>>(
      `/purchasing/requisitions/${id}/convert`,
      payload
    );
    return response.data.data;
  },

  // Purchase Orders
  getOrders: async (params?: OrderFilterParams): Promise<PaginatedResponse<PurchaseOrder>> => {
    const response = await apiClient.get<APIResponse<PaginatedResponse<PurchaseOrder>>>('/purchasing/orders', { params });
    return response.data.data;
  },

  getOrder: async (id: string): Promise<PurchaseOrderDetail> => {
    const response = await apiClient.get<APIResponse<PurchaseOrderDetail>>(`/purchasing/orders/${id}`);
    return response.data.data;
  },

  createOrder: async (payload: CreateOrderInput): Promise<PurchaseOrder> => {
    const response = await apiClient.post<APIResponse<PurchaseOrder>>('/purchasing/orders', payload);
    return response.data.data;
  },

  updateOrder: async (id: string, payload: UpdateOrderInput): Promise<PurchaseOrder> => {
    const response = await apiClient.patch<APIResponse<PurchaseOrder>>(`/purchasing/orders/${id}`, payload);
    return response.data.data;
  },

  approveOrder: async (id: string): Promise<PurchaseOrder> => {
    const response = await apiClient.post<APIResponse<PurchaseOrder>>(`/purchasing/orders/${id}/approve`);
    return response.data.data;
  },

  sendOrder: async (id: string): Promise<PurchaseOrder> => {
    const response = await apiClient.post<APIResponse<PurchaseOrder>>(`/purchasing/orders/${id}/send`);
    return response.data.data;
  },

  acknowledgeOrder: async (id: string): Promise<PurchaseOrder> => {
    const response = await apiClient.post<APIResponse<PurchaseOrder>>(`/purchasing/orders/${id}/acknowledge`);
    return response.data.data;
  },

  cancelOrder: async (id: string): Promise<PurchaseOrder> => {
    const response = await apiClient.post<APIResponse<PurchaseOrder>>(`/purchasing/orders/${id}/cancel`);
    return response.data.data;
  },

  // Goods Receipts
  createReceipt: async (orderId: string, payload: CreateReceiptInput): Promise<GoodsReceipt> => {
    const response = await apiClient.post<APIResponse<GoodsReceipt>>(`/purchasing/orders/${orderId}/receipts`, payload);
    return response.data.data;
  },

  getReceipts: async (params?: ReceiptFilterParams): Promise<PaginatedResponse<GoodsReceipt>> => {
    const response = await apiClient.get<APIResponse<PaginatedResponse<GoodsReceipt>>>('/purchasing/receipts', { params });
    return response.data.data;
  },

  getReceipt: async (id: string): Promise<GoodsReceipt> => {
    const response = await apiClient.get<APIResponse<GoodsReceipt>>(`/purchasing/receipts/${id}`);
    return response.data.data;
  },

  // Purchase Returns
  createReturn: async (orderId: string, payload: CreateReturnInput): Promise<PurchaseReturn> => {
    const response = await apiClient.post<APIResponse<PurchaseReturn>>(`/purchasing/orders/${orderId}/returns`, payload);
    return response.data.data;
  },

  getReturns: async (params?: ReturnFilterParams): Promise<PaginatedResponse<PurchaseReturn>> => {
    const response = await apiClient.get<APIResponse<PaginatedResponse<PurchaseReturn>>>('/purchasing/returns', { params });
    return response.data.data;
  },

  approveReturn: async (id: string): Promise<PurchaseReturn> => {
    const response = await apiClient.post<APIResponse<PurchaseReturn>>(`/purchasing/returns/${id}/approve`);
    return response.data.data;
  },

  creditReturn: async (id: string): Promise<PurchaseReturn> => {
    const response = await apiClient.post<APIResponse<PurchaseReturn>>(`/purchasing/returns/${id}/credit`);
    return response.data.data;
  },

  // Metrics Summary
  getSummary: async (): Promise<PurchasingSummary> => {
    const response = await apiClient.get<APIResponse<PurchasingSummary>>('/purchasing/summary');
    return response.data.data;
  },
};
