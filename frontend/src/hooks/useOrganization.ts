import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { organizationService } from '@/services/organizationService'
import type { OrganizationSettings } from '@/types'

export function useDepartments(params: { page?: number; page_size?: number; search?: string } = {}) {
  return useQuery({
    queryKey: ['departments', params],
    queryFn: () => organizationService.listDepartments(params),
  })
}

export function useDesignations(params: { page?: number; page_size?: number; search?: string } = {}) {
  return useQuery({
    queryKey: ['designations', params],
    queryFn: () => organizationService.listDesignations(params),
  })
}

export function useLeaveTypes(params: { page?: number; page_size?: number; search?: string; is_active?: boolean } = {}) {
  return useQuery({
    queryKey: ['leaveTypes', params],
    queryFn: () => organizationService.listLeaveTypes(params),
  })
}

export function useLeavePolicies(params: { page?: number; page_size?: number; search?: string } = {}) {
  return useQuery({
    queryKey: ['leavePolicies', params],
    queryFn: () => organizationService.listLeavePolicies(params),
  })
}

export function useHolidays(params: { page?: number; page_size?: number; year?: number; search?: string } = {}) {
  return useQuery({
    queryKey: ['holidays', params],
    queryFn: () => organizationService.listHolidays(params),
  })
}

export function useOrganizationSettings() {
  return useQuery({
    queryKey: ['orgSettings'],
    queryFn: () => organizationService.getOrganizationSettings(),
  })
}

export function useUpdateOrganizationSettings() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (payload: Partial<OrganizationSettings>) => organizationService.updateOrganizationSettings(payload),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['orgSettings'] }),
  })
}
