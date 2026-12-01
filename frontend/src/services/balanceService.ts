import { apiClient } from '@/api/client'
import type { ApiResponse, BalanceTransaction, LeaveBalance, PaginatedData } from '@/types'

export const balanceService = {
  async me(leave_year?: number) {
    const res = await apiClient.get<ApiResponse<LeaveBalance[]>>('/balances/me', {
      params: leave_year ? { leave_year } : undefined,
    })
    return res.data.data
  },
  async listAll(params: { page?: number; page_size?: number; leave_year?: number; search?: string } = {}) {
    const res = await apiClient.get<ApiResponse<PaginatedData<LeaveBalance>>>('/balances', { params })
    return res.data.data
  },
  async byEmployee(employeeId: string, leave_year?: number) {
    const res = await apiClient.get<ApiResponse<LeaveBalance[]>>(`/balances/employee/${employeeId}`, {
      params: leave_year ? { leave_year } : undefined,
    })
    return res.data.data
  },
  async history(params: { employee_id?: string; page?: number; page_size?: number } = {}) {
    const res = await apiClient.get<ApiResponse<PaginatedData<BalanceTransaction>>>('/balances/history', { params })
    return res.data.data
  },
  async allocate(payload: {
    employeeId: string
    leaveTypeId: string
    leaveYear: number
    allocatedDays: number
    carryForwardDays: number
    reason: string
  }) {
    const res = await apiClient.post<ApiResponse<LeaveBalance>>('/balances/allocate', payload)
    return res.data.data
  },
  async adjust(payload: {
    employeeId: string
    leaveTypeId: string
    leaveYear: number
    adjustmentDelta: number
    reason: string
  }) {
    const res = await apiClient.post<ApiResponse<LeaveBalance>>('/balances/adjust', payload)
    return res.data.data
  },
}
