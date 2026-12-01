import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { approvalService } from '@/services/approvalService'
import type { LeaveStatus } from '@/types'

export function usePendingApprovals(params: { page?: number; page_size?: number; search?: string } = {}) {
  return useQuery({
    queryKey: ['approvals', 'pending', params],
    queryFn: () => approvalService.pending(params),
  })
}

export function useApprovalHistory(params: { page?: number; page_size?: number; search?: string } = {}) {
  return useQuery({
    queryKey: ['approvals', 'history', params],
    queryFn: () => approvalService.history(params),
  })
}

export function useTeamRequests(params: { page?: number; page_size?: number; status?: LeaveStatus; search?: string } = {}) {
  return useQuery({
    queryKey: ['approvals', 'team', params],
    queryFn: () => approvalService.teamRequests(params),
  })
}

export function useTeamMembers(params: { page?: number; page_size?: number; search?: string } = {}) {
  return useQuery({
    queryKey: ['approvals', 'team-members', params],
    queryFn: () => approvalService.teamMembers(params),
  })
}

export function useTeamOverlaps(requestId?: string) {
  return useQuery({
    queryKey: ['approvals', 'overlaps', requestId],
    queryFn: () => approvalService.overlaps(requestId!),
    enabled: Boolean(requestId),
  })
}

export function useApproveLeave() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({ id, remarks }: { id: string; remarks?: string }) => approvalService.approve(id, remarks),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['approvals'] })
      qc.invalidateQueries({ queryKey: ['leaves'] })
      qc.invalidateQueries({ queryKey: ['balances'] })
      qc.invalidateQueries({ queryKey: ['dashboard'] })
    },
  })
}

export function useRejectLeave() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({ id, remarks }: { id: string; remarks: string }) => approvalService.reject(id, remarks),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['approvals'] })
      qc.invalidateQueries({ queryKey: ['leaves'] })
      qc.invalidateQueries({ queryKey: ['balances'] })
      qc.invalidateQueries({ queryKey: ['dashboard'] })
    },
  })
}
