"use client"

import { useRouter } from "next/navigation"
import { zodResolver } from "@hookform/resolvers/zod"
import { useForm } from "react-hook-form"
import { Save, X } from "lucide-react"
import { useCreateOrganization, useUpdateOrganization } from "@/features/organization/hooks"
import { ORGANIZATION_ROUTES } from "@/features/organization/constants"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from "@/components/ui/card"
import { Form, FormControl, FormDescription, FormField, FormItem, FormLabel, FormMessage } from "@/components/ui/form"
import { Input } from "@/components/ui/input"
import { Textarea } from "@/components/ui/textarea"
import { cn } from "@/lib/utils"
import type { Organization } from "@/features/organization/types"
import { z } from "zod"

// Single unified schema - keeps it simple
const organizationFormSchema = z.object({
  name: z.string().min(2, "Name must be at least 2 characters").max(255).optional(),
  slug: z.string().min(2, "Slug must be at least 2 characters").max(100).optional(),
  description: z.string().max(1000).optional(),
  // logo_url: removed - not needed for create, handled in edit separately
  // status: removed - domain state, use actions
  // settings: removed - separate settings experience
})

type FormValues = z.infer<typeof organizationFormSchema>

interface OrganizationFormProps {
  initialData?: Organization
  mode: "create" | "edit"
  className?: string
}

export function OrganizationForm({ initialData, mode, className }: OrganizationFormProps) {
  const router = useRouter()
  const isEdit = mode === "edit"

  const createOrg = useCreateOrganization()
  const updateOrg = useUpdateOrganization()

  const form = useForm<FormValues>({
    resolver: zodResolver(organizationFormSchema),
    defaultValues: isEdit
      ? {
          name: initialData?.name || "",
          description: initialData?.description || "",
        }
      : {
          name: "",
          slug: "",
          description: "",
        },
  })

  const isLoading = createOrg.isPending || updateOrg.isPending

  const onSubmit = async (values: FormValues) => {
    try {
      if (isEdit && initialData) {
        const updateData: Record<string, unknown> = {}
        if (values.name) updateData.name = values.name
        if (values.description !== undefined) updateData.description = values.description

        await updateOrg.mutateAsync({
          id: initialData.id,
          data: updateData,
        })
        router.push(ORGANIZATION_ROUTES.DETAIL(initialData.id))
      } else {
        if (!values.name) {
          form.setError("name", { message: "Organization name is required" })
          return
        }
        const result = await createOrg.mutateAsync({
          name: values.name,
          slug: values.slug,
          description: values.description,
        })
        router.push(ORGANIZATION_ROUTES.DETAIL(result.id))
      }
    } catch {
      // Error handled by mutation
    }
  }

  const handleCancel = () => {
    if (isEdit && initialData) {
      router.push(ORGANIZATION_ROUTES.DETAIL(initialData.id))
    } else {
      router.push(ORGANIZATION_ROUTES.LIST)
    }
  }

  return (
    <Card className={cn("max-w-2xl", className)}>
      <CardHeader>
        <CardTitle>{isEdit ? "Edit Organization" : "Create Organization"}</CardTitle>
        <CardDescription>
          {isEdit ? "Update your organization details" : "Create your first organization to get started"}
        </CardDescription>
      </CardHeader>

      <Form {...form}>
        <form onSubmit={form.handleSubmit(onSubmit)}>
          <CardContent className="space-y-4">
            <FormField
              control={form.control}
              name="name"
              render={({ field }) => (
                <FormItem>
                  <FormLabel>Organization Name {!isEdit && "*"}</FormLabel>
                  <FormControl>
                    <Input placeholder="e.g., Acme Inc." {...field} value={field.value || ""} />
                  </FormControl>
                  <FormMessage />
                </FormItem>
              )}
            />

            {!isEdit && (
              <FormField
                control={form.control}
                name="slug"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Slug</FormLabel>
                    <FormControl>
                      <Input
                        placeholder="e.g., acme-inc (auto-generated if empty)"
                        {...field}
                        value={field.value || ""}
                        onChange={(e) => field.onChange(e.target.value.toLowerCase().replace(/\s+/g, "-"))}
                      />
                    </FormControl>
                    <FormDescription>URL-friendly identifier</FormDescription>
                    <FormMessage />
                  </FormItem>
                )}
              />
            )}

            <FormField
              control={form.control}
              name="description"
              render={({ field }) => (
                <FormItem>
                  <FormLabel>Description</FormLabel>
                  <FormControl>
                    <Textarea
                      placeholder="Brief description of your organization"
                      className="min-h-[100px]"
                      {...field}
                      value={field.value || ""}
                    />
                  </FormControl>
                  <FormMessage />
                </FormItem>
              )}
            />
          </CardContent>

          <CardFooter className="flex justify-between border-t px-6 py-4">
            <Button type="button" variant="outline" onClick={handleCancel} disabled={isLoading}>
              <X className="mr-2 h-4 w-4" />
              Cancel
            </Button>
            <Button type="submit" disabled={isLoading}>
              <Save className="mr-2 h-4 w-4" />
              {isLoading ? (isEdit ? "Updating..." : "Creating...") : isEdit ? "Update" : "Create"}
            </Button>
          </CardFooter>
        </form>
      </Form>
    </Card>
  )
}