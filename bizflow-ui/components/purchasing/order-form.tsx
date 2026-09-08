'use client';

import React from 'react';
import { useForm, useFieldArray, useWatch } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { createOrderSchema, type CreateOrderInput } from '@/features/purchasing/schemas';
import { useCreateOrder } from '@/features/purchasing/hooks';
import { PurchaseOrderType } from '@/features/purchasing/types';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Textarea } from '@/components/ui/textarea';
import { Form, FormControl, FormField, FormItem, FormLabel, FormMessage } from '@/components/ui/form';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Trash2, Plus, Calculator } from 'lucide-react';

interface OrderFormProps {
  onSuccess?: () => void;
  onCancel?: () => void;
}

export function OrderForm({ onSuccess, onCancel }: OrderFormProps) {
  const createMutation = useCreateOrder();

  const form = useForm<CreateOrderInput>({
    resolver: zodResolver(createOrderSchema),
    defaultValues: {
      supplier_id: '',
      order_type: PurchaseOrderType.STANDARD,
      currency: 'USD',
      expected_delivery_date: '',
      shipping_method: '',
      payment_terms: '',
      notes: '',
      items: [
        {
          product_id: '',
          quantity: 1,
          unit_price: 0,
          discount_type: undefined,
          discount_value: 0,
          tax_rate: 0,
        },
      ],
    },
  });

  const { fields, append, remove } = useFieldArray({
    control: form.control,
    name: 'items',
  });

  const watchedItems = useWatch({
    control: form.control,
    name: 'items',
  });

  const totals = (watchedItems || []).reduce(
    (acc, item) => {
      const qty = Number(item?.quantity || 0);
      const price = Number(item?.unit_price || 0);
      const lineSubtotal = qty * price;

      let discount = 0;
      if (item?.discount_type === 'percentage') {
        discount = lineSubtotal * (Number(item?.discount_value || 0) / 100);
      } else if (item?.discount_type === 'fixed') {
        discount = Number(item?.discount_value || 0);
      }

      const taxable = Math.max(0, lineSubtotal - discount);
      const tax = taxable * (Number(item?.tax_rate || 0) / 100);

      return {
        subtotal: acc.subtotal + lineSubtotal,
        discount: acc.discount + discount,
        tax: acc.tax + tax,
        grandTotal: acc.grandTotal + taxable + tax,
      };
    },
    { subtotal: 0, discount: 0, tax: 0, grandTotal: 0 }
  );

  const onSubmit = (data: CreateOrderInput) => {
    createMutation.mutate(data, {
      onSuccess: () => {
        form.reset();
        onSuccess?.();
      },
    });
  };

  return (
    <Form {...form}>
      <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-6">
        <div className="grid gap-4 sm:grid-cols-3">
          <FormField
            control={form.control}
            name="supplier_id"
            render={({ field }) => (
              <FormItem className="sm:col-span-2">
                <FormLabel>Supplier UUID *</FormLabel>
                <FormControl>
                  <Input placeholder="Supplier UUID" {...field} />
                </FormControl>
                <FormMessage />
              </FormItem>
            )}
          />

          <FormField
            control={form.control}
            name="currency"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Currency Code *</FormLabel>
                <FormControl>
                  <Input placeholder="USD" maxLength={3} {...field} />
                </FormControl>
                <FormMessage />
              </FormItem>
            )}
          />
        </div>

        <div className="grid gap-4 sm:grid-cols-3">
          <FormField
            control={form.control}
            name="order_type"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Order Type</FormLabel>
                <Select onValueChange={field.onChange} defaultValue={field.value}>
                  <FormControl>
                    <SelectTrigger>
                      <SelectValue placeholder="Select type" />
                    </SelectTrigger>
                  </FormControl>
                  <SelectContent>
                    <SelectItem value={PurchaseOrderType.STANDARD}>Standard</SelectItem>
                    <SelectItem value={PurchaseOrderType.BLANKET}>Blanket</SelectItem>
                    <SelectItem value={PurchaseOrderType.CONTRACT}>Contract</SelectItem>
                  </SelectContent>
                </Select>
                <FormMessage />
              </FormItem>
            )}
          />

          <FormField
            control={form.control}
            name="expected_delivery_date"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Expected Delivery Date</FormLabel>
                <FormControl>
                  <Input type="datetime-local" {...field} value={field.value || ''} />
                </FormControl>
                <FormMessage />
              </FormItem>
            )}
          />

          <FormField
            control={form.control}
            name="payment_terms"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Payment Terms</FormLabel>
                <FormControl>
                  <Input placeholder="e.g. Net 30" {...field} value={field.value || ''} />
                </FormControl>
                <FormMessage />
              </FormItem>
            )}
          />
        </div>

        <div className="space-y-3">
          <div className="flex items-center justify-between border-b pb-2">
            <h4 className="text-sm font-semibold">Order Items *</h4>
            <Button
              type="button"
              variant="outline"
              size="sm"
              onClick={() =>
                append({
                  product_id: '',
                  quantity: 1,
                  unit_price: 0,
                  discount_type: undefined,
                  discount_value: 0,
                  tax_rate: 0,
                })
              }
            >
              <Plus className="mr-1 h-3.5 w-3.5" /> Add Line Item
            </Button>
          </div>

          {fields.map((fieldItem, index) => (
            <div key={fieldItem.id} className="grid grid-cols-1 gap-3 rounded-lg border p-3 sm:grid-cols-6 items-end">
              <FormField
                control={form.control}
                name={`items.${index}.product_id`}
                render={({ field }) => (
                  <FormItem className="sm:col-span-2">
                    <FormLabel className="text-xs">Product UUID *</FormLabel>
                    <FormControl>
                      <Input placeholder="Product UUID" {...field} />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />

              <FormField
                control={form.control}
                name={`items.${index}.quantity`}
                render={({ field }) => (
                  <FormItem>
                    <FormLabel className="text-xs">Quantity *</FormLabel>
                    <FormControl>
                      <Input
                        type="number"
                        min={1}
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
                    <FormLabel className="text-xs">Unit Price *</FormLabel>
                    <FormControl>
                      <Input
                        type="number"
                        step="0.01"
                        min={0}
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
                name={`items.${index}.tax_rate`}
                render={({ field }) => (
                  <FormItem>
                    <FormLabel className="text-xs">Tax Rate (%)</FormLabel>
                    <FormControl>
                      <Input
                        type="number"
                        step="0.1"
                        min={0}
                        max={100}
                        {...field}
                        value={field.value ?? 0}
                        onChange={(e) => field.onChange(Number(e.target.value))}
                      />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />

              <div className="flex items-center justify-between sm:justify-end">
                {fields.length > 1 && (
                  <Button
                    type="button"
                    variant="ghost"
                    size="icon"
                    className="text-destructive"
                    onClick={() => remove(index)}
                  >
                    <Trash2 className="h-4 w-4" />
                  </Button>
                )}
              </div>
            </div>
          ))}
        </div>

        <div className="rounded-lg bg-muted/40 p-4 border space-y-2">
          <div className="flex items-center gap-2 text-sm font-semibold">
            <Calculator className="h-4 w-4 text-primary" /> Estimated Order Breakdown
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 text-xs">
            <div>
              <span className="text-muted-foreground block">Subtotal:</span>
              <span className="font-semibold text-sm">${totals.subtotal.toFixed(2)}</span>
            </div>
            <div>
              <span className="text-muted-foreground block">Discount Total:</span>
              <span className="font-semibold text-sm">${totals.discount.toFixed(2)}</span>
            </div>
            <div>
              <span className="text-muted-foreground block">Tax Total:</span>
              <span className="font-semibold text-sm">${totals.tax.toFixed(2)}</span>
            </div>
            <div>
              <span className="text-muted-foreground block">Estimated Grand Total:</span>
              <span className="font-bold text-sm text-primary">${totals.grandTotal.toFixed(2)}</span>
            </div>
          </div>
        </div>

        <FormField
          control={form.control}
          name="notes"
          render={({ field }) => (
            <FormItem>
              <FormLabel>Notes</FormLabel>
              <FormControl>
                <Textarea placeholder="Special instructions or terms..." {...field} value={field.value || ''} />
              </FormControl>
              <FormMessage />
            </FormItem>
          )}
        />

        <div className="flex justify-end gap-2 pt-4 border-t">
          {onCancel && (
            <Button type="button" variant="outline" onClick={onCancel}>
              Cancel
            </Button>
          )}
          <Button type="submit" disabled={createMutation.isPending}>
            {createMutation.isPending ? 'Generating Order...' : 'Create Purchase Order'}
          </Button>
        </div>
      </form>
    </Form>
  );
}