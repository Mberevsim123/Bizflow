'use client';

import React from 'react';
import { useParams, useRouter } from 'next/navigation';
import { OrderDetail } from '@/components/purchasing/order-detail';
import { Button } from '@/components/ui/button';
import { PURCHASING_ROUTES } from '@/features/purchasing/constants';
import { ArrowLeft } from 'lucide-react';

export default function OrderDetailPage() {
  const params = useParams();
  const router = useRouter();
  const orderId = params?.id as string;

  return (
    <div className="space-y-6 p-6">
      <div className="flex items-center gap-4">
        <Button variant="ghost" size="sm" onClick={() => router.push(PURCHASING_ROUTES.ORDERS)}>
          <ArrowLeft className="mr-2 h-4 w-4" /> Back to Orders
        </Button>
      </div>

      <OrderDetail orderId={orderId} />
    </div>
  );
}