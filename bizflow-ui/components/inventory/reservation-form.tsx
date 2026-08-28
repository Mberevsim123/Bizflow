"use client"

import { zodResolver } from "@hookform/resolvers/zod"
import { useForm } from "react-hook-form"
import { Save, X } from "lucide-react"
import { useCreateReservation } from "@/features/inventory/hooks"
import { createReservationSchema, type CreateReservationFormValues } from "@/features/inventory/schemas"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from "@/components/ui/card"
import { Form, FormControl, FormField, FormItem, FormLabel, FormMessage } from "@/components/ui/form"
import { Input } from "@/components/ui/input"
import { cn } from "@/lib/utils"

interface ReservationFormProps {
  className?: string
  onSuccess?: () => void
  onCancel?: () => void
}

export function ReservationForm({ className, onSuccess, onCancel }: ReservationFormProps) {
  const createReservation = useCreateReservation()

  const form = useForm<CreateReservationFormValues>({
    resolver: zodResolver(createReservationSchema),
    defaultValues: {
      warehouse_id: "",
      product_id: "",
      variant_id: null,
      reference_type: "",
      reference_id: "",
      reference_item_id: null,
      quantity: 1,
      expires_at: null,
      metadata: null,
    },
  })

  const isLoading = createReservation.isPending

  const onSubmit = (values: CreateReservationFormValues) => {
    createReservation.mutate(values, {
      onSuccess: () => {
        onSuccess?.()
      },
    })
  }

  return (
    <Card className={cn("max-w-2xl", className)}>
      <CardHeader>
        <CardTitle>Create Stock Reservation</CardTitle>
        <CardDescription>Reserve stock for an order or transfer</CardDescription>
      </CardHeader>

      <Form {...form}>
        <form onSubmit={form.handleSubmit(onSubmit)}>
          <CardContent className="space-y-4">
            <div className="grid gap-4 sm:grid-cols-2">
              <FormField
                control={form.control}
                name="warehouse_id"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Warehouse ID *</FormLabel>
                    <FormControl>
                      <Input placeholder="Enter warehouse UUID" {...field} value={field.value || ""} />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />

              <FormField
                control={form.control}
                name="product_id"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Product ID *</FormLabel>
                    <FormControl>
                      <Input placeholder="Enter product UUID" {...field} value={field.value || ""} />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              <FormField
                control={form.control}
                name="reference_type"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Reference Type *</FormLabel>
                    <FormControl>
                      <Input placeholder="e.g., sales_order, purchase_order" {...field} value={field.value || ""} />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />

              <FormField
                control={form.control}
                name="reference_id"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Reference ID *</FormLabel>
                    <FormControl>
                      <Input placeholder="Reference document UUID" {...field} value={field.value || ""} />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              <FormField
                control={form.control}
                name="quantity"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Quantity *</FormLabel>
                    <FormControl>
                      <Input
                        type="number"
                        placeholder="Quantity to reserve"
                        {...field}
                        onChange={(e) => field.onChange(parseInt(e.target.value) || 0)}
                      />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />

              <FormField
                control={form.control}
                name="expires_at"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Expires At</FormLabel>
                    <FormControl>
                      <Input type="datetime-local" {...field} value={field.value || ""} />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />
            </div>
          </CardContent>

          <CardFooter className="flex justify-between border-t px-6 py-4">
            <Button type="button" variant="outline" onClick={onCancel} disabled={isLoading}>
              <X className="mr-2 h-4 w-4" />
              Cancel
            </Button>
            <Button type="submit" disabled={isLoading}>
              <Save className="mr-2 h-4 w-4" />
              {isLoading ? "Creating..." : "Create Reservation"}
            </Button>
          </CardFooter>
        </form>
      </Form>
    </Card>
  )
}