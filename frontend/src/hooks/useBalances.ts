import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { balanceService } from '@/services/balanceService'

export function useMyBalances(leaveYear?: number) {
  return useQuery({
    queryKey: ['balances', 'me', leaveYear],
    queryFn: () => balanceService.me(leaveYear),
  })
}

export function useAllBalances(params: { page?: number; page_size?: number; leave_year?: number; search?: string } = {}) {
  return useQuery({
    queryKey: ['balances', 'all', params],
    queryFn: () => balanceService.listAll(params),
  })
}

export function useEmployeeBalances(employeeId?: string, leaveYear?: number) {
  return useQuery({
    queryKey: ['balances', 'employee', employeeId, leaveYear],
    queryFn: () => balanceService.byEmployee(employeeId!, leaveYear),
    enabled: Boolean(employeeId),
  })
}

export function useBalanceHistory(params: { employee_id?: string; page?: number; page_size?: number } = {}) {
  return useQuery({
    queryKey: ['balances', 'history', params],
    queryFn: () => balanceService.history(params),
  })
}

export function useAllocateBalance() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: balanceService.allocate,
    onSuccess: () => qc.invalidateQueries({ queryKey: ['balances'] }),
  })
}

export function useAdjustBalance() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: balanceService.adjust,
    onSuccess: () => qc.invalidateQueries({ queryKey: ['balances'] }),
  })
}
