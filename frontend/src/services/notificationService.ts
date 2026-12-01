import { apiClient } from '@/api/client'
import type { ApiResponse, NotificationItem, NotificationType, PaginatedData } from '@/types'

export const notificationService = {
  async list(params: { page?: number; page_size?: number; is_read?: boolean; notif_type?: NotificationType } = {}) {
    const res = await apiClient.get<ApiResponse<PaginatedData<NotificationItem>>>('/notifications', { params })
    return res.data.data
  },
  async unreadCount() {
    const res = await apiClient.get<ApiResponse<{ count: number }>>('/notifications/unread-count')
    return res.data.data.count
  },
  async markRead(id: string) {
    const res = await apiClient.patch<ApiResponse<NotificationItem>>(`/notifications/${id}/read`)
    return res.data.data
  },
  async markAllRead() {
    const res = await apiClient.post<ApiResponse<{ updated: number }>>('/notifications/read-all')
    return res.data.data
  },
  async sendAnnouncement(payload: { title: string; message: string; departmentId?: string | null }) {
    const res = await apiClient.post<ApiResponse<{ message: string }>>('/notifications/announcements', payload)
    return res.data.data
  },
}
