'use client';

import React from 'react';
import { usePurchasingSummary } from '@/features/purchasing/hooks';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Skeleton } from '@/components/ui/skeleton';
import { FileText, ShoppingCart, DollarSign, Clock, AlertTriangle } from 'lucide-react';

export function PurchasingDashboard() {
  const { data: summary, isLoading, error } = usePurchasingSummary();

  if (isLoading) {
    return (
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-5">
        {Array.from({ length: 5 }).map((_, i) => (
          <Skeleton key={i} className="h-32 w-full rounded-xl" />
        ))}
      </div>
    );
  }

  if (error || !summary) {
    return (
      <div className="rounded-lg bg-destructive/10 p-4 text-destructive text-sm font-medium">
        Failed to load purchasing metrics. Please verify your connection or authorization.
      </div>
    );
  }

  const formatCurrency = (amount: number) =>
    new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD' }).format(amount);

  const cards = [
    {
      title: 'Total Requisitions',
      value: summary.total_requisitions,
      icon: FileText,
      description: 'Active requisitions',
    },
    {
      title: 'Total Orders',
      value: summary.total_orders,
      icon: ShoppingCart,
      description: 'Purchase orders generated',
    },
    {
      title: 'Total Value',
      value: formatCurrency(Number(summary.total_purchase_value || 0)),
      icon: DollarSign,
      description: 'Combined PO expenditure',
    },
    {
      title: 'Pending Approvals',
      value: summary.pending_approvals,
      icon: Clock,
      description: 'Requires authorization',
      highlight: summary.pending_approvals > 0,
    },
    {
      title: 'Overdue Orders',
      value: summary.overdue_orders,
      icon: AlertTriangle,
      description: 'Past expected delivery',
      alert: summary.overdue_orders > 0,
    },
  ];

  return (
    <div className="space-y-6">
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-5">
        {cards.map((card, idx) => {
          const Icon = card.icon;
          return (
            <Card key={idx} className={card.alert ? 'border-destructive/50 bg-destructive/5' : ''}>
              <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                <CardTitle className="text-sm font-medium">{card.title}</CardTitle>
                <Icon
                  className={`h-4 w-4 ${
                    card.alert ? 'text-destructive' : card.highlight ? 'text-amber-500' : 'text-muted-foreground'
                  }`}
                />
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold">{card.value}</div>
                <p className="text-xs text-muted-foreground">{card.description}</p>
              </CardContent>
            </Card>
          );
        })}
      </div>

      {summary.by_status && summary.by_status.length > 0 && (
        <Card>
          <CardHeader>
            <CardTitle className="text-base font-semibold">Orders Breakdown by Status</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              {summary.by_status.map((st) => (
                <div key={st.status} className="flex items-center justify-between rounded-md border p-3">
                  <span className="capitalize text-sm font-medium">{st.status.replace(/_/g, ' ')}</span>
                  <div className="text-right">
                    <span className="block text-sm font-bold">{st.count} orders</span>
                    <span className="text-xs text-muted-foreground">{formatCurrency(Number(st.total_value || 0))}</span>
                  </div>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
}