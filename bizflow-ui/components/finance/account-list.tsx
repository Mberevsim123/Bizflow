"use client"

import { FormEvent, useMemo, useState } from "react"
import { BookOpen, Eye, GitBranch, Edit, Plus, Trash2 } from "lucide-react"
import { ACCOUNT_TYPES, FINANCE_PERMISSIONS } from "@/features/finance/constants"
import { useAccount, useAccounts, useAccountTree, useCreateAccount, useDeleteAccount, useUpdateAccount } from "@/features/finance/hooks"
import type { Account, AccountType, CreateAccountRequest } from "@/features/finance/types"
import { PermissionGuard } from "@/components/access/permission-guard"
import { Button } from "@/components/ui/button"
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import { Textarea } from "@/components/ui/textarea"
import { cn } from "@/lib/utils"
import { AccountSelector } from "./finance-selectors"
import { FinanceEmptyState, FinanceLoading, FinancePageHeader, FinanceStatusBadge, labelize } from "./finance-ui"

const blankForm: CreateAccountRequest = {
  code: "",
  name: "",
  description: "",
  account_type: "asset",
  parent_id: null,
  is_active: true,
  is_system: false,
}

export function AccountList({ className }: { className?: string }) {
  const [typeFilter, setTypeFilter] = useState<AccountType | "all">("all")
  const [activeFilter, setActiveFilter] = useState<"all" | "active" | "inactive">("all")
  const [editing, setEditing] = useState<Account | null>(null)
  const [selected, setSelected] = useState<Account | null>(null)
  const [dialogOpen, setDialogOpen] = useState(false)
  const filters = {
    page: 1,
    page_size: 100,
    account_type: typeFilter === "all" ? undefined : typeFilter,
    is_active: activeFilter === "all" ? undefined : activeFilter === "active",
  }
  const { data, isLoading, isError } = useAccounts(filters)
  const tree = useAccountTree()
  const deleteAccount = useDeleteAccount()

  const accounts = useMemo(() => data?.items || [], [data?.items])

  return (
    <div className={cn("space-y-6", className)}>
      <FinancePageHeader
        title="Chart of Accounts"
        description="Maintain ledger accounts by type, status, and normal balance inside the active organization."
        icon={BookOpen}
        actions={
          <PermissionGuard permission={FINANCE_PERMISSIONS.ACCOUNT_CREATE}>
            <Button
              onClick={() => {
                setEditing(null)
                setDialogOpen(true)
              }}
            >
              <Plus className="mr-2 h-4 w-4" />
              New Account
            </Button>
          </PermissionGuard>
        }
      />

      <div className="flex flex-col gap-3 rounded-lg border bg-card p-4 sm:flex-row">
        <Select value={typeFilter} onValueChange={(value) => setTypeFilter(value as AccountType | "all")}>
          <SelectTrigger className="sm:w-64">
            <SelectValue placeholder="Account type" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">All account types</SelectItem>
            {ACCOUNT_TYPES.map((type) => (
              <SelectItem key={type.value} value={type.value}>
                {type.label}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
        <Select value={activeFilter} onValueChange={(value) => setActiveFilter(value as typeof activeFilter)}>
          <SelectTrigger className="sm:w-48">
            <SelectValue placeholder="Status" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">All statuses</SelectItem>
            <SelectItem value="active">Active</SelectItem>
            <SelectItem value="inactive">Inactive</SelectItem>
          </SelectContent>
        </Select>
      </div>

      <div className="grid gap-6 xl:grid-cols-[1.8fr_1fr]">
      {isLoading ? (
        <FinanceLoading label="Loading chart of accounts..." />
      ) : isError ? (
        <FinanceEmptyState title="Accounts unavailable" description="The chart of accounts could not be loaded." />
      ) : accounts.length === 0 ? (
        <FinanceEmptyState title="No accounts found" description="Create the first account for this organization." />
      ) : (
        <div className="rounded-lg border bg-card">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Code</TableHead>
                <TableHead>Name</TableHead>
                <TableHead>Type</TableHead>
                <TableHead>Normal Balance</TableHead>
                <TableHead>Status</TableHead>
                <TableHead className="w-28 text-right">Actions</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {accounts.map((account) => (
                <TableRow key={account.id}>
                  <TableCell className="font-mono text-sm">{account.code}</TableCell>
                  <TableCell>
                    <div className="font-medium">{account.name}</div>
                    {account.description && <div className="text-xs text-muted-foreground">{account.description}</div>}
                  </TableCell>
                  <TableCell>{labelize(account.account_type)}</TableCell>
                  <TableCell>{labelize(account.normal_balance)}</TableCell>
                  <TableCell>
                    <FinanceStatusBadge status={account.is_active ? "active" : "inactive"} />
                  </TableCell>
                  <TableCell className="text-right">
                    <div className="flex justify-end gap-2">
                      <PermissionGuard permission={FINANCE_PERMISSIONS.ACCOUNT_UPDATE}>
                        <Button
                          variant="ghost"
                          size="icon"
                          onClick={() => {
                            setEditing(account)
                            setDialogOpen(true)
                          }}
                        >
                          <Edit className="h-4 w-4" />
                          <span className="sr-only">Edit account</span>
                        </Button>
                      </PermissionGuard>
                      <Button variant="ghost" size="icon" onClick={() => setSelected(account)}>
                        <Eye className="h-4 w-4" />
                        <span className="sr-only">View account</span>
                      </Button>
                      <PermissionGuard permission={FINANCE_PERMISSIONS.ACCOUNT_DELETE}>
                        <Button
                          variant="ghost"
                          size="icon"
                          disabled={account.is_system || deleteAccount.isPending}
                          onClick={() => deleteAccount.mutate(account.id)}
                        >
                          <Trash2 className="h-4 w-4" />
                          <span className="sr-only">Delete account</span>
                        </Button>
                      </PermissionGuard>
                    </div>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </div>
      )}

      <div className="rounded-lg border bg-card p-4">
        <div className="mb-4 flex items-center gap-2">
          <GitBranch className="h-4 w-4 text-muted-foreground" />
          <h2 className="text-sm font-semibold">Account Hierarchy</h2>
        </div>
        {tree.isLoading ? (
          <div className="text-sm text-muted-foreground">Loading hierarchy...</div>
        ) : tree.isError ? (
          <div className="text-sm text-destructive">Unable to load hierarchy.</div>
        ) : (tree.data || []).length === 0 ? (
          <div className="text-sm text-muted-foreground">No hierarchy yet.</div>
        ) : (
          <div className="space-y-1">
            {(tree.data || []).map((account) => (
              <AccountTreeRow key={account.id} account={account} onSelect={setSelected} />
            ))}
          </div>
        )}
      </div>
      </div>

      <AccountDialog key={editing?.id || "new"} account={editing} open={dialogOpen} onOpenChange={setDialogOpen} />
      <AccountDetailDialog account={selected} open={Boolean(selected)} onOpenChange={(open) => !open && setSelected(null)} />
    </div>
  )
}

function AccountTreeRow({ account, depth = 0, onSelect }: { account: Account; depth?: number; onSelect: (account: Account) => void }) {
  return (
    <div>
      <button
        type="button"
        onClick={() => onSelect(account)}
        className="flex w-full items-center justify-between gap-3 rounded-md px-2 py-2 text-left text-sm hover:bg-muted"
        style={{ paddingLeft: `${8 + depth * 16}px` }}
      >
        <span className="min-w-0">
          <span className="font-mono text-xs text-muted-foreground">{account.code}</span>{" "}
          <span className="font-medium">{account.name}</span>
        </span>
        <span className="shrink-0 text-xs text-muted-foreground">{labelize(account.account_type)}</span>
      </button>
      {(account.children || []).map((child) => (
        <AccountTreeRow key={child.id} account={child} depth={depth + 1} onSelect={onSelect} />
      ))}
    </div>
  )
}

function AccountDetailDialog({ account, open, onOpenChange }: { account: Account | null; open: boolean; onOpenChange: (open: boolean) => void }) {
  const detail = useAccount(account?.id)
  const data = detail.data || account

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>{data?.name || "Account"}</DialogTitle>
          <DialogDescription>{data?.code} · {labelize(data?.account_type)}</DialogDescription>
        </DialogHeader>
        {detail.isLoading || !data ? (
          <FinanceLoading label="Loading account..." />
        ) : (
          <div className="grid gap-3 text-sm">
            <div className="grid grid-cols-2 gap-3 rounded-lg border bg-muted/30 p-3">
              <div>
                <div className="text-xs text-muted-foreground">Normal Balance</div>
                <div className="font-medium">{labelize(data.normal_balance)}</div>
              </div>
              <div>
                <div className="text-xs text-muted-foreground">Status</div>
                <div className="font-medium">{data.is_active ? "Active" : "Inactive"}</div>
              </div>
              <div>
                <div className="text-xs text-muted-foreground">System Account</div>
                <div className="font-medium">{data.is_system ? "Yes" : "No"}</div>
              </div>
              <div>
                <div className="text-xs text-muted-foreground">Children</div>
                <div className="font-medium">{data.children?.length || 0}</div>
              </div>
            </div>
            {data.description && <p className="text-muted-foreground">{data.description}</p>}
          </div>
        )}
      </DialogContent>
    </Dialog>
  )
}

function AccountDialog({
  account,
  open,
  onOpenChange,
}: {
  account: Account | null
  open: boolean
  onOpenChange: (open: boolean) => void
}) {
  const createAccount = useCreateAccount({ onSuccess: () => onOpenChange(false) })
  const updateAccount = useUpdateAccount({ onSuccess: () => onOpenChange(false) })

  const initialForm = account
    ? {
        code: account.code,
        name: account.name,
        description: account.description || "",
        account_type: account.account_type,
        parent_id: account.parent_id,
        is_active: account.is_active,
        is_system: account.is_system,
      }
    : blankForm

  const [form, setForm] = useState<CreateAccountRequest>(initialForm)

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (account) {
      updateAccount.mutate({
        id: account.id,
        data: {
          name: form.name,
          description: form.description || null,
          is_active: form.is_active,
        },
      })
    } else {
      createAccount.mutate({
        ...form,
        code: form.code.trim(),
        name: form.name.trim(),
        description: form.description || null,
        parent_id: form.parent_id || null,
      })
    }
  }

  const pending = createAccount.isPending || updateAccount.isPending

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-h-[90vh] overflow-y-auto sm:max-w-2xl">
        <DialogHeader>
          <DialogTitle>{account ? "Edit Account" : "New Account"}</DialogTitle>
          <DialogDescription>{account ? "Update editable account details." : "Create a ledger account for the active organization."}</DialogDescription>
        </DialogHeader>
        <form className="space-y-4" onSubmit={submit}>
          <div className="grid gap-4 sm:grid-cols-2">
            <div className="space-y-2">
              <Label htmlFor="account-code">Code</Label>
              <Input id="account-code" value={form.code} disabled={Boolean(account)} onChange={(event) => setForm((current) => ({ ...current, code: event.target.value }))} required />
            </div>
            <div className="space-y-2">
              <Label htmlFor="account-name">Name</Label>
              <Input id="account-name" value={form.name} onChange={(event) => setForm((current) => ({ ...current, name: event.target.value }))} required />
            </div>
            <div className="space-y-2">
              <Label>Type</Label>
              <Select value={form.account_type} disabled={Boolean(account)} onValueChange={(value) => setForm((current) => ({ ...current, account_type: value as AccountType }))}>
                <SelectTrigger>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  {ACCOUNT_TYPES.map((type) => (
                    <SelectItem key={type.value} value={type.value}>
                      {type.label}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <div className="space-y-2">
              <Label>Parent Account</Label>
              <AccountSelector value={form.parent_id} onChange={(value) => setForm((current) => ({ ...current, parent_id: value }))} disabled={Boolean(account)} placeholder="Optional parent account..." />
            </div>
          </div>
          <div className="space-y-2">
            <Label htmlFor="account-description">Description</Label>
            <Textarea id="account-description" value={form.description || ""} onChange={(event) => setForm((current) => ({ ...current, description: event.target.value }))} />
          </div>
          <label className="flex items-center gap-2 text-sm">
            <input type="checkbox" checked={Boolean(form.is_active)} onChange={(event) => setForm((current) => ({ ...current, is_active: event.target.checked }))} />
            Active
          </label>
          <DialogFooter>
            <Button type="button" variant="outline" onClick={() => onOpenChange(false)}>
              Cancel
            </Button>
            <Button type="submit" disabled={pending}>
              {account ? "Save Account" : "Create Account"}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  )
}
