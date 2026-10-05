"use client"

import { useEffect } from "react"
import { useForm } from "react-hook-form"
import { zodResolver } from "@hookform/resolvers/zod"
import { useRouter } from "next/navigation"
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
import { Checkbox } from "@/components/ui/checkbox"
import { EnterpriseSection } from "@/components/shared/enterprise-ui"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import {
  createCategorySchema,
  type CreateCategoryFormValues,
  type CreateCategorySubmitValues,
} from "@/features/catalog/schemas"
import { useCreateCategory, useUpdateCategory } from "@/features/catalog/hooks"
import { CATALOG_ROUTES } from "@/features/catalog/constants"
import type { Category } from "@/features/catalog/types"
import { cn } from "@/lib/utils"

interface CategoryFormProps {
  className?: string
  initialData?: Category
  categories?: Category[]
  isEditing?: boolean
  defaultParentId?: string | null
}

export function CategoryForm({
  className,
  initialData,
  categories = [],
  isEditing = false,
  defaultParentId = null,
}: CategoryFormProps) {
  const router = useRouter()
  const createMutation = useCreateCategory()
  const updateMutation = useUpdateCategory()
  const isPending = createMutation.isPending || updateMutation.isPending

  const form = useForm<CreateCategoryFormValues, unknown, CreateCategorySubmitValues>({
    resolver: zodResolver(createCategorySchema),
    defaultValues: {
      name: initialData?.name || "",
      slug: initialData?.slug || "",
      description: initialData?.description || "",
      parent_id: initialData?.parent_id || defaultParentId,
      display_order: initialData?.display_order || 0,
      icon: initialData?.icon || "",
      image_url: initialData?.image_url || "",
      is_active: initialData?.is_active !== undefined ? initialData.is_active : true,
      metadata: initialData?.metadata || {},
    },
  })

  useEffect(() => {
    if (initialData) {
      form.reset({
        name: initialData.name,
        slug: initialData.slug,
        description: initialData.description || "",
        parent_id: initialData.parent_id || null,
        display_order: initialData.display_order || 0,
        icon: initialData.icon || "",
        image_url: initialData.image_url || "",
        is_active: initialData.is_active !== undefined ? initialData.is_active : true,
        metadata: initialData.metadata || {},
      })
    }
  }, [initialData, form])

  const onSubmit = (data: CreateCategorySubmitValues) => {
    if (isEditing && initialData) {
      updateMutation.mutate(
        { id: initialData.id, data },
        {
          onSuccess: () => {
            router.push(CATALOG_ROUTES.CATEGORY_DETAIL(initialData.id))
          },
        }
      )
    } else {
      createMutation.mutate(data)
    }
  }

  // Filter out the current category from parent options to prevent self-reference
  const parentOptions = categories.filter(
    (cat) => !isEditing || cat.id !== initialData?.id
  )

  return (
    <Form {...form}>
      <form onSubmit={form.handleSubmit(onSubmit)} className={cn("space-y-6", className)}>
        <EnterpriseSection
          title="Category Identity"
          description="Define the category name, URL identifier, and description used across the catalog."
        >
          <FormField
          control={form.control}
          name="name"
          render={({ field }) => (
            <FormItem>
              <FormLabel>Category Name *</FormLabel>
              <FormControl>
                <Input placeholder="Enter category name" disabled={isPending} {...field} />
              </FormControl>
              <FormMessage />
            </FormItem>
          )}
          />

          <FormField
          control={form.control}
          name="slug"
          render={({ field }) => (
            <FormItem>
              <FormLabel>Slug</FormLabel>
              <FormControl>
                <Input
                  placeholder="category-slug"
                  disabled={isPending}
                  {...field}
                />
              </FormControl>
              <FormDescription className="text-xs">
                URL-friendly identifier. If not provided, one will be generated.
              </FormDescription>
              <FormMessage />
            </FormItem>
          )}
          />

          <FormField
          control={form.control}
          name="description"
          render={({ field }) => (
            <FormItem>
              <FormLabel>Description</FormLabel>
              <FormControl>
                <Textarea
                  placeholder="Describe the category"
                  className="min-h-[80px]"
                  disabled={isPending}
                  {...field}
                />
              </FormControl>
              <FormMessage />
            </FormItem>
          )}
          />
        </EnterpriseSection>

        <EnterpriseSection
          title="Structure & Presentation"
          description="Control hierarchy, display order, icon metadata, imagery, and visibility."
        >
          <div className="grid gap-4 sm:grid-cols-2">
          <FormField
            control={form.control}
            name="parent_id"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Parent Category</FormLabel>
                <Select
                  onValueChange={(value) => field.onChange(value === "none" ? null : value)}
                  value={field.value || "none"}
                  disabled={isPending}
                >
                  <FormControl>
                    <SelectTrigger>
                      <SelectValue placeholder="None (Root Category)" />
                    </SelectTrigger>
                  </FormControl>
                  <SelectContent>
                    <SelectItem value="none">None (Root Category)</SelectItem>
                    {parentOptions.map((category) => (
                      <SelectItem key={category.id} value={category.id}>
                        {category.name}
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
            name="display_order"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Display Order</FormLabel>
                <FormControl>
                  <Input
                    type="number"
                    placeholder="0"
                    disabled={isPending}
                    {...field}
                    onChange={(e) => field.onChange(parseInt(e.target.value, 10) || 0)}
                  />
                </FormControl>
                <FormDescription className="text-xs">
                  Categories with lower numbers appear first
                </FormDescription>
                <FormMessage />
              </FormItem>
            )}
          />
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
          <FormField
            control={form.control}
            name="icon"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Icon</FormLabel>
                <FormControl>
                  <Input placeholder="📁" disabled={isPending} {...field} />
                </FormControl>
                <FormMessage />
              </FormItem>
            )}
          />

          <FormField
            control={form.control}
            name="image_url"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Image URL</FormLabel>
                <FormControl>
                  <Input
                    placeholder="https://example.com/image.jpg"
                    disabled={isPending}
                    {...field}
                  />
                </FormControl>
                <FormMessage />
              </FormItem>
            )}
          />
          </div>

          <FormField
          control={form.control}
          name="is_active"
          render={({ field }) => (
            <FormItem className="flex flex-row items-start gap-3 space-y-0 rounded-md border p-4">
              <FormControl>
                <Checkbox
                  checked={field.value ?? false}
                  onCheckedChange={field.onChange}
                  disabled={isPending}
                />
              </FormControl>
              <div className="space-y-1 leading-none">
                <FormLabel className="text-sm font-normal">Active</FormLabel>
                <FormDescription className="text-xs">
                  Inactive categories are hidden from the storefront
                </FormDescription>
              </div>
            </FormItem>
          )}
          />
        </EnterpriseSection>

        <div className="flex flex-col-reverse gap-3 border-t pt-4 sm:flex-row sm:justify-end">
          <Button
            type="button"
            variant="outline"
            onClick={() => router.back()}
            disabled={isPending}
          >
            Cancel
          </Button>
          <Button type="submit" disabled={isPending} loading={isPending}>
            {isEditing ? "Update Category" : "Create Category"}
          </Button>
        </div>

        {(createMutation.isError || updateMutation.isError) && (
          <div className="rounded-md border border-destructive/20 bg-destructive/5 p-3 text-sm text-destructive">
            {createMutation.error?.message ||
              updateMutation.error?.message ||
              "Failed to save category. Please try again."}
          </div>
        )}
      </form>
    </Form>
  )
}
