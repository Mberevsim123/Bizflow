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
} from "@/components/ui/form"
import { Input } from "@/components/ui/input"
import { Textarea } from "@/components/ui/textarea"
import { recordCountSchema, type RecordCountFormValues } from "@/features/inventory/schemas"
import { useRecordCountItems } from "@/features/inventory/hooks"
import { cn } from "@/lib/utils"

interface CountRecordFormProps {
  className?: string
  countId: string
  items: Array<{
    product_id: string
    variant_id?: string | null
    system_quantity: number
    product_name?: string
    product_sku?: string
  }>
  onSuccess?: () => void
}

export function CountRecordForm({
  className,
  countId,
  items: initialItems,
  onSuccess,
}: CountRecordFormProps) {
  const recordMutation = useRecordCountItems()
  const isPending = recordMutation.isPending

  const form = useForm<RecordCountFormValues>({
    resolver: zodResolver(recordCountSchema),
    defaultValues: {
      items: initialItems.map((item) => ({
        product_id: item.product_id,
        variant_id: item.variant_id || null,
        counted_quantity: item.system_quantity,
        notes: "",
      })),
    },
  })

  const onSubmit = (data: RecordCountFormValues) => {
    recordMutation.mutate(
      { countId, items: data.items },
      { onSuccess }
    )
  }

  const { fields } = useFieldArray({
    control: form.control,
    name: "items",
  })

  return (
    <Form {...form}>
      <form onSubmit={form.handleSubmit(onSubmit)} className={cn("space-y-6", className)}>
        {fields.map((field, index) => {
          const item = initialItems[index]
          return (
            <div key={field.id} className="space-y-4 rounded-md border bg-background p-4">
                <div>
                  <p className="font-medium">{item.product_name || item.product_id}</p>
                  <p className="text-sm text-muted-foreground">SKU: {item.product_sku || "—"}</p>
                  <p className="text-sm text-muted-foreground">
                    System Quantity: {item.system_quantity}
                  </p>
                </div>

                <FormField
                  control={form.control}
                  name={`items.${index}.counted_quantity`}
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Counted Quantity *</FormLabel>
                      <FormControl>
                        <Input
                          type="number"
                          placeholder="0"
                          disabled={isPending}
                          {...field}
                          value={field.value ?? 0}
                          onChange={(e) => field.onChange(parseInt(e.target.value, 10) || 0)}
                        />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />

                <FormField
                  control={form.control}
                  name={`items.${index}.notes`}
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Notes</FormLabel>
                      <FormControl>
                        <Textarea
                          placeholder="Additional notes"
                          className="min-h-[60px]"
                          disabled={isPending}
                          {...field}
                          value={field.value ?? ""}
                        />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />
            </div>
          )
        })}

        <div className="flex gap-4 pt-2">
          <Button type="button" variant="outline" onClick={onSuccess} disabled={isPending}>
            Cancel
          </Button>
          <Button type="submit" disabled={isPending} loading={isPending}>
            Record Counts
          </Button>
        </div>

        {recordMutation.isError && (
          <div className="rounded-md border border-destructive/20 bg-destructive/5 p-3 text-sm text-destructive">
            {recordMutation.error?.message || "Failed to record counts. Please try again."}
          </div>
        )}
      </form>
    </Form>
  )
}
