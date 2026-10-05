"use client"

import { useMutation, useQuery } from "@tanstack/react-query"
import { useToast } from "@/hooks/use-toast"
import { useOrganizationStore } from "@/stores"
import { auditKeys } from "./constants"
import * as api from "./api"
import type { AuditLogFilters } from "./types"

const STALE_TIME = 1000 * 45

function useActiveOrganizationId() {
  return useOrganizationStore((state) => state.currentOrganization?.id ?? "")
}

export function useAuditLogs(filters?: AuditLogFilters) {
  const organizationId = useActiveOrganizationId()
  return useQuery({
    queryKey: auditKeys.logs(organizationId, filters),
    queryFn: async () => (await api.getAuditLogs(filters)).data,
    enabled: Boolean(organizationId),
    staleTime: STALE_TIME,
  })
}

export function useAuditLog(id?: string | null) {
  const organizationId = useActiveOrganizationId()
  return useQuery({
    queryKey: auditKeys.detail(organizationId, id || ""),
    queryFn: async () => (await api.getAuditLog(id || "")).data,
    enabled: Boolean(organizationId && id),
    staleTime: STALE_TIME,
  })
}

export function useExportAuditLogs() {
  const { toast } = useToast()
  return useMutation({
    mutationFn: api.exportAuditLogs,
    onSuccess: (response) => {
      const payload = JSON.stringify(response.data.items, null, 2)
      const blob = new Blob([payload], { type: "application/json" })
      const url = URL.createObjectURL(blob)
      const link = document.createElement("a")
      link.href = url
      link.download = `audit-export-${new Date().toISOString()}.json`
      link.click()
      URL.revokeObjectURL(url)
      toast.success("Audit export ready", `${response.data.exported} records downloaded`)
    },
    onError: (error) => toast.error("Failed to export audit logs", error),
  })
}
