"use client"

import { useState } from "react"
import { Plus, Edit } from "lucide-react"
import { useBranches } from "@/features/organization/hooks"
import { PermissionGuard } from "@/components/access/permission-guard"
import { Button } from "@/components/ui/button"
import { Card } from "@/components/ui/card"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import { Badge } from "@/components/ui/badge"
import { Skeleton } from "@/components/ui/skeleton"
import { cn } from "@/lib/utils"
import { BranchForm } from "./branch-form"

interface BranchListProps {
  organizationId: string
  className?: string
}

export function BranchList({ organizationId, className }: BranchListProps) {
  const [showCreateForm, setShowCreateForm] = useState(false)
  const [editingBranchId, setEditingBranchId] = useState<string | null>(null)

  const { data, isLoading, error, refetch } = useBranches(organizationId)
  const branches = data?.items || []

  const handleSuccess = () => {
    setShowCreateForm(false)
    setEditingBranchId(null)
    refetch()
  }

  if (isLoading) {
    return (
      <div className="space-y-2">
        {Array.from({ length: 3 }).map((_, index) => (
          <Skeleton key={index} className="h-12 w-full" />
        ))}
      </div>
    )
  }

  if (error) {
    return (
      <Card className="p-8 text-center">
        <p className="text-destructive">Failed to load branches</p>
      </Card>
    )
  }

  if (showCreateForm) {
    return (
      <BranchForm
        organizationId={organizationId}
        mode="create"
        onSuccess={handleSuccess}
        onCancel={() => setShowCreateForm(false)}
      />
    )
  }

  const editingBranch = branches.find((b) => b.id === editingBranchId)
  if (editingBranchId && editingBranch) {
    return (
      <BranchForm
        organizationId={organizationId}
        initialData={editingBranch}
        mode="edit"
        onSuccess={handleSuccess}
        onCancel={() => setEditingBranchId(null)}
      />
    )
  }

  return (
    <div className={cn("space-y-4", className)}>
      <div className="flex items-center justify-between">
        <div>
          <h3 className="text-lg font-semibold">Branches</h3>
          <p className="text-sm text-muted-foreground">Manage your organization branches</p>
        </div>
        <PermissionGuard permission="org.branch.create">
          <Button onClick={() => setShowCreateForm(true)} className="gap-2" size="sm">
            <Plus className="h-4 w-4" />
            Add Branch
          </Button>
        </PermissionGuard>
      </div>

      {branches.length === 0 ? (
        <Card className="p-8 text-center">
          <p className="text-muted-foreground">No branches found</p>
          <PermissionGuard permission="org.branch.create">
            <Button onClick={() => setShowCreateForm(true)} className="mt-4 gap-2" variant="outline">
              <Plus className="h-4 w-4" />
              Create Branch
            </Button>
          </PermissionGuard>
        </Card>
      ) : (
        <div className="rounded-md border">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Name</TableHead>
                <TableHead>Code</TableHead>
                <TableHead>Location</TableHead>
                <TableHead>Status</TableHead>
                <TableHead className="text-right">Actions</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {branches.map((branch) => (
                <TableRow key={branch.id}>
                  <TableCell>
                    <div>
                      <p className="font-medium">{branch.name}</p>
                      {branch.is_headquarters && (
                        <Badge variant="outline" className="text-xs">
                          HQ
                        </Badge>
                      )}
                    </div>
                  </TableCell>
                  <TableCell>
                    <code className="rounded bg-muted px-2 py-1 text-xs">{branch.code}</code>
                  </TableCell>
                  <TableCell>
                    <div className="space-y-1 text-sm">
                      {branch.city && branch.state && (
                        <span>
                          {branch.city}, {branch.state}
                        </span>
                      )}
                      {branch.country && <span className="text-muted-foreground">{branch.country}</span>}
                    </div>
                  </TableCell>
                  <TableCell>
                    <Badge variant={branch.is_active ? "default" : "secondary"}>
                      {branch.is_active ? "Active" : "Inactive"}
                    </Badge>
                  </TableCell>
                  <TableCell className="text-right">
                    <PermissionGuard permission="org.branch.update">
                      <Button variant="ghost" size="icon" onClick={() => setEditingBranchId(branch.id)}>
                        <Edit className="h-4 w-4" />
                      </Button>
                    </PermissionGuard>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </div>
      )}
    </div>
  )
}