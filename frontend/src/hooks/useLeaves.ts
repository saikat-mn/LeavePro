import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { leaveService, type LeaveListParams } from '@/services/leaveService'
import type { DayPortion } from '@/types'

export function useMyLeaves(params: LeaveListParams = {}) {
  return useQuery({
    queryKey: ['leaves', 'my', params],
    queryFn: () => leaveService.myRequests(params),
  })
}

export function useAllLeaves(params: LeaveListParams = {}) {
  return useQuery({
    queryKey: ['leaves', 'all', params],
    queryFn: () => leaveService.listAll(params),
  })
}

export function useLeaveDetail(id?: string) {
  return useQuery({
    queryKey: ['leaves', 'detail', id],
    queryFn: () => leaveService.getById(id!),
    enabled: Boolean(id),
  })
}

export function useLeaveCalendar(params: { start_date?: string; end_date?: string; scope?: 'personal' | 'team' | 'org' }) {
  return useQuery({
    queryKey: ['leaves', 'calendar', params],
    queryFn: () => leaveService.calendar(params),
  })
}

export function useLeavePreview() {
  return useMutation({
    mutationFn: (payload: { startDate: string; endDate: string; dayPortion: DayPortion }) =>
      leaveService.preview(payload),
  })
}

export function useApplyLeave() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: leaveService.apply,
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['leaves'] })
      qc.invalidateQueries({ queryKey: ['balances'] })
      qc.invalidateQueries({ queryKey: ['dashboard'] })
    },
  })
}

export function useCancelLeave() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({ id, reason }: { id: string; reason?: string }) => leaveService.cancel(id, reason),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['leaves'] })
      qc.invalidateQueries({ queryKey: ['balances'] })
      qc.invalidateQueries({ queryKey: ['dashboard'] })
      qc.invalidateQueries({ queryKey: ['approvals'] })
    },
  })
}
