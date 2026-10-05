"use client"

import { zodResolver } from "@hookform/resolvers/zod"
import { useForm, useWatch } from "react-hook-form"
import { Save, X } from "lucide-react"
import { useCreateReservation } from "@/features/inventory/hooks"
import { createReservationSchema, type CreateReservationFormValues } from "@/features/inventory/schemas"
import { Button } from "@/components/ui/button"
import { Form, FormControl, FormField, FormItem, FormLabel, FormMessage } from "@/components/ui/form"
import { Input } from "@/components/ui/input"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { cn } from "@/lib/utils"
import { ProductSelector, ReferenceSelector, VariantSelector, WarehouseSelector } from "./entity-selectors"

interface ReservationFormProps {
  className?: string
  onSuccess?: () => void
  onCancel?: () => void
}

const reservationReferenceTypes = [
  { value: "sales_order", label: "Sales Order" },
  { value: "purchase_order", label: "Purchase Order" },
  { value: "shipment", label: "Shipment" },
] as const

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
  const productId = useWatch({ control: form.control, name: "product_id" })
  const referenceType = useWatch({ control: form.control, name: "reference_type" })

  const onSubmit = (values: CreateReservationFormValues) => {
    createReservation.mutate(values, {
      onSuccess: () => {
        onSuccess?.()
      },
    })
  }

  return (
    <div className={cn("max-w-3xl", className)}>
      <Form {...form}>
        <form onSubmit={form.handleSubmit(onSubmit)}>
          <div className="space-y-5">
            <div className="grid gap-4 sm:grid-cols-2">
              <FormField
                control={form.control}
                name="warehouse_id"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Warehouse *</FormLabel>
                    <FormControl>
                      <WarehouseSelector value={field.value} onChange={(value) => field.onChange(value || "")} />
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
                    <FormLabel>Product *</FormLabel>
                    <FormControl>
                      <ProductSelector
                        value={field.value}
                        onChange={(value) => {
                          field.onChange(value || "")
                          form.setValue("variant_id", null)
                        }}
                      />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />
            </div>

            <FormField
              control={form.control}
              name="variant_id"
              render={({ field }) => (
                <FormItem>
                  <FormLabel>Variant</FormLabel>
                  <FormControl>
                    <VariantSelector
                      productId={productId}
                      value={field.value}
                      onChange={field.onChange}
                    />
                  </FormControl>
                  <FormMessage />
                </FormItem>
              )}
            />

            <div className="grid gap-4 sm:grid-cols-2">
              <FormField
                control={form.control}
                name="reference_type"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Reference Type *</FormLabel>
                    <Select
                      onValueChange={(value) => {
                        field.onChange(value)
                        form.setValue("reference_id", "")
                      }}
                      value={field.value || undefined}
                    >
                      <FormControl>
                        <SelectTrigger>
                          <SelectValue placeholder="Select reference type" />
                        </SelectTrigger>
                      </FormControl>
                      <SelectContent>
                        {reservationReferenceTypes.map((type) => (
                          <SelectItem key={type.value} value={type.value}>
                            {type.label}
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                    <FormMessage />
                  </FormItem>
                )}
              />

              <FormField
                control={form.control}
                name="reference_id"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Reference *</FormLabel>
                    <FormControl>
                      <ReferenceSelector
                        referenceType={referenceType}
                        value={field.value}
                        onChange={(value) => field.onChange(value || "")}
                        required
                      />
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
          </div>

          <div className="mt-6 flex justify-between border-t pt-4">
            <Button type="button" variant="outline" onClick={onCancel} disabled={isLoading}>
              <X className="mr-2 h-4 w-4" />
              Cancel
            </Button>
            <Button type="submit" disabled={isLoading}>
              <Save className="mr-2 h-4 w-4" />
              {isLoading ? "Creating..." : "Create Reservation"}
            </Button>
          </div>
        </form>
      </Form>
    </div>
  )
}
