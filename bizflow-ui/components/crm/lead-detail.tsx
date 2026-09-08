"use client"

import { useState } from "react"
import { useRouter } from "next/navigation"
import Link from "next/link"
import {
  UserPlus,
  Mail,
  Phone,
  Building2,
  Edit,
  Trash2,
  ArrowLeft,
  Calendar,
  Star,
  User,
} from "lucide-react"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { Skeleton } from "@/components/ui/skeleton"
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
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog"
import { useLead, useDeleteLead, useConvertLead } from "@/features/crm/hooks"
import { LEAD_STATUS_COLORS, LEAD_SOURCES, CRM_ROUTES } from "@/features/crm/constants"
import { cn, formatDate } from "@/lib/utils"
import type { Customer } from "@/features/crm/schemas"
import { CustomerForm } from "./customer-form"

interface LeadDetailProps {
  id: string
}

export function LeadDetail({ id }: LeadDetailProps) {
  const router = useRouter()
  const [showDeleteDialog, setShowDeleteDialog] = useState(false)
  const [showConvertDialog, setShowConvertDialog] = useState(false)

  const { data: lead, isLoading, isError } = useLead(id)
  const deleteMutation = useDeleteLead()
  const convertMutation = useConvertLead()

  const handleDelete = () => {
    deleteMutation.mutate(id, {
      onSuccess: () => {
        router.push(CRM_ROUTES.LEADS)
      },
    })
  }

  const handleConvert = (customerData: Record<string, unknown>) => {
    convertMutation.mutate(
      { id, data: { customer_data: customerData as never } },
      {
        onSuccess: () => {
          setShowConvertDialog(false)
          router.push(CRM_ROUTES.CUSTOMERS)
        },
      }
    )
  }

  if (isLoading) {
    return (
      <div className="space-y-6">
        <div className="flex items-center gap-4">
          <Skeleton className="h-10 w-10 rounded-lg" />
          <Skeleton className="h-8 w-48" />
        </div>
        <div className="grid gap-6 md:grid-cols-3">
          {Array.from({ length: 3 }).map((_, i) => (
            <Skeleton key={i} className="h-24 w-full" />
          ))}
        </div>
      </div>
    )
  }

  if (isError || !lead) {
    return (
      <div className="rounded-md bg-destructive/10 p-4 text-sm text-destructive">
        Failed to load lead details. Please try again.
      </div>
    )
  }

  const statusColor = LEAD_STATUS_COLORS[lead.status] || "bg-gray-100 text-gray-700"
  const sourceLabel = LEAD_SOURCES.find((s) => s.value === lead.source)?.label || lead.source
  const isConvertible = lead.status !== "CONVERTED" && lead.status !== "UNQUALIFIED"

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
        <div className="flex items-start gap-4">
          <Button
            variant="ghost"
            size="icon"
            onClick={() => router.push(CRM_ROUTES.LEADS)}
          >
            <ArrowLeft className="h-5 w-5" />
          </Button>
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-3xl font-bold tracking-tight">{lead.company_name}</h1>
              <Badge className={cn("text-xs", statusColor)}>
                {lead.status}
              </Badge>
            </div>
            <p className="text-muted-foreground">Contact: {lead.contact_name}</p>
            <div className="flex flex-wrap items-center gap-4 text-sm text-muted-foreground">
              <span className="flex items-center gap-1">
                <Star className={cn(
                  "h-4 w-4",
                  lead.score >= 75 ? "fill-yellow-400 text-yellow-400" :
                  lead.score >= 50 ? "text-yellow-400" : "text-muted-foreground"
                )} />
                Score: {lead.score}
              </span>
              <span className="flex items-center gap-1">
                <User className="h-3 w-3" />
                Source: {sourceLabel}
              </span>
              {lead.email && (
                <span className="flex items-center gap-1">
                  <Mail className="h-3 w-3" />
                  {lead.email}
                </span>
              )}
              {lead.phone && (
                <span className="flex items-center gap-1">
                  <Phone className="h-3 w-3" />
                  {lead.phone}
                </span>
              )}
            </div>
          </div>
        </div>
        <div className="flex gap-2">
          {isConvertible && (
            <Button
              className="bg-green-600 hover:bg-green-700"
              onClick={() => setShowConvertDialog(true)}
            >
              <UserPlus className="mr-2 h-4 w-4" />
              Convert
            </Button>
          )}
          <Button variant="outline" asChild>
            <Link href={CRM_ROUTES.LEAD_EDIT(lead.id)}>
              <Edit className="mr-2 h-4 w-4" />
              Edit
            </Link>
          </Button>
          <Button
            variant="destructive"
            onClick={() => setShowDeleteDialog(true)}
          >
            <Trash2 className="mr-2 h-4 w-4" />
            Delete
          </Button>
        </div>
      </div>

      {/* Stats */}
      <div className="grid gap-4 sm:grid-cols-3">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">
              Lead Score
            </CardTitle>
            <Star className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="flex items-center gap-2">
              <span className="text-2xl font-bold">{lead.score}</span>
              <span className="text-sm text-muted-foreground">/ 100</span>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">
              Created
            </CardTitle>
            <Calendar className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">
              {formatDate(lead.created_at)}
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">
              Industry
            </CardTitle>
            <Building2 className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">
              {lead.industry || "N/A"}
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Details */}
      <Card>
        <CardHeader>
          <CardTitle>Lead Information</CardTitle>
        </CardHeader>
        <CardContent className="space-y-3">
          {lead.notes && (
            <div>
              <p className="text-sm font-medium">Notes</p>
              <p className="text-sm text-muted-foreground whitespace-pre-wrap">{lead.notes}</p>
            </div>
          )}
          <div className="grid gap-2 sm:grid-cols-2">
            <div>
              <p className="text-sm font-medium">Company Size</p>
              <p className="text-sm text-muted-foreground">{lead.company_size || "N/A"}</p>
            </div>
            <div>
              <p className="text-sm font-medium">Assigned To</p>
              <p className="text-sm text-muted-foreground">{lead.assigned_to || "Unassigned"}</p>
            </div>
          </div>
          {lead.converted_at && (
            <div>
              <p className="text-sm font-medium">Converted</p>
              <p className="text-sm text-muted-foreground">{formatDate(lead.converted_at)}</p>
            </div>
          )}
        </CardContent>
      </Card>

      {/* Convert Dialog */}
      <Dialog open={showConvertDialog} onOpenChange={setShowConvertDialog}>
        <DialogContent className="max-w-2xl max-h-[90vh] overflow-y-auto">
          <DialogHeader>
            <DialogTitle>Convert Lead to Customer</DialogTitle>
          </DialogHeader>
          <CustomerForm
            initialData={{
              display_name: lead.company_name,
              company_name: lead.company_name,
              email: lead.email,
              phone: lead.phone,
              industry: lead.industry,
            } as Partial<Customer>}
            onSuccess={handleConvert}
          />
        </DialogContent>
      </Dialog>

      <AlertDialog open={showDeleteDialog} onOpenChange={setShowDeleteDialog}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Delete Lead</AlertDialogTitle>
            <AlertDialogDescription>
              This action cannot be undone. This will permanently delete the lead.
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