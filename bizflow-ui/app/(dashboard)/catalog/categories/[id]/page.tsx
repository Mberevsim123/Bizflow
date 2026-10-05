"use client"

import { useState } from "react"
import Link from "next/link"
import { useParams, useRouter } from "next/navigation"
import { ArrowLeft, Edit, Folder, FolderOpen, Hash, ImageIcon, Trash2 } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Skeleton } from "@/components/ui/skeleton"
import {
  EnterpriseErrorState,
  EnterpriseMetric,
  EnterprisePage,
  EnterprisePageHeader,
  EnterpriseSection,
  EnterpriseStatusBadge,
} from "@/components/shared/enterprise-ui"
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from "@/components/ui/alert-dialog"
import { CATALOG_ROUTES } from "@/features/catalog/constants"
import { useCategory, useDeleteCategory } from "@/features/catalog/hooks"
import { formatDate } from "@/lib/utils"

export default function CategoryDetailPage() {
  const params = useParams()
  const router = useRouter()
  const id = params.id as string
  const [showDeleteDialog, setShowDeleteDialog] = useState(false)

  const { data: category, isLoading, isError, refetch } = useCategory(id)
  const deleteMutation = useDeleteCategory()

  const handleDelete = () => {
    deleteMutation.mutate(id, {
      onSuccess: () => router.push(CATALOG_ROUTES.CATEGORIES),
    })
  }

  if (isLoading) {
    return (
      <EnterprisePage>
        <Skeleton className="h-10 w-64" />
        <Skeleton className="h-48 w-full" />
      </EnterprisePage>
    )
  }

  if (isError || !category) {
    return <EnterpriseErrorState title="Failed to load category" onRetry={() => refetch()} />
  }

  const stats = [
    { label: "Slug", value: category.slug, icon: Hash },
    { label: "Parent", value: category.parent_id ? category.parent_id.slice(0, 8) : "Root", icon: FolderOpen },
    { label: "Display Order", value: category.display_order, icon: Folder },
  ]

  return (
    <EnterprisePage>
      <EnterprisePageHeader
        eyebrow="Catalog Category"
        title={category.name}
        description={`Created ${formatDate(category.created_at)} · ${category.slug}`}
        icon={Folder}
        actions={
          <>
            <Button variant="outline" asChild>
              <Link href={CATALOG_ROUTES.CATEGORY_EDIT(category.id)}>
                <Edit className="mr-2 h-4 w-4" />
                Edit Category
              </Link>
            </Button>
            <Button variant="destructive" onClick={() => setShowDeleteDialog(true)}>
              <Trash2 className="mr-2 h-4 w-4" />
              Delete
            </Button>
          </>
        }
      />

      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex flex-wrap items-center gap-2">
          <EnterpriseStatusBadge status={category.is_active ? "active" : "inactive"} label={category.is_active ? "Active" : "Inactive"} />
          <EnterpriseStatusBadge status={category.parent_id ? "confirmed" : "pending"} label={category.parent_id ? "Child Category" : "Root Category"} />
        </div>
        <Button
          variant="ghost"
          className="w-fit px-0"
          onClick={() => router.push(CATALOG_ROUTES.CATEGORIES)}
        >
          <ArrowLeft className="mr-2 h-4 w-4" />
          Back to Categories
        </Button>
      </div>

      <div className="grid gap-4 sm:grid-cols-3">
        {stats.map((stat) => (
          <EnterpriseMetric key={stat.label} label={stat.label} value={stat.value} icon={stat.icon} />
        ))}
      </div>

      <EnterpriseSection title="Category Information" icon={FolderOpen} className="border bg-background p-4">
        <dl className="grid gap-4 md:grid-cols-2">
          <div className="md:col-span-2">
            <dt className="text-xs font-medium uppercase tracking-normal text-muted-foreground">Description</dt>
            <dd className="mt-1 text-sm">{category.description || "No description provided."}</dd>
          </div>
          <div>
            <dt className="text-xs font-medium uppercase tracking-normal text-muted-foreground">Icon</dt>
            <dd className="mt-1 text-sm">{category.icon || "Not set"}</dd>
          </div>
          <div>
            <dt className="flex items-center gap-1 text-xs font-medium uppercase tracking-normal text-muted-foreground">
              <ImageIcon className="h-3.5 w-3.5" />
              Image URL
            </dt>
            <dd className="mt-1 break-all text-sm">{category.image_url || "Not set"}</dd>
          </div>
        </dl>
      </EnterpriseSection>

      <AlertDialog open={showDeleteDialog} onOpenChange={setShowDeleteDialog}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Delete Category</AlertDialogTitle>
            <AlertDialogDescription>
              Categories with products or subcategories cannot be deleted.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancel</AlertDialogCancel>
            <AlertDialogAction
              onClick={handleDelete}
              className="bg-destructive text-destructive-foreground hover:bg-destructive/90"
            >
              {deleteMutation.isPending ? "Deleting..." : "Delete"}
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </EnterprisePage>
  )
}
