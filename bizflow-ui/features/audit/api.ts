import { apiClient } from "@/lib/api-client"
import type { APIResponse } from "@/lib/api-types"
import type { AuditExport, AuditLogDetail, AuditLogFilters, AuditLogPage } from "./types"

const BASE_PATH = "/audit"

function compactParams(params?: object) {
  return Object.fromEntries(
    Object.entries(params || {}).filter(([, value]) => value !== undefined && value !== null && value !== "" && value !== "all")
  )
}

export async function getAuditLogs(filters?: AuditLogFilters): Promise<APIResponse<AuditLogPage>> {
  const response = await apiClient.get(`${BASE_PATH}/logs`, { params: compactParams(filters) })
  return response.data
}

export async function getAuditLog(id: string): Promise<APIResponse<AuditLogDetail>> {
  const response = await apiClient.get(`${BASE_PATH}/logs/${id}`)
  return response.data
}

export async function exportAuditLogs(filters?: AuditLogFilters): Promise<APIResponse<AuditExport>> {
  const response = await apiClient.get(`${BASE_PATH}/export`, { params: compactParams(filters) })
  return response.data
}
