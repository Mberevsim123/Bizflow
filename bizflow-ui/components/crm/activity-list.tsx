"use client"

import { useState } from "react"
import { Calendar, Clock, CheckCircle, MoreHorizontal } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Badge } from "@/components/ui/badge"
import { Skeleton } from "@/components/ui/skeleton"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import { useActivities, useCompleteActivity } from "@/features/crm/hooks"
import { ACTIVITY_STATUS_COLORS, ACTIVITY_TYPES } from "@/features/crm/constants"
import { useOrganizationStore } from "@/stores"
import { cn, formatDate } from "@/lib/utils"

interface ActivityListProps {
  customerId?: string
  className?: string
}

export function ActivityList({ customerId, className }: ActivityListProps) {
  const { currentOrganization } = useOrganizationStore()
  const [page] = useState(1)
  const pageSize = 20

  const { data, isLoading, isError } = useActivities(currentOrganization?.id || "", {
    limit: pageSize,
    offset: (page - 1) * pageSize,
    customer_id: customerId,
  })

  const completeMutation = useCompleteActivity()

  const activities = data?.items || []

  if (isLoading) {
    return (
      <div className={cn("space-y-4", className)}>
        {Array.from({ length: 3 }).map((_, i) => (
          <Skeleton key={i} className="h-16 w-full" />
        ))}
      </div>
    )
  }

  if (isError) {
    return (
      <div className="rounded-md bg-destructive/10 p-4 text-sm text-destructive">
        Failed to load activities.
      </div>
    )
  }

  if (activities.length === 0) {
    return (
      <div className="rounded-lg border border-dashed p-8 text-center text-muted-foreground">
        No activities yet.
      </div>
    )
  }

  const handleComplete = (id: string) => {
    completeMutation.mutate({ id, data: {} })
  }

  return (
    <div className={cn("space-y-2", className)}>
      {activities.map((activity) => {
        const statusColor = ACTIVITY_STATUS_COLORS[activity.status] || "bg-gray-100 text-gray-700"
        const typeLabel = ACTIVITY_TYPES.find((t) => t.value === activity.activity_type)?.label || activity.activity_type

        return (
          <div
            key={activity.id}
            className="flex items-center justify-between rounded-lg border p-4"
          >
            <div className="flex items-start gap-3">
              <div className="mt-1">
                <Calendar className="h-4 w-4 text-muted-foreground" />
              </div>
              <div>
                <div className="flex items-center gap-2">
                  <p className="font-medium">{activity.subject}</p>
                  <Badge variant="outline" className="text-xs">
                    {typeLabel}
                  </Badge>
                  <Badge className={cn("text-xs", statusColor)}>
                    {activity.status}
                  </Badge>
                </div>
                {activity.description && (
                  <p className="text-sm text-muted-foreground">{activity.description}</p>
                )}
                <div className="flex items-center gap-3 text-xs text-muted-foreground">
                  {activity.due_date && (
                    <span className="flex items-center gap-1">
                      <Clock className="h-3 w-3" />
                      Due: {formatDate(activity.due_date)}
                    </span>
                  )}
                  <span>Priority: {activity.priority}</span>
                </div>
              </div>
            </div>
            <div className="flex items-center gap-2">
              {activity.status !== "COMPLETED" && activity.status !== "CANCELLED" && (
                <Button
                  variant="ghost"
                  size="sm"
                  className="text-green-600 hover:text-green-700 hover:bg-green-50"
                  onClick={() => handleComplete(activity.id)}
                >
                  <CheckCircle className="mr-1 h-4 w-4" />
                  Complete
                </Button>
              )}
              <DropdownMenu>
                <DropdownMenuTrigger asChild>
                  <Button variant="ghost" size="icon" className="h-8 w-8">
                    <MoreHorizontal className="h-4 w-4" />
                  </Button>
                </DropdownMenuTrigger>
                <DropdownMenuContent align="end">
                  <DropdownMenuItem>Edit</DropdownMenuItem>
                  <DropdownMenuItem className="text-destructive">Delete</DropdownMenuItem>
                </DropdownMenuContent>
              </DropdownMenu>
            </div>
          </div>
        )
      })}
    </div>
  )
}