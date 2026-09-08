'use client';

import React from 'react';
import { useRouter } from 'next/navigation';
import { OrderList } from '@/components/purchasing/order-list';
import { Button } from '@/components/ui/button';
import { PURCHASING_ROUTES } from '@/features/purchasing/constants';
import { Plus } from 'lucide-react';

export default function OrdersPage() {
  const router = useRouter();

  return (
    <div className="space-y-6 p-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Purchase Orders</h1>
          <p className="text-sm text-muted-foreground">
            Issue and manage formal purchase orders sent to suppliers.
          </p>
        </div>
        <Button onClick={() => router.push(PURCHASING_ROUTES.ORDER_CREATE)}>
          <Plus className="mr-2 h-4 w-4" /> Create Order
        </Button>
      </div>

      <OrderList
        onSelectOrder={(order) => router.push(PURCHASING_ROUTES.ORDER_DETAIL(order.id))}
        onCreateClick={() => router.push(PURCHASING_ROUTES.ORDER_CREATE)}
      />
    </div>
  );
}