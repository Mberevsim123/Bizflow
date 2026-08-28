import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { useToast } from "@/hooks"
import * as api from "./api"
import type {
  CreateRequisitionRequest,
  UpdateRequisitionRequest,
  CreateOrderRequest,
  UpdateOrderRequest,
  CreateReceiptRequest,
  CreateReturnRequest,
} from "./types"

// ===== Query Keys =====
export const purchasingKeys = {
  all: ["purchasing"] as const,
  requisitions: {
    all: ["purchasing", "requisitions"] as const,
    lists: () => [...purchasingKeys.requisitions.all, "list"] as const,
    list: (params: Record<string, unknown>) => [...purchasingKeys.requisitions.lists(), params] as const,
    detail: (id: string) => [...purchasingKeys.requisitions.all, "detail", id] as const,
  },
  orders: {
    all: ["purchasing", "orders"] as const,
    lists: () => [...purchasingKeys.orders.all, "list"] as const,
    list: (params: Record<string, unknown>) => [...purchasingKeys.orders.lists(), params] as const,
    detail: (id: string) => [...purchasingKeys.orders.all, "detail", id] as const,
  },
  receipts: {
    all: ["purchasing", "receipts"] as const,
    lists: () => [...purchasingKeys.receipts.all, "list"] as const,
    list: (params: Record<string, unknown>) => [...purchasingKeys.receipts.lists(), params] as const,
    detail: (id: string) => [...purchasingKeys.receipts.all, "detail", id] as const,
  },
  returns: {
    all: ["purchasing", "returns"] as const,
    lists: () => [...purchasingKeys.returns.all, "list"] as const,
    list: (params: Record<string, unknown>) => [...purchasingKeys.returns.lists(), params] as const,
    detail: (id: string) => [...purchasingKeys.returns.all, "detail", id] as const,
  },
}

// ===== Requisition Hooks =====

export function useRequisitions(params: {
  organizationId: string
  page?: number
  pageSize?: number
  status?: string
  requestedBy?: string
  priority?: string
  search?: string
}) {
  const { organizationId, ...rest } = params
  return useQuery({
    queryKey: purchasingKeys.requisitions.list(rest),
    queryFn: () => api.getRequisitions(organizationId, rest.page, rest.pageSize, rest.status, rest.requestedBy, rest.priority, rest.search),
    enabled: !!organizationId,
  })
}

export function useRequisition(id: string) {
  return useQuery({
    queryKey: purchasingKeys.requisitions.detail(id),
    queryFn: () => api.getRequisition(id),
    enabled: !!id,
  })
}

export function useCreateRequisition() {
  const queryClient = useQueryClient()
  const { toast } = useToast()
  return useMutation({
    mutationFn: (data: CreateRequisitionRequest) => api.createRequisition(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: purchasingKeys.requisitions.lists() })
      toast.success("Requisition created", "Purchase requisition has been created successfully")
    },
    onError: (error: Error) => toast.error("Failed to create requisition", error.message),
  })
}

export function useUpdateRequisition() {
  const queryClient = useQueryClient()
  const { toast } = useToast()
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: UpdateRequisitionRequest }) => api.updateRequisition(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: purchasingKeys.requisitions.lists() })
      toast.success("Requisition updated", "Requisition has been updated successfully")
    },
    onError: (error: Error) => toast.error("Failed to update requisition", error.message),
  })
}

export function useApproveRequisition() {
  const queryClient = useQueryClient()
  const { toast } = useToast()
  return useMutation({
    mutationFn: ({ id, approvedBy }: { id: string; approvedBy: string }) => api.approveRequisition(id, approvedBy),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: purchasingKeys.requisitions.lists() })
      toast.success("Requisition approved", "Requisition has been approved successfully")
    },
    onError: (error: Error) => toast.error("Failed to approve requisition", error.message),
  })
}

export function useConvertRequisition() {
  const queryClient = useQueryClient()
  const { toast } = useToast()
  return useMutation({
    mutationFn: ({ id, supplierId }: { id: string; supplierId: string }) =>
      api.convertRequisitionToOrder(id, supplierId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: purchasingKeys.requisitions.lists() })
      queryClient.invalidateQueries({ queryKey: purchasingKeys.orders.lists() })
      toast.success("Requisition converted", "Requisition has been converted to a purchase order")
    },
    onError: (error: Error) => toast.error("Failed to convert requisition", error.message),
  })
}

// ===== Order Hooks =====

export function useOrders(params: {
  organizationId: string
  page?: number
  pageSize?: number
  status?: string
  supplierId?: string
  startDate?: string
  endDate?: string
  search?: string
}) {
  const { organizationId, ...rest } = params
  return useQuery({
    queryKey: purchasingKeys.orders.list(rest),
    queryFn: () => api.getOrders(organizationId, rest.page, rest.pageSize, rest.status, rest.supplierId, rest.startDate, rest.endDate, rest.search),
    enabled: !!organizationId,
  })
}

export function useOrder(id: string) {
  return useQuery({
    queryKey: purchasingKeys.orders.detail(id),
    queryFn: () => api.getOrder(id),
    enabled: !!id,
  })
}

export function useCreatePurchaseOrder() {
  const queryClient = useQueryClient()
  const { toast } = useToast()
  return useMutation({
    mutationFn: (data: CreateOrderRequest) => api.createOrder(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: purchasingKeys.orders.lists() })
      toast.success("Purchase order created", "Purchase order has been created successfully")
    },
    onError: (error: Error) => toast.error("Failed to create purchase order", error.message),
  })
}

