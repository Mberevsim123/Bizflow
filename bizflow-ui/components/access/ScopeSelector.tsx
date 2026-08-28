/**
 * ScopeSelector Component
 * Scope type and ID selector for role assignments and permission checks
 */

"use client"

import { useState, useEffect } from "react"
import { Building2, Warehouse, GitBranch, Search } from "lucide-react"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Badge } from "@/components/ui/badge"
import { cn } from "@/lib/utils"
import { ScopeType } from "@/features/access/types"
import { SCOPE_TYPE_OPTIONS, getScopeTypeLabel } from "@/features/access/constants"

interface ScopeSelectorProps {
  value: {
    scopeType: ScopeType
    scopeId: string | null
  }
  onChange: (value: { scopeType: ScopeType; scopeId: string | null }) => void
  disabled?: boolean
  className?: string
  showLabel?: boolean
  organizationId?: string
}

export function ScopeSelector({
  value,
  onChange,
  disabled = false,
  className,
  showLabel = true,
  organizationId,
}: ScopeSelectorProps) {
  const [scopeType, setScopeType] = useState<ScopeType>(value.scopeType || ScopeType.ORGANIZATION)
  const [scopeId, setScopeId] = useState<string | null>(value.scopeId || null)

  useEffect(() => {
    setScopeType(value.scopeType || ScopeType.ORGANIZATION)
    setScopeId(value.scopeId || null)
  }, [value])

  const handleScopeTypeChange = (type: ScopeType) => {
    setScopeType(type)
    const newScopeId = type === ScopeType.ORGANIZATION ? null : scopeId
    setScopeId(newScopeId)
    onChange({ scopeType: type, scopeId: newScopeId })
  }

  const handleScopeIdChange = (id: string) => {
    const newId = id.trim() || null
    setScopeId(newId)
    onChange({ scopeType, scopeId: newId })
  }

  const isOrganizationScope = scopeType === ScopeType.ORGANIZATION

  const getScopeIcon = (type: ScopeType) => {
    switch (type) {
      case ScopeType.ORGANIZATION:
        return <Building2 className="h-4 w-4" />
      case ScopeType.BRANCH:
        return <GitBranch className="h-4 w-4" />
      case ScopeType.WAREHOUSE:
        return <Warehouse className="h-4 w-4" />
      default:
        return <Search className="h-4 w-4" />
    }
  }

  return (
    <div className={cn("space-y-3", className)}>
      {showLabel && (
        <Label className="text-sm font-medium">Scope</Label>
      )}

      <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
        <div className="flex-1 min-w-[180px]">
          <Select
            value={scopeType}
            onValueChange={(val) => handleScopeTypeChange(val as ScopeType)}
            disabled={disabled}
          >
            <SelectTrigger className="w-full">
              <SelectValue placeholder="Select scope type">
                <div className="flex items-center gap-2">
                  {getScopeIcon(scopeType)}
                  <span>{getScopeTypeLabel(scopeType)}</span>
                </div>
              </SelectValue>
            </SelectTrigger>
            <SelectContent>
              {SCOPE_TYPE_OPTIONS.map((option) => (
                <SelectItem key={option.value} value={option.value}>
                  <div className="flex items-center gap-2">
                    {getScopeIcon(option.value)}
                    <span>{option.label}</span>
                  </div>
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>

        {!isOrganizationScope && (
          <div className="flex-1">
            <div className="relative">
              <Search className="absolute left-2.5 top-2.5 h-4 w-4 text-muted-foreground" />
              <Input
                placeholder={`Enter ${getScopeTypeLabel(scopeType)} UUID`}
                value={scopeId || ""}
                onChange={(e) => handleScopeIdChange(e.target.value)}
                disabled={disabled}
                className="pl-8"
              />
            </div>
            {organizationId && (
              <p className="mt-1 text-xs text-muted-foreground">
                Must belong to organization: {organizationId.slice(0, 8)}...
              </p>
            )}
          </div>
        )}

        {isOrganizationScope && (
          <div className="flex-1">
            <Badge variant="outline" className="flex items-center gap-2 py-2">
              <Building2 className="h-4 w-4" />
              <span>Full Organization Scope</span>
            </Badge>
            <p className="mt-1 text-xs text-muted-foreground">
              This assignment applies to the entire organization
            </p>
          </div>
        )}
      </div>
    </div>
  )
}