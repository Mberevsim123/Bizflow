/**
 * Inventory Module - React Query Hooks
 */

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { useToast } from "@/hooks/use-toast"
import * as api from "./api"
import { inventoryKeys } from "./constants"
import type {
  StockAdjustmentRequest,
  CreateMovementRequest,
  CreateReservationRequest,
  FulfillReservationRequest,
  CreateTransferRequest,
  TransferShipRequest,
  TransferReceiveRequest,
  CreateCountRequest,
  RecordCountItemRequest,
  CompleteCountRequest,
} from "./types"

// ===== Stock Balance Hooks =====

export function useStockBalances(params: {
  organization_id: string
  page?: number
  page_size?: number
  warehouse_id?: string
  product_id?: string
  low_stock_only?: boolean
}) {
  return useQuery({
    queryKey: inventoryKeys.balances.list(params),
    queryFn: () => api.getStockBalances(params),
    enabled: !!params.organization_id,
    staleTime: 60 * 1000,
  })
}

export function useAdjustStock() {
  const queryClient = useQueryClient()
  const { toast } = useToast()

  return useMutation({
    mutationFn: (data: StockAdjustmentRequest) => api.adjustStock(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: inventoryKeys.balances.all })
      toast.success("Stock adjusted successfully")
    },
    onError: (error: Error) => {
      toast.error("Failed to adjust stock", error.message)
    },
  })
}

// ===== Movement Hooks =====

export function useMovements(params: {
  organization_id: string
  page?: number
  page_size?: number
  movement_type?: string
  status?: string
  warehouse_id?: string
  start_date?: string
  end_date?: string
}) {
  return useQuery({
    queryKey: inventoryKeys.movements.list(params),
    queryFn: () => api.getMovements(params),
    enabled: !!params.organization_id,
    staleTime: 60 * 1000,
  })
}

export function useCreateMovement() {
  const queryClient = useQueryClient()
  const { toast } = useToast()

  return useMutation({
    mutationFn: (data: CreateMovementRequest) => api.createMovement(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: inventoryKeys.movements.all })
      queryClient.invalidateQueries({ queryKey: inventoryKeys.balances.all })
      toast.success("Movement created successfully")
    },
    onError: (error: Error) => {
      toast.error("Failed to create movement", error.message)
    },
  })
}

export function useApproveMovement() {
  const queryClient = useQueryClient()
  const { toast } = useToast()

  return useMutation({
    mutationFn: (movementId: string) => api.approveMovement(movementId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: inventoryKeys.movements.all })
      toast.success("Movement approved successfully")
    },
    onError: (error: Error) => {
      toast.error("Failed to approve movement", error.message)
    },
  })
}

export function useRejectMovement() {
  const queryClient = useQueryClient()
  const { toast } = useToast()

  return useMutation({
    mutationFn: ({ movementId, reason }: { movementId: string; reason: string }) =>
      api.rejectMovement(movementId, reason),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: inventoryKeys.movements.all })
      toast.success("Movement rejected")
    },
    onError: (error: Error) => {
      toast.error("Failed to reject movement", error.message)
    },
  })
}

// ===== Reservation Hooks =====

export function useReservations(params: {
  organization_id: string
  page?: number
  page_size?: number
  status?: string
}) {
  return useQuery({
    queryKey: inventoryKeys.reservations.list(params),
    queryFn: () => api.getReservations(params),
    enabled: !!params.organization_id,
    staleTime: 60 * 1000,
  })
}

export function useCreateReservation() {
  const queryClient = useQueryClient()
  const { toast } = useToast()

  return useMutation({
    mutationFn: (data: CreateReservationRequest) => api.createReservation(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: inventoryKeys.reservations.all })
      queryClient.invalidateQueries({ queryKey: inventoryKeys.balances.all })
      toast.success("Reservation created successfully")
    },
    onError: (error: Error) => {
      toast.error("Failed to create reservation", error.message)
    },
  })
}

export function useFulfillReservation() {
  const queryClient = useQueryClient()
  const { toast } = useToast()

  return useMutation({
    mutationFn: ({ reservationId, data }: { reservationId: string; data: FulfillReservationRequest }) =>
      api.fulfillReservation(reservationId, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: inventoryKeys.reservations.all })
      queryClient.invalidateQueries({ queryKey: inventoryKeys.balances.all })
      toast.success("Reservation fulfilled successfully")
    },
    onError: (error: Error) => {
      toast.error("Failed to fulfill reservation", error.message)
    },
  })
}

export function useCancelReservation() {
  const queryClient = useQueryClient()
  const { toast } = useToast()

  return useMutation({
    mutationFn: (reservationId: string) => api.cancelReservation(reservationId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: inventoryKeys.reservations.all })
      queryClient.invalidateQueries({ queryKey: inventoryKeys.balances.all })
      toast.success("Reservation cancelled")
    },
    onError: (error: Error) => {
      toast.error("Failed to cancel reservation", error.message)
    },
  })
}

// ===== Transfer Hooks =====

