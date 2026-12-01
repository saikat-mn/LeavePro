import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { employeeService, type EmployeeListParams, type UpdateEmployeeInput } from '@/services/employeeService'
import type { EmploymentStatus } from '@/types'

export function useEmployees(params: EmployeeListParams = {}) {
  return useQuery({
    queryKey: ['employees', 'list', params],
    queryFn: () => employeeService.list(params),
  })
}

export function useEmployee(id?: string) {
  return useQuery({
    queryKey: ['employees', 'detail', id],
    queryFn: () => employeeService.getById(id!),
    enabled: Boolean(id),
  })
}

export function useMyProfile() {
  return useQuery({
    queryKey: ['employees', 'me'],
    queryFn: () => employeeService.getMe(),
  })
}

export function useUpdateMyProfile() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: employeeService.updateMe,
    onSuccess: () => qc.invalidateQueries({ queryKey: ['employees', 'me'] }),
  })
}

export function useCreateEmployee() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: employeeService.create,
    onSuccess: () => qc.invalidateQueries({ queryKey: ['employees'] }),
  })
}

export function useUpdateEmployee() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: UpdateEmployeeInput }) => employeeService.update(id, data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['employees'] }),
  })
}

export function useToggleEmployeeStatus() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({ id, isActive, employmentStatus }: { id: string; isActive?: boolean; employmentStatus?: EmploymentStatus }) =>
      employeeService.updateStatus(id, { isActive, employmentStatus }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['employees'] }),
  })
}
