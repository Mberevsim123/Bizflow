"use client"

import { Scale } from "lucide-react"
import { useCurrentPeriod, usePeriods, useTrialBalance } from "@/features/finance/hooks"
import { useState } from "react"
import { Button } from "@/components/ui/button"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { Table, TableBody, TableCell, TableFooter, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import { FinanceEmptyState, FinanceLoading, FinancePageHeader, FinanceStatusBadge, formatMoney, labelize } from "./finance-ui"

export function TrialBalanceReport() {
  const currentPeriod = useCurrentPeriod()
  const periods = usePeriods({ page: 1, page_size: 100 })
  const [periodId, setPeriodId] = useState("")
  const [submittedPeriodId, setSubmittedPeriodId] = useState<string | null>(null)
  const selectedPeriodId = periodId || currentPeriod.data?.id || ""
  const trialBalance = useTrialBalance(submittedPeriodId)
  const balanced = trialBalance.data ? trialBalance.data.total_debits === trialBalance.data.total_credits : false

  return (
    <div className="space-y-6">
      <FinancePageHeader
        title="Trial Balance"
        description="Review debit and credit balances by account for a selected financial period."
        icon={Scale}
        actions={
          <div className="flex flex-col gap-2 sm:flex-row">
            <Select value={selectedPeriodId} onValueChange={setPeriodId}>
              <SelectTrigger className="w-72">
                <SelectValue placeholder="Select period" />
              </SelectTrigger>
              <SelectContent>
                {(periods.data?.items || []).map((period) => (
                  <SelectItem key={period.id} value={period.id}>
                    {period.name}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
            <Button onClick={() => setSubmittedPeriodId(selectedPeriodId)} disabled={!selectedPeriodId}>
              Generate
            </Button>
          </div>
        }
      />

      {!selectedPeriodId ? (
        <FinanceEmptyState title="No period selected" description="Create or select a period to view the trial balance." />
      ) : !submittedPeriodId ? (
        <FinanceEmptyState title="Report ready" description="Select a financial period and generate the trial balance." />
      ) : trialBalance.isLoading ? (
        <FinanceLoading label="Loading trial balance..." />
      ) : trialBalance.isError || !trialBalance.data ? (
        <FinanceEmptyState title="Trial balance unavailable" description="The report could not be loaded for the selected period." />
      ) : (
        <div className="space-y-4">
          <div className="grid gap-4 sm:grid-cols-3">
            <div className="rounded-lg border bg-card p-4">
              <div className="text-sm text-muted-foreground">Total Debits</div>
              <div className="mt-2 text-2xl font-semibold">{formatMoney(trialBalance.data.total_debits)}</div>
            </div>
            <div className="rounded-lg border bg-card p-4">
              <div className="text-sm text-muted-foreground">Total Credits</div>
              <div className="mt-2 text-2xl font-semibold">{formatMoney(trialBalance.data.total_credits)}</div>
            </div>
            <div className="rounded-lg border bg-card p-4">
              <div className="text-sm text-muted-foreground">Balance Status</div>
              <div className="mt-3">
                <FinanceStatusBadge status={balanced ? "posted" : "overdue"} />
              </div>
            </div>
          </div>

          <div className="rounded-lg border bg-card">
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Account</TableHead>
                  <TableHead>Type</TableHead>
                  <TableHead className="text-right">Debit</TableHead>
                  <TableHead className="text-right">Credit</TableHead>
                  <TableHead className="text-right">Net</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {trialBalance.data.items.map((item) => (
                  <TableRow key={item.account_id}>
                    <TableCell>
                      <div className="font-medium">{item.account_name}</div>
                      <div className="font-mono text-xs text-muted-foreground">{item.account_code}</div>
                    </TableCell>
                    <TableCell>{labelize(item.account_type)}</TableCell>
                    <TableCell className="text-right">{formatMoney(item.debit_balance)}</TableCell>
                    <TableCell className="text-right">{formatMoney(item.credit_balance)}</TableCell>
                    <TableCell className="text-right">{formatMoney(item.net_balance)}</TableCell>
                  </TableRow>
                ))}
              </TableBody>
              <TableFooter>
                <TableRow>
                  <TableCell colSpan={2}>Totals</TableCell>
                  <TableCell className="text-right">{formatMoney(trialBalance.data.total_debits)}</TableCell>
                  <TableCell className="text-right">{formatMoney(trialBalance.data.total_credits)}</TableCell>
                  <TableCell />
                </TableRow>
              </TableFooter>
            </Table>
          </div>
        </div>
      )}
    </div>
  )
}
