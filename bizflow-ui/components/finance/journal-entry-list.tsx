"use client"

import { FormEvent, useMemo, useState } from "react"
import { BookMarked, Eye, Plus, Send, XCircle } from "lucide-react"
import { FINANCE_PERMISSIONS, JOURNAL_STATUSES } from "@/features/finance/constants"
import {
  useCancelJournalEntry,
  useCreateJournalEntry,
  useCurrentPeriod,
  useJournalEntry,
  useJournalEntries,
  usePeriods,
  usePostJournalEntry,
} from "@/features/finance/hooks"
import type { JournalEntryLineRequest, JournalEntryStatus } from "@/features/finance/types"
import { PermissionGuard } from "@/components/access/permission-guard"
import { Button } from "@/components/ui/button"
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import { FinanceReferenceSelector, AccountSelector } from "./finance-selectors"
import { FinanceEmptyState, FinanceLoading, FinancePageHeader, FinanceStatusBadge, formatDate, formatMoney, labelize, localDateTimeValue, toIsoDateTime } from "./finance-ui"

type LineForm = JournalEntryLineRequest & { key: string }

const makeLine = (): LineForm => ({
  key: crypto.randomUUID(),
  account_id: "",
  description: "",
  debit: 0,
  credit: 0,
})

export function JournalEntryList() {
  const currentPeriod = useCurrentPeriod()
  const periods = usePeriods({ page: 1, page_size: 50 })
  const [periodId, setPeriodId] = useState("")
  const [status, setStatus] = useState<JournalEntryStatus | "all">("all")
  const [dialogOpen, setDialogOpen] = useState(false)
  const [selectedEntryId, setSelectedEntryId] = useState<string | null>(null)
  const selectedPeriodId = periodId || currentPeriod.data?.id || periods.data?.items?.[0]?.id || ""
  const entries = useJournalEntries(
    selectedPeriodId ? { page: 1, page_size: 100, period_id: selectedPeriodId, status: status === "all" ? undefined : status } : null
  )
  const postEntry = usePostJournalEntry()
  const cancelEntry = useCancelJournalEntry()

  const periodOptions = periods.data?.items || []

  return (
    <div className="space-y-6">
      <FinancePageHeader
        title="Journal Entries"
        description="Create balanced entries, review drafts, and post approved finance activity to the ledger."
        icon={BookMarked}
        actions={
          <PermissionGuard permission={FINANCE_PERMISSIONS.JOURNAL_CREATE}>
            <Button onClick={() => setDialogOpen(true)} disabled={!selectedPeriodId}>
              <Plus className="mr-2 h-4 w-4" />
              New Entry
            </Button>
          </PermissionGuard>
        }
      />

      <div className="flex flex-col gap-3 rounded-lg border bg-card p-4 sm:flex-row">
        <Select value={selectedPeriodId} onValueChange={setPeriodId}>
          <SelectTrigger className="sm:w-72">
            <SelectValue placeholder="Select period" />
          </SelectTrigger>
          <SelectContent>
            {periodOptions.map((period) => (
              <SelectItem key={period.id} value={period.id}>
                {period.name}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
        <Select value={status} onValueChange={(value) => setStatus(value as JournalEntryStatus | "all")}>
          <SelectTrigger className="sm:w-48">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">All statuses</SelectItem>
            {JOURNAL_STATUSES.map((option) => (
              <SelectItem key={option.value} value={option.value}>
                {option.label}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>

      {entries.isLoading ? (
        <FinanceLoading label="Loading journal entries..." />
      ) : !selectedPeriodId ? (
        <FinanceEmptyState title="No financial period" description="Create an open financial period before recording journal entries." />
      ) : entries.isError ? (
        <FinanceEmptyState title="Journal entries unavailable" description="Entries could not be loaded for the selected period." />
      ) : (entries.data?.items || []).length === 0 ? (
        <FinanceEmptyState title="No journal entries" description="Record the first balanced entry for this period." />
      ) : (
        <div className="rounded-lg border bg-card">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Entry</TableHead>
                <TableHead>Date</TableHead>
                <TableHead>Description</TableHead>
                <TableHead>Status</TableHead>
                <TableHead className="text-right">Debits</TableHead>
                <TableHead className="text-right">Credits</TableHead>
                <TableHead className="w-32 text-right">Actions</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {(entries.data?.items || []).map((entry) => (
                <TableRow key={entry.id}>
                  <TableCell className="font-mono text-sm">{entry.entry_number}</TableCell>
                  <TableCell>{formatDate(entry.entry_date)}</TableCell>
                  <TableCell className="max-w-sm truncate">{entry.description}</TableCell>
                  <TableCell>
                    <FinanceStatusBadge status={entry.status} />
                  </TableCell>
                  <TableCell className="text-right">{formatMoney(entry.total_debits)}</TableCell>
                  <TableCell className="text-right">{formatMoney(entry.total_credits)}</TableCell>
                  <TableCell className="text-right">
                    <div className="flex justify-end gap-2">
                      <Button variant="ghost" size="icon" onClick={() => setSelectedEntryId(entry.id)}>
                        <Eye className="h-4 w-4" />
                        <span className="sr-only">View entry</span>
                      </Button>
                      {entry.status === "draft" && (
                        <>
                        <PermissionGuard permission={FINANCE_PERMISSIONS.JOURNAL_POST}>
                          <Button variant="ghost" size="icon" disabled={postEntry.isPending} onClick={() => postEntry.mutate(entry.id)}>
                            <Send className="h-4 w-4" />
                            <span className="sr-only">Post entry</span>
                          </Button>
                        </PermissionGuard>
                        <PermissionGuard permission={FINANCE_PERMISSIONS.JOURNAL_CANCEL}>
                          <Button variant="ghost" size="icon" disabled={cancelEntry.isPending} onClick={() => cancelEntry.mutate(entry.id)}>
                            <XCircle className="h-4 w-4" />
                            <span className="sr-only">Cancel entry</span>
                          </Button>
                        </PermissionGuard>
                        </>
                      )}
                    </div>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </div>
      )}

      <JournalEntryDialog periodId={selectedPeriodId} open={dialogOpen} onOpenChange={setDialogOpen} />
      <JournalDetailDialog entryId={selectedEntryId} open={Boolean(selectedEntryId)} onOpenChange={(open) => !open && setSelectedEntryId(null)} />
    </div>
  )
}

function JournalEntryDialog({ periodId, open, onOpenChange }: { periodId: string; open: boolean; onOpenChange: (open: boolean) => void }) {
  const [description, setDescription] = useState("")
  const [entryDate, setEntryDate] = useState(localDateTimeValue())
  const [referenceType, setReferenceType] = useState<"" | "invoice" | "purchase_order">("")
  const [referenceId, setReferenceId] = useState<string | null>(null)
  const [lines, setLines] = useState<LineForm[]>([makeLine(), makeLine()])
  const createEntry = useCreateJournalEntry({
    onSuccess: () => {
      onOpenChange(false)
      setDescription("")
      setEntryDate(localDateTimeValue())
      setReferenceType("")
      setReferenceId(null)
      setLines([makeLine(), makeLine()])
    },
  })

  const totals = useMemo(
    () => ({
      debit: lines.reduce((sum, line) => sum + Number(line.debit || 0), 0),
      credit: lines.reduce((sum, line) => sum + Number(line.credit || 0), 0),
    }),
    [lines]
  )
  const balanced = totals.debit > 0 && totals.debit === totals.credit

  function updateLine(key: string, patch: Partial<LineForm>) {
    setLines((current) => current.map((line) => (line.key === key ? { ...line, ...patch } : line)))
  }

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    createEntry.mutate({
      period_id: periodId,
      entry_date: toIsoDateTime(entryDate),
      description: description.trim(),
      reference_type: referenceType || null,
      reference_id: referenceType ? referenceId : null,
      lines: lines.map((line) => ({
        account_id: line.account_id,
        debit: Number(line.debit || 0),
        credit: Number(line.credit || 0),
        description: line.description || null,
      })),
    })
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-h-[92vh] overflow-y-auto sm:max-w-5xl">
        <DialogHeader>
          <DialogTitle>New Journal Entry</DialogTitle>
          <DialogDescription>Debits and credits must balance before the entry can be saved.</DialogDescription>
        </DialogHeader>
        <form className="space-y-5" onSubmit={submit}>
          <div className="grid gap-4 sm:grid-cols-2">
            <div className="space-y-2">
              <Label htmlFor="entry-date">Entry Date</Label>
              <Input id="entry-date" type="datetime-local" value={entryDate} onChange={(event) => setEntryDate(event.target.value)} required />
            </div>
            <div className="space-y-2">
              <Label htmlFor="entry-description">Description</Label>
              <Input id="entry-description" value={description} onChange={(event) => setDescription(event.target.value)} required />
            </div>
          </div>
          <div className="grid gap-4 sm:grid-cols-2">
            <div className="space-y-2">
              <Label>Reference Type</Label>
              <Select
                value={referenceType || "none"}
                onValueChange={(value) => {
                  setReferenceType(value === "none" ? "" : (value as typeof referenceType))
                  setReferenceId(null)
                }}
              >
                <SelectTrigger>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="none">No reference</SelectItem>
                  <SelectItem value="invoice">Invoice</SelectItem>
                  <SelectItem value="purchase_order">Purchase Order</SelectItem>
                </SelectContent>
              </Select>
            </div>
            {referenceType && (
              <div className="space-y-2">
                <Label>Reference</Label>
                <FinanceReferenceSelector referenceType={referenceType} value={referenceId} onChange={setReferenceId} />
              </div>
            )}
          </div>
          <div className="space-y-3">
            {lines.map((line) => (
              <div key={line.key} className="grid gap-3 rounded-lg border p-3 lg:grid-cols-[1.5fr_1fr_140px_140px_auto]">
                <AccountSelector value={line.account_id} onChange={(value) => updateLine(line.key, { account_id: value || "" })} />
                <Input value={line.description || ""} onChange={(event) => updateLine(line.key, { description: event.target.value })} placeholder="Line memo" />
                <Input type="number" min="0" step="0.01" value={line.debit || ""} onChange={(event) => updateLine(line.key, { debit: Number(event.target.value), credit: 0 })} placeholder="Debit" />
                <Input type="number" min="0" step="0.01" value={line.credit || ""} onChange={(event) => updateLine(line.key, { credit: Number(event.target.value), debit: 0 })} placeholder="Credit" />
                <Button type="button" variant="ghost" disabled={lines.length <= 2} onClick={() => setLines((current) => current.filter((item) => item.key !== line.key))}>
                  Remove
                </Button>
              </div>
            ))}
          </div>
          <div className="flex flex-col gap-3 rounded-lg bg-muted/40 p-3 text-sm sm:flex-row sm:items-center sm:justify-between">
            <div>
              Debits {formatMoney(totals.debit)} · Credits {formatMoney(totals.credit)}
            </div>
            <Button type="button" variant="outline" onClick={() => setLines((current) => [...current, makeLine()])}>
              Add Line
            </Button>
          </div>
          <DialogFooter>
            <Button type="button" variant="outline" onClick={() => onOpenChange(false)}>
              Cancel
            </Button>
            <Button type="submit" disabled={!balanced || createEntry.isPending || !periodId || Boolean(referenceType && !referenceId)}>
              Create Entry
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  )
}

function JournalDetailDialog({ entryId, open, onOpenChange }: { entryId: string | null; open: boolean; onOpenChange: (open: boolean) => void }) {
  const entry = useJournalEntry(entryId)
  const data = entry.data

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-h-[90vh] overflow-y-auto sm:max-w-4xl">
        <DialogHeader>
          <DialogTitle>{data?.entry_number || "Journal Entry"}</DialogTitle>
          <DialogDescription>{data?.period_name || "Ledger entry detail"}</DialogDescription>
        </DialogHeader>
        {entry.isLoading || !data ? (
          <FinanceLoading label="Loading journal entry..." />
        ) : (
          <div className="space-y-4">
            <div className="grid gap-3 rounded-lg border bg-muted/30 p-3 sm:grid-cols-4">
              <div>
                <div className="text-xs text-muted-foreground">Date</div>
                <div className="font-medium">{formatDate(data.entry_date)}</div>
              </div>
              <div>
                <div className="text-xs text-muted-foreground">Status</div>
                <div className="mt-1"><FinanceStatusBadge status={data.status} /></div>
              </div>
              <div>
                <div className="text-xs text-muted-foreground">Debits</div>
                <div className="font-medium">{formatMoney(data.total_debits)}</div>
              </div>
              <div>
                <div className="text-xs text-muted-foreground">Credits</div>
                <div className="font-medium">{formatMoney(data.total_credits)}</div>
              </div>
            </div>
            <div>
              <div className="text-sm font-medium">{data.description}</div>
              {data.reference_type && (
                <div className="mt-1 text-xs text-muted-foreground">
                  {labelize(data.reference_type)} reference linked
                </div>
              )}
            </div>
            <div className="rounded-lg border">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Account</TableHead>
                    <TableHead>Description</TableHead>
                    <TableHead className="text-right">Debit</TableHead>
                    <TableHead className="text-right">Credit</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {data.lines.map((line) => (
                    <TableRow key={line.id}>
                      <TableCell>
                        <div className="font-medium">{line.account_name || "Account"}</div>
                        <div className="font-mono text-xs text-muted-foreground">{line.account_code}</div>
                      </TableCell>
                      <TableCell>{line.description || "No memo"}</TableCell>
                      <TableCell className="text-right">{formatMoney(line.debit)}</TableCell>
                      <TableCell className="text-right">{formatMoney(line.credit)}</TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </div>
          </div>
        )}
      </DialogContent>
    </Dialog>
  )
}
