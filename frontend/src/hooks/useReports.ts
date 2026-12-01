import { useQuery } from '@tanstack/react-query'
import { reportService } from '@/services/reportService'

export function useDashboardStats(rolePath: 'employee' | 'manager' | 'hr' | 'admin') {
  return useQuery({
    queryKey: ['dashboard', rolePath],
    queryFn: () => reportService.getDashboard(rolePath),
  })
}

export function useMonthlyReport(year: number) {
  return useQuery({
    queryKey: ['reports', 'monthly', year],
    queryFn: () => reportService.monthly(year),
  })
}

export function useDepartmentReport(year: number) {
  return useQuery({
    queryKey: ['reports', 'department', year],
    queryFn: () => reportService.department(year),
  })
}

export function useEmployeeReport(year: number) {
  return useQuery({
    queryKey: ['reports', 'employee', year],
    queryFn: () => reportService.employee(year),
  })
}

export function useLeaveTypeReport(year: number) {
  return useQuery({
    queryKey: ['reports', 'leaveTypes', year],
    queryFn: () => reportService.leaveTypes(year),
  })
}
