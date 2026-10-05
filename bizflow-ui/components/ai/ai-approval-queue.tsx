"use client";

import { useMemo, useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  RefreshCw,
  ShieldCheck,
  XCircle,
} from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { toast } from "@/hooks/use-toast";
import {
  useAIApprovals,
  useDecideAIApproval,
} from "@/features/ai/hooks";
import type {
  AIApprovalStatus,
  IAIApprovalResponse,
} from "@/features/ai/types";
import { cn } from "@/lib/utils";

const STATUS_FILTERS: Array<{
  label: string;
  value: "all" | AIApprovalStatus;
}> = [
  { label: "All", value: "all" },
  { label: "Pending", value: "pending" },
  { label: "Approved", value: "approved" },
  { label: "Executed", value: "executed" },
  { label: "Rejected", value: "rejected" },
  { label: "Expired", value: "expired" },
];

function formatDate(value?: string | null) {
  if (!value) {
    return "Not recorded";
  }

  return new Intl.DateTimeFormat(undefined, {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(new Date(value));
}

function statusVariant(status: AIApprovalStatus) {
  if (status === "pending") {
    return "warning" as const;
  }

  if (status === "executed" || status === "approved") {
    return "success" as const;
  }

  if (status === "rejected") {
    return "destructive" as const;
  }

  return "secondary" as const;
}

function riskClassName(risk: string) {
  if (risk === "R4" || risk === "R5") {
    return "border-destructive/30 bg-destructive/10 text-destructive";
  }

  if (risk === "R3") {
    return "border-amber-500/30 bg-amber-500/10 text-amber-700";
  }

  return "border-emerald-500/30 bg-emerald-500/10 text-emerald-700";
}

function ArgumentPreview({
  approval,
}: {
  approval: IAIApprovalResponse;
}) {
  const payload = useMemo(
    () =>
      JSON.stringify(
        approval.arguments ?? {},
        null,
        2
      ),
    [approval.arguments]
  );

  return (
    <pre className="max-h-32 min-w-[18rem] overflow-auto rounded-md border bg-muted/40 p-2 text-[11px] leading-relaxed text-muted-foreground">
      {payload}
    </pre>
  );
}

export function AIApprovalQueue() {
  const [status, setStatus] =
    useState<"all" | AIApprovalStatus>("pending");

  const params = useMemo(
    () => ({
      page: 1,
      page_size: 50,
      ...(status === "all"
        ? {}
        : {
            status,
          }),
    }),
    [status]
  );

  const approvalsQuery =
    useAIApprovals(params);

  const decisionMutation =
    useDecideAIApproval();

  const approvals =
    approvalsQuery.data?.data?.items ?? [];

  const pendingDecisionId =
    decisionMutation.variables?.id;

  const decide = async (
    approval: IAIApprovalResponse,
    approve: boolean
  ) => {
    try {
      await decisionMutation.mutateAsync({
        id: approval.id,
        approve,
        reason: approve
          ? "Approved from approval queue."
          : "Rejected from approval queue.",
      });

      toast.success(
        approve
          ? "Approval executed"
          : "Approval rejected"
      );
    } catch (error) {
      toast.error(
        "Approval decision failed",
        error
      );
    }
  };

  return (
    <div className="flex min-h-full flex-col gap-4 px-1 pb-6">
      <div className="flex flex-col gap-3 border-b pb-4 sm:flex-row sm:items-center sm:justify-between">
        <div className="min-w-0">
          <div className="flex items-center gap-2">
            <ShieldCheck className="h-5 w-5 text-primary" />
            <h2 className="text-lg font-semibold tracking-normal">
              AI Approvals
            </h2>
          </div>
          <p className="mt-1 text-sm text-muted-foreground">
            Review consequential AI tool actions before execution.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <Select
            value={status}
            onValueChange={(value) =>
              setStatus(value as "all" | AIApprovalStatus)
            }
          >
            <SelectTrigger className="h-9 w-40">
              <SelectValue />
            </SelectTrigger>
            <SelectContent align="end">
              {STATUS_FILTERS.map((filter) => (
                <SelectItem
                  key={filter.value}
                  value={filter.value}
                >
                  {filter.label}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>

          <Button
            type="button"
            variant="outline"
            size="icon"
            aria-label="Refresh approvals"
            onClick={() =>
              approvalsQuery.refetch()
            }
            disabled={
              approvalsQuery.isFetching
            }
          >
            <RefreshCw
              className={cn(
                "h-4 w-4",
                approvalsQuery.isFetching &&
                  "animate-spin"
              )}
            />
          </Button>
        </div>
      </div>

      {approvalsQuery.isError && (
        <div className="flex items-center gap-2 rounded-md border border-destructive/30 bg-destructive/10 p-3 text-sm text-destructive">
          <AlertTriangle className="h-4 w-4 shrink-0" />
          Approval requests could not be loaded.
        </div>
      )}

      <Table>
        <TableHeader>
          <TableRow>
            <TableHead>Action</TableHead>
            <TableHead>Status</TableHead>
            <TableHead>Risk</TableHead>
            <TableHead>Arguments</TableHead>
            <TableHead>Expires</TableHead>
            <TableHead className="text-right">Decision</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {approvals.map((approval) => {
            const isPending =
              approval.status === "pending";
            const isMutating =
              pendingDecisionId === approval.id &&
              decisionMutation.isPending;

            return (
              <TableRow key={approval.id}>
                <TableCell className="min-w-48">
                  <div className="font-medium">
                    {approval.proposed_action}
                  </div>
                  <div className="mt-1 text-xs text-muted-foreground">
                    {approval.resource_type ??
                      "Business action"}
                  </div>
                </TableCell>
                <TableCell>
                  <Badge variant={statusVariant(approval.status)}>
                    {approval.status}
                  </Badge>
                </TableCell>
                <TableCell>
                  <Badge
                    variant="outline"
                    className={riskClassName(approval.risk_level)}
                  >
                    {approval.risk_level}
                  </Badge>
                </TableCell>
                <TableCell>
                  <ArgumentPreview approval={approval} />
                </TableCell>
                <TableCell className="min-w-36 text-sm text-muted-foreground">
                  {formatDate(approval.expires_at)}
                </TableCell>
                <TableCell>
                  <div className="flex justify-end gap-2">
                    <Button
                      type="button"
                      size="sm"
                      onClick={() =>
                        decide(approval, true)
                      }
                      disabled={
                        !isPending ||
                        isMutating
                      }
                    >
                      <CheckCircle2 className="mr-1.5 h-4 w-4" />
                      Approve
                    </Button>
                    <Button
                      type="button"
                      size="sm"
                      variant="outline"
                      onClick={() =>
                        decide(approval, false)
                      }
                      disabled={
                        !isPending ||
                        isMutating
                      }
                    >
                      <XCircle className="mr-1.5 h-4 w-4" />
                      Reject
                    </Button>
                  </div>
                </TableCell>
              </TableRow>
            );
          })}

          {!approvalsQuery.isLoading &&
            approvals.length === 0 && (
              <TableRow>
                <TableCell
                  colSpan={6}
                  className="h-28 text-center text-sm text-muted-foreground"
                >
                  No approval requests found.
                </TableCell>
              </TableRow>
            )}
        </TableBody>
      </Table>
    </div>
  );
}
