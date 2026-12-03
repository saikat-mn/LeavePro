import axios, { type AxiosError, type InternalAxiosRequestConfig } from 'axios'
import type { ApiResponse, TokenResponse } from '@/types'

const RAW_BASE_URL = (import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1').replace(/\/+$/, '')
const BASE_URL = RAW_BASE_URL.endsWith('/api/v1') ? RAW_BASE_URL : `${RAW_BASE_URL}/api/v1`

let accessTokenMemory: string | null = null
let csrfTokenMemory: string | null = null
let onAuthFailureCallback: (() => void) | null = null

export function setAuthTokens(accessToken: string | null, csrfToken: string | null) {
  accessTokenMemory = accessToken
  csrfTokenMemory = csrfToken
}

export function getAccessToken(): string | null {
  return accessTokenMemory
}

export function getCsrfToken(): string | null {
  if (csrfTokenMemory) return csrfTokenMemory
  if (typeof document !== 'undefined') {
    const match = document.cookie.match(/(?:^|;\s*)olms_csrf_token=([^;]+)/)
    if (match) return decodeURIComponent(match[1])
  }
  return null
}

export function registerAuthFailureHandler(cb: () => void) {
  onAuthFailureCallback = cb
}

export const apiClient = axios.create({
  baseURL: BASE_URL,
  withCredentials: true,
})

apiClient.interceptors.request.use((config: InternalAxiosRequestConfig) => {
  if (accessTokenMemory) {
    config.headers.Authorization = `Bearer ${accessTokenMemory}`
  }
  const csrf = getCsrfToken()
  if (csrf) {
    config.headers['X-CSRF-Token'] = csrf
  }
  return config
})

let isRefreshing = false
let pendingQueue: Array<{
  resolve: (token: string) => void
  reject: (err: unknown) => void
}> = []

function flushQueue(err: unknown, token: string | null) {
  pendingQueue.forEach((p) => {
    if (err || !token) p.reject(err)
    else p.resolve(token)
  })
  pendingQueue = []
}

apiClient.interceptors.response.use(
  (res) => res,
  async (error: AxiosError) => {
    const original = error.config as (InternalAxiosRequestConfig & { _retry?: boolean }) | undefined
    const status = error.response?.status

    if (
      status === 401 &&
      original &&
      !original._retry &&
      !original.url?.includes('/auth/login') &&
      !original.url?.includes('/auth/refresh')
    ) {
      if (isRefreshing) {
        return new Promise((resolve, reject) => {
          pendingQueue.push({
            resolve: (token: string) => {
              original.headers.Authorization = `Bearer ${token}`
              resolve(apiClient(original))
            },
            reject,
          })
        })
      }

      original._retry = true
      isRefreshing = true
      try {
        const csrf = getCsrfToken()
        const resp = await axios.post<ApiResponse<TokenResponse>>(
          `${BASE_URL}/auth/refresh`,
          {},
          {
            withCredentials: true,
            headers: csrf ? { 'X-CSRF-Token': csrf } : {},
          }
        )
        const { accessToken, csrfToken } = resp.data.data
        setAuthTokens(accessToken, csrfToken)
        flushQueue(null, accessToken)
        original.headers.Authorization = `Bearer ${accessToken}`
        return apiClient(original)
      } catch (refreshError) {
        flushQueue(refreshError, null)
        setAuthTokens(null, null)
        if (onAuthFailureCallback) {
          onAuthFailureCallback()
        } else if (typeof window !== 'undefined' && !window.location.pathname.includes('/login')) {
          window.location.href = '/login'
        }
        return Promise.reject(refreshError)
      } finally {
        isRefreshing = false
      }
    }

    return Promise.reject(error)
  }
)
