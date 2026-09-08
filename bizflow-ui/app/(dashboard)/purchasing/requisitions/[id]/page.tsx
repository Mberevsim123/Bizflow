'use client';

import React from 'react';
import { useParams, useRouter } from 'next/navigation';
import { RequisitionDetail } from '@/components/purchasing/requisition-detail';
import { Button } from '@/components/ui/button';
import { PURCHASING_ROUTES } from '@/features/purchasing/constants';
import { ArrowLeft } from 'lucide-react';

export default function RequisitionDetailPage() {
  const params = useParams();
  const router = useRouter();
  const requisitionId = params?.id as string;

  return (
    <div className="space-y-6 p-6">
      <div className="flex items-center gap-4">
        <Button variant="ghost" size="sm" onClick={() => router.push(PURCHASING_ROUTES.REQUISITIONS)}>
          <ArrowLeft className="mr-2 h-4 w-4" /> Back to Requisitions
        </Button>
      </div>

      <RequisitionDetail requisitionId={requisitionId} onClose={() => router.push(PURCHASING_ROUTES.REQUISITIONS)} />
    </div>
  );
}