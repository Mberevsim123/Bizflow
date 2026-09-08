"use client"

import { useState } from "react"
import { useRouter } from "next/navigation"
import Link from "next/link"
import {
  TrendingUp,
  Edit,
  Trash2,
  ArrowLeft,
  Calendar,
  DollarSign,
  User,
  CheckCircle,
  XCircle,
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
import { useOpportunity, useDeleteOpportunity, useWinOpportunity, useLoseOpportunity } from "@/features/crm/hooks"
import { OPPORTUNITY_STAGE_COLORS, OPPORTUNITY_STAGES, CRM_ROUTES } from "@/features/crm/constants"
import { cn, formatDate, formatCurrency } from "@/lib/utils"

interface OpportunityDetailProps {
  id: string
}

export function OpportunityDetail({ id }: OpportunityDetailProps) {
  const router = useRouter()
  const [showDeleteDialog, setShowDeleteDialog] = useState(false)
  const [showWinDialog, setShowWinDialog] = useState(false)
  const [showLoseDialog, setShowLoseDialog] = useState(false)

  const { data: opportunity, isLoading, isError } = useOpportunity(id)
  const deleteMutation = useDeleteOpportunity()
  const winMutation = useWinOpportunity()
  const loseMutation = useLoseOpportunity()

  const handleDelete = () => {
    deleteMutation.mutate(id, {
      onSuccess: () => {
        router.push(CRM_ROUTES.OPPORTUNITIES)
      },
    })
  }

  const handleWin = () => {
    winMutation.mutate(
      { id, data: {} },
      {
        onSuccess: () => {
          setShowWinDialog(false)
        },
      }
    )
  }

  const handleLose = (reason: string) => {
    loseMutation.mutate(
      { id, data: { loss_reason: reason } },
      {
        onSuccess: () => {
          setShowLoseDialog(false)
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

  if (isError || !opportunity) {
    return (
      <div className="rounded-md bg-destructive/10 p-4 text-sm text-destructive">
        Failed to load opportunity details. Please try again.
      </div>
    )
  }

  const stageColor = OPPORTUNITY_STAGE_COLORS[opportunity.stage] || "bg-gray-100 text-gray-700"
  const stageLabel = OPPORTUNITY_STAGES.find((s) => s.value === opportunity.stage)?.label || opportunity.stage
  const isClosed = opportunity.stage === "CLOSED_WON" || opportunity.stage === "CLOSED_LOST"
  const canModify = !isClosed

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
        <div className="flex items-start gap-4">
          <Button
            variant="ghost"
            size="icon"
            onClick={() => router.push(CRM_ROUTES.OPPORTUNITIES)}
          >
            <ArrowLeft className="h-5 w-5" />
          </Button>
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-3xl font-bold tracking-tight">{opportunity.name}</h1>
              <Badge className={cn("text-xs", stageColor)}>
                {stageLabel}
              </Badge>
            </div>
            <div className="flex flex-wrap items-center gap-4 text-sm text-muted-foreground">
              <span className="flex items-center gap-1">
                <DollarSign className="h-3 w-3" />
                Value: {formatCurrency(opportunity.value || 0)}
              </span>
              <span className="flex items-center gap-1">
                <TrendingUp className="h-3 w-3" />
                Probability: {opportunity.probability}%
              </span>
              {opportunity.customer_id && (
                <span className="flex items-center gap-1">
                  <User className="h-3 w-3" />
                  Customer: {opportunity.customer_id.slice(0, 8)}
                </span>
              )}
            </div>
          </div>
        </div>
        <div className="flex gap-2">
          {canModify && (
            <>
              <Button
                variant="outline"
                className="text-green-600 border-green-600 hover:bg-green-50"
                onClick={() => setShowWinDialog(true)}
              >
                <CheckCircle className="mr-2 h-4 w-4" />
                Win
              </Button>
              <Button
                variant="outline"
                className="text-red-600 border-red-600 hover:bg-red-50"
                onClick={() => setShowLoseDialog(true)}
              >
                <XCircle className="mr-2 h-4 w-4" />
                Lose
              </Button>
            </>
          )}
          <Button variant="outline" asChild>
            <Link href={CRM_ROUTES.OPPORTUNITY_EDIT(opportunity.id)}>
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
              Value
            </CardTitle>
            <DollarSign className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">
              {formatCurrency(opportunity.value || 0)}
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">
              Probability
            </CardTitle>
            <TrendingUp className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="flex items-center gap-2">
              <div className="h-2 flex-1 rounded-full bg-muted">
                <div
                  className="h-2 rounded-full bg-primary transition-all"
                  style={{ width: `${opportunity.probability}%` }}
                />
              </div>
              <span className="text-2xl font-bold">{opportunity.probability}%</span>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">
              Expected Close
            </CardTitle>
            <Calendar className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">
              {opportunity.expected_close_date ? formatDate(opportunity.expected_close_date) : "N/A"}
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Details */}
      <Card>
        <CardHeader>
          <CardTitle>Opportunity Details</CardTitle>
        </CardHeader>
        <CardContent className="space-y-3">
          {opportunity.description && (
            <div>
              <p className="text-sm font-medium">Description</p>
              <p className="text-sm text-muted-foreground whitespace-pre-wrap">
                {opportunity.description}
              </p>
            </div>
          )}
          <div className="grid gap-2 sm:grid-cols-2">
            <div>
              <p className="text-sm font-medium">Stage</p>
              <p className="text-sm text-muted-foreground">{stageLabel}</p>
            </div>
            <div>
              <p className="text-sm font-medium">Assigned To</p>
              <p className="text-sm text-muted-foreground">
                {opportunity.assigned_to || "Unassigned"}
              </p>
            </div>
          </div>
          {isClosed && (
            <div>
              <p className="text-sm font-medium">Closed Date</p>
              <p className="text-sm text-muted-foreground">
                {formatDate(opportunity.actual_close_date || opportunity.updated_at)}
              </p>
              {opportunity.loss_reason && (
                <p className="text-sm text-muted-foreground">
                  Loss Reason: {opportunity.loss_reason}
                </p>
              )}
            </div>
          )}
        </CardContent>
      </Card>

      {/* Win Dialog */}
      <AlertDialog open={showWinDialog} onOpenChange={setShowWinDialog}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Win Opportunity</AlertDialogTitle>
            <AlertDialogDescription>
              Are you sure you want to mark this opportunity as won?
              This action cannot be undone.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancel</AlertDialogCancel>
            <AlertDialogAction
              onClick={handleWin}
              className="bg-green-600 hover:bg-green-700"
            >
              {winMutation.isPending ? "Processing..." : "Win Opportunity"}
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>

      {/* Lose Dialog */}
      <AlertDialog open={showLoseDialog} onOpenChange={setShowLoseDialog}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Lose Opportunity</AlertDialogTitle>
            <AlertDialogDescription>
              Please provide a reason for losing this opportunity.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <div className="grid gap-2">
            <Button
              variant="outline"
              onClick={() => handleLose("Lost to competitor")}
            >
              Lost to competitor
            </Button>
            <Button
              variant="outline"
              onClick={() => handleLose("Budget constraints")}
            >
              Budget constraints
            </Button>
            <Button
              variant="outline"
              onClick={() => handleLose("No longer interested")}
            >
              No longer interested
            </Button>
            <Button
              variant="outline"
              onClick={() => handleLose("Decision delayed")}
            >
              Decision delayed
            </Button>
            <Button
              variant="outline"
              onClick={() => handleLose("Other")}
            >
              Other
            </Button>
          </div>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancel</AlertDialogCancel>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>

      {/* Delete Dialog */}
      <AlertDialog open={showDeleteDialog} onOpenChange={setShowDeleteDialog}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Delete Opportunity</AlertDialogTitle>
            <AlertDialogDescription>
              This action cannot be undone. This will permanently delete the opportunity.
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