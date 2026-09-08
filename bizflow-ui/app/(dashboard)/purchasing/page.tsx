'use client';

import React, { useState } from 'react';
import { useRouter } from 'next/navigation';
import { PurchasingDashboard } from '@/components/purchasing/purchasing-dashboard';
import { RequisitionList } from '@/components/purchasing/requisition-list';
import { OrderList } from '@/components/purchasing/order-list';
import { RequisitionForm } from '@/components/purchasing/requisition-form';
import { Dialog, DialogContent, DialogHeader, DialogTitle } from '@/components/ui/dialog';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Button } from '@/components/ui/button';
import { PURCHASING_ROUTES } from '@/features/purchasing/constants';
import { Plus } from 'lucide-react';

export default function PurchasingOverviewPage() {
  const router = useRouter();
  const [createReqOpen, setCreateReqOpen] = useState(false);

  return (
    <div className="space-y-6 p-6">
      <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Purchasing & Procurement</h1>
          <p className="text-sm text-muted-foreground">
            Monitor requisitions, handle purchase orders, and track inbound inventory receipts.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="outline" onClick={() => setCreateReqOpen(true)}>
            <Plus className="mr-2 h-4 w-4" /> New Requisition
          </Button>
          <Button onClick={() => router.push(PURCHASING_ROUTES.ORDER_CREATE)}>
            <Plus className="mr-2 h-4 w-4" /> New Order
          </Button>
        </div>
      </div>

      {/* Analytics Summary */}
      <PurchasingDashboard />

      {/* Management Tabs */}
      <Tabs defaultValue="requisitions" className="space-y-4">
        <TabsList>
          <TabsTrigger value="requisitions">Recent Requisitions</TabsTrigger>
          <TabsTrigger value="orders">Recent Purchase Orders</TabsTrigger>
        </TabsList>

        <TabsContent value="requisitions" className="space-y-4">
          <RequisitionList
            onSelectRequisition={(req) => router.push(PURCHASING_ROUTES.REQUISITION_DETAIL(req.id))}
            onCreateClick={() => setCreateReqOpen(true)}
          />
        </TabsContent>

        <TabsContent value="orders" className="space-y-4">
          <OrderList
            onSelectOrder={(order) => router.push(PURCHASING_ROUTES.ORDER_DETAIL(order.id))}
            onCreateClick={() => router.push(PURCHASING_ROUTES.ORDER_CREATE)}
          />
        </TabsContent>
      </Tabs>

      {/* Requisition Creation Modal */}
      <Dialog open={createReqOpen} onOpenChange={setCreateReqOpen}>
        <DialogContent className="max-w-3xl max-h-[90vh] overflow-y-auto">
          <DialogHeader>
            <DialogTitle>Create Purchase Requisition</DialogTitle>
          </DialogHeader>
          <RequisitionForm
            onSuccess={() => setCreateReqOpen(false)}
            onCancel={() => setCreateReqOpen(false)}
          />
        </DialogContent>
      </Dialog>
    </div>
  );
}