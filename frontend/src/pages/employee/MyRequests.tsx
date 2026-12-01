import React, { useState } from 'react'
import { Link } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { apiClient } from '@/api/client'
import type { ApiResponse } from '@/types'
import { useToast } from '@/context/ToastContext'

type StatusFilter = 'ALL' | 'PENDING' | 'APPROVED' | 'REJECTED' | 'CANCELLED'

interface LeaveRequest {
  id: string
  leaveTypeName: string
  startDate: string
  endDate: string
  workingDays: number
  status: 'PENDING' | 'APPROVED' | 'REJECTED' | 'CANCELLED'
  reason: string
  createdAt: string
}

interface PaginatedResponse {
  items: LeaveRequest[]
  meta: { total: number; page: number; pageSize: number; totalPages: number }
}

const STATUS_COLORS: Record<string, string> = {
  PENDING: 'bg-amber-100 text-amber-700',
  APPROVED: 'bg-green-100 text-green-700',
  REJECTED: 'bg-red-100 text-red-700',
  CANCELLED: 'bg-slate-100 text-slate-600',
}

const MyRequests: React.FC = () => {
  const { showToast } = useToast()
  const queryClient = useQueryClient()
  const [statusFilter, setStatusFilter] = useState<StatusFilter>('ALL')
  const [page, setPage] = useState(1)
  const [cancelModal, setCancelModal] = useState<{ open: boolean; id: string | null }>({ open: false, id: null })
  const [cancelReason, setCancelReason] = useState('')

  const { data, isLoading, isError } = useQuery({
    queryKey: ['leaves', 'my', statusFilter, page],
    queryFn: async () => {
      const params = new URLSearchParams({ page: String(page), page_size: '10' })
      if (statusFilter !== 'ALL') params.set('status', statusFilter)
      const res = await apiClient.get<ApiResponse<PaginatedResponse>>(`/leaves/my-requests?${params}`)
      return res.data.data
    },
  })

  const cancelMutation = useMutation({
    mutationFn: async ({ id, reason }: { id: string; reason: string }) => {
      await apiClient.post(`/leaves/${id}/cancel`, { reason })
    },
    onSuccess: () => {
      showToast('Leave request cancelled', 'success')
      queryClient.invalidateQueries({ queryKey: ['leaves'] })
      setCancelModal({ open: false, id: null })
      setCancelReason('')
    },
    onError: (err: any) => {
      showToast(err?.response?.data?.message ?? 'Failed to cancel request', 'error')
    },
  })

  const tabs: StatusFilter[] = ['ALL', 'PENDING', 'APPROVED', 'REJECTED', 'CANCELLED']

  const handleCancelConfirm = () => {
    if (!cancelModal.id) return
    cancelMutation.mutate({ id: cancelModal.id, reason: cancelReason })
  }

  return (
    <div className="py-8 px-4 max-w-6xl mx-auto">
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-bold text-slate-800">My Leave Requests</h1>
        <Link
          to="/employee/apply"
          className="bg-indigo-600 text-white px-4 py-2 rounded-lg text-sm font-medium hover:bg-indigo-700 transition-colors"
        >
          + Apply Leave
        </Link>
      </div>

      {/* Tabs */}
      <div className="flex gap-1 bg-slate-100 rounded-lg p-1 mb-6 w-fit">
        {tabs.map((tab) => (
          <button
            key={tab}
            onClick={() => { setStatusFilter(tab); setPage(1) }}
            className={`px-4 py-1.5 rounded-md text-sm font-medium transition-colors ${
              statusFilter === tab ? 'bg-white text-indigo-700 shadow-sm' : 'text-slate-600 hover:text-slate-800'
            }`}
          >
            {tab.charAt(0) + tab.slice(1).toLowerCase()}
          </button>
        ))}
      </div>

      {/* Table */}
      <div className="bg-white rounded-xl shadow-sm border border-slate-200 overflow-hidden">
        {isLoading ? (
          <div className="p-8 text-center">
            <div className="inline-block w-8 h-8 border-4 border-indigo-600 border-t-transparent rounded-full animate-spin" />
            <p className="mt-2 text-slate-500 text-sm">Loading requests...</p>
          </div>
        ) : isError ? (
          <div className="p-8 text-center text-red-500">Failed to load requests. Please try again.</div>
        ) : !data?.items?.length ? (
          <div className="p-12 text-center text-slate-400">
            <svg className="mx-auto mb-3 w-12 h-12 text-slate-300" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2" />
            </svg>
            <p>No leave requests found</p>
          </div>
        ) : (
          <table className="w-full text-sm">
            <thead className="bg-slate-50 border-b border-slate-200">
              <tr>
                <th className="text-left px-5 py-3 text-slate-600 font-medium">Leave Type</th>
                <th className="text-left px-5 py-3 text-slate-600 font-medium">Dates</th>
                <th className="text-left px-5 py-3 text-slate-600 font-medium">Duration</th>
                <th className="text-left px-5 py-3 text-slate-600 font-medium">Status</th>
                <th className="text-left px-5 py-3 text-slate-600 font-medium">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {data.items.map((req) => (
                <tr key={req.id} className="hover:bg-slate-50 transition-colors">
                  <td className="px-5 py-3 font-medium text-slate-800">{req.leaveTypeName}</td>
                  <td className="px-5 py-3 text-slate-600">
                    {new Date(req.startDate).toLocaleDateString()} – {new Date(req.endDate).toLocaleDateString()}
                  </td>
                  <td className="px-5 py-3 text-slate-600">{req.workingDays} day{req.workingDays !== 1 ? 's' : ''}</td>
                  <td className="px-5 py-3">
                    <span className={`px-2.5 py-0.5 rounded-full text-xs font-medium ${STATUS_COLORS[req.status]}`}>
                      {req.status.charAt(0) + req.status.slice(1).toLowerCase()}
                    </span>
                  </td>
                  <td className="px-5 py-3">
                    <div className="flex items-center gap-3">
                      <Link
                        to={`/employee/requests/${req.id}`}
                        className="text-indigo-600 hover:text-indigo-800 font-medium"
                      >
                        View
                      </Link>
                      {req.status === 'PENDING' && (
                        <button
                          onClick={() => setCancelModal({ open: true, id: req.id })}
                          className="text-red-500 hover:text-red-700 font-medium"
                        >
                          Cancel
                        </button>
                      )}
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      {/* Pagination */}
      {data && data.meta.totalPages > 1 && (
        <div className="flex items-center justify-between mt-4 text-sm text-slate-600">
          <span>Showing {((page - 1) * 10) + 1}–{Math.min(page * 10, data.meta.total)} of {data.meta.total}</span>
          <div className="flex gap-2">
            <button
              onClick={() => setPage((p) => Math.max(1, p - 1))}
              disabled={page === 1}
              className="px-3 py-1 rounded border border-slate-300 disabled:opacity-40 hover:bg-slate-50"
            >
              Previous
            </button>
            <button
              onClick={() => setPage((p) => Math.min(data.meta.totalPages, p + 1))}
              disabled={page === data.meta.totalPages}
              className="px-3 py-1 rounded border border-slate-300 disabled:opacity-40 hover:bg-slate-50"
            >
              Next
            </button>
          </div>
        </div>
      )}

      {/* Cancel Modal */}
      {cancelModal.open && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50">
          <div className="bg-white rounded-xl shadow-xl p-6 w-full max-w-md mx-4">
            <h3 className="text-lg font-semibold text-slate-800 mb-3">Cancel Leave Request</h3>
            <p className="text-slate-600 text-sm mb-4">Please provide a reason for cancellation.</p>
            <textarea
              value={cancelReason}
              onChange={(e) => setCancelReason(e.target.value)}
              rows={3}
              placeholder="Reason for cancellation..."
              className="w-full border border-slate-300 rounded-lg px-3 py-2 text-slate-800 focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 outline-none resize-none text-sm"
            />
            <div className="flex gap-3 mt-4">
              <button
                onClick={() => { setCancelModal({ open: false, id: null }); setCancelReason('') }}
                className="flex-1 border border-slate-300 text-slate-700 rounded-lg py-2 text-sm font-medium hover:bg-slate-50"
              >
                Back
              </button>
              <button
                onClick={handleCancelConfirm}
                disabled={!cancelReason.trim() || cancelMutation.isPending}
                className="flex-1 bg-red-600 text-white rounded-lg py-2 text-sm font-medium hover:bg-red-700 disabled:opacity-50"
              >
                {cancelMutation.isPending ? 'Cancelling...' : 'Confirm Cancel'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

export default MyRequests
