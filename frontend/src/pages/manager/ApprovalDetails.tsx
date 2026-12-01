import React, { useState } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { apiClient } from '@/api/client'
import type { ApiResponse } from '@/types'
import { useToast } from '@/context/ToastContext'

interface ApprovalDetail {
  id: string
  status: 'PENDING' | 'APPROVED' | 'REJECTED'
  leaveTypeName: string
  startDate: string
  endDate: string
  workingDays: number
  dayPortion: string
  reason: string
  contactDuringLeave?: string
  attachmentUrl?: string
  submittedAt: string
  employee: {
    id: string
    name: string
    code: string
    department: string
    designation: string
    email: string
    phone?: string
  }
  overlap?: {
    hasOverlap: boolean
    overlappingEmployees: string[]
  }
}

const ApprovalDetails: React.FC = () => {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const { showToast } = useToast()
  const queryClient = useQueryClient()
  const [remarks, setRemarks] = useState('')
  const [action, setAction] = useState<'approve' | 'reject' | null>(null)

  const { data: approval, isLoading, isError } = useQuery({
    queryKey: ['approval', id],
    queryFn: async () => {
      const res = await apiClient.get<ApiResponse<ApprovalDetail>>(`/approvals/${id}`)
      return res.data.data
    },
    enabled: !!id,
  })

  const approveMutation = useMutation({
    mutationFn: async (remarks: string) => {
      await apiClient.post(`/approvals/${id}/approve`, { remarks })
    },
    onSuccess: () => {
      showToast('Request approved', 'success')
      queryClient.invalidateQueries({ queryKey: ['approvals'] })
      navigate('/manager/pending-approvals')
    },
    onError: (err: any) => showToast(err?.response?.data?.message ?? 'Failed to approve', 'error'),
  })

  const rejectMutation = useMutation({
    mutationFn: async (remarks: string) => {
      await apiClient.post(`/approvals/${id}/reject`, { remarks })
    },
    onSuccess: () => {
      showToast('Request rejected', 'success')
      queryClient.invalidateQueries({ queryKey: ['approvals'] })
      navigate('/manager/pending-approvals')
    },
    onError: (err: any) => showToast(err?.response?.data?.message ?? 'Failed to reject', 'error'),
  })

  const handleAction = () => {
    if (!action) return
    if (action === 'reject' && !remarks.trim()) {
      showToast('Remarks required for rejection', 'error')
      return
    }
    if (action === 'approve') approveMutation.mutate(remarks)
    else rejectMutation.mutate(remarks)
  }

  if (isLoading) {
    return (
      <div className="flex justify-center items-center min-h-64">
        <div className="w-8 h-8 border-4 border-indigo-600 border-t-transparent rounded-full animate-spin" />
      </div>
    )
  }

  if (isError || !approval) {
    return <div className="text-center text-red-500 py-12">Failed to load approval details.</div>
  }

  const isMutating = approveMutation.isPending || rejectMutation.isPending

  return (
    <div className="max-w-3xl mx-auto py-8 px-4">
      <div className="flex items-center gap-3 mb-6">
        <button onClick={() => navigate(-1)} className="text-slate-500 hover:text-slate-700">
          <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 19l-7-7 7-7" />
          </svg>
        </button>
        <h1 className="text-2xl font-bold text-slate-800">Approval Details</h1>
        {approval.status !== 'PENDING' && (
          <span className={`ml-auto px-3 py-1 rounded-full text-sm font-medium ${
            approval.status === 'APPROVED' ? 'bg-green-100 text-green-700' : 'bg-red-100 text-red-700'
          }`}>{approval.status.charAt(0) + approval.status.slice(1).toLowerCase()}</span>
        )}
      </div>

      {/* Overlap Warning */}
      {approval.overlap?.hasOverlap && (
        <div className="mb-5 bg-amber-50 border border-amber-200 rounded-xl p-4">
          <div className="flex items-start gap-2">
            <svg className="w-5 h-5 text-amber-500 mt-0.5 flex-shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
            </svg>
            <div>
              <p className="font-medium text-amber-800 text-sm">Leave Overlap Warning</p>
              <p className="text-amber-700 text-sm mt-0.5">
                Other team members on leave during this period: {approval.overlap.overlappingEmployees.join(', ')}
              </p>
            </div>
          </div>
        </div>
      )}

      {/* Employee Info */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-6 mb-5">
        <h2 className="text-base font-semibold text-slate-700 mb-4">Employee Information</h2>
        <div className="flex items-center gap-4 mb-4">
          <div className="w-12 h-12 rounded-full bg-indigo-100 flex items-center justify-center text-indigo-700 font-bold text-lg">
            {approval.employee.name.charAt(0)}
          </div>
          <div>
            <div className="font-semibold text-slate-800">{approval.employee.name}</div>
            <div className="text-sm text-slate-500">{approval.employee.code} · {approval.employee.email}</div>
          </div>
        </div>
        <div className="grid grid-cols-2 gap-3 text-sm">
          <Field label="Department" value={approval.employee.department} />
          <Field label="Designation" value={approval.employee.designation} />
          {approval.employee.phone && <Field label="Phone" value={approval.employee.phone} />}
        </div>
      </div>

      {/* Leave Request Details */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-6 mb-5">
        <h2 className="text-base font-semibold text-slate-700 mb-4">Leave Request</h2>
        <div className="grid grid-cols-2 gap-4 text-sm mb-4">
          <Field label="Leave Type" value={approval.leaveTypeName} />
          <Field label="Duration" value={`${approval.workingDays} day${approval.workingDays !== 1 ? 's' : ''}`} />
          <Field label="Start Date" value={new Date(approval.startDate).toLocaleDateString()} />
          <Field label="End Date" value={new Date(approval.endDate).toLocaleDateString()} />
          <Field label="Day Portion" value={approval.dayPortion.replace(/_/g, ' ')} />
          <Field label="Submitted" value={new Date(approval.submittedAt).toLocaleString()} />
        </div>
        <div className="mb-3">
          <div className="text-xs font-medium text-slate-500 uppercase tracking-wide mb-1">Reason</div>
          <div className="bg-slate-50 rounded-lg px-3 py-2 text-slate-700 text-sm">{approval.reason}</div>
        </div>
        {approval.contactDuringLeave && <Field label="Contact During Leave" value={approval.contactDuringLeave} />}
        {approval.attachmentUrl && (
          <div className="mt-3">
            <a href={approval.attachmentUrl} target="_blank" rel="noopener noreferrer"
              className="text-sm text-indigo-600 hover:text-indigo-800 font-medium flex items-center gap-1">
              <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15.172 7l-6.586 6.586a2 2 0 102.828 2.828l6.414-6.586a4 4 0 00-5.656-5.656l-6.415 6.585a6 6 0 108.486 8.486L20.5 13" />
              </svg>
              View Attachment
            </a>
          </div>
        )}
      </div>

      {/* Action Panel */}
      {approval.status === 'PENDING' && (
        <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-6">
          <h2 className="text-base font-semibold text-slate-700 mb-4">Your Decision</h2>
          <div className="flex gap-3 mb-4">
            <button
              onClick={() => setAction(action === 'approve' ? null : 'approve')}
              className={`flex-1 py-2.5 rounded-lg font-medium text-sm border-2 transition-colors ${
                action === 'approve' ? 'border-green-500 bg-green-50 text-green-700' : 'border-slate-200 text-slate-700 hover:border-green-300'
              }`}
            >
              ✅ Approve
            </button>
            <button
              onClick={() => setAction(action === 'reject' ? null : 'reject')}
              className={`flex-1 py-2.5 rounded-lg font-medium text-sm border-2 transition-colors ${
                action === 'reject' ? 'border-red-500 bg-red-50 text-red-700' : 'border-slate-200 text-slate-700 hover:border-red-300'
              }`}
            >
              ❌ Reject
            </button>
          </div>
          {action && (
            <>
              <textarea
                value={remarks}
                onChange={(e) => setRemarks(e.target.value)}
                rows={3}
                placeholder={action === 'reject' ? 'Reason for rejection (required)...' : 'Remarks (optional)...'}
                className="w-full border border-slate-300 rounded-lg px-3 py-2 text-slate-800 text-sm focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 outline-none resize-none mb-3"
              />
              <button
                onClick={handleAction}
                disabled={isMutating}
                className={`w-full py-2.5 rounded-lg text-white font-medium text-sm disabled:opacity-50 transition-colors ${
                  action === 'approve' ? 'bg-green-600 hover:bg-green-700' : 'bg-red-600 hover:bg-red-700'
                }`}
              >
                {isMutating ? 'Processing...' : `Confirm ${action === 'approve' ? 'Approval' : 'Rejection'}`}
              </button>
            </>
          )}
        </div>
      )}
    </div>
  )
}

const Field: React.FC<{ label: string; value: string }> = ({ label, value }) => (
  <div>
    <div className="text-xs font-medium text-slate-500 uppercase tracking-wide mb-0.5">{label}</div>
    <div className="text-slate-800 font-medium">{value}</div>
  </div>
)

export default ApprovalDetails
