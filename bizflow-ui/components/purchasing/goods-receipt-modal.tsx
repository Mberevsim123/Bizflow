'use client';

import React from 'react';
import { useForm, useFieldArray } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { createReceiptSchema, type CreateReceiptInput } from '@/features/purchasing/schemas';
import { useCreateReceipt } from '@/features/purchasing/hooks';
import type { PurchaseOrderDetail } from '@/features/purchasing/types';
import { Dialog, DialogContent, DialogHeader, DialogTitle } from '@/components/ui/dialog';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Form, FormControl, FormField, FormItem, FormLabel, FormMessage } from '@/components/ui/form';

interface GoodsReceiptModalProps {
  order: PurchaseOrderDetail;
  isOpen: boolean;
  onClose: () => void;
}

export function GoodsReceiptModal({ order, isOpen, onClose }: GoodsReceiptModalProps) {
  const receiptMutation = useCreateReceipt();

  const receivableItems = order.items.filter(
    (item) => (item.remaining_to_receive ?? item.quantity - item.quantity_received) > 0
  );

  const form = useForm<CreateReceiptInput>({
    resolver: zodResolver(createReceiptSchema),
    defaultValues: {
      warehouse_id: '',
      notes: '',
      items: receivableItems.map((i) => ({
        order_item_id: i.id,
        product_id: i.product_id,
        variant_id: i.variant_id,
        quantity: i.remaining_to_receive ?? i.quantity - i.quantity_received,
        unit_price: Number(i.unit_price || 0),
        notes: '',
      })),
    },
  });

  const { fields } = useFieldArray({
    control: form.control,
    name: 'items',
  });

  const onSubmit = (data: CreateReceiptInput) => {
    receiptMutation.mutate(
      { orderId: order.id, payload: data },
      {
        onSuccess: () => {
          onClose();
        },
      }
    );
  };

  return (
    <Dialog open={isOpen} onOpenChange={onClose}>
      <DialogContent className="max-w-2xl">
        <DialogHeader>
          <DialogTitle>Receive Goods for PO: {order.order_number}</DialogTitle>
        </DialogHeader>

        <Form {...form}>
          <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-4">
            <FormField
              control={form.control}
              name="warehouse_id"
              render={({ field }) => (
                <FormItem>
                  <FormLabel>Destination Warehouse UUID *</FormLabel>
                  <FormControl>
                    <Input placeholder="Enter Warehouse UUID" {...field} />
                  </FormControl>
                  <FormMessage />
                </FormItem>
              )}
            />

            <div className="space-y-3">
              <h4 className="text-sm font-semibold">Line Items to Receive</h4>
              {fields.map((fieldItem, index) => {
                const original = order.items.find((i) => i.id === fieldItem.order_item_id);
                return (
                  <div key={fieldItem.id} className="grid grid-cols-3 gap-2 border p-3 rounded-md">
                    <div>
                      <span className="block text-xs font-semibold">Product UUID</span>
                      <span className="font-mono text-xs">{fieldItem.product_id}</span>
                    </div>

                    <FormField
                      control={form.control}
                      name={`items.${index}.quantity`}
                      render={({ field }) => (
                        <FormItem>
                          <FormLabel className="text-xs">
                            Quantity (Max: {original?.remaining_to_receive ?? 0})
                          </FormLabel>
                          <FormControl>
                            <Input
                              type="number"
                              min={1}
                              max={original?.remaining_to_receive ?? undefined}
                              {...field}
                              onChange={(e) => field.onChange(Number(e.target.value))}
                            />
                          </FormControl>
                          <FormMessage />
                        </FormItem>
                      )}
                    />

                    <FormField
                      control={form.control}
                      name={`items.${index}.unit_price`}
                      render={({ field }) => (
                        <FormItem>
                          <FormLabel className="text-xs">Unit Price</FormLabel>
                          <FormControl>
                            <Input
                              type="number"
                              step="0.01"
                              {...field}
                              onChange={(e) => field.onChange(Number(e.target.value))}
                            />
                          </FormControl>
                          <FormMessage />
                        </FormItem>
                      )}
                    />
                  </div>
                );
              })}
            </div>

            <div className="flex justify-end gap-2 pt-4">
              <Button type="button" variant="outline" onClick={onClose}>
                Cancel
              </Button>
              <Button type="submit" disabled={receiptMutation.isPending}>
                {receiptMutation.isPending ? 'Processing...' : 'Confirm Goods Receipt'}
              </Button>
            </div>
          </form>
        </Form>
      </DialogContent>
    </Dialog>
  );
}