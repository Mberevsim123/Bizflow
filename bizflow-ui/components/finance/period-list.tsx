"use client"

import { FormEvent, useState } from "react"
import { CalendarDays, Lock, Plus } from "lucide-react"
import { FINANCE_PERMISSIONS, PERIOD_STATUSES } from "@/features/finance/constants"
import { useClosePeriod, useCreatePeriod, usePeriods } from "@/features/finance/hooks"
import type { FinancialPeriodStatus } from "@/features/finance/types"
import { PermissionGuard } from "@/components/access/permission-guard"
import { Button } from "@/components/ui/button"
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import { FinanceEmptyState, FinanceLoading, FinancePageHeader, FinanceStatusBadge, formatDate, localDateTimeValue, toIsoDateTime } from "./finance-ui"

export function PeriodList() {
  const [status, setStatus] = useState<FinancialPeriodStatus | "all">("all")
  const [open, setOpen] = useState(false)
  const periods = usePeriods({ page: 1, page_size: 100, status: status === "all" ? undefined : status })
  const closePeriod = useClosePeriod()

  return (
    <div className="space-y-6">
      <FinancePageHeader
        title="Financial Periods"
        description="Create and close accounting periods for the active organization."
        icon={CalendarDays}
        actions={
          <PermissionGuard permission={FINANCE_PERMISSIONS.PERIOD_CREATE}>
            <Button onClick={() => setOpen(true)}>
              <Plus className="mr-2 h-4 w-4" />
              New Period
            </Button>
          </PermissionGuard>
        }
      />

      <div className="rounded-lg border bg-card p-4">
        <Select value={status} onValueChange={(value) => setStatus(value as FinancialPeriodStatus | "all")}>
          <SelectTrigger className="sm:w-64">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">All statuses</SelectItem>
            {PERIOD_STATUSES.map((option) => (
              <SelectItem key={option.value} value={option.value}>
                {option.label}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>

      {periods.isLoading ? (
        <FinanceLoading label="Loading periods..." />
      ) : periods.isError ? (
        <FinanceEmptyState title="Periods unavailable" description="Financial periods could not be loaded." />
      ) : (periods.data?.items || []).length === 0 ? (
        <FinanceEmptyState title="No periods found" description="Create an accounting period before recording finance activity." />
      ) : (
        <div className="rounded-lg border bg-card">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Name</TableHead>
                <TableHead>Start</TableHead>
                <TableHead>End</TableHead>
                <TableHead>Status</TableHead>
                <TableHead>Closed</TableHead>
                <TableHead className="w-32 text-right">Actions</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {(periods.data?.items || []).map((period) => (
                <TableRow key={period.id}>
                  <TableCell className="font-medium">{period.name}</TableCell>
                  <TableCell>{formatDate(period.start_date)}</TableCell>
                  <TableCell>{formatDate(period.end_date)}</TableCell>
                  <TableCell>
                    <FinanceStatusBadge status={period.status} />
                  </TableCell>
                  <TableCell>{period.closed_at ? formatDate(period.closed_at) : "Open"}</TableCell>
                  <TableCell className="text-right">
                    {period.status === "open" && (
                      <PermissionGuard permission={FINANCE_PERMISSIONS.PERIOD_CLOSE}>
                        <Button variant="outline" size="sm" disabled={closePeriod.isPending} onClick={() => closePeriod.mutate(period.id)}>
                          <Lock className="mr-2 h-4 w-4" />
                          Close
                        </Button>
                      </PermissionGuard>
                    )}
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </div>
      )}

      <PeriodDialog open={open} onOpenChange={setOpen} />
    </div>
  )
}

export function PeriodDialog({ open, onOpenChange }: { open: boolean; onOpenChange: (open: boolean) => void }) {
  const [name, setName] = useState("")
  const [startDate, setStartDate] = useState(localDateTimeValue())
  const [endDate, setEndDate] = useState(() => localDateTimeValue(new Date(new Date().getTime() + 30 * 24 * 60 * 60 * 1000)))
  const createPeriod = useCreatePeriod({ onSuccess: () => onOpenChange(false) })

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    createPeriod.mutate({
      name: name.trim(),
      start_date: toIsoDateTime(startDate),
      end_date: toIsoDateTime(endDate),
    })
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>New Financial Period</DialogTitle>
          <DialogDescription>Create an accounting period for the active organization.</DialogDescription>
        </DialogHeader>
        <form className="space-y-4" onSubmit={submit}>
          <div className="space-y-2">
            <Label htmlFor="period-name">Name</Label>
            <Input id="period-name" value={name} onChange={(event) => setName(event.target.value)} placeholder="September 2026" required />
          </div>
          <div className="grid gap-4 sm:grid-cols-2">
            <div className="space-y-2">
              <Label htmlFor="period-start">Start</Label>
              <Input id="period-start" type="datetime-local" value={startDate} onChange={(event) => setStartDate(event.target.value)} required />
            </div>
            <div className="space-y-2">
              <Label htmlFor="period-end">End</Label>
              <Input id="period-end" type="datetime-local" value={endDate} onChange={(event) => setEndDate(event.target.value)} required />
            </div>
          </div>
          <DialogFooter>
            <Button type="button" variant="outline" onClick={() => onOpenChange(false)}>
              Cancel
            </Button>
            <Button type="submit" disabled={createPeriod.isPending}>
              Create Period
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  )
}
