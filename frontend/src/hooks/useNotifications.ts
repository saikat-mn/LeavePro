import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { notificationService } from '@/services/notificationService'
import type { NotificationType } from '@/types'

export function useNotifications(params: { page?: number; page_size?: number; is_read?: boolean; notif_type?: NotificationType } = {}) {
  return useQuery({
    queryKey: ['notifications', 'list', params],
    queryFn: () => notificationService.list(params),
  })
}

export function useUnreadNotificationCount() {
  return useQuery({
    queryKey: ['notifications', 'unreadCount'],
    queryFn: () => notificationService.unreadCount(),
    refetchInterval: 30000,
  })
}

export function useMarkNotificationRead() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: notificationService.markRead,
    onSuccess: () => qc.invalidateQueries({ queryKey: ['notifications'] }),
  })
}

export function useMarkAllRead() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: notificationService.markAllRead,
    onSuccess: () => qc.invalidateQueries({ queryKey: ['notifications'] }),
  })
}

export function useSendAnnouncement() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: notificationService.sendAnnouncement,
    onSuccess: () => qc.invalidateQueries({ queryKey: ['notifications'] }),
  })
}
