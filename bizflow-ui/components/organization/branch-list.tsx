"use client"

import { useMemo, useState } from "react"
import { Edit, GitBranch, MapPin, Plus, RotateCw, Search } from "lucide-react"
import { useBranches } from "@/features/organization/hooks"
import { PermissionGuard } from "@/components/access/permission-guard"
import { Button } from "@/components/ui/button"
import { Card } from "@/components/ui/card"
import { Input } from "@/components/ui/input"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import { Badge } from "@/components/ui/badge"
import { Skeleton } from "@/components/ui/skeleton"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { cn } from "@/lib/utils"
import { BranchForm } from "./branch-form"

interface BranchListProps {
  organizationId: string
  className?: string
}

export function BranchList({ organizationId, className }: BranchListProps) {
  const [showCreateForm, setShowCreateForm] = useState(false)
  const [editingBranchId, setEditingBranchId] = useState<string | null>(null)
  const [search, setSearch] = useState("")
  const [statusFilter, setStatusFilter] = useState<"all" | "active" | "inactive">("all")

  const { data, isLoading, error, refetch } = useBranches(organizationId, 1, 100, true)
  const branches = useMemo(() => data?.items || [], [data?.items])
  const total = data?.total ?? branches.length
  const filteredBranches = useMemo(() => {
    const query = search.trim().toLowerCase()
    return branches.filter((branch) => {
      const searchable = [
        branch.name,
        branch.code,
        branch.city ?? "",
        branch.state ?? "",
        branch.country ?? "",
      ].join(" ").toLowerCase()
      const matchesSearch = !query || searchable.includes(query)
      const matchesStatus =
        statusFilter === "all" ||
        (statusFilter === "active" ? branch.is_active : !branch.is_active)
      return matchesSearch && matchesStatus
    })
  }, [branches, search, statusFilter])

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
      <Card className={cn("p-8 text-center", className)}>
        <GitBranch className="mx-auto h-10 w-10 text-muted-foreground/50" />
        <p className="mt-3 font-medium text-destructive">Failed to load branches</p>
        <Button variant="outline" size="sm" onClick={() => refetch()} className="mt-4 gap-2">
          <RotateCw className="h-4 w-4" />
          Retry
        </Button>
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
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div className="space-y-1">
          <div className="flex items-center gap-2">
            <GitBranch className="h-4 w-4 text-muted-foreground" />
            <h3 className="text-base font-semibold">Branches</h3>
            <Badge variant="outline">{total}</Badge>
          </div>
          <p className="text-sm text-muted-foreground">Operating locations owned by this organization.</p>
        </div>
        <PermissionGuard permission="org.branch.create">
          <Button onClick={() => setShowCreateForm(true)} className="w-full gap-2 sm:w-auto" size="sm">
            <Plus className="h-4 w-4" />
            Add Branch
          </Button>
        </PermissionGuard>
      </div>

      <div className="flex flex-col gap-2 md:flex-row md:items-center">
        <div className="relative md:max-w-sm md:flex-1">
          <Search className="absolute left-2.5 top-2.5 h-4 w-4 text-muted-foreground" />
          <Input
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            placeholder="Search branches"
            className="pl-8"
          />
        </div>
        <Select value={statusFilter} onValueChange={(value) => setStatusFilter(value as typeof statusFilter)}>
          <SelectTrigger className="w-full md:w-44">
            <SelectValue placeholder="Status" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">All statuses</SelectItem>
            <SelectItem value="active">Active</SelectItem>
            <SelectItem value="inactive">Inactive</SelectItem>
          </SelectContent>
        </Select>
      </div>

      {filteredBranches.length === 0 ? (
        <Card className="p-8 text-center">
          <GitBranch className="mx-auto h-10 w-10 text-muted-foreground/50" />
          <p className="mt-3 font-medium">No branches found</p>
          <p className="mx-auto mt-1 max-w-sm text-sm text-muted-foreground">
            Create branches for offices, shops, service points, or regional operating units.
          </p>
          <PermissionGuard permission="org.branch.create">
            <Button onClick={() => setShowCreateForm(true)} className="mt-4 gap-2" variant="outline">
              <Plus className="h-4 w-4" />
              Create Branch
            </Button>
          </PermissionGuard>
        </Card>
      ) : (
        <div className="overflow-hidden rounded-md border bg-background">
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
              {filteredBranches.map((branch) => (
                <TableRow key={branch.id}>
                  <TableCell>
                    <div>
                      <p className="font-medium leading-none">{branch.name}</p>
                      {branch.is_headquarters && (
                        <Badge variant="outline" className="mt-2 text-xs">
                          HQ
                        </Badge>
                      )}
                    </div>
                  </TableCell>
                  <TableCell>
                    <code className="rounded bg-muted px-2 py-1 text-xs">{branch.code}</code>
                  </TableCell>
                  <TableCell>
                    <div className="flex items-start gap-2 text-sm">
                      <MapPin className="mt-0.5 h-3.5 w-3.5 shrink-0 text-muted-foreground" />
                      <div>
                        <p>{[branch.city, branch.state].filter(Boolean).join(", ") || "Not specified"}</p>
                        {branch.country && <p className="text-xs text-muted-foreground">{branch.country}</p>}
                      </div>
                    </div>
                  </TableCell>
                  <TableCell>
                    <Badge variant={branch.is_active ? "default" : "secondary"}>
                      {branch.is_active ? "Active" : "Inactive"}
                    </Badge>
                  </TableCell>
                  <TableCell className="text-right">
                    <PermissionGuard permission="org.branch.update">
                      <Button
                        variant="ghost"
                        size="icon"
                        onClick={() => setEditingBranchId(branch.id)}
                        aria-label={`Edit ${branch.name}`}
                      >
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
