'use client';

import React, { useState } from 'react';
import {
  useOrder,
  useApproveOrder,
  useSendOrder,
  useAcknowledgeOrder,
  useCancelOrder,
} from '@/features/purchasing/hooks';
import { PurchaseOrderStatus } from '@/features/purchasing/types';
import {
  PURCHASE_ORDER_STATUSES,
  PURCHASE_ORDER_STATUS_COLORS,
} from '@/features/purchasing/constants';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { GoodsReceiptModal } from './goods-receipt-modal';
import { Check, Send, ThumbsUp, XCircle, PackageCheck } from 'lucide-react';

interface OrderDetailProps {
  orderId: string;
}

export function OrderDetail({ orderId }: OrderDetailProps) {
  const { data: order, isLoading } = useOrder(orderId);
  const approveMutation = useApproveOrder();
  const sendMutation = useSendOrder();
  const acknowledgeMutation = useAcknowledgeOrder();
  const cancelMutation = useCancelOrder();

  const [receiptModalOpen, setReceiptModalOpen] = useState(false);

  if (isLoading || !order) {
    return <div className="p-6 text-center text-muted-foreground font-medium">Loading purchase order details...</div>;
  }

  const statusObj = PURCHASE_ORDER_STATUSES.find((s) => s.value === order.status);
  const statusLabel = statusObj?.label || order.status;
  const statusColorClass = PURCHASE_ORDER_STATUS_COLORS[order.status] || 'bg-gray-100 text-gray-700';

  return (
    <div className="space-y-6 p-4 border rounded-lg bg-card">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b pb-4">
        <div>
          <div className="flex items-center gap-2">
            <h2 className="text-xl font-bold font-mono">{order.order_number}</h2>
            <Badge variant="outline" className={statusColorClass}>
              {statusLabel}
            </Badge>
          </div>
          <p className="text-xs text-muted-foreground mt-1">Supplier ID: {order.supplier_id}</p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {order.status === PurchaseOrderStatus.PENDING_APPROVAL && (
            <Button size="sm" onClick={() => approveMutation.mutate(order.id)}>
              <Check className="mr-1.5 h-4 w-4" /> Approve
            </Button>
          )}

          {order.status === PurchaseOrderStatus.APPROVED && (
            <Button size="sm" onClick={() => sendMutation.mutate(order.id)}>
              <Send className="mr-1.5 h-4 w-4" /> Send to Supplier
            </Button>
          )}

          {order.status === PurchaseOrderStatus.SENT && (
            <Button size="sm" onClick={() => acknowledgeMutation.mutate(order.id)}>
              <ThumbsUp className="mr-1.5 h-4 w-4" /> Acknowledge
            </Button>
          )}

          {[PurchaseOrderStatus.APPROVED, PurchaseOrderStatus.SENT, PurchaseOrderStatus.ACKNOWLEDGED, PurchaseOrderStatus.PARTIALLY_RECEIVED].includes(order.status) && (
            <Button size="sm" variant="default" onClick={() => setReceiptModalOpen(true)}>
              <PackageCheck className="mr-1.5 h-4 w-4" /> Receive Goods
            </Button>
          )}

          {![PurchaseOrderStatus.CANCELLED, PurchaseOrderStatus.CLOSED, PurchaseOrderStatus.RECEIVED].includes(order.status) && (
            <Button size="sm" variant="destructive" onClick={() => cancelMutation.mutate(order.id)}>
              <XCircle className="mr-1.5 h-4 w-4" /> Cancel
            </Button>
          )}
        </div>
      </div>

      <div className="grid gap-4 sm:grid-cols-4 text-sm">
        <div>
          <span className="block text-xs font-semibold text-muted-foreground">Subtotal</span>
          <span>${Number(order.subtotal || 0).toFixed(2)}</span>
        </div>
        <div>
          <span className="block text-xs font-semibold text-muted-foreground">Tax</span>
          <span>${Number(order.tax_total || 0).toFixed(2)}</span>
        </div>
        <div>
          <span className="block text-xs font-semibold text-muted-foreground">Discount</span>
          <span>${Number(order.discount_total || 0).toFixed(2)}</span>
        </div>
        <div>
          <span className="block text-xs font-semibold text-muted-foreground">Grand Total</span>
          <span className="font-bold text-base">${Number(order.total || 0).toFixed(2)} {order.currency}</span>
        </div>
      </div>

      <div className="space-y-2">
        <h4 className="text-sm font-semibold">Order Items</h4>
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Product ID</TableHead>
              <TableHead className="text-right">Ordered</TableHead>
              <TableHead className="text-right">Received</TableHead>
              <TableHead className="text-right">Returned</TableHead>
              <TableHead className="text-right">Unit Price</TableHead>
              <TableHead className="text-right">Total</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {order.items.map((item) => (
              <TableRow key={item.id}>
                <TableCell className="font-mono text-xs">{item.product_id}</TableCell>
                <TableCell className="text-right">{item.quantity}</TableCell>
                <TableCell className="text-right text-emerald-600 font-medium">{item.quantity_received}</TableCell>
                <TableCell className="text-right text-rose-600">{item.quantity_returned}</TableCell>
                <TableCell className="text-right">${Number(item.unit_price || 0).toFixed(2)}</TableCell>
                <TableCell className="text-right font-medium">${Number(item.total || 0).toFixed(2)}</TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </div>

      {receiptModalOpen && (
        <GoodsReceiptModal
          order={order}
          isOpen={receiptModalOpen}
          onClose={() => setReceiptModalOpen(false)}
        />
      )}
    </div>
  );
}