export function useUpdatePurchaseOrder() {
  const queryClient = useQueryClient()
  const { toast } = useToast()
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: UpdateOrderRequest }) => api.updateOrder(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: purchasingKeys.orders.detail(id) })
      queryClient.invalidateQueries({ queryKey: purchasingKeys.orders.lists() })
      toast.success("Purchase order updated", "Purchase order has been updated successfully")
    },
    onError: (error: Error) => toast.error("Failed to update purchase order", error.message),
  })
}

export function useApprovePurchaseOrder() {
  const queryClient = useQueryClient()
  const { toast } = useToast()
  return useMutation({
    mutationFn: ({ id, approvedBy }: { id: string; approvedBy: string }) => api.approveOrder(id, approvedBy),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: purchasingKeys.orders.lists() })
      toast.success("Purchase order approved", "Purchase order has been approved successfully")
    },
    onError: (error: Error) => toast.error("Failed to approve purchase order", error.message),
  })
}

export function useSendPurchaseOrder() {
  const queryClient = useQueryClient()
  const { toast } = useToast()
  return useMutation({
    mutationFn: (id: string) => api.sendOrder(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: purchasingKeys.orders.lists() })
      toast.success("Purchase order sent", "Purchase order has been sent to supplier")
    },
    onError: (error: Error) => toast.error("Failed to send purchase order", error.message),
  })
}

export function useAcknowledgePurchaseOrder() {
  const queryClient = useQueryClient()
  const { toast } = useToast()
  return useMutation({
    mutationFn: (id: string) => api.acknowledgeOrder(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: purchasingKeys.orders.lists() })
      toast.success("Purchase order acknowledged", "Purchase order has been acknowledged by supplier")
    },
    onError: (error: Error) => toast.error("Failed to acknowledge purchase order", error.message),
  })
}

export function useCancelPurchaseOrder() {
  const queryClient = useQueryClient()
  const { toast } = useToast()
  return useMutation({
    mutationFn: (id: string) => api.cancelOrder(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: purchasingKeys.orders.lists() })
      toast.success("Purchase order cancelled", "Purchase order has been cancelled")
    },
    onError: (error: Error) => toast.error("Failed to cancel purchase order", error.message),
  })
}

// ===== Receipt Hooks =====

export function useReceipts(params: {
  organizationId: string
  page?: number
  pageSize?: number
  status?: string
  orderId?: string
  warehouseId?: string
}) {
  const { organizationId, ...rest } = params
  return useQuery({
    queryKey: purchasingKeys.receipts.list(rest),
    queryFn: () => api.getReceipts(organizationId, rest.page, rest.pageSize, rest.status, rest.orderId, rest.warehouseId),
    enabled: !!organizationId,
  })
}

export function useReceipt(id: string) {
  return useQuery({
    queryKey: purchasingKeys.receipts.detail(id),
    queryFn: () => api.getReceipt(id),
    enabled: !!id,
  })
}

export function useCreateReceipt() {
  const queryClient = useQueryClient()
  const { toast } = useToast()
  return useMutation({
    mutationFn: ({ orderId, data }: { orderId: string; data: CreateReceiptRequest }) =>
      api.createReceipt(orderId, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: purchasingKeys.receipts.lists() })
      queryClient.invalidateQueries({ queryKey: purchasingKeys.orders.lists() })
      toast.success("Receipt created", "Goods receipt has been created successfully")
    },
    onError: (error: Error) => toast.error("Failed to create receipt", error.message),
  })
}

// ===== Return Hooks =====

export function useReturns(params: {
  organizationId: string
  page?: number
  pageSize?: number
  status?: string
  supplierId?: string
  orderId?: string
}) {
  const { organizationId, ...rest } = params
  return useQuery({
    queryKey: purchasingKeys.returns.list(rest),
    queryFn: () => api.getReturns(organizationId, rest.page, rest.pageSize, rest.status, rest.supplierId, rest.orderId),
    enabled: !!organizationId,
  })
}

export function useCreateReturn() {
  const queryClient = useQueryClient()
  const { toast } = useToast()
  return useMutation({
    mutationFn: ({ orderId, data }: { orderId: string; data: CreateReturnRequest }) =>
      api.createReturn(orderId, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: purchasingKeys.returns.lists() })
      queryClient.invalidateQueries({ queryKey: purchasingKeys.orders.lists() })
      toast.success("Return created", "Purchase return has been created successfully")
    },
    onError: (error: Error) => toast.error("Failed to create return", error.message),
  })
}

export function useApproveReturn() {
  const queryClient = useQueryClient()
  const { toast } = useToast()
  return useMutation({
    mutationFn: ({ id, approvedBy }: { id: string; approvedBy: string }) => api.approveReturn(id, approvedBy),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: purchasingKeys.returns.lists() })
      toast.success("Return approved", "Purchase return has been approved")
    },
    onError: (error: Error) => toast.error("Failed to approve return", error.message),
  })
}

export function useCreditReturn() {
  const queryClient = useQueryClient()
  const { toast } = useToast()
  return useMutation({
    mutationFn: (id: string) => api.creditReturn(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: purchasingKeys.returns.lists() })
      toast.success("Return credited", "Purchase return has been marked as credited")
    },
    onError: (error: Error) => toast.error("Failed to mark return as credited", error.message),
  })
}