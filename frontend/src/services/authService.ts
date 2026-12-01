import { apiClient } from '@/api/client'
import type { ApiResponse, AuthUser, TokenResponse } from '@/types'

export const authService = {
  async login(payload: { email: string; password: string }) {
    const res = await apiClient.post<ApiResponse<TokenResponse>>('/auth/login', payload)
    return res.data.data
  },
  async refresh() {
    const res = await apiClient.post<ApiResponse<TokenResponse>>('/auth/refresh', {})
    return res.data.data
  },
  async logout() {
    await apiClient.post('/auth/logout', {})
  },
  async me() {
    const res = await apiClient.get<ApiResponse<AuthUser>>('/auth/me')
    return res.data.data
  },
  async forgotPassword(email: string) {
    const res = await apiClient.post<ApiResponse<{ message: string }>>('/auth/forgot-password', { email })
    return res.data.data
  },
  async resetPassword(payload: { token: string; newPassword: string }) {
    const res = await apiClient.post<ApiResponse<{ message: string }>>('/auth/reset-password', payload)
    return res.data.data
  },
  async changePassword(payload: { currentPassword: string; newPassword: string }) {
    const res = await apiClient.post<ApiResponse<{ message: string }>>('/auth/change-password', payload)
    return res.data.data
  },
}
