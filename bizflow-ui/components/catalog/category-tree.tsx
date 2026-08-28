"use client"

import { useState } from "react"
import Link from "next/link"
import { useRouter } from "next/navigation"
import { ChevronRight, ChevronDown, Folder, FolderOpen, Plus, Edit, Trash2, MoreHorizontal } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Card, CardContent } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { Skeleton } from "@/components/ui/skeleton"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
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
import { useCategoryTree, useDeleteCategory } from "@/features/catalog/hooks"
import type { CategoryTree } from "@/features/catalog/types"
import { cn } from "@/lib/utils"
import { CATALOG_ROUTES } from "@/features/catalog/constants"

interface CategoryTreeProps {
  organizationId: string
  className?: string
}

export function CategoryTree({ organizationId, className }: CategoryTreeProps) {
  const router = useRouter()
  const [deleteId, setDeleteId] = useState<string | null>(null)
  const [expandedIds, setExpandedIds] = useState<Set<string>>(new Set())

  const { data: categories, isLoading, isError } = useCategoryTree(organizationId)
  const deleteMutation = useDeleteCategory()

  const toggleExpand = (id: string) => {
    setExpandedIds((prev) => {
      const newSet = new Set(prev)
      if (newSet.has(id)) {
        newSet.delete(id)
      } else {
        newSet.add(id)
      }
      return newSet
    })
  }

  const handleDelete = () => {
    if (deleteId) {
      deleteMutation.mutate(deleteId, {
        onSuccess: () => setDeleteId(null),
      })
    }
  }

  if (isLoading) {
    return (
      <div className={cn("space-y-2", className)}>
        {Array.from({ length: 5 }).map((_, i) => (
          <Skeleton key={i} className="h-12 w-full" />
        ))}
      </div>
    )
  }

  if (isError) {
    return (
      <div className="rounded-md bg-destructive/10 p-4 text-sm text-destructive">
        Failed to load categories. Please try again.
      </div>
    )
  }

  if (!categories || categories.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center rounded-lg border border-dashed p-8 text-center">
        <Folder className="h-8 w-8 text-muted-foreground/50" />
        <h4 className="mt-2 text-sm font-medium">No categories</h4>
        <p className="text-xs text-muted-foreground">Create your first category</p>
        <Button className="mt-4" asChild>
          <Link href={CATALOG_ROUTES.CATEGORY_CREATE}>Create Category</Link>
        </Button>
      </div>
    )
  }

  const renderCategory = (category: CategoryTree, depth: number = 0) => {
    const isExpanded = expandedIds.has(category.id)
    const hasChildren = category.children && category.children.length > 0

    return (
      <div key={category.id} className="relative">
        <div
          className={cn(
            "flex items-center gap-2 rounded-lg p-2 transition-colors hover:bg-muted/50",
            depth > 0 && "ml-6"
          )}
        >
          {hasChildren ? (
            <Button
              variant="ghost"
              size="icon"
              className="h-6 w-6 shrink-0"
              onClick={() => toggleExpand(category.id)}
            >
              {isExpanded ? (
                <ChevronDown className="h-4 w-4" />
              ) : (
                <ChevronRight className="h-4 w-4" />
              )}
            </Button>
          ) : (
            <div className="w-6 shrink-0" />
          )}

          <div
            className="flex flex-1 cursor-pointer items-center gap-2"
            onClick={() => router.push(CATALOG_ROUTES.CATEGORY_DETAIL(category.id))}
          >
            {isExpanded ? (
              <FolderOpen className="h-4 w-4 text-primary" />
            ) : (
              <Folder className="h-4 w-4 text-muted-foreground" />
            )}
            <span className="text-sm font-medium">{category.name}</span>
            {!category.is_active && (
              <Badge variant="secondary" className="text-xs">
                Inactive
              </Badge>
            )}
            {category.product_count !== undefined && category.product_count > 0 && (
              <Badge variant="outline" className="text-xs">
                {category.product_count} products
              </Badge>
            )}
          </div>

          <DropdownMenu>
            <DropdownMenuTrigger asChild>
              <Button variant="ghost" size="icon" className="h-8 w-8">
                <MoreHorizontal className="h-4 w-4" />
              </Button>
            </DropdownMenuTrigger>
            <DropdownMenuContent align="end">
              <DropdownMenuItem asChild>
                <Link href={CATALOG_ROUTES.CATEGORY_DETAIL(category.id)}>
                  <Folder className="mr-2 h-4 w-4" />
                  View
                </Link>
              </DropdownMenuItem>
              <DropdownMenuItem asChild>
                <Link href={`${CATALOG_ROUTES.CATEGORY_DETAIL(category.id)}/edit`}>
                  <Edit className="mr-2 h-4 w-4" />
                  Edit
                </Link>
              </DropdownMenuItem>
              <DropdownMenuItem asChild>
                <Link href={`${CATALOG_ROUTES.CATEGORY_CREATE}?parent=${category.id}`}>
                  <Plus className="mr-2 h-4 w-4" />
                  Add Subcategory
                </Link>
              </DropdownMenuItem>
              <DropdownMenuItem
                className="text-destructive"
                onClick={() => setDeleteId(category.id)}
              >
                <Trash2 className="mr-2 h-4 w-4" />
                Delete
              </DropdownMenuItem>
            </DropdownMenuContent>
          </DropdownMenu>
        </div>

        {hasChildren && isExpanded && (
          <div className="ml-4 border-l-2 border-muted pl-2">
            {category.children.map((child) => renderCategory(child, depth + 1))}
          </div>
        )}
      </div>
    )
  }

  return (
    <div className={cn("space-y-2", className)}>
      {categories.map((category) => renderCategory(category))}

      <AlertDialog open={!!deleteId} onOpenChange={() => setDeleteId(null)}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Delete Category</AlertDialogTitle>
            <AlertDialogDescription>
              This action cannot be undone. This will permanently delete the category
              and all its subcategories.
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
    </div>
  )
}