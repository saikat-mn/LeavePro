import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { userService } from '@/services/userService'
import type { UserRole } from '@/types'

export function useUsers(params: { page?: number; page_size?: number; search?: string; role?: UserRole } = {}) {
  return useQuery({
    queryKey: ['users', params],
    queryFn: () => userService.list(params),
  })
}

export function useCreateUser() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: userService.create,
    onSuccess: () => qc.invalidateQueries({ queryKey: ['users'] }),
  })
}

export function useUpdateUserRole() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({ id, role }: { id: string; role: UserRole }) => userService.updateRole(id, role),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['users'] }),
  })
}

export function useUpdateUserStatus() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({ id, isActive }: { id: string; isActive: boolean }) => userService.updateStatus(id, isActive),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['users'] }),
  })
}

export function useAuditLogs(params: { page?: number; page_size?: number; search?: string; entity_type?: string; action?: string } = {}) {
  return useQuery({
    queryKey: ['auditLogs', params],
    queryFn: () => userService.listAuditLogs(params),
  })
}
