'use client';

import React, { useState } from 'react';
import { useRequisitions, useApproveRequisition } from '@/features/purchasing/hooks';
import { RequisitionStatus, type PurchaseRequisition } from '@/features/purchasing/types';
import {
  REQUISITION_STATUSES,
  REQUISITION_STATUS_COLORS,
} from '@/features/purchasing/constants';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Check, Eye, Search, Plus } from 'lucide-react';

interface RequisitionListProps {
  onSelectRequisition?: (requisition: PurchaseRequisition) => void;
  onCreateClick?: () => void;
}

export function RequisitionList({ onSelectRequisition, onCreateClick }: RequisitionListProps) {
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState<string>('all');
  const [page] = useState(1);

  const { data, isLoading } = useRequisitions({
    page,
    page_size: 10,
    search: search || undefined,
    status: statusFilter !== 'all' ? statusFilter : undefined,
  });

  const approveMutation = useApproveRequisition();

  return (
    <div className="space-y-4">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex flex-1 items-center gap-2">
          <div className="relative flex-1 max-w-sm">
            <Search className="absolute left-2.5 top-2.5 h-4 w-4 text-muted-foreground" />
            <Input
              placeholder="Search by number or title..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="pl-8"
            />
          </div>
          <Select value={statusFilter} onValueChange={setStatusFilter}>
            <SelectTrigger className="w-[180px]">
              <SelectValue placeholder="Filter Status" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All Statuses</SelectItem>
              {REQUISITION_STATUSES.map((st) => (
                <SelectItem key={st.value} value={st.value}>
                  {st.label}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>
        {onCreateClick && (
          <Button onClick={onCreateClick}>
            <Plus className="mr-2 h-4 w-4" /> New Requisition
          </Button>
        )}
      </div>

      <div className="rounded-md border">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Req #</TableHead>
              <TableHead>Title</TableHead>
              <TableHead>Priority</TableHead>
              <TableHead>Status</TableHead>
              <TableHead>Items</TableHead>
              <TableHead>Created At</TableHead>
              <TableHead className="text-right">Actions</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {isLoading ? (
              <TableRow>
                <TableCell colSpan={7} className="text-center py-8 text-muted-foreground">
                  Loading requisitions...
                </TableCell>
              </TableRow>
            ) : !data?.items || data.items.length === 0 ? (
              <TableRow>
                <TableCell colSpan={7} className="text-center py-8 text-muted-foreground">
                  No requisitions found.
                </TableCell>
              </TableRow>
            ) : (
              data.items.map((req) => {
                const statusObj = REQUISITION_STATUSES.find((s) => s.value === req.status);
                const statusLabel = statusObj?.label || req.status;
                const statusColorClass = REQUISITION_STATUS_COLORS[req.status] || 'bg-gray-100 text-gray-700';

                return (
                  <TableRow key={req.id}>
                    <TableCell className="font-mono text-xs font-semibold">{req.requisition_number}</TableCell>
                    <TableCell className="font-medium">{req.title}</TableCell>
                    <TableCell className="capitalize text-xs">{req.priority}</TableCell>
                    <TableCell>
                      <Badge variant="outline" className={statusColorClass}>
                        {statusLabel}
                      </Badge>
                    </TableCell>
                    <TableCell>{req.items?.length ?? 0}</TableCell>
                    <TableCell className="text-xs text-muted-foreground">
                      {new Date(req.created_at).toLocaleDateString()}
                    </TableCell>
                    <TableCell className="text-right space-x-1">
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => onSelectRequisition?.(req)}
                      >
                        <Eye className="h-4 w-4" />
                      </Button>
                      {req.status === RequisitionStatus.PENDING_APPROVAL && (
                        <Button
                          variant="outline"
                          size="sm"
                          disabled={approveMutation.isPending}
                          onClick={() => approveMutation.mutate(req.id)}
                        >
                          <Check className="h-4 w-4 text-emerald-600" />
                        </Button>
                      )}
                    </TableCell>
                  </TableRow>
                );
              })
            )}
          </TableBody>
        </Table>
      </div>
    </div>
  );
}