'use client';

import React from 'react';
import { useRouter } from 'next/navigation';
import { OrderForm } from '@/components/purchasing/order-form';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { PURCHASING_ROUTES } from '@/features/purchasing/constants';
import { ArrowLeft } from 'lucide-react';

export default function CreateOrderPage() {
  const router = useRouter();

  return (
    <div className="space-y-6 p-6 max-w-5xl mx-auto">
      <div className="flex items-center gap-4">
        <Button variant="ghost" size="sm" onClick={() => router.back()}>
          <ArrowLeft className="mr-2 h-4 w-4" /> Back to Orders
        </Button>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Create Purchase Order</CardTitle>
        </CardHeader>
        <CardContent>
          <OrderForm
            onSuccess={() => router.push(PURCHASING_ROUTES.ORDERS)}
            onCancel={() => router.back()}
          />
        </CardContent>
      </Card>
    </div>
  );
}