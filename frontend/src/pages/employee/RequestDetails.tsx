import React, { useState } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { apiClient } from '@/api/client'
import type { ApiResponse } from '@/types'
import { useToast } from '@/context/ToastContext'

interface ApprovalHistory {
  id: string
  action: string
  actorName: string
  remarks?: string
  createdAt: string
}

interface LeaveRequestDetail {
  id: string
  leaveTypeName: string
  startDate: string
  endDate: string
  workingDays: number
  dayPortion: string
  status: 'PENDING' | 'APPROVED' | 'REJECTED' | 'CANCELLED'
  reason: string
  contactDuringLeave?: string
  attachmentUrl?: string
  attachmentName?: string
  createdAt: string
  approvalHistory: ApprovalHistory[]
}

const STATUS_COLORS: Record<string, string> = {
  PENDING: 'bg-amber-100 text-amber-700',
  APPROVED: 'bg-green-100 text-green-700',
  REJECTED: 'bg-red-100 text-red-700',
  CANCELLED: 'bg-slate-100 text-slate-600',
}

const RequestDetails: React.FC = () => {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const { showToast } = useToast()
  const queryClient = useQueryClient()
  const [cancelReason, setCancelReason] = useState('')
  const [showCancelForm, setShowCancelForm] = useState(false)

  const { data: request, isLoading, isError } = useQuery({
    queryKey: ['leave', id],
    queryFn: async () => {
      const res = await apiClient.get<ApiResponse<LeaveRequestDetail>>(`/leaves/${id}`)
      return res.data.data
    },
    enabled: !!id,
  })

  const cancelMutation = useMutation({
    mutationFn: async (reason: string) => {
      await apiClient.post(`/leaves/${id}/cancel`, { reason })
    },
    onSuccess: () => {
      showToast('Leave request cancelled', 'success')
      queryClient.invalidateQueries({ queryKey: ['leave', id] })
      queryClient.invalidateQueries({ queryKey: ['leaves'] })
      setShowCancelForm(false)
    },
    onError: (err: any) => {
      showToast(err?.response?.data?.message ?? 'Failed to cancel', 'error')
    },
  })

  if (isLoading) {
    return (
      <div className="flex justify-center items-center min-h-64">
        <div className="w-8 h-8 border-4 border-indigo-600 border-t-transparent rounded-full animate-spin" />
      </div>
    )
  }

  if (isError || !request) {
    return (
      <div className="max-w-2xl mx-auto py-8 px-4 text-center text-red-500">
        Failed to load request details.
        <button onClick={() => navigate(-1)} className="ml-3 text-indigo-600 underline">Go back</button>
      </div>
    )
  }

  return (
    <div className="max-w-2xl mx-auto py-8 px-4">
      <div className="flex items-center gap-3 mb-6">
        <button onClick={() => navigate(-1)} className="text-slate-500 hover:text-slate-700">
          <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 19l-7-7 7-7" />
          </svg>
        </button>
        <h1 className="text-2xl font-bold text-slate-800">Request Details</h1>
        <span className={`ml-auto px-3 py-1 rounded-full text-sm font-medium ${STATUS_COLORS[request.status]}`}>
          {request.status.charAt(0) + request.status.slice(1).toLowerCase()}
        </span>
      </div>

      <div className="bg-white rounded-xl shadow-sm border border-slate-200 p-6 space-y-5">
        <div className="grid grid-cols-2 gap-4">
          <Field label="Leave Type" value={request.leaveTypeName} />
          <Field label="Duration" value={`${request.workingDays} day${request.workingDays !== 1 ? 's' : ''}`} />
          <Field label="Start Date" value={new Date(request.startDate).toLocaleDateString()} />
          <Field label="End Date" value={new Date(request.endDate).toLocaleDateString()} />
          <Field label="Day Portion" value={request.dayPortion.replace(/_/g, ' ')} />
          <Field label="Applied On" value={new Date(request.createdAt).toLocaleDateString()} />
        </div>

        <div>
          <div className="text-xs font-medium text-slate-500 uppercase tracking-wide mb-1">Reason</div>
          <div className="text-slate-800 bg-slate-50 rounded-lg p-3 text-sm">{request.reason}</div>
        </div>

        {request.contactDuringLeave && (
          <Field label="Contact During Leave" value={request.contactDuringLeave} />
        )}

        {request.attachmentUrl && (
          <div>
            <div className="text-xs font-medium text-slate-500 uppercase tracking-wide mb-1">Attachment</div>
            <a
              href={request.attachmentUrl}
              download={request.attachmentName ?? 'attachment'}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-2 text-sm text-indigo-600 hover:text-indigo-800 font-medium"
            >
              <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
              </svg>
              {request.attachmentName ?? 'Download Attachment'}
            </a>
          </div>
        )}
      </div>

      {/* Approval History */}
      {request.approvalHistory?.length > 0 && (
        <div className="mt-6 bg-white rounded-xl shadow-sm border border-slate-200 p-6">
          <h2 className="text-base font-semibold text-slate-700 mb-4">Approval History</h2>
          <div className="space-y-4">
            {request.approvalHistory.map((h) => (
              <div key={h.id} className="flex gap-4">
                <div className="w-8 h-8 rounded-full bg-indigo-100 flex items-center justify-center flex-shrink-0">
                  <span className="text-xs font-bold text-indigo-600">{h.actorName.charAt(0)}</span>
                </div>
                <div className="flex-1">
                  <div className="flex items-center gap-2">
                    <span className="text-sm font-medium text-slate-800">{h.actorName}</span>
                    <span className={`text-xs px-2 py-0.5 rounded-full font-medium ${
                      h.action === 'APPROVED' ? 'bg-green-100 text-green-700' :
                      h.action === 'REJECTED' ? 'bg-red-100 text-red-700' :
                      'bg-slate-100 text-slate-600'
                    }`}>{h.action.charAt(0) + h.action.slice(1).toLowerCase()}</span>
                    <span className="text-xs text-slate-400 ml-auto">{new Date(h.createdAt).toLocaleString()}</span>
                  </div>
                  {h.remarks && (
                    <p className="mt-1 text-sm text-slate-600 bg-slate-50 rounded-lg px-3 py-2">{h.remarks}</p>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Cancel Action */}
      {request.status === 'PENDING' && (
        <div className="mt-6">
          {!showCancelForm ? (
            <button
              onClick={() => setShowCancelForm(true)}
              className="w-full border border-red-300 text-red-600 rounded-lg py-2.5 font-medium hover:bg-red-50 transition-colors"
            >
              Cancel This Request
            </button>
          ) : (
            <div className="bg-white rounded-xl shadow-sm border border-red-200 p-6">
              <h3 className="text-base font-semibold text-slate-800 mb-3">Cancel Request</h3>
              <textarea
                value={cancelReason}
                onChange={(e) => setCancelReason(e.target.value)}
                rows={3}
                placeholder="Reason for cancellation..."
                className="w-full border border-slate-300 rounded-lg px-3 py-2 text-slate-800 focus:ring-2 focus:ring-red-400 focus:border-red-400 outline-none resize-none text-sm mb-3"
              />
              <div className="flex gap-3">
                <button onClick={() => setShowCancelForm(false)} className="flex-1 border border-slate-300 text-slate-700 rounded-lg py-2 text-sm font-medium">
                  Back
                </button>
                <button
                  onClick={() => cancelMutation.mutate(cancelReason)}
                  disabled={!cancelReason.trim() || cancelMutation.isPending}
                  className="flex-1 bg-red-600 text-white rounded-lg py-2 text-sm font-medium hover:bg-red-700 disabled:opacity-50"
                >
                  {cancelMutation.isPending ? 'Cancelling...' : 'Confirm Cancel'}
                </button>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  )
}

const Field: React.FC<{ label: string; value: string }> = ({ label, value }) => (
  <div>
    <div className="text-xs font-medium text-slate-500 uppercase tracking-wide mb-0.5">{label}</div>
    <div className="text-slate-800 text-sm font-medium">{value}</div>
  </div>
)

export default RequestDetails
