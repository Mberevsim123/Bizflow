"use client"

import { useState, useMemo } from "react"
import { Search } from "lucide-react"
import { usePermissions } from "@/features/access/hooks"
import { groupPermissionsByModule } from "@/lib/permission-helpers"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Input } from "@/components/ui/input"
import { Badge } from "@/components/ui/badge"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import { Skeleton } from "@/components/ui/skeleton"
import { cn } from "@/lib/utils"

interface PermissionListProps {
  className?: string
  module?: string
}

export function PermissionList({ className, module }: PermissionListProps) {
  const [searchQuery, setSearchQuery] = useState("")
  const { data, isLoading, error } = usePermissions({ module })

  const filteredPermissions = useMemo(() => {
    const permissions = data?.items || []
    let result = permissions
    if (searchQuery.trim()) {
      const query = searchQuery.toLowerCase().trim()
      result = result.filter(
        (p) =>
          p.code.toLowerCase().includes(query) ||
          p.description?.toLowerCase().includes(query) ||
          p.module.toLowerCase().includes(query)
      )
    }
    return result
  }, [data?.items, searchQuery])

  const groupedPermissions = useMemo(() => groupPermissionsByModule(filteredPermissions), [filteredPermissions])

  if (error) {
    return (
      <Card className={cn("p-8 text-center", className)}>
        <p className="text-destructive">Failed to load permissions</p>
      </Card>
    )
  }

  return (
    <div className={cn("space-y-4", className)}>
      <div className="relative max-w-sm">
        <Search className="absolute left-2.5 top-2.5 h-4 w-4 text-muted-foreground" />
        <Input
          placeholder="Search permissions..."
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
          className="pl-8"
        />
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Permissions</CardTitle>
        </CardHeader>
        <CardContent>
          {isLoading ? (
            <div className="space-y-2">
              {Array.from({ length: 5 }).map((_, i) => (
                <Skeleton key={i} className="h-12 w-full" />
              ))}
            </div>
          ) : filteredPermissions.length === 0 ? (
            <div className="py-8 text-center text-muted-foreground">
              {searchQuery ? "No permissions match your search" : "No permissions available"}
            </div>
          ) : (
            <div className="rounded-md border">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Code</TableHead>
                    <TableHead>Module</TableHead>
                    <TableHead>Description</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {Object.entries(groupedPermissions).map(([moduleName, perms]) => (
                    <TableRow key={moduleName}>
                      <TableCell colSpan={3}>
                        <div className="py-2">
                          <Badge variant="outline" className="mb-2">
                            {moduleName}
                          </Badge>
                          <div className="space-y-1">
                            {perms.map((p) => (
                              <div key={p.id} className="flex items-center gap-4 py-1 text-sm">
                                <code className="font-mono text-xs bg-muted px-2 py-0.5 rounded">
                                  {p.code}
                                </code>
                                {p.description && (
                                  <span className="text-muted-foreground">{p.description}</span>
                                )}
                              </div>
                            ))}
                          </div>
                        </div>
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  )
}
