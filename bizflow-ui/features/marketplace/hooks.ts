import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { useToast } from "@/hooks"
import * as api from "./api"
import type { MarketplaceCheckoutCreate, MarketplaceListParams, MarketplaceOrderCreate } from "./types"

export const marketplaceKeys = {
  all: ["marketplace"] as const,
  businesses: (params: MarketplaceListParams = {}) => ["marketplace", "businesses", params] as const,
  products: (params: MarketplaceListParams = {}) => ["marketplace", "products", params] as const,
  product: (id: string) => ["marketplace", "products", id] as const,
  orders: (params: MarketplaceListParams = {}) => ["marketplace", "orders", params] as const,
  order: (id: string) => ["marketplace", "orders", id] as const,
}

export function useMarketplaceBusinesses(params: MarketplaceListParams = {}) {
  return useQuery({
    queryKey: marketplaceKeys.businesses(params),
    queryFn: () => api.getMarketplaceBusinesses(params),
  })
}

export function useMarketplaceProducts(params: MarketplaceListParams = {}) {
  return useQuery({
    queryKey: marketplaceKeys.products(params),
    queryFn: () => api.getMarketplaceProducts(params),
  })
}

export function useMarketplaceProduct(id: string) {
  return useQuery({
    queryKey: marketplaceKeys.product(id),
    queryFn: () => api.getMarketplaceProduct(id),
    enabled: !!id,
  })
}

export function useMarketplaceOrders(params: MarketplaceListParams = {}) {
  return useQuery({
    queryKey: marketplaceKeys.orders(params),
    queryFn: () => api.getMarketplaceOrders(params),
  })
}

export function useCreateMarketplaceOrder() {
  const queryClient = useQueryClient()
  const { toast } = useToast()

  return useMutation({
    mutationFn: (data: MarketplaceOrderCreate) => api.createMarketplaceOrder(data),
    onSuccess: (order) => {
      queryClient.invalidateQueries({ queryKey: marketplaceKeys.all })
      toast.success("Order placed", `Order ${order.order_number} has been created.`)
    },
    onError: (error) => {
      toast.error("Checkout failed", error)
    },
  })
}

export function useCreateMarketplaceCheckout() {
  const queryClient = useQueryClient()
  const { toast } = useToast()

  return useMutation({
    mutationFn: (data: MarketplaceCheckoutCreate) => api.createMarketplaceCheckout(data),
    onSuccess: (checkout) => {
      queryClient.invalidateQueries({ queryKey: marketplaceKeys.all })
      toast.success("Checkout initialized", `Order ${checkout.order.order_number} is ready for payment.`)
    },
    onError: (error) => {
      toast.error("Checkout failed", error)
    },
  })
}

export function useVerifyMarketplaceOrderPayment() {
  const queryClient = useQueryClient()
  const { toast } = useToast()

  return useMutation({
    mutationFn: ({ orderId, transactionId }: { orderId: string; transactionId: string }) =>
      api.verifyMarketplaceOrderPayment(orderId, transactionId),
    onSuccess: (result) => {
      queryClient.invalidateQueries({ queryKey: marketplaceKeys.all })
      toast.success("Payment verified", `Order ${result.order.order_number} is ${result.payment.status}.`)
    },
    onError: (error) => {
      toast.error("Payment verification failed", error)
    },
  })
}
