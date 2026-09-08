"use client"

import { useState } from "react"
import { FileText, Pin, Trash2, Edit, MoreHorizontal } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Badge } from "@/components/ui/badge"
import { Skeleton } from "@/components/ui/skeleton"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import { cn, formatDate } from "@/lib/utils"
import { useOrganizationStore } from "@/stores"
import { useDeleteNote, useNotes } from "@/features/crm/hooks"
import type { Note } from "@/features/crm/schemas"

interface NoteListProps {
  customerId?: string
  className?: string
}

export function NoteList({ customerId, className }: NoteListProps) {
  const { currentOrganization } = useOrganizationStore()
  const [page] = useState(1)
  const pageSize = 20

  const { data, isLoading, isError } = useNotes(currentOrganization?.id || "", {
    customer_id: customerId,
    limit: pageSize,
    offset: (page - 1) * pageSize,
  })
  const deleteMutation = useDeleteNote()

  const notes = data?.items || []

  if (isLoading) {
    return (
      <div className={cn("space-y-4", className)}>
        {Array.from({ length: 3 }).map((_, i) => (
          <Skeleton key={i} className="h-20 w-full" />
        ))}
      </div>
    )
  }

  if (isError) {
    return (
      <div className="rounded-md bg-destructive/10 p-4 text-sm text-destructive">
        Failed to load notes.
      </div>
    )
  }

  if (notes.length === 0) {
    return (
      <div className="rounded-lg border border-dashed p-8 text-center text-muted-foreground">
        No notes yet.
      </div>
    )
  }

  return (
    <div className={cn("space-y-4", className)}>
      {notes.map((note: Note) => (
        <div
          key={note.id}
          className="rounded-lg border p-4"
        >
          <div className="flex items-start justify-between">
            <div className="flex items-start gap-3">
              <FileText className="mt-0.5 h-4 w-4 text-muted-foreground" />
              <div>
                {note.title && (
                  <p className="font-medium">{note.title}</p>
                )}
                <p className="text-sm whitespace-pre-wrap">{note.content}</p>
                <div className="mt-1 flex items-center gap-3 text-xs text-muted-foreground">
                  <span>{formatDate(note.created_at)}</span>
                  {note.pinned && (
                    <Badge variant="outline" className="text-xs">
                      <Pin className="mr-1 h-3 w-3" />
                      Pinned
                    </Badge>
                  )}
                  {note.is_private && (
                    <Badge variant="secondary" className="text-xs">
                      Private
                    </Badge>
                  )}
                </div>
              </div>
            </div>
            <DropdownMenu>
              <DropdownMenuTrigger asChild>
                <Button variant="ghost" size="icon" className="h-8 w-8">
                  <MoreHorizontal className="h-4 w-4" />
                </Button>
              </DropdownMenuTrigger>
              <DropdownMenuContent align="end">
                <DropdownMenuItem>
                  <Edit className="mr-2 h-4 w-4" />
                  Edit
                </DropdownMenuItem>
                <DropdownMenuItem
                  className="text-destructive"
                  onClick={() => deleteMutation.mutate(note.id)}
                  disabled={deleteMutation.isPending}
                >
                  <Trash2 className="mr-2 h-4 w-4" />
                  Delete
                </DropdownMenuItem>
              </DropdownMenuContent>
            </DropdownMenu>
          </div>
        </div>
      ))}
    </div>
  )
}