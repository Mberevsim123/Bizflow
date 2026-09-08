'use client';

import React, { useState } from 'react';
import { useRequisition, useApproveRequisition, useConvertRequisition } from '@/features/purchasing/hooks';
import { RequisitionStatus } from '@/features/purchasing/types';
import { REQUISITION_STATUSES, REQUISITION_STATUS_COLORS } from '@/features/purchasing/constants';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter } from '@/components/ui/dialog';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { Check, ArrowRightLeft } from 'lucide-react';

interface RequisitionDetailProps {
  requisitionId: string;
  onClose?: () => void;
}

export function RequisitionDetail({ requisitionId, onClose }: RequisitionDetailProps) {
  const { data: req, isLoading } = useRequisition(requisitionId);
  const approveMutation = useApproveRequisition();
  const convertMutation = useConvertRequisition();

  const [convertModalOpen, setConvertModalOpen] = useState(false);
  const [supplierId, setSupplierId] = useState('');

  if (isLoading || !req) {
    return <div className="p-6 text-center text-muted-foreground font-medium">Loading requisition details...</div>;
  }

  const statusObj = REQUISITION_STATUSES.find((s) => s.value === req.status);
  const statusLabel = statusObj?.label || req.status;
  const statusColorClass = REQUISITION_STATUS_COLORS[req.status] || 'bg-gray-100 text-gray-700';

  const handleConvertSubmit = () => {
    if (!supplierId) return;
    convertMutation.mutate(
      { id: req.id, payload: { supplier_id: supplierId } },
      {
        onSuccess: () => {
          setConvertModalOpen(false);
          onClose?.();
        },
      }
    );
  };

  return (
    <div className="space-y-6 p-4 border rounded-lg bg-card">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b pb-4">
        <div>
          <div className="flex items-center gap-2">
            <h2 className="text-xl font-bold">{req.title}</h2>
            <Badge variant="outline" className={statusColorClass}>
              {statusLabel}
            </Badge>
          </div>
          <p className="text-xs text-muted-foreground font-mono mt-1">{req.requisition_number}</p>
        </div>

        <div className="flex items-center gap-2">
          {req.status === RequisitionStatus.PENDING_APPROVAL && (
            <Button
              size="sm"
              disabled={approveMutation.isPending}
              onClick={() => approveMutation.mutate(req.id)}
            >
              <Check className="mr-1.5 h-4 w-4" /> Approve
            </Button>
          )}

          {req.status === RequisitionStatus.APPROVED && (
            <Button
              size="sm"
              variant="default"
              onClick={() => setConvertModalOpen(true)}
            >
              <ArrowRightLeft className="mr-1.5 h-4 w-4" /> Convert to PO
            </Button>
          )}
        </div>
      </div>

      <div className="grid gap-4 sm:grid-cols-3 text-sm">
        <div>
          <span className="block text-xs font-semibold text-muted-foreground">Department</span>
          <span>{req.department || 'N/A'}</span>
        </div>
        <div>
          <span className="block text-xs font-semibold text-muted-foreground">Priority</span>
          <span className="capitalize">{req.priority}</span>
        </div>
        <div>
          <span className="block text-xs font-semibold text-muted-foreground">Required Date</span>
          <span>{req.required_date ? new Date(req.required_date).toLocaleDateString() : 'N/A'}</span>
        </div>
      </div>

      <div className="space-y-2">
        <h4 className="text-sm font-semibold">Requested Items</h4>
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Product ID</TableHead>
              <TableHead className="text-right">Qty</TableHead>
              <TableHead className="text-right">Est. Unit Price</TableHead>
              <TableHead className="text-right">Total</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {req.items.map((item) => (
              <TableRow key={item.id}>
                <TableCell className="font-mono text-xs">{item.product_id}</TableCell>
                <TableCell className="text-right">{item.quantity}</TableCell>
                <TableCell className="text-right">
                  {item.unit_price ? `$${Number(item.unit_price).toFixed(2)}` : '-'}
                </TableCell>
                <TableCell className="text-right font-medium">
                  {item.total ? `$${Number(item.total).toFixed(2)}` : '-'}
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </div>

      <Dialog open={convertModalOpen} onOpenChange={setConvertModalOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Convert Requisition to Purchase Order</DialogTitle>
          </DialogHeader>
          <div className="space-y-4 py-2">
            <label className="text-sm font-medium">Supplier UUID *</label>
            <Input
              placeholder="Target Supplier UUID"
              value={supplierId}
              onChange={(e) => setSupplierId(e.target.value)}
            />
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setConvertModalOpen(false)}>
              Cancel
            </Button>
            <Button
              disabled={!supplierId || convertMutation.isPending}
              onClick={handleConvertSubmit}
            >
              {convertMutation.isPending ? 'Converting...' : 'Generate PO'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}