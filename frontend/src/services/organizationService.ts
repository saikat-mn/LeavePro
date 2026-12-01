import { apiClient } from '@/api/client'
import type {
  ApiResponse,
  Department,
  Designation,
  Holiday,
  LeavePolicy,
  LeaveType,
  OrganizationSettings,
  PaginatedData,
} from '@/types'

export const organizationService = {
  async listDepartments(params: { page?: number; page_size?: number; search?: string } = {}) {
    const res = await apiClient.get<ApiResponse<PaginatedData<Department>>>('/departments', { params })
    return res.data.data
  },
  async createDepartment(payload: { name: string; code: string; description?: string }) {
    const res = await apiClient.post<ApiResponse<Department>>('/departments', payload)
    return res.data.data
  },
  async updateDepartment(id: string, payload: Partial<{ name: string; code: string; description: string; isActive: boolean }>) {
    const res = await apiClient.put<ApiResponse<Department>>(`/departments/${id}`, payload)
    return res.data.data
  },
  async deleteDepartment(id: string) {
    await apiClient.delete(`/departments/${id}`)
  },

  async listDesignations(params: { page?: number; page_size?: number; search?: string } = {}) {
    const res = await apiClient.get<ApiResponse<PaginatedData<Designation>>>('/designations', { params })
    return res.data.data
  },
  async createDesignation(payload: { title: string; code: string; level: number; description?: string }) {
    const res = await apiClient.post<ApiResponse<Designation>>('/designations', payload)
    return res.data.data
  },
  async updateDesignation(id: string, payload: Partial<{ title: string; code: string; level: number; description: string; isActive: boolean }>) {
    const res = await apiClient.put<ApiResponse<Designation>>(`/designations/${id}`, payload)
    return res.data.data
  },
  async deleteDesignation(id: string) {
    await apiClient.delete(`/designations/${id}`)
  },

  async listLeaveTypes(params: { page?: number; page_size?: number; search?: string; is_active?: boolean } = {}) {
    const res = await apiClient.get<ApiResponse<PaginatedData<LeaveType>>>('/leave-types', { params })
    return res.data.data
  },
  async createLeaveType(payload: {
    name: string
    code: string
    description?: string
    color: string
    isPaid: boolean
    requiresDocument: boolean
    maxDaysPerYear: number
    allowHalfDay: boolean
    allowCarryForward: boolean
    maxCarryForwardDays: number
  }) {
    const res = await apiClient.post<ApiResponse<LeaveType>>('/leave-types', payload)
    return res.data.data
  },
  async updateLeaveType(id: string, payload: Record<string, unknown>) {
    const res = await apiClient.put<ApiResponse<LeaveType>>(`/leave-types/${id}`, payload)
    return res.data.data
  },
  async deleteLeaveType(id: string) {
    await apiClient.delete(`/leave-types/${id}`)
  },

  async listLeavePolicies(params: { page?: number; page_size?: number; search?: string } = {}) {
    const res = await apiClient.get<ApiResponse<PaginatedData<LeavePolicy>>>('/leave-policies', { params })
    return res.data.data
  },
  async createLeavePolicy(payload: Record<string, unknown>) {
    const res = await apiClient.post<ApiResponse<LeavePolicy>>('/leave-policies', payload)
    return res.data.data
  },
  async updateLeavePolicy(id: string, payload: Record<string, unknown>) {
    const res = await apiClient.put<ApiResponse<LeavePolicy>>(`/leave-policies/${id}`, payload)
    return res.data.data
  },

  async listHolidays(params: { page?: number; page_size?: number; year?: number; search?: string } = {}) {
    const res = await apiClient.get<ApiResponse<PaginatedData<Holiday>>>('/holidays', { params })
    return res.data.data
  },
  async createHoliday(payload: { name: string; date: string; description?: string; isRecurring?: boolean }) {
    const res = await apiClient.post<ApiResponse<Holiday>>('/holidays', payload)
    return res.data.data
  },
  async updateHoliday(id: string, payload: Record<string, unknown>) {
    const res = await apiClient.put<ApiResponse<Holiday>>(`/holidays/${id}`, payload)
    return res.data.data
  },
  async deleteHoliday(id: string) {
    await apiClient.delete(`/holidays/${id}`)
  },

  async getOrganizationSettings() {
    const res = await apiClient.get<ApiResponse<OrganizationSettings>>('/settings/organization')
    return res.data.data
  },
  async updateOrganizationSettings(payload: Partial<OrganizationSettings>) {
    const res = await apiClient.put<ApiResponse<OrganizationSettings>>('/settings/organization', payload)
    return res.data.data
  },
}
