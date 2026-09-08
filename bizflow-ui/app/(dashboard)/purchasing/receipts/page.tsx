'use client';

import React from 'react';
import { ReceiptList } from '@/components/purchasing/receipt-list';

export default function ReceiptsPage() {
  return (
    <div className="space-y-6 p-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Goods Receipts Log</h1>
        <p className="text-sm text-muted-foreground">
          Historical record of physical goods received into warehouses against purchase orders.
        </p>
      </div>

      <ReceiptList />
    </div>
  );
}