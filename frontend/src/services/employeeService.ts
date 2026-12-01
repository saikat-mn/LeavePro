import { apiClient } from '@/api/client'
import type { ApiResponse, Employee, EmploymentStatus, PaginatedData, UserRole } from '@/types'

export interface EmployeeListParams {
  page?: number
  page_size?: number
  search?: string
  department_id?: string
  designation_id?: string
  employment_status?: EmploymentStatus
  is_active?: boolean
  sort_by?: string
  sort_order?: 'asc' | 'desc'
}

export interface CreateEmployeeInput {
  email: string
  password: string
  role: UserRole
  employeeCode: string
  firstName: string
  lastName: string
  phone?: string
  emergencyContact?: string
  address?: string
  dateOfJoining: string
  departmentId: string
  designationId: string
  managerId?: string | null
}

export interface UpdateEmployeeInput {
  firstName?: string
  lastName?: string
  phone?: string
  emergencyContact?: string
  address?: string
  dateOfJoining?: string
  employmentStatus?: EmploymentStatus
  departmentId?: string
  designationId?: string
  managerId?: string | null
  role?: UserRole
}

export const employeeService = {
  async list(params: EmployeeListParams = {}) {
    const res = await apiClient.get<ApiResponse<PaginatedData<Employee>>>('/employees', { params })
    return res.data.data
  },
  async getById(id: string) {
    const res = await apiClient.get<ApiResponse<Employee>>(`/employees/${id}`)
    return res.data.data
  },
  async getMe() {
    const res = await apiClient.get<ApiResponse<Employee>>('/employees/me')
    return res.data.data
  },
  async updateMe(payload: { phone?: string; emergencyContact?: string; address?: string }) {
    const res = await apiClient.put<ApiResponse<Employee>>('/employees/me', payload)
    return res.data.data
  },
  async create(payload: CreateEmployeeInput) {
    const res = await apiClient.post<ApiResponse<Employee>>('/employees', payload)
    return res.data.data
  },
  async update(id: string, payload: UpdateEmployeeInput) {
    const res = await apiClient.put<ApiResponse<Employee>>(`/employees/${id}`, payload)
    return res.data.data
  },
  async updateStatus(id: string, payload: { isActive?: boolean; employmentStatus?: EmploymentStatus }) {
    const res = await apiClient.patch<ApiResponse<Employee>>(`/employees/${id}/status`, payload)
    return res.data.data
  },
}
