import { apiClient } from '@/api/client'
import type { ApiResponse, AuditLogItem, PaginatedData, UserRecord, UserRole } from '@/types'

export const userService = {
  async list(params: { page?: number; page_size?: number; search?: string; role?: UserRole } = {}) {
    const res = await apiClient.get<ApiResponse<PaginatedData<UserRecord>>>('/users', { params })
    return res.data.data
  },
  async create(payload: { email: string; password: string; role: UserRole; isActive: boolean }) {
    const res = await apiClient.post<ApiResponse<UserRecord>>('/users', payload)
    return res.data.data
  },
  async update(id: string, payload: Partial<{ email: string; role: UserRole; isActive: boolean; password: string }>) {
    const res = await apiClient.put<ApiResponse<UserRecord>>(`/users/${id}`, payload)
    return res.data.data
  },
  async updateRole(id: string, role: UserRole) {
    const res = await apiClient.patch<ApiResponse<UserRecord>>(`/users/${id}/role`, { role })
    return res.data.data
  },
  async updateStatus(id: string, isActive: boolean) {
    const res = await apiClient.patch<ApiResponse<UserRecord>>(`/users/${id}/status`, { isActive })
    return res.data.data
  },
  async listAuditLogs(params: { page?: number; page_size?: number; search?: string; entity_type?: string; action?: string } = {}) {
    const res = await apiClient.get<ApiResponse<PaginatedData<AuditLogItem>>>('/audit-logs', { params })
    return res.data.data
  },
}
