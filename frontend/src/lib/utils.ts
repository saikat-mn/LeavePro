import { clsx, type ClassValue } from 'clsx'
import { twMerge } from 'tailwind-merge'

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs))
}

export function formatDate(dateStr?: string | null): string {
  if (!dateStr) return '—'
  const d = new Date(dateStr.includes('T') ? dateStr : `${dateStr}T00:00:00`)
  if (Number.isNaN(d.getTime())) return dateStr
  return d.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' })
}

export function formatDateTime(dateStr?: string | null): string {
  if (!dateStr) return '—'
  const d = new Date(dateStr)
  if (Number.isNaN(d.getTime())) return dateStr
  return d.toLocaleString('en-US', {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  })
}

export function extractErrorMessage(err: unknown, fallback = 'Something went wrong'): string {
  if (typeof err === 'string') return err
  if (err && typeof err === 'object') {
    const anyErr = err as {
      response?: { data?: { error?: { message?: string; details?: Array<{ message?: string }> }; detail?: string } }
      message?: string
    }
    const apiErr = anyErr.response?.data?.error
    if (apiErr?.message) {
      if (Array.isArray(apiErr.details) && apiErr.details.length > 0 && apiErr.details[0]?.message) {
        return `${apiErr.message}: ${apiErr.details[0].message}`
      }
      return apiErr.message
    }
    if (anyErr.response?.data?.detail) return anyErr.response.data.detail
    if (anyErr.message) return anyErr.message
  }
  return fallback
}
