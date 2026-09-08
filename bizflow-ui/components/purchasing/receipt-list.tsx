'use client';

import React, { useState } from 'react';
import { useReceipts } from '@/features/purchasing/hooks';
import { ReceiptStatus } from '@/features/purchasing/types';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { Badge } from '@/components/ui/badge';
import { Input } from '@/components/ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Search } from 'lucide-react';

export function ReceiptList() {
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState<string>('all');
  const [page] = useState(1);

  const { data, isLoading } = useReceipts({
    page,
    page_size: 10,
    status: statusFilter !== 'all' ? statusFilter : undefined,
  });

  return (
    <div className="space-y-4">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex flex-1 items-center gap-2">
          <div className="relative flex-1 max-w-sm">
            <Search className="absolute left-2.5 top-2.5 h-4 w-4 text-muted-foreground" />
            <Input
              placeholder="Filter receipts..."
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
              {Object.values(ReceiptStatus).map((st) => (
                <SelectItem key={st} value={st} className="capitalize">
                  {st.replace(/_/g, ' ')}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>
      </div>

      <div className="rounded-md border">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Receipt #</TableHead>
              <TableHead>Order ID</TableHead>
              <TableHead>Warehouse ID</TableHead>
              <TableHead>Status</TableHead>
              <TableHead>Receipt Date</TableHead>
              <TableHead className="text-right">Items Count</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {isLoading ? (
              <TableRow>
                <TableCell colSpan={6} className="text-center py-8 text-muted-foreground">
                  Loading goods receipts...
                </TableCell>
              </TableRow>
            ) : !data?.items || data.items.length === 0 ? (
              <TableRow>
                <TableCell colSpan={6} className="text-center py-8 text-muted-foreground">
                  No goods receipts found.
                </TableCell>
              </TableRow>
            ) : (
              data.items.map((receipt) => (
                <TableRow key={receipt.id}>
                  <TableCell className="font-mono text-xs font-semibold">{receipt.receipt_number}</TableCell>
                  <TableCell className="font-mono text-xs">{receipt.order_id}</TableCell>
                  <TableCell className="font-mono text-xs">{receipt.warehouse_id}</TableCell>
                  <TableCell>
                    <Badge variant={receipt.status === ReceiptStatus.COMPLETED ? 'default' : 'secondary'}>
                      {receipt.status}
                    </Badge>
                  </TableCell>
                  <TableCell className="text-xs text-muted-foreground">
                    {new Date(receipt.receipt_date).toLocaleDateString()}
                  </TableCell>
                  <TableCell className="text-right font-medium">{receipt.items?.length ?? 0}</TableCell>
                </TableRow>
              ))
            )}
          </TableBody>
        </Table>
      </div>
    </div>
  );
}