export function useTransfers(params: {
  organization_id: string
  page?: number
  page_size?: number
  status?: string
  source_warehouse_id?: string
  destination_warehouse_id?: string
}) {
  return useQuery({
    queryKey: inventoryKeys.transfers.list(params),
    queryFn: () => api.getTransfers(params),
    enabled: !!params.organization_id,
    staleTime: 60 * 1000,
  })
}

export function useCreateTransfer() {
  const queryClient = useQueryClient()
  const { toast } = useToast()

  return useMutation({
    mutationFn: (data: CreateTransferRequest) => api.createTransfer(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: inventoryKeys.transfers.all })
      queryClient.invalidateQueries({ queryKey: inventoryKeys.balances.all })
      toast.success("Transfer created successfully")
    },
    onError: (error: Error) => {
      toast.error("Failed to create transfer", error.message)
    },
  })
}

export function useApproveTransfer() {
  const queryClient = useQueryClient()
  const { toast } = useToast()

  return useMutation({
    mutationFn: (transferId: string) => api.approveTransfer(transferId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: inventoryKeys.transfers.all })
      toast.success("Transfer approved successfully")
    },
    onError: (error: Error) => {
      toast.error("Failed to approve transfer", error.message)
    },
  })
}

export function useShipTransfer() {
  const queryClient = useQueryClient()
  const { toast } = useToast()

  return useMutation({
    mutationFn: ({ transferId, data }: { transferId: string; data?: TransferShipRequest }) =>
      api.shipTransfer(transferId, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: inventoryKeys.transfers.all })
      queryClient.invalidateQueries({ queryKey: inventoryKeys.balances.all })
      toast.success("Transfer shipped successfully")
    },
    onError: (error: Error) => {
      toast.error("Failed to ship transfer", error.message)
    },
  })
}

export function useReceiveTransfer() {
  const queryClient = useQueryClient()
  const { toast } = useToast()

  return useMutation({
    mutationFn: ({ transferId, data }: { transferId: string; data?: TransferReceiveRequest }) =>
      api.receiveTransfer(transferId, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: inventoryKeys.transfers.all })
      queryClient.invalidateQueries({ queryKey: inventoryKeys.balances.all })
      toast.success("Transfer received successfully")
    },
    onError: (error: Error) => {
      toast.error("Failed to receive transfer", error.message)
    },
  })
}

// ===== Count Hooks =====

export function useCounts(params: {
  organization_id: string
  page?: number
  page_size?: number
  status?: string
  warehouse_id?: string
}) {
  return useQuery({
    queryKey: inventoryKeys.counts.list(params),
    queryFn: () => api.getCounts(params),
    enabled: !!params.organization_id,
    staleTime: 60 * 1000,
  })
}

export function useCreateCount() {
  const queryClient = useQueryClient()
  const { toast } = useToast()

  return useMutation({
    mutationFn: (data: CreateCountRequest) => api.createCount(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: inventoryKeys.counts.all })
      toast.success("Count created successfully")
    },
    onError: (error: Error) => {
      toast.error("Failed to create count", error.message)
    },
  })
}

export function useStartCount() {
  const queryClient = useQueryClient()
  const { toast } = useToast()

  return useMutation({
    mutationFn: (countId: string) => api.startCount(countId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: inventoryKeys.counts.all })
      toast.success("Count started successfully")
    },
    onError: (error: Error) => {
      toast.error("Failed to start count", error.message)
    },
  })
}

export function useRecordCountItems() {
  const queryClient = useQueryClient()
  const { toast } = useToast()

  return useMutation({
    mutationFn: ({ countId, items }: { countId: string; items: RecordCountItemRequest[] }) =>
      api.recordCountItems(countId, items),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: inventoryKeys.counts.all })
      toast.success("Count items recorded successfully")
    },
    onError: (error: Error) => {
      toast.error("Failed to record count items", error.message)
    },
  })
}

export function useCompleteCount() {
  const queryClient = useQueryClient()
  const { toast } = useToast()

  return useMutation({
    mutationFn: ({ countId, data }: { countId: string; data: CompleteCountRequest }) =>
      api.completeCount(countId, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: inventoryKeys.counts.all })
      queryClient.invalidateQueries({ queryKey: inventoryKeys.balances.all })
      toast.success("Count completed successfully")
    },
    onError: (error: Error) => {
      toast.error("Failed to complete count", error.message)
    },
  })
}

// ===== Alert Hooks =====

export function useAlerts(params: {
  organization_id: string
  page?: number
  page_size?: number
  unresolved_only?: boolean
}) {
  return useQuery({
    queryKey: inventoryKeys.alerts.list(params),
    queryFn: () => api.getAlerts(params),
    enabled: !!params.organization_id,
    staleTime: 30 * 1000,
  })
}

export function useResolveAlert() {
  const queryClient = useQueryClient()
  const { toast } = useToast()

  return useMutation({
    mutationFn: (alertId: string) => api.resolveAlert(alertId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: inventoryKeys.alerts.all })
      toast.success("Alert resolved successfully")
    },
    onError: (error: Error) => {
      toast.error("Failed to resolve alert", error.message)
    },
  })
}
