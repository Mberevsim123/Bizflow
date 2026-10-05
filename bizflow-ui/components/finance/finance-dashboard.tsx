"use client"

import { useState } from "react"
import { ArrowRight, Banknote, BookMarked, BookOpen, CalendarDays, FileText, Plus, ReceiptText, Scale } from "lucide-react"
import { useRouter } from "next/navigation"
import { FINANCE_PERMISSIONS, FINANCE_ROUTES } from "@/features/finance/constants"
import {
  useAccounts,
  useCurrentPeriod,
  useOverduePayables,
  useOverdueReceivables,
  usePayables,
  useReceivables,
} from "@/features/finance/hooks"
import { PermissionGuard } from "@/components/access/permission-guard"
import { Button } from "@/components/ui/button"
import { cn } from "@/lib/utils"
import {
  FinanceEmptyState,
  FinanceLoading,
  FinanceMetricCard,
  FinancePageHeader,
  FinanceSectionCard,
  FinanceStatusBadge,
  formatDate,
  formatMoney,
} from "./finance-ui"
import { PeriodDialog } from "./period-list"

const moduleLinks = [
  {
    label: "Chart of Accounts",
    description: "Structure ledger accounts and normal balances.",
    route: FINANCE_ROUTES.ACCOUNTS,
    icon: BookOpen,
  },
  {
    label: "Journal Entries",
    description: "Record, validate, and post balanced entries.",
    route: FINANCE_ROUTES.JOURNAL_ENTRIES,
    icon: BookMarked,
  },
  {
    label: "Receivables",
    description: "Track customer balances and collections.",
    route: FINANCE_ROUTES.RECEIVABLES,
    icon: ReceiptText,
  },
  {
    label: "Payables",
    description: "Manage supplier obligations and payments.",
    route: FINANCE_ROUTES.PAYABLES,
    icon: FileText,
  },
  {
    label: "Financial Periods",
    description: "Open and close accounting periods.",
    route: FINANCE_ROUTES.PERIODS,
    icon: CalendarDays,
  },
  {
    label: "Trial Balance",
    description: "Validate ledger debit and credit balances.",
    route: FINANCE_ROUTES.TRIAL_BALANCE,
    icon: Scale,
  },
] as const

export function FinanceDashboard({ className }: { className?: string }) {
  const router = useRouter()
  const [periodOpen, setPeriodOpen] = useState(false)
  const accounts = useAccounts({ page: 1, page_size: 1 })
  const receivables = useReceivables({ page: 1, page_size: 100 })
  const payables = usePayables({ page: 1, page_size: 100 })
  const overdueReceivables = useOverdueReceivables()
  const overduePayables = useOverduePayables()
  const currentPeriod = useCurrentPeriod()

  const receivableBalance = (receivables.data?.items || []).reduce((sum, item) => sum + item.balance, 0)
  const payableBalance = (payables.data?.items || []).reduce((sum, item) => sum + item.balance, 0)
  const loading = accounts.isLoading || receivables.isLoading || payables.isLoading || currentPeriod.isLoading

  if (loading) return <FinanceLoading />

  return (
    <div className={cn("space-y-6", className)}>
      <FinancePageHeader
        title="Finance"
        description="A tenant-scoped control center for ledger structure, accounting periods, receivables, payables, and trial balance checks."
        icon={Banknote}
        actions={
          <PermissionGuard permission={FINANCE_PERMISSIONS.PERIOD_CREATE}>
            <Button onClick={() => setPeriodOpen(true)}>
              <Plus className="mr-2 h-4 w-4" />
              New Period
            </Button>
          </PermissionGuard>
        }
      />

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-5">
        <FinanceMetricCard label="Accounts" value={`${accounts.data?.total || 0}`} icon={BookOpen} />
        <FinanceMetricCard label="Receivable Balance" value={formatMoney(receivableBalance)} icon={ReceiptText} tone={receivableBalance > 0 ? "info" : "default"} />
        <FinanceMetricCard label="Payable Balance" value={formatMoney(payableBalance)} icon={FileText} tone={payableBalance > 0 ? "warning" : "default"} />
        <FinanceMetricCard label="Overdue Receivables" value={`${overdueReceivables.data?.length || 0}`} icon={ReceiptText} tone={(overdueReceivables.data?.length || 0) > 0 ? "danger" : "success"} />
        <FinanceMetricCard label="Overdue Payables" value={`${overduePayables.data?.length || 0}`} icon={FileText} tone={(overduePayables.data?.length || 0) > 0 ? "danger" : "success"} />
      </div>

      <div className="grid gap-6 xl:grid-cols-12">
        <FinanceSectionCard title="Current Period" description="Open period used by automated payment journals." className="xl:col-span-5">
          {currentPeriod.data ? (
            <div className="space-y-4">
              <div className="flex items-start justify-between gap-3">
                <div>
                  <div className="text-lg font-semibold">{currentPeriod.data.name}</div>
                  <div className="mt-1 text-sm text-muted-foreground">
                    {formatDate(currentPeriod.data.start_date)} to {formatDate(currentPeriod.data.end_date)}
                  </div>
                </div>
                <FinanceStatusBadge status={currentPeriod.data.status} />
              </div>
              <Button variant="outline" className="w-full justify-between" onClick={() => router.push(FINANCE_ROUTES.TRIAL_BALANCE)}>
                Open Trial Balance
                <ArrowRight className="h-4 w-4" />
              </Button>
            </div>
          ) : (
            <FinanceEmptyState title="No open period" description="Create a financial period before posting entries or recording payments." />
          )}
        </FinanceSectionCard>

        <FinanceSectionCard title="Finance Workspaces" description="Move directly into the accounting workflow you need." className="xl:col-span-7">
          <div className="grid gap-3 sm:grid-cols-2">
            {moduleLinks.map((link) => {
              const Icon = link.icon
              return (
                <button
                  key={link.label}
                  type="button"
                  onClick={() => router.push(link.route)}
                  className="group flex min-h-24 items-start gap-3 rounded-lg border bg-background p-4 text-left transition-colors hover:border-primary/40 hover:bg-muted/40 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2"
                >
                  <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg border bg-card">
                    <Icon className="h-4 w-4 text-muted-foreground" />
                  </span>
                  <span className="min-w-0 flex-1">
                    <span className="flex items-center justify-between gap-2 text-sm font-semibold">
                      {link.label}
                      <ArrowRight className="h-4 w-4 shrink-0 text-muted-foreground transition-transform group-hover:translate-x-0.5" />
                    </span>
                    <span className="mt-1 block text-sm text-muted-foreground">{link.description}</span>
                  </span>
                </button>
              )
            })}
          </div>
        </FinanceSectionCard>
      </div>

      <PeriodDialog open={periodOpen} onOpenChange={setPeriodOpen} />
    </div>
  )
}
