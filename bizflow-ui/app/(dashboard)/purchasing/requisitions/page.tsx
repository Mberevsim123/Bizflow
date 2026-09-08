'use client';

import React, { useState } from 'react';
import { useRouter } from 'next/navigation';
import { RequisitionList } from '@/components/purchasing/requisition-list';
import { RequisitionForm } from '@/components/purchasing/requisition-form';
import { Dialog, DialogContent, DialogHeader, DialogTitle } from '@/components/ui/dialog';
import { Button } from '@/components/ui/button';
import { PURCHASING_ROUTES } from '@/features/purchasing/constants';
import { Plus } from 'lucide-react';

export default function RequisitionsPage() {
  const router = useRouter();
  const [createModalOpen, setCreateModalOpen] = useState(false);

  return (
    <div className="space-y-6 p-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Purchase Requisitions</h1>
          <p className="text-sm text-muted-foreground">
            Manage internal requests for products and raw materials.
          </p>
        </div>
        <Button onClick={() => setCreateModalOpen(true)}>
          <Plus className="mr-2 h-4 w-4" /> New Requisition
        </Button>
      </div>

      <RequisitionList
        onSelectRequisition={(req) => router.push(PURCHASING_ROUTES.REQUISITION_DETAIL(req.id))}
        onCreateClick={() => setCreateModalOpen(true)}
      />

      <Dialog open={createModalOpen} onOpenChange={setCreateModalOpen}>
        <DialogContent className="max-w-3xl max-h-[90vh] overflow-y-auto">
          <DialogHeader>
            <DialogTitle>Create Purchase Requisition</DialogTitle>
          </DialogHeader>
          <RequisitionForm
            onSuccess={() => setCreateModalOpen(false)}
            onCancel={() => setCreateModalOpen(false)}
          />
        </DialogContent>
      </Dialog>
    </div>
  );
}