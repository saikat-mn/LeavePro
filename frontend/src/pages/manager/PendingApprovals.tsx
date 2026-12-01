import React, { useState } from 'react'
import { Link } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { apiClient } from '@/api/client'
import type { ApiResponse } from '@/types'
import { useToast } from '@/context/ToastContext'

interface PendingApproval {
  id: string
  employeeName: string
  employeeCode: string
  leaveTypeName: string
  startDate: string
  endDate: string
  workingDays: number
  reason: string
  submittedAt: string
}

interface RemarksModal {
  open: boolean
  id: string | null
  action: 'approve' | 'reject'
}

const PendingApprovals: React.FC = () => {
  const { showToast } = useToast()
  const queryClient = useQueryClient()
  const [page, setPage] = useState(1)
  const [modal, setModal] = useState<RemarksModal>({ open: false, id: null, action: 'approve' })
  const [remarks, setRemarks] = useState('')

  const { data, isLoading, isError } = useQuery({
    queryKey: ['approvals', 'pending', page],
    queryFn: async () => {
      const res = await apiClient.get<ApiResponse<{
        items: PendingApproval[]
        meta: { total: number; page: number; totalPages: number }
      }>>(`/approvals/pending?page=${page}&page_size=10`)
      return res.data.data
    },
  })

  const approveMutation = useMutation({
    mutationFn: async ({ id, remarks }: { id: string; remarks: string }) => {
      await apiClient.post(`/approvals/${id}/approve`, { remarks })
    },
    onSuccess: () => {
      showToast('Request approved successfully', 'success')
      queryClient.invalidateQueries({ queryKey: ['approvals'] })
      closeModal()
    },
    onError: (err: any) => showToast(err?.response?.data?.message ?? 'Failed to approve', 'error'),
  })

  const rejectMutation = useMutation({
    mutationFn: async ({ id, remarks }: { id: string; remarks: string }) => {
      await apiClient.post(`/approvals/${id}/reject`, { remarks })
    },
    onSuccess: () => {
      showToast('Request rejected', 'success')
      queryClient.invalidateQueries({ queryKey: ['approvals'] })
      closeModal()
    },
    onError: (err: any) => showToast(err?.response?.data?.message ?? 'Failed to reject', 'error'),
  })

  const openModal = (id: string, action: 'approve' | 'reject') => {
    setModal({ open: true, id, action })
    setRemarks('')
  }

  const closeModal = () => {
    setModal({ open: false, id: null, action: 'approve' })
    setRemarks('')
  }

  const handleConfirm = () => {
    if (!modal.id) return
    if (modal.action === 'approve') {
      approveMutation.mutate({ id: modal.id, remarks })
    } else {
      if (!remarks.trim()) {
        showToast('Remarks are required for rejection', 'error')
        return
      }
      rejectMutation.mutate({ id: modal.id, remarks })
    }
  }

  const isMutating = approveMutation.isPending || rejectMutation.isPending

  return (
    <div className="max-w-6xl mx-auto py-8 px-4">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold text-slate-800">Pending Approvals</h1>
          {data?.meta?.total !== undefined && (
            <p className="text-slate-500 text-sm mt-0.5">{data.meta.total} request{data.meta.total !== 1 ? 's' : ''} awaiting your action</p>
          )}
        </div>
      </div>

      <div className="bg-white rounded-xl shadow-sm border border-slate-200 overflow-hidden">
        {isLoading ? (
          <div className="p-10 text-center">
            <div className="inline-block w-8 h-8 border-4 border-indigo-600 border-t-transparent rounded-full animate-spin" />
            <p className="mt-2 text-slate-500 text-sm">Loading approvals...</p>
          </div>
        ) : isError ? (
          <div className="p-8 text-center text-red-500">Failed to load pending approvals.</div>
        ) : !data?.items?.length ? (
          <div className="p-16 text-center">
            <svg className="mx-auto mb-3 w-12 h-12 text-green-300" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
            <p className="text-slate-500">No pending approvals. All caught up!</p>
          </div>
        ) : (
          <table className="w-full text-sm">
            <thead className="bg-slate-50 border-b border-slate-200">
              <tr>
                <th className="text-left px-5 py-3 text-slate-600 font-medium">Employee</th>
                <th className="text-left px-5 py-3 text-slate-600 font-medium">Leave Type</th>
                <th className="text-left px-5 py-3 text-slate-600 font-medium">Dates</th>
                <th className="text-left px-5 py-3 text-slate-600 font-medium">Duration</th>
                <th className="text-left px-5 py-3 text-slate-600 font-medium">Submitted</th>
                <th className="text-left px-5 py-3 text-slate-600 font-medium">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {data.items.map((item) => (
                <tr key={item.id} className="hover:bg-slate-50 transition-colors">
                  <td className="px-5 py-3">
                    <div className="font-medium text-slate-800">{item.employeeName}</div>
                    <div className="text-xs text-slate-400">{item.employeeCode}</div>
                  </td>
                  <td className="px-5 py-3 text-slate-700">{item.leaveTypeName}</td>
                  <td className="px-5 py-3 text-slate-600">
                    {new Date(item.startDate).toLocaleDateString()} – {new Date(item.endDate).toLocaleDateString()}
                  </td>
                  <td className="px-5 py-3 text-slate-600">{item.workingDays} day{item.workingDays !== 1 ? 's' : ''}</td>
                  <td className="px-5 py-3 text-slate-500 text-xs">{new Date(item.submittedAt).toLocaleDateString()}</td>
                  <td className="px-5 py-3">
                    <div className="flex items-center gap-2">
                      <Link to={`/manager/approvals/${item.id}`} className="text-indigo-600 hover:text-indigo-800 text-xs font-medium">
                        Details
                      </Link>
                      <button
                        onClick={() => openModal(item.id, 'approve')}
                        className="px-2.5 py-1 bg-green-100 text-green-700 rounded text-xs font-medium hover:bg-green-200"
                      >
                        Approve
                      </button>
                      <button
                        onClick={() => openModal(item.id, 'reject')}
                        className="px-2.5 py-1 bg-red-100 text-red-700 rounded text-xs font-medium hover:bg-red-200"
                      >
                        Reject
                      </button>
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
          <span>Page {page} of {data.meta.totalPages}</span>
          <div className="flex gap-2">
            <button onClick={() => setPage((p) => Math.max(1, p - 1))} disabled={page === 1}
              className="px-3 py-1 rounded border border-slate-300 disabled:opacity-40 hover:bg-slate-50">Previous</button>
            <button onClick={() => setPage((p) => Math.min(data.meta.totalPages, p + 1))} disabled={page === data.meta.totalPages}
              className="px-3 py-1 rounded border border-slate-300 disabled:opacity-40 hover:bg-slate-50">Next</button>
          </div>
        </div>
      )}

      {/* Remarks Modal */}
      {modal.open && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50">
          <div className="bg-white rounded-xl shadow-xl p-6 w-full max-w-md mx-4">
            <h3 className="text-lg font-semibold text-slate-800 mb-1">
              {modal.action === 'approve' ? '✅ Approve' : '❌ Reject'} Request
            </h3>
            <p className="text-slate-500 text-sm mb-4">
              {modal.action === 'reject' ? 'Remarks are required for rejection.' : 'Optionally add remarks.'}
            </p>
            <textarea
              value={remarks}
              onChange={(e) => setRemarks(e.target.value)}
              rows={3}
              placeholder={modal.action === 'reject' ? 'Reason for rejection (required)...' : 'Remarks (optional)...'}
              className="w-full border border-slate-300 rounded-lg px-3 py-2 text-slate-800 text-sm focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 outline-none resize-none"
            />
            <div className="flex gap-3 mt-4">
              <button onClick={closeModal} className="flex-1 border border-slate-300 text-slate-700 rounded-lg py-2 text-sm font-medium hover:bg-slate-50">
                Cancel
              </button>
              <button
                onClick={handleConfirm}
                disabled={isMutating}
                className={`flex-1 text-white rounded-lg py-2 text-sm font-medium disabled:opacity-50 ${
                  modal.action === 'approve' ? 'bg-green-600 hover:bg-green-700' : 'bg-red-600 hover:bg-red-700'
                }`}
              >
                {isMutating ? 'Processing...' : modal.action === 'approve' ? 'Approve' : 'Reject'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

export default PendingApprovals
