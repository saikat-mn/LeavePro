import { apiClient } from '@/api/client'
import type {
  ApiResponse,
  DashboardStats,
  DepartmentReportRow,
  EmployeeReportRow,
  LeaveTypeReportRow,
  MonthlyReportRow,
} from '@/types'

export const reportService = {
  async getDashboard(rolePath: 'employee' | 'manager' | 'hr' | 'admin') {
    const res = await apiClient.get<ApiResponse<DashboardStats>>(`/dashboard/${rolePath}`)
    return res.data.data
  },
  async monthly(year: number) {
    const res = await apiClient.get<ApiResponse<MonthlyReportRow[]>>('/reports/monthly', { params: { year } })
    return res.data.data
  },
  async department(year: number) {
    const res = await apiClient.get<ApiResponse<DepartmentReportRow[]>>('/reports/department', { params: { year } })
    return res.data.data
  },
  async employee(year: number) {
    const res = await apiClient.get<ApiResponse<EmployeeReportRow[]>>('/reports/employee', { params: { year } })
    return res.data.data
  },
  async leaveTypes(year: number) {
    const res = await apiClient.get<ApiResponse<LeaveTypeReportRow[]>>('/reports/leave-types', { params: { year } })
    return res.data.data
  },
  async downloadExport(report: string, format: 'csv' | 'pdf', year: number) {
    const res = await apiClient.get('/reports/export', {
      params: { report, format, year },
      responseType: 'blob',
    })
    const url = window.URL.createObjectURL(res.data)
    const link = document.createElement('a')
    link.href = url
    link.setAttribute('download', `olms_${report}_${year}.${format}`)
    document.body.appendChild(link)
    link.click()
    link.remove()
    window.URL.revokeObjectURL(url)
  },
}
