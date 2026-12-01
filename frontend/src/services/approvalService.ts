import { apiClient } from '@/api/client'
import type { ApiResponse, Employee, LeaveRequest, LeaveStatus, PaginatedData } from '@/types'

export const approvalService = {
  async pending(params: { page?: number; page_size?: number; search?: string } = {}) {
    const res = await apiClient.get<ApiResponse<PaginatedData<LeaveRequest>>>('/approvals/pending', { params })
    return res.data.data
  },
  async approve(id: string, remarks?: string) {
    const res = await apiClient.post<ApiResponse<LeaveRequest>>(`/approvals/${id}/approve`, { remarks })
    return res.data.data
  },
  async reject(id: string, remarks: string) {
    const res = await apiClient.post<ApiResponse<LeaveRequest>>(`/approvals/${id}/reject`, { remarks })
    return res.data.data
  },
  async history(params: { page?: number; page_size?: number; search?: string } = {}) {
    const res = await apiClient.get<ApiResponse<PaginatedData<LeaveRequest>>>('/approvals/history', { params })
    return res.data.data
  },
  async teamRequests(params: { page?: number; page_size?: number; status?: LeaveStatus; search?: string } = {}) {
    const res = await apiClient.get<ApiResponse<PaginatedData<LeaveRequest>>>('/approvals/team', { params })
    return res.data.data
  },
  async teamMembers(params: { page?: number; page_size?: number; search?: string } = {}) {
    const res = await apiClient.get<ApiResponse<PaginatedData<Employee>>>('/approvals/team-members', { params })
    return res.data.data
  },
  async overlaps(id: string) {
    const res = await apiClient.get<ApiResponse<LeaveRequest[]>>(`/approvals/${id}/overlaps`)
    return res.data.data
  },
}
