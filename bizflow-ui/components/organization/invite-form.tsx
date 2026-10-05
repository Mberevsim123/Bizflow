"use client"

import { MembershipInvite } from "./membership-invite"

interface InviteFormProps {
  className?: string
  organizationId: string
  onSuccess?: () => void
  onCancel?: () => void
}

export function InviteForm({
  className,
  organizationId,
  onSuccess,
  onCancel,
}: InviteFormProps) {
  return (
    <MembershipInvite
      className={className}
      organizationId={organizationId}
      onSuccess={onSuccess}
      onCancel={onCancel ?? onSuccess}
    />
  )
}
