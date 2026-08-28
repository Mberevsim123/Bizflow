"use client"

import { useParams, useRouter } from "next/navigation"
import type { Route } from "next"
import { useState } from "react"
import { zodResolver } from "@hookform/resolvers/zod"
import { useForm, useFieldArray } from "react-hook-form"
import { ArrowLeft, Save, X, Plus, Trash2 } from "lucide-react"
import { useCounts, useRecordCountItems } from "@/features/inventory/hooks"
import { useOrganizationStore } from "@/stores"
import { recordCountSchema } from "@/features/inventory/schemas"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from "@/components/ui/card"
import { Form, FormControl, FormField, FormItem, FormLabel, FormMessage } from "@/components/ui/form"
import { Input } from "@/components/ui/input"
import { Skeleton } from "@/components/ui/skeleton"
import { cn } from "@/lib/utils"

type FormValues = {
  items: Array<{
    product_id: string
    variant_id?: string | null
    counted_quantity: number
    notes?: string | null
  }>
}

export default function RecordCountPage() {
  const params = useParams()
  const router = useRouter()
  const { currentOrganization } = useOrganizationStore()
  const countId = params.id as string

  const { data, isLoading } = useCounts({
    organization_id: currentOrganization?.id || "",
    page: 1,
    page_size: 50,
  })

  const count = data?.items?.find((c) => c.id === countId)
  const recordCount = useRecordCountItems()

  const form = useForm<FormValues>({
    resolver: zodResolver(recordCountSchema),
    defaultValues: {
      items: count?.items?.map((item) => ({
        product_id: item.product_id,
        variant_id: item.variant_id,
        counted_quantity: item.system_quantity || 0,
        notes: item.notes || "",
      })) || [{ product_id: "", counted_quantity: 0 }],
    },
  })

  const { fields, remove } = useFieldArray({
    control: form.control,
    name: "items",
  })

  if (isLoading) {
    return (
      <div className="container mx-auto py-6 space-y-6">
        <Skeleton className="h-10 w-32" />
        <Skeleton className="h-64 w-full" />
      </div>
    )
  }

  if (!count) {
    return (
      <div className="container mx-auto py-6 text-center">
        <p className="text-destructive">Count not found</p>
        <Button variant="outline" onClick={() => router.push("/inventory/counts" as Route)} className="mt-4">
          Back to Counts
        </Button>
      </div>
    )
  }

  const onSubmit = (values: FormValues) => {
    recordCount.mutate({
      countId: count.id,
      items: values.items,
    }, {
      onSuccess: () => {
        router.push(`/inventory/counts/${count.id}` as Route)
      },
    })
  }

  const isLoadingSubmit = recordCount.isPending

  return (
    <div className="container mx-auto py-6 space-y-6">
      <div className="flex items-center gap-4">
        <Button variant="outline" size="icon" onClick={() => router.push(`/inventory/counts/${count.id}` as Route)}>
          <ArrowLeft className="h-4 w-4" />
        </Button>
        <div>
          <h1 className="text-2xl font-bold">Record Count Items</h1>
          <p className="text-muted-foreground">Enter physical count quantities for #{count.count_number}</p>
        </div>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Count Items</CardTitle>
          <CardDescription>Enter the physical counted quantities for each item</CardDescription>
        </CardHeader>
        <Form {...form}>
          <form onSubmit={form.handleSubmit(onSubmit)}>
            <CardContent className="space-y-4">
              {fields.map((field, index) => {
                const originalItem = count.items?.find((i) => i.product_id === form.getValues(`items.${index}.product_id`))

                return (
                  <div key={field.id} className="relative rounded-md border p-4">
                    <div className="grid gap-4 sm:grid-cols-3">
                      <div>
                        <p className="text-sm font-medium">{originalItem?.product_name || "Unknown Product"}</p>
                        {originalItem?.product_sku && (
                          <p className="text-xs text-muted-foreground">SKU: {originalItem.product_sku}</p>
                        )}
                        <p className="text-xs text-muted-foreground">System Qty: {originalItem?.system_quantity || 0}</p>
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
                                placeholder="Physical count"
                                {...field}
                                value={field.value ?? 0}
                                onChange={(e) => field.onChange(parseInt(e.target.value) || 0)}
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
                    </div>

                    {fields.length > 1 && (
                      <Button
                        type="button"
                        variant="ghost"
                        size="sm"
                        className="absolute right-2 top-2 text-destructive hover:text-destructive"
                        onClick={() => remove(index)}
                      >
                        <Trash2 className="h-4 w-4" />
                      </Button>
                    )}
                  </div>
                )
              })}
            </CardContent>

            <CardFooter className="flex justify-between border-t px-6 py-4">
              <Button
                type="button"
                variant="outline"
                onClick={() => router.push(`/inventory/counts/${count.id}` as Route)}
                disabled={isLoadingSubmit}
              >
                <X className="mr-2 h-4 w-4" />
                Cancel
              </Button>
              <Button type="submit" disabled={isLoadingSubmit}>
                <Save className="mr-2 h-4 w-4" />
                {isLoadingSubmit ? "Recording..." : "Record Count"}
              </Button>
            </CardFooter>
          </form>
        </Form>
      </Card>
    </div>
  )
}