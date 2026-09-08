'use client';

import React, { useState } from 'react';
import { useOrders } from '@/features/purchasing/hooks';
import { type PurchaseOrder } from '@/features/purchasing/types';
import {
  PURCHASE_ORDER_STATUSES,
  PURCHASE_ORDER_STATUS_COLORS,
} from '@/features/purchasing/constants';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Eye, Search, Plus } from 'lucide-react';

interface OrderListProps {
  onSelectOrder?: (order: PurchaseOrder) => void;
  onCreateClick?: () => void;
}

export function OrderList({ onSelectOrder, onCreateClick }: OrderListProps) {
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState<string>('all');
  const [page] = useState(1);

  const { data, isLoading } = useOrders({
    page,
    page_size: 10,
    search: search || undefined,
    status: statusFilter !== 'all' ? statusFilter : undefined,
  });

  return (
    <div className="space-y-4">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex flex-1 items-center gap-2">
          <div className="relative flex-1 max-w-sm">
            <Search className="absolute left-2.5 top-2.5 h-4 w-4 text-muted-foreground" />
            <Input
              placeholder="Search order # or supplier..."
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
              {PURCHASE_ORDER_STATUSES.map((st) => (
                <SelectItem key={st.value} value={st.value}>
                  {st.label}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>
        {onCreateClick && (
          <Button onClick={onCreateClick}>
            <Plus className="mr-2 h-4 w-4" /> Create Order
          </Button>
        )}
      </div>

      <div className="rounded-md border">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Order #</TableHead>
              <TableHead>Supplier ID</TableHead>
              <TableHead>Type</TableHead>
              <TableHead>Status</TableHead>
              <TableHead className="text-right">Total Amount</TableHead>
              <TableHead>Order Date</TableHead>
              <TableHead className="text-right">Action</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {isLoading ? (
              <TableRow>
                <TableCell colSpan={7} className="text-center py-8 text-muted-foreground">
                  Loading purchase orders...
                </TableCell>
              </TableRow>
            ) : !data?.items || data.items.length === 0 ? (
              <TableRow>
                <TableCell colSpan={7} className="text-center py-8 text-muted-foreground">
                  No purchase orders found.
                </TableCell>
              </TableRow>
            ) : (
              data.items.map((order) => {
                const statusObj = PURCHASE_ORDER_STATUSES.find((s) => s.value === order.status);
                const statusLabel = statusObj?.label || order.status;
                const statusColorClass = PURCHASE_ORDER_STATUS_COLORS[order.status] || 'bg-gray-100 text-gray-700';

                return (
                  <TableRow key={order.id}>
                    <TableCell className="font-mono text-xs font-semibold">{order.order_number}</TableCell>
                    <TableCell className="font-mono text-xs">{order.supplier_id}</TableCell>
                    <TableCell className="capitalize text-xs">{order.order_type}</TableCell>
                    <TableCell>
                      <Badge variant="outline" className={statusColorClass}>
                        {statusLabel}
                      </Badge>
                    </TableCell>
                    <TableCell className="text-right font-medium">
                      ${Number(order.total || 0).toFixed(2)} {order.currency}
                    </TableCell>
                    <TableCell className="text-xs text-muted-foreground">
                      {new Date(order.order_date).toLocaleDateString()}
                    </TableCell>
                    <TableCell className="text-right">
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => onSelectOrder?.(order)}
                      >
                        <Eye className="h-4 w-4" />
                      </Button>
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