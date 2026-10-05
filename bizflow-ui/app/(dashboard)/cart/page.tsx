"use client"

import Link from "next/link"
import Image from "next/image"
import type { Route } from "next"
import { useRouter } from "next/navigation"
import { CreditCard, Landmark, Minus, Plus, ShoppingCart, Trash2 } from "lucide-react"
import { useMemo, useState } from "react"
import { useCreateMarketplaceCheckout } from "@/features/marketplace"
import type { PaymentMethod } from "@/features/payments/types"
import { useCustomerCartStore } from "@/stores"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from "@/components/ui/card"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { Textarea } from "@/components/ui/textarea"

function money(value: string | number | null, currency = "USD") {
  return new Intl.NumberFormat(undefined, { style: "currency", currency }).format(Number(value || 0))
}

export default function CartPage() {
  const router = useRouter()
  const items = useCustomerCartStore((state) => state.items)
  const updateQuantity = useCustomerCartStore((state) => state.updateQuantity)
  const removeItem = useCustomerCartStore((state) => state.removeItem)
  const [notes, setNotes] = useState("")
  const [paymentMethod, setPaymentMethod] = useState<PaymentMethod>("card")
  const checkout = useCreateMarketplaceCheckout()

  const groups = useMemo(() => {
    return items.reduce<Record<string, typeof items>>((acc, item) => {
      acc[item.organizationId] = acc[item.organizationId] || []
      acc[item.organizationId].push(item)
      return acc
    }, {})
  }, [items])

  const groupEntries = Object.entries(groups)

  async function placeOrder(organizationId: string) {
    const groupItems = groups[organizationId] || []
    const checkoutResult = await checkout.mutateAsync({
      organization_id: organizationId,
      currency: groupItems[0]?.currency || "USD",
      notes: notes || null,
      payment_method: paymentMethod,
      callback_url: typeof window !== "undefined" ? `${window.location.origin}/orders` : null,
      items: groupItems.map((item) => ({
        product_id: item.productId,
        variant_id: item.variantId,
        quantity: item.quantity,
      })),
    })
    groupItems.forEach((item) => removeItem(item.productId, item.variantId))
    if (checkoutResult.initialization.checkout_url) {
      window.location.assign(checkoutResult.initialization.checkout_url)
      return
    }
    router.push(`/orders?orderId=${checkoutResult.order.id}` as Route)
  }

  if (!items.length) {
    return (
      <div className="mx-auto flex min-h-[55vh] w-full max-w-2xl flex-col items-center justify-center text-center">
        <ShoppingCart className="h-10 w-10 text-muted-foreground" />
        <h1 className="mt-4 text-2xl font-semibold">Your cart is empty</h1>
        <p className="mt-2 text-sm text-muted-foreground">Add products from the customer catalog when you are ready to order.</p>
        <Button asChild className="mt-5">
          <Link href={"/products" as Route}>Browse Products</Link>
        </Button>
      </div>
    )
  }

  return (
    <div className="mx-auto w-full max-w-7xl space-y-6">
      <div>
        <p className="text-sm font-medium text-muted-foreground">Cart</p>
        <h1 className="mt-2 text-3xl font-semibold tracking-tight">Review checkout</h1>
        <p className="mt-2 text-sm text-muted-foreground">Orders are created separately per business for accurate fulfillment and billing.</p>
      </div>

      <div className="grid gap-6 xl:grid-cols-[1fr_360px]">
        <div className="space-y-4">
          {groupEntries.map(([organizationId, groupItems]) => {
            const subtotal = groupItems.reduce((total, item) => total + Number(item.unitPrice || 0) * item.quantity, 0)
            const currency = groupItems[0]?.currency || "USD"
            return (
              <Card key={organizationId}>
                <CardHeader>
                  <CardTitle>{groupItems[0]?.businessName}</CardTitle>
                  <CardDescription>{groupItems.length} item{groupItems.length === 1 ? "" : "s"} ready for checkout</CardDescription>
                </CardHeader>
                <CardContent className="space-y-4">
                  {groupItems.map((item) => (
                    <div key={`${item.productId}:${item.variantId || "base"}`} className="grid gap-3 rounded-md border p-3 md:grid-cols-[72px_1fr_auto] md:items-center">
                      <div className="flex h-16 w-16 items-center justify-center overflow-hidden rounded-md bg-muted">
                        {item.imageUrl ? <Image src={item.imageUrl} alt="" width={64} height={64} className="h-full w-full object-cover" unoptimized /> : <ShoppingCart className="h-5 w-5 text-muted-foreground" />}
                      </div>
                      <div className="min-w-0">
                        <p className="truncate font-medium">{item.productName}</p>
                        <p className="truncate text-sm text-muted-foreground">{item.variantName || item.sku}</p>
                        <p className="mt-1 text-sm font-semibold">{money(item.unitPrice, item.currency)}</p>
                        {item.availableQuantity !== null ? (
                          <p className="text-xs text-muted-foreground">{item.availableQuantity} available</p>
                        ) : null}
                      </div>
                      <div className="flex items-center gap-2">
                        <Button variant="outline" size="icon" onClick={() => updateQuantity(item.productId, item.variantId, item.quantity - 1)} disabled={item.quantity <= 1}>
                          <Minus className="h-4 w-4" />
                        </Button>
                        <Input className="h-10 w-16 text-center" value={item.quantity} readOnly />
                        <Button
                          variant="outline"
                          size="icon"
                          onClick={() => updateQuantity(item.productId, item.variantId, item.quantity + 1)}
                          disabled={item.availableQuantity !== null && item.quantity >= item.availableQuantity}
                        >
                          <Plus className="h-4 w-4" />
                        </Button>
                        <Button variant="ghost" size="icon" onClick={() => removeItem(item.productId, item.variantId)}>
                          <Trash2 className="h-4 w-4" />
                        </Button>
                      </div>
                    </div>
                  ))}
                </CardContent>
                <CardFooter className="flex flex-col gap-3 md:flex-row md:items-center md:justify-between">
                  <p className="text-sm font-semibold">Subtotal: {money(subtotal, currency)}</p>
                  <Button onClick={() => placeOrder(organizationId)} loading={checkout.isPending}>
                    Place Order
                  </Button>
                </CardFooter>
              </Card>
            )
          })}
        </div>

        <Card>
          <CardHeader>
            <CardTitle>Checkout Notes</CardTitle>
            <CardDescription>Payment and optional instructions for the seller.</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="space-y-2">
              <Label>Payment Method</Label>
              <Select value={paymentMethod} onValueChange={(value) => setPaymentMethod(value as PaymentMethod)}>
                <SelectTrigger><SelectValue /></SelectTrigger>
                <SelectContent>
                  <SelectItem value="card">
                    <span className="inline-flex items-center gap-2"><CreditCard className="h-4 w-4" /> Card</span>
                  </SelectItem>
                  <SelectItem value="bank_transfer">
                    <span className="inline-flex items-center gap-2"><Landmark className="h-4 w-4" /> Bank Transfer</span>
                  </SelectItem>
                </SelectContent>
              </Select>
            </div>
            <Textarea value={notes} onChange={(event) => setNotes(event.target.value)} placeholder="Delivery notes, contact preference, or purchase reference" rows={6} />
          </CardContent>
        </Card>
      </div>
    </div>
  )
}
