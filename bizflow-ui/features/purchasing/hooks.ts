import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { purchasingApi } from './api';
import type {
  ConvertRequisitionPayload,
  OrderFilterParams,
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
import { useToast } from '@/hooks/use-toast';

export const PURCHASING_KEYS = {
  all: ['purchasing'] as const,
  requisitions: () => [...PURCHASING_KEYS.all, 'requisitions'] as const,
  requisitionList: (filters?: RequisitionFilterParams) => [...PURCHASING_KEYS.requisitions(), 'list', filters] as const,
  requisitionDetail: (id: string) => [...PURCHASING_KEYS.requisitions(), 'detail', id] as const,
  orders: () => [...PURCHASING_KEYS.all, 'orders'] as const,
  orderList: (filters?: OrderFilterParams) => [...PURCHASING_KEYS.orders(), 'list', filters] as const,
  orderDetail: (id: string) => [...PURCHASING_KEYS.orders(), 'detail', id] as const,
  receipts: () => [...PURCHASING_KEYS.all, 'receipts'] as const,
  receiptList: (filters?: ReceiptFilterParams) => [...PURCHASING_KEYS.receipts(), 'list', filters] as const,
  receiptDetail: (id: string) => [...PURCHASING_KEYS.receipts(), 'detail', id] as const,
  returns: () => [...PURCHASING_KEYS.all, 'returns'] as const,
  returnList: (filters?: ReturnFilterParams) => [...PURCHASING_KEYS.returns(), 'list', filters] as const,
  summary: () => [...PURCHASING_KEYS.all, 'summary'] as const,
};

// Requisitions Hooks
export function useRequisitions(params?: RequisitionFilterParams) {
  return useQuery({
    queryKey: PURCHASING_KEYS.requisitionList(params),
    queryFn: () => purchasingApi.getRequisitions(params),
  });
}

export function useRequisition(id: string) {
  return useQuery({
    queryKey: PURCHASING_KEYS.requisitionDetail(id),
    queryFn: () => purchasingApi.getRequisition(id),
    enabled: Boolean(id),
  });
}

export function useCreateRequisition() {
  const queryClient = useQueryClient();
  const { toast } = useToast();

  return useMutation({
    mutationFn: (payload: CreateRequisitionInput) => purchasingApi.createRequisition(payload),
    onSuccess: () => {
      toast.success('Requisition created successfully');
      queryClient.invalidateQueries({ queryKey: PURCHASING_KEYS.requisitions() });
      queryClient.invalidateQueries({ queryKey: PURCHASING_KEYS.summary() });
    },
    onError: (error) => {
      toast.error('Failed to create requisition', error);
    },
  });
}

export function useUpdateRequisition() {
  const queryClient = useQueryClient();
  const { toast } = useToast();

  return useMutation({
    mutationFn: ({ id, payload }: { id: string; payload: UpdateRequisitionInput }) =>
      purchasingApi.updateRequisition(id, payload),
    onSuccess: (_, variables) => {
      toast.success('Requisition updated successfully');
      queryClient.invalidateQueries({ queryKey: PURCHASING_KEYS.requisitionDetail(variables.id) });
      queryClient.invalidateQueries({ queryKey: PURCHASING_KEYS.requisitions() });
    },
    onError: (error) => {
      toast.error('Failed to update requisition', error);
    },
  });
}

export function useApproveRequisition() {
  const queryClient = useQueryClient();
  const { toast } = useToast();

  return useMutation({
    mutationFn: (id: string) => purchasingApi.approveRequisition(id),
    onSuccess: (data) => {
      toast.success('Requisition Approved', `Requisition ${data.requisition_number} approved`);
      queryClient.invalidateQueries({ queryKey: PURCHASING_KEYS.requisitions() });
      queryClient.invalidateQueries({ queryKey: PURCHASING_KEYS.summary() });
    },
    onError: (error) => {
      toast.error('Failed to approve requisition', error);
    },
  });
}

export function useConvertRequisition() {
  const queryClient = useQueryClient();
  const { toast } = useToast();

  return useMutation({
    mutationFn: ({ id, payload }: { id: string; payload: ConvertRequisitionPayload }) =>
      purchasingApi.convertRequisition(id, payload),
    onSuccess: ({ order }) => {
      toast.success('Requisition Converted', `Order ${order.order_number} generated successfully`);
      queryClient.invalidateQueries({ queryKey: PURCHASING_KEYS.requisitions() });
      queryClient.invalidateQueries({ queryKey: PURCHASING_KEYS.orders() });
      queryClient.invalidateQueries({ queryKey: PURCHASING_KEYS.summary() });
    },
    onError: (error) => {
      toast.error('Failed to convert requisition', error);
    },
  });
}

// Purchase Orders Hooks
export function useOrders(params?: OrderFilterParams, options?: { enabled?: boolean }) {
  return useQuery({
    queryKey: PURCHASING_KEYS.orderList(params),
    queryFn: () => purchasingApi.getOrders(params),
    ...options,
  });
}

export function useOrder(id: string) {
  return useQuery({
    queryKey: PURCHASING_KEYS.orderDetail(id),
    queryFn: () => purchasingApi.getOrder(id),
    enabled: Boolean(id),
  });
}

export function useCreateOrder() {
  const queryClient = useQueryClient();
  const { toast } = useToast();

  return useMutation({
    mutationFn: (payload: CreateOrderInput) => purchasingApi.createOrder(payload),
    onSuccess: () => {
      toast.success('Purchase order created successfully');
      queryClient.invalidateQueries({ queryKey: PURCHASING_KEYS.orders() });
      queryClient.invalidateQueries({ queryKey: PURCHASING_KEYS.summary() });
    },
    onError: (error) => {
      toast.error('Failed to create purchase order', error);
    },
  });
}

export function useUpdateOrder() {
  const queryClient = useQueryClient();
  const { toast } = useToast();

  return useMutation({
    mutationFn: ({ id, payload }: { id: string; payload: UpdateOrderInput }) =>
      purchasingApi.updateOrder(id, payload),
    onSuccess: (_, variables) => {
      toast.success('Order updated successfully');
      queryClient.invalidateQueries({ queryKey: PURCHASING_KEYS.orderDetail(variables.id) });
      queryClient.invalidateQueries({ queryKey: PURCHASING_KEYS.orders() });
    },
    onError: (error) => {
      toast.error('Failed to update purchase order', error);
    },
  });
}

export function useApproveOrder() {
  const queryClient = useQueryClient();
  const { toast } = useToast();

  return useMutation({
    mutationFn: (id: string) => purchasingApi.approveOrder(id),
    onSuccess: (data) => {
      toast.success('Order Approved', `Order ${data.order_number} approved`);
      queryClient.invalidateQueries({ queryKey: PURCHASING_KEYS.orders() });
      queryClient.invalidateQueries({ queryKey: PURCHASING_KEYS.summary() });
    },
    onError: (error) => {
      toast.error('Failed to approve purchase order', error);
    },
  });
}

export function useSendOrder() {
  const queryClient = useQueryClient();
  const { toast } = useToast();

  return useMutation({
    mutationFn: (id: string) => purchasingApi.sendOrder(id),
    onSuccess: (data) => {
      toast.success('Order Sent', `Order ${data.order_number} marked as sent`);
      queryClient.invalidateQueries({ queryKey: PURCHASING_KEYS.orders() });
    },
    onError: (error) => {
      toast.error('Failed to send purchase order', error);
    },
  });
}

export function useAcknowledgeOrder() {
  const queryClient = useQueryClient();
  const { toast } = useToast();

  return useMutation({
    mutationFn: (id: string) => purchasingApi.acknowledgeOrder(id),
    onSuccess: (data) => {
      toast.success('Order Acknowledged', `Order ${data.order_number} acknowledged by supplier`);
      queryClient.invalidateQueries({ queryKey: PURCHASING_KEYS.orders() });
    },
    onError: (error) => {
      toast.error('Failed to acknowledge order', error);
    },
  });
}

export function useCancelOrder() {
  const queryClient = useQueryClient();
  const { toast } = useToast();

  return useMutation({
    mutationFn: (id: string) => purchasingApi.cancelOrder(id),
    onSuccess: (data) => {
      toast.warning('Order Cancelled', `Order ${data.order_number} has been cancelled`);
      queryClient.invalidateQueries({ queryKey: PURCHASING_KEYS.orders() });
      queryClient.invalidateQueries({ queryKey: PURCHASING_KEYS.summary() });
    },
    onError: (error) => {
      toast.error('Failed to cancel order', error);
    },
  });
}

// Goods Receipts Hooks
export function useCreateReceipt() {
  const queryClient = useQueryClient();
  const { toast } = useToast();

  return useMutation({
    mutationFn: ({ orderId, payload }: { orderId: string; payload: CreateReceiptInput }) =>
      purchasingApi.createReceipt(orderId, payload),
    onSuccess: () => {
      toast.success('Goods Received', 'Goods receipt recorded and inventory updated');
      queryClient.invalidateQueries({ queryKey: PURCHASING_KEYS.all });
    },
    onError: (error) => {
      toast.error('Failed to record goods receipt', error);
    },
  });
}

export function useReceipts(params?: ReceiptFilterParams, options?: { enabled?: boolean }) {
  return useQuery({
    queryKey: PURCHASING_KEYS.receiptList(params),
    queryFn: () => purchasingApi.getReceipts(params),
    ...options,
  });
}

export function useReceipt(id: string) {
  return useQuery({
    queryKey: PURCHASING_KEYS.receiptDetail(id),
    queryFn: () => purchasingApi.getReceipt(id),
    enabled: Boolean(id),
  });
}

// Purchase Returns Hooks
export function useCreateReturn() {
  const queryClient = useQueryClient();
  const { toast } = useToast();

  return useMutation({
    mutationFn: ({ orderId, payload }: { orderId: string; payload: CreateReturnInput }) =>
      purchasingApi.createReturn(orderId, payload),
    onSuccess: () => {
      toast.success('Return Created', 'Purchase return created successfully');
      queryClient.invalidateQueries({ queryKey: PURCHASING_KEYS.all });
    },
    onError: (error) => {
      toast.error('Failed to create purchase return', error);
    },
  });
}

export function useReturns(params?: ReturnFilterParams, options?: { enabled?: boolean }) {
  return useQuery({
    queryKey: PURCHASING_KEYS.returnList(params),
    queryFn: () => purchasingApi.getReturns(params),
    ...options,
  });
}

export function useApproveReturn() {
  const queryClient = useQueryClient();
  const { toast } = useToast();

  return useMutation({
    mutationFn: (id: string) => purchasingApi.approveReturn(id),
    onSuccess: () => {
      toast.success('Return Approved', 'Return approved successfully');
      queryClient.invalidateQueries({ queryKey: PURCHASING_KEYS.returns() });
    },
    onError: (error) => {
      toast.error('Failed to approve return', error);
    },
  });
}

export function useCreditReturn() {
  const queryClient = useQueryClient();
  const { toast } = useToast();

  return useMutation({
    mutationFn: (id: string) => purchasingApi.creditReturn(id),
    onSuccess: () => {
      toast.success('Return Credited', 'Return marked as credited');
      queryClient.invalidateQueries({ queryKey: PURCHASING_KEYS.returns() });
    },
    onError: (error) => {
      toast.error('Failed to mark return as credited', error);
    },
  });
}

// Metrics Summary Hook
export function usePurchasingSummary() {
  return useQuery({
    queryKey: PURCHASING_KEYS.summary(),
    queryFn: () => purchasingApi.getSummary(),
  });
}
