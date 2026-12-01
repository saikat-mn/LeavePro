import { apiClient } from '@/api/client'
import type {
  ApiResponse,
  CalendarEvent,
  DayPortion,
  LeavePreview,
  LeaveRequest,
  LeaveStatus,
  PaginatedData,
} from '@/types'

export interface LeaveListParams {
  page?: number
  page_size?: number
  status?: LeaveStatus
  leave_type_id?: string
  department_id?: string
  search?: string
  sort_by?: string
  sort_order?: 'asc' | 'desc'
}

export const leaveService = {
  async preview(payload: { startDate: string; endDate: string; dayPortion: DayPortion }) {
    const res = await apiClient.post<ApiResponse<LeavePreview>>('/leaves/preview', payload)
    return res.data.data
  },
  async apply(payload: {
    leaveTypeId: string
    startDate: string
    endDate: string
    dayPortion: DayPortion
    reason: string
    contactDuringLeave?: string
    attachment?: File | null
  }) {
    if (payload.attachment) {
      const form = new FormData()
      form.append('leaveTypeId', payload.leaveTypeId)
      form.append('startDate', payload.startDate)
      form.append('endDate', payload.endDate)
      form.append('dayPortion', payload.dayPortion)
      form.append('reason', payload.reason)
      if (payload.contactDuringLeave) form.append('contactDuringLeave', payload.contactDuringLeave)
      form.append('attachment', payload.attachment)
      const res = await apiClient.post<ApiResponse<LeaveRequest>>('/leaves', form)
      return res.data.data
    }
    const res = await apiClient.post<ApiResponse<LeaveRequest>>('/leaves', {
      leaveTypeId: payload.leaveTypeId,
      startDate: payload.startDate,
      endDate: payload.endDate,
      dayPortion: payload.dayPortion,
      reason: payload.reason,
      contactDuringLeave: payload.contactDuringLeave || null,
    })
    return res.data.data
  },
  async myRequests(params: LeaveListParams = {}) {
    const res = await apiClient.get<ApiResponse<PaginatedData<LeaveRequest>>>('/leaves/my-requests', { params })
    return res.data.data
  },
  async listAll(params: LeaveListParams = {}) {
    const res = await apiClient.get<ApiResponse<PaginatedData<LeaveRequest>>>('/leaves', { params })
    return res.data.data
  },
  async getById(id: string) {
    const res = await apiClient.get<ApiResponse<LeaveRequest>>(`/leaves/${id}`)
    return res.data.data
  },
  async cancel(id: string, reason?: string) {
    const res = await apiClient.post<ApiResponse<LeaveRequest>>(`/leaves/${id}/cancel`, { reason })
    return res.data.data
  },
  async calendar(params: { start_date?: string; end_date?: string; scope?: 'personal' | 'team' | 'org' } = {}) {
    const res = await apiClient.get<ApiResponse<CalendarEvent[]>>('/leaves/calendar', { params })
    return res.data.data
  },
  async downloadAttachment(requestId: string, filename: string) {
    const res = await apiClient.get(`/files/leave-requests/${requestId}/attachment`, { responseType: 'blob' })
    const url = window.URL.createObjectURL(res.data)
    const link = document.createElement('a')
    link.href = url
    link.setAttribute('download', filename)
    document.body.appendChild(link)
    link.click()
    link.remove()
    window.URL.revokeObjectURL(url)
  },
}
