"use client"

import { useEffect } from "react"
import { useParams, useRouter } from "next/navigation"
import type { Route } from "next"
import { zodResolver } from "@hookform/resolvers/zod"
import { useFieldArray, useForm } from "react-hook-form"
import { ArrowLeft, ClipboardList, Save, Trash2, X } from "lucide-react"

import { Button } from "@/components/ui/button"
import { Form, FormControl, FormField, FormItem, FormLabel, FormMessage } from "@/components/ui/form"
import { Input } from "@/components/ui/input"
import { Skeleton } from "@/components/ui/skeleton"
import { EnterprisePage, EnterpriseSection } from "@/components/shared/enterprise-ui"
import {
  InventoryEmptyState,
  InventoryPageHeader,
  formatInventoryNumber,
} from "@/components/inventory/inventory-ui"
import { useCounts, useRecordCountItems } from "@/features/inventory/hooks"
import { recordCountSchema } from "@/features/inventory/schemas"
import { useOrganizationStore } from "@/stores"

type FormValues = {
  items: Array<{
    product_id: string
    variant_id?: string | null
    counted_quantity: number
    notes?: string | null
  }>
}

const emptyDefaultValues: FormValues = {
  items: [{ product_id: "", counted_quantity: 0, notes: "" }],
}

export default function RecordCountPage() {
  const params = useParams()
  const router = useRouter()
  const { currentOrganization } = useOrganizationStore()
  const countId = params.id as string

  const { data, isLoading } = useCounts({
    organization_id: currentOrganization?.id || "",
    page: 1,
    page_size: 100,
  })

  const count = data?.items?.find((item) => item.id === countId)
  const recordCount = useRecordCountItems()

  const form = useForm<FormValues>({
    resolver: zodResolver(recordCountSchema),
    defaultValues: emptyDefaultValues,
  })

  const { fields, remove } = useFieldArray({
    control: form.control,
    name: "items",
  })

  useEffect(() => {
    if (!count?.items?.length) return

    form.reset({
      items: count.items.map((item) => ({
        product_id: item.product_id,
        variant_id: item.variant_id,
        counted_quantity: item.counted_quantity ?? item.system_quantity ?? 0,
        notes: item.notes || "",
      })),
    })
  }, [count, form])

  if (isLoading) {
    return (
      <EnterprisePage>
        <Skeleton className="h-24 w-full rounded-md" />
        <Skeleton className="h-72 w-full rounded-md" />
      </EnterprisePage>
    )
  }

  if (!count) {
    return (
      <EnterprisePage>
        <InventoryEmptyState
          icon={ClipboardList}
          title="Count not found"
          description="The selected inventory count is unavailable or outside the current business workspace."
          action={
            <Button variant="outline" onClick={() => router.push("/inventory/counts" as Route)}>
              <ArrowLeft className="mr-2 h-4 w-4" />
              Back to Counts
            </Button>
          }
        />
      </EnterprisePage>
    )
  }

  const onSubmit = (values: FormValues) => {
    recordCount.mutate(
      {
        countId: count.id,
        items: values.items,
      },
      {
        onSuccess: () => {
          router.push(`/inventory/counts/${count.id}` as Route)
        },
      }
    )
  }

  const isSubmitting = recordCount.isPending

  return (
    <EnterprisePage>
      <InventoryPageHeader
        title="Record Count"
        description={`Enter physical quantities for count ${count.count_number}.`}
        icon={ClipboardList}
        actions={
          <Button variant="outline" onClick={() => router.push(`/inventory/counts/${count.id}` as Route)}>
            <ArrowLeft className="mr-2 h-4 w-4" />
            Count Detail
          </Button>
        }
      />

      <EnterpriseSection title="Count Items" description="Review system quantity and enter the counted quantity for each item." icon={ClipboardList}>
        <Form {...form}>
          <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-4">
            <div className="space-y-3">
              {fields.map((field, index) => {
                const originalItem = count.items?.find(
                  (item) => item.product_id === form.getValues(`items.${index}.product_id`)
                )

                return (
                  <div key={field.id} className="rounded-md border bg-background p-4">
                    <div className="grid gap-4 lg:grid-cols-[minmax(0,1fr)_180px_minmax(0,1fr)_auto] lg:items-start">
                      <div className="min-w-0">
                        <p className="text-sm font-medium">{originalItem?.product_name || "Unknown Product"}</p>
                        {originalItem?.product_sku && (
                          <p className="mt-1 text-xs text-muted-foreground">SKU: {originalItem.product_sku}</p>
                        )}
                        <p className="mt-1 text-xs text-muted-foreground">
                          System Qty: {formatInventoryNumber(originalItem?.system_quantity || 0)}
                        </p>
                      </div>

                      <FormField
                        control={form.control}
                        name={`items.${index}.counted_quantity`}
                        render={({ field }) => (
                          <FormItem>
                            <FormLabel>Counted Quantity</FormLabel>
                            <FormControl>
                              <Input
                                type="number"
                                min={0}
                                placeholder="Physical count"
                                {...field}
                                value={field.value ?? 0}
                                onChange={(event) => field.onChange(Number.parseInt(event.target.value, 10) || 0)}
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
                              <Input placeholder="Optional notes" {...field} value={field.value || ""} />
                            </FormControl>
                            <FormMessage />
                          </FormItem>
                        )}
                      />

                      {fields.length > 1 && (
                        <Button
                          type="button"
                          variant="ghost"
                          size="icon"
                          className="text-destructive hover:text-destructive"
                          onClick={() => remove(index)}
                          aria-label="Remove count item"
                        >
                          <Trash2 className="h-4 w-4" />
                        </Button>
                      )}
                    </div>
                  </div>
                )
              })}
            </div>

            <div className="flex flex-col-reverse gap-2 border-t pt-4 sm:flex-row sm:justify-between">
              <Button
                type="button"
                variant="outline"
                onClick={() => router.push(`/inventory/counts/${count.id}` as Route)}
                disabled={isSubmitting}
              >
                <X className="mr-2 h-4 w-4" />
                Cancel
              </Button>
              <Button type="submit" disabled={isSubmitting} loading={isSubmitting}>
                <Save className="mr-2 h-4 w-4" />
                {isSubmitting ? "Recording..." : "Record Count"}
              </Button>
            </div>
          </form>
        </Form>
      </EnterpriseSection>
    </EnterprisePage>
  )
}
