"use client"

import { useForm, useFieldArray } from "react-hook-form"
import { zodResolver } from "@hookform/resolvers/zod"
import { Button } from "@/components/ui/button"
import {
  Form,
  FormControl,
  FormField,
  FormItem,
  FormLabel,
  FormMessage,
  FormDescription,
} from "@/components/ui/form"
import { Input } from "@/components/ui/input"
import { Textarea } from "@/components/ui/textarea"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import { Plus, X } from "lucide-react"
import { createFulfillmentSchema, type CreateFulfillmentFormData } from "@/features/sales/schemas"
import { useCreateFulfillment, useOrder } from "@/features/sales/hooks"
import { useWarehouses } from "@/features/organization/hooks"
import { useOrganizationStore } from "@/stores"
import { cn } from "@/lib"

interface FulfillmentFormProps {
  className?: string
  orderId: string
  onSuccess?: () => void
}

export function FulfillmentForm({ className, orderId, onSuccess }: FulfillmentFormProps) {
  const { currentOrganization } = useOrganizationStore()
  const createMutation = useCreateFulfillment()
  const isPending = createMutation.isPending

  const { data: order } = useOrder(orderId)
  const { data: warehousesData } = useWarehouses(currentOrganization?.id || "", 1, 100)
  const warehouses = warehousesData?.items || []

  const orderItems = order?.items || []

  const form = useForm<CreateFulfillmentFormData>({
    resolver: zodResolver(createFulfillmentSchema as never) as never,
    defaultValues: {
      warehouse_id: "",
      shipping_method: "",
      notes: "",
      items: orderItems.length > 0
        ? orderItems.map((item) => ({
            order_item_id: item.id,
            product_id: item.product_id,
            variant_id: item.variant_id || null,
            quantity: item.quantity - item.quantity_shipped,
            metadata_: {},
          }))
        : [{ order_item_id: "", product_id: "", variant_id: null, quantity: 1, metadata_: {} }],
      metadata_: {},
    },
  })

  const { fields, append, remove } = useFieldArray({
    control: form.control,
    name: "items",
  })

  const onSubmit = (data: CreateFulfillmentFormData) => {
    createMutation.mutate(
      { orderId, data },
      {
        onSuccess: () => {
          onSuccess?.()
        },
      }
    )
  }

  return (
    <Form {...form}>
      <form onSubmit={form.handleSubmit(onSubmit)} className={cn("space-y-6", className)}>
        <div className="grid gap-4 sm:grid-cols-2">
          <FormField
            control={form.control}
            name="warehouse_id"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Warehouse *</FormLabel>
                <Select
                  onValueChange={field.onChange}
                  value={field.value || undefined}
                  disabled={isPending}
                >
                  <FormControl>
                    <SelectTrigger>
                      <SelectValue placeholder="Select warehouse" />
                    </SelectTrigger>
                  </FormControl>
                  <SelectContent>
                    {warehouses.map((w) => (
                      <SelectItem key={w.id} value={w.id}>
                        {w.name}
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
            name="shipping_method"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Shipping Method</FormLabel>
                <FormControl>
                  <Input placeholder="Standard, Express, etc." disabled={isPending} {...field} value={String(field.value ?? "")} />
                </FormControl>
                <FormMessage />
              </FormItem>
            )}
          />
        </div>

        <FormField
          control={form.control}
          name="notes"
          render={({ field }) => (
            <FormItem>
              <FormLabel>Notes</FormLabel>
              <FormControl>
                <Textarea
                  placeholder="Fulfillment notes"
                  className="min-h-15"
                  disabled={isPending}
                  {...field}
                  value={String(field.value ?? "")}
                />
              </FormControl>
              <FormMessage />
            </FormItem>
          )}
        />

        {/* Items */}
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <FormLabel>Items *</FormLabel>
            <Button
              type="button"
              variant="outline"
              size="sm"
              onClick={() => append({ order_item_id: "", product_id: "", variant_id: null, quantity: 1, metadata_: {} })}
              disabled={isPending}
            >
              <Plus className="mr-1 h-4 w-4" />
              Add Item
            </Button>
          </div>

          {fields.map((field, index) => (
            <div key={field.id} className="border bg-background p-4">
              <div className="space-y-4">
                <div className="flex justify-end">
                  <Button
                    type="button"
                    variant="ghost"
                    size="icon"
                    className="h-8 w-8 text-destructive"
                    onClick={() => remove(index)}
                    disabled={fields.length <= 1 || isPending}
                  >
                    <X className="h-4 w-4" />
                  </Button>
                </div>

                <FormField
                  control={form.control}
                  name={`items.${index}.quantity`}
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Quantity *</FormLabel>
                      <FormControl>
                        <Input
                          type="number"
                          placeholder="1"
                          disabled={isPending}
                          value={field.value || 1}
                          onChange={(e) => field.onChange(parseInt(e.target.value, 10) || 1)}
                        />
                      </FormControl>
                      <FormDescription className="text-xs">
                        Enter the quantity to fulfill for this item
                      </FormDescription>
                      <FormMessage />
                    </FormItem>
                  )}
                />
              </div>
            </div>
          ))}
        </div>

        <div className="flex flex-col-reverse gap-3 border-t pt-4 sm:flex-row sm:justify-end">
          <Button type="button" variant="outline" onClick={onSuccess} disabled={isPending}>
            Cancel
          </Button>
          <Button type="submit" disabled={isPending} loading={isPending}>
            Create Fulfillment
          </Button>
        </div>

        {createMutation.isError && (
          <div className="rounded-md border border-destructive/20 bg-destructive/5 p-3 text-sm text-destructive">
            {createMutation.error?.message || "Failed to create fulfillment. Please try again."}
          </div>
        )}
      </form>
    </Form>
  )
}