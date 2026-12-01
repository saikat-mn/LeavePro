import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useAllLeaves } from '@/hooks/useLeaves'
import { useApproveLeave, useRejectLeave } from '@/hooks/useApprovals'
import { useToast } from '@/context/ToastContext'
import { extractErrorMessage, formatDate } from '@/lib/utils'
import StatusBadge from '@/components/ui/StatusBadge'
import { Check, X, Eye, Search } from 'lucide-react'
import type { LeaveStatus } from '@/types'

export default function HRLeaveRequests() {
  const { toast } = useToast()
  const [page, setPage] = useState(1)
  const [status, setStatus] = useState<LeaveStatus | ''>('')
  const [search, setSearch] = useState('')
  const [rejectId, setRejectId] = useState<string | null>(null)
  const [remarks, setRemarks] = useState('')

  const { data, isLoading, isError } = useAllLeaves({
    page,
    page_size: 10,
    status: status || undefined,
    search: search || undefined,
  })

  const approveMut = useApproveLeave()
  const rejectMut = useRejectLeave()

  const handleApprove = async (id: string) => {
    try {
      await approveMut.mutateAsync({ id, remarks: 'Approved by HR' })
      toast({ title: 'Leave request approved', variant: 'success' })
    } catch (err) {
      toast({ title: 'Approval failed', description: extractErrorMessage(err), variant: 'error' })
    }
  }

  const handleReject = async () => {
    if (!rejectId || !remarks.trim()) return
    try {
      await rejectMut.mutateAsync({ id: rejectId, remarks: remarks.trim() })
      toast({ title: 'Leave request rejected', variant: 'success' })
      setRejectId(null)
      setRemarks('')
    } catch (err) {
      toast({ title: 'Rejection failed', description: extractErrorMessage(err), variant: 'error' })
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-slate-900">All Leave Requests</h2>
        <p className="text-slate-500 mt-1">Review and manage leave requests across the organization.</p>
      </div>

      <div className="bg-white rounded-xl border border-slate-200 p-4 flex flex-wrap gap-3">
        <div className="relative flex-1 min-w-[200px]">
          <Search className="h-4 w-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            value={search}
            onChange={(e) => { setSearch(e.target.value); setPage(1) }}
            placeholder="Search employee or reason..."
            className="w-full rounded-lg border border-slate-300 pl-9 pr-3 py-2 text-sm"
          />
        </div>
        <select
          value={status}
          onChange={(e) => { setStatus(e.target.value as LeaveStatus | ''); setPage(1) }}
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm bg-white"
        >
          <option value="">All Statuses</option>
          <option value="PENDING">Pending</option>
          <option value="APPROVED">Approved</option>
          <option value="REJECTED">Rejected</option>
          <option value="CANCELLED">Cancelled</option>
        </select>
      </div>

      <div className="bg-white rounded-xl border border-slate-200 overflow-hidden">
        {isLoading ? (
          <div className="p-8 text-center text-sm text-slate-500">Loading leave requests...</div>
        ) : isError ? (
          <div className="p-8 text-center text-sm text-red-600">Failed to load leave requests.</div>
        ) : !data?.items.length ? (
          <div className="p-8 text-center text-sm text-slate-500">No leave requests found.</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead className="bg-slate-50 text-slate-600 font-medium border-b border-slate-200">
                <tr>
                  <th className="px-4 py-3">Employee</th>
                  <th className="px-4 py-3">Leave Type</th>
                  <th className="px-4 py-3">Dates</th>
                  <th className="px-4 py-3">Days</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {data.items.map((req) => (
                  <tr key={req.id} className="hover:bg-slate-50">
                    <td className="px-4 py-3">
                      <p className="font-medium text-slate-900">
                        {req.employee ? `${req.employee.firstName} ${req.employee.lastName}` : req.employeeId}
                      </p>
                      <p className="text-xs text-slate-500">{req.employee?.departmentName ?? ''}</p>
                    </td>
                    <td className="px-4 py-3 text-slate-700">{req.leaveType?.name ?? req.leaveTypeId}</td>
                    <td className="px-4 py-3 text-slate-700">
                      {formatDate(req.startDate)} – {formatDate(req.endDate)}
                    </td>
                    <td className="px-4 py-3 font-medium">{req.totalDays}</td>
                    <td className="px-4 py-3">
                      <StatusBadge status={req.status} />
                    </td>
                    <td className="px-4 py-3 text-right space-x-2">
                      <Link
                        to={`/employee/requests/${req.id}`}
                        className="inline-flex items-center gap-1 rounded border border-slate-200 px-2.5 py-1 text-xs text-slate-700 hover:bg-slate-100"
                      >
                        <Eye className="h-3.5 w-3.5" /> View
                      </Link>
                      {req.status === 'PENDING' && (
                        <>
                          <button
                            type="button"
                            onClick={() => handleApprove(req.id)}
                            disabled={approveMut.isPending}
                            className="inline-flex items-center gap-1 rounded border border-emerald-200 px-2.5 py-1 text-xs text-emerald-700 hover:bg-emerald-50"
                          >
                            <Check className="h-3.5 w-3.5" /> Approve
                          </button>
                          <button
                            type="button"
                            onClick={() => setRejectId(req.id)}
                            className="inline-flex items-center gap-1 rounded border border-red-200 px-2.5 py-1 text-xs text-red-700 hover:bg-red-50"
                          >
                            <X className="h-3.5 w-3.5" /> Reject
                          </button>
                        </>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {data && data.meta.total_pages > 1 && (
          <div className="flex items-center justify-between px-4 py-3 border-t border-slate-200 text-sm">
            <span className="text-slate-500">Page {data.meta.page} of {data.meta.total_pages}</span>
            <div className="flex gap-2">
              <button type="button" disabled={page <= 1} onClick={() => setPage((p) => p - 1)} className="rounded border px-3 py-1 disabled:opacity-50">Prev</button>
              <button type="button" disabled={page >= data.meta.total_pages} onClick={() => setPage((p) => p + 1)} className="rounded border px-3 py-1 disabled:opacity-50">Next</button>
            </div>
          </div>
        )}
      </div>

      {rejectId && (
        <div className="fixed inset-0 bg-black/40 flex items-center justify-center p-4 z-50">
          <div className="bg-white rounded-xl max-w-md w-full p-6 space-y-4">
            <h3 className="text-lg font-semibold text-slate-900">Reject Leave Request</h3>
            <textarea
              rows={3}
              value={remarks}
              onChange={(e) => setRemarks(e.target.value)}
              placeholder="Enter mandatory rejection reason..."
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
            <div className="flex justify-end gap-2">
              <button type="button" onClick={() => { setRejectId(null); setRemarks('') }} className="rounded-lg border px-4 py-2 text-sm">
                Cancel
              </button>
              <button
                type="button"
                disabled={!remarks.trim() || rejectMut.isPending}
                onClick={handleReject}
                className="rounded-lg bg-red-600 px-4 py-2 text-sm font-semibold text-white hover:bg-red-700 disabled:opacity-60"
              >
                Confirm Reject
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
