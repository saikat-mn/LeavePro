import React, { useState } from 'react'
import { Link } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { apiClient } from '@/api/client'
import type { ApiResponse } from '@/types'

type StatusFilter = 'ALL' | 'PENDING' | 'APPROVED' | 'REJECTED' | 'CANCELLED'

interface TeamRequest {
  id: string
  employeeName: string
  employeeCode: string
  leaveTypeName: string
  startDate: string
  endDate: string
  workingDays: number
  status: 'PENDING' | 'APPROVED' | 'REJECTED' | 'CANCELLED'
  submittedAt: string
}

const STATUS_COLORS: Record<string, string> = {
  PENDING: 'bg-amber-100 text-amber-700',
  APPROVED: 'bg-green-100 text-green-700',
  REJECTED: 'bg-red-100 text-red-700',
  CANCELLED: 'bg-slate-100 text-slate-600',
}

const TeamRequests: React.FC = () => {
  const [status, setStatus] = useState<StatusFilter>('ALL')
  const [page, setPage] = useState(1)

  const { data, isLoading, isError } = useQuery({
    queryKey: ['approvals', 'team', status, page],
    queryFn: async () => {
      const params = new URLSearchParams({ page: String(page), page_size: '15' })
      if (status !== 'ALL') params.set('status', status)
      const res = await apiClient.get<ApiResponse<{
        items: TeamRequest[]
        meta: { total: number; page: number; totalPages: number }
      }>>(`/approvals/team?${params}`)
      return res.data.data
    },
  })

  return (
    <div className="max-w-6xl mx-auto py-8 px-4">
      <h1 className="text-2xl font-bold text-slate-800 mb-6">Team Requests</h1>

      {/* Filter Tabs */}
      <div className="flex gap-1 bg-slate-100 rounded-lg p-1 mb-5 w-fit">
        {(['ALL', 'PENDING', 'APPROVED', 'REJECTED', 'CANCELLED'] as StatusFilter[]).map((s) => (
          <button
            key={s}
            onClick={() => { setStatus(s); setPage(1) }}
            className={`px-4 py-1.5 rounded-md text-sm font-medium transition-colors ${
              status === s ? 'bg-white text-indigo-700 shadow-sm' : 'text-slate-600 hover:text-slate-800'
            }`}
          >
            {s.charAt(0) + s.slice(1).toLowerCase()}
          </button>
        ))}
      </div>

      <div className="bg-white rounded-xl shadow-sm border border-slate-200 overflow-hidden">
        {isLoading ? (
          <div className="p-10 text-center">
            <div className="inline-block w-8 h-8 border-4 border-indigo-600 border-t-transparent rounded-full animate-spin" />
          </div>
        ) : isError ? (
          <div className="p-8 text-center text-red-500">Failed to load team requests.</div>
        ) : !data?.items?.length ? (
          <div className="p-12 text-center text-slate-400">No requests found.</div>
        ) : (
          <table className="w-full text-sm">
            <thead className="bg-slate-50 border-b border-slate-200">
              <tr>
                <th className="text-left px-5 py-3 text-slate-600 font-medium">Employee</th>
                <th className="text-left px-5 py-3 text-slate-600 font-medium">Leave Type</th>
                <th className="text-left px-5 py-3 text-slate-600 font-medium">Dates</th>
                <th className="text-left px-5 py-3 text-slate-600 font-medium">Days</th>
                <th className="text-left px-5 py-3 text-slate-600 font-medium">Status</th>
                <th className="text-left px-5 py-3 text-slate-600 font-medium">Submitted</th>
                <th className="text-left px-5 py-3 text-slate-600 font-medium"></th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {data.items.map((req) => (
                <tr key={req.id} className="hover:bg-slate-50 transition-colors">
                  <td className="px-5 py-3">
                    <div className="font-medium text-slate-800">{req.employeeName}</div>
                    <div className="text-xs text-slate-400">{req.employeeCode}</div>
                  </td>
                  <td className="px-5 py-3 text-slate-700">{req.leaveTypeName}</td>
                  <td className="px-5 py-3 text-slate-600">
                    {new Date(req.startDate).toLocaleDateString()} – {new Date(req.endDate).toLocaleDateString()}
                  </td>
                  <td className="px-5 py-3 text-slate-600">{req.workingDays}</td>
                  <td className="px-5 py-3">
                    <span className={`px-2.5 py-0.5 rounded-full text-xs font-medium ${STATUS_COLORS[req.status]}`}>
                      {req.status.charAt(0) + req.status.slice(1).toLowerCase()}
                    </span>
                  </td>
                  <td className="px-5 py-3 text-slate-500 text-xs">{new Date(req.submittedAt).toLocaleDateString()}</td>
                  <td className="px-5 py-3">
                    {req.status === 'PENDING' ? (
                      <Link to={`/manager/approvals/${req.id}`} className="text-indigo-600 hover:text-indigo-800 text-xs font-medium">
                        Review →
                      </Link>
                    ) : (
                      <Link to={`/manager/approvals/${req.id}`} className="text-slate-500 hover:text-slate-700 text-xs">
                        View
                      </Link>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      {data && data.meta.totalPages > 1 && (
        <div className="flex items-center justify-between mt-4 text-sm text-slate-600">
          <span>{data.meta.total} total requests</span>
          <div className="flex gap-2">
            <button onClick={() => setPage((p) => Math.max(1, p - 1))} disabled={page === 1}
              className="px-3 py-1 rounded border border-slate-300 disabled:opacity-40 hover:bg-slate-50">Previous</button>
            <button onClick={() => setPage((p) => Math.min(data.meta.totalPages, p + 1))} disabled={page === data.meta.totalPages}
              className="px-3 py-1 rounded border border-slate-300 disabled:opacity-40 hover:bg-slate-50">Next</button>
          </div>
        </div>
      )}
    </div>
  )
}

export default TeamRequests
