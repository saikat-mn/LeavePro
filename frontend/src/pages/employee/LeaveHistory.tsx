import React, { useState } from 'react'
import { Link } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { apiClient } from '@/api/client'
import type { ApiResponse } from '@/types'

interface LeaveRecord {
  id: string
  leaveTypeName: string
  startDate: string
  endDate: string
  workingDays: number
  status: 'APPROVED' | 'REJECTED'
  reason: string
  remarks?: string
  createdAt: string
}

const STATUS_COLORS: Record<string, string> = {
  APPROVED: 'bg-green-100 text-green-700',
  REJECTED: 'bg-red-100 text-red-700',
}

const LeaveHistory: React.FC = () => {
  const [search, setSearch] = useState('')
  const [statusFilter, setStatusFilter] = useState<'ALL' | 'APPROVED' | 'REJECTED'>('ALL')
  const [page, setPage] = useState(1)

  const { data, isLoading, isError } = useQuery({
    queryKey: ['leave-history', statusFilter, search, page],
    queryFn: async () => {
      const params = new URLSearchParams({ page: String(page), page_size: '15' })
      params.set('status', statusFilter === 'ALL' ? 'APPROVED,REJECTED' : statusFilter)
      if (search) params.set('search', search)
      const res = await apiClient.get<ApiResponse<{
        items: LeaveRecord[]
        meta: { total: number; page: number; totalPages: number }
      }>>(`/leaves/my?${params}`)
      return res.data.data
    },
  })

  return (
    <div className="max-w-6xl mx-auto py-8 px-4">
      <h1 className="text-2xl font-bold text-slate-800 mb-6">Leave History</h1>

      {/* Filters */}
      <div className="flex flex-wrap gap-3 mb-5">
        <div className="relative flex-1 min-w-48">
          <svg className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
          </svg>
          <input
            type="text"
            value={search}
            onChange={(e) => { setSearch(e.target.value); setPage(1) }}
            placeholder="Search by leave type or reason..."
            className="w-full pl-9 pr-3 py-2 border border-slate-300 rounded-lg text-sm text-slate-700 focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 outline-none"
          />
        </div>
        <div className="flex gap-1 bg-slate-100 rounded-lg p-1">
          {(['ALL', 'APPROVED', 'REJECTED'] as const).map((s) => (
            <button
              key={s}
              onClick={() => { setStatusFilter(s); setPage(1) }}
              className={`px-4 py-1.5 rounded-md text-sm font-medium transition-colors ${
                statusFilter === s ? 'bg-white text-indigo-700 shadow-sm' : 'text-slate-600 hover:text-slate-800'
              }`}
            >
              {s.charAt(0) + s.slice(1).toLowerCase()}
            </button>
          ))}
        </div>
      </div>

      {/* Table */}
      <div className="bg-white rounded-xl shadow-sm border border-slate-200 overflow-hidden">
        {isLoading ? (
          <div className="p-10 text-center">
            <div className="inline-block w-8 h-8 border-4 border-indigo-600 border-t-transparent rounded-full animate-spin" />
            <p className="mt-2 text-slate-500 text-sm">Loading history...</p>
          </div>
        ) : isError ? (
          <div className="p-8 text-center text-red-500">Failed to load leave history.</div>
        ) : !data?.items?.length ? (
          <div className="p-12 text-center text-slate-400">
            <svg className="mx-auto mb-3 w-12 h-12 text-slate-300" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
            <p>No leave history found</p>
          </div>
        ) : (
          <table className="w-full text-sm">
            <thead className="bg-slate-50 border-b border-slate-200">
              <tr>
                <th className="text-left px-5 py-3 text-slate-600 font-medium">Leave Type</th>
                <th className="text-left px-5 py-3 text-slate-600 font-medium">Dates</th>
                <th className="text-left px-5 py-3 text-slate-600 font-medium">Days</th>
                <th className="text-left px-5 py-3 text-slate-600 font-medium">Status</th>
                <th className="text-left px-5 py-3 text-slate-600 font-medium">Remarks</th>
                <th className="text-left px-5 py-3 text-slate-600 font-medium">Applied</th>
                <th className="text-left px-5 py-3 text-slate-600 font-medium"></th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {data.items.map((rec) => (
                <tr key={rec.id} className="hover:bg-slate-50 transition-colors">
                  <td className="px-5 py-3 font-medium text-slate-800">{rec.leaveTypeName}</td>
                  <td className="px-5 py-3 text-slate-600">
                    {new Date(rec.startDate).toLocaleDateString()} – {new Date(rec.endDate).toLocaleDateString()}
                  </td>
                  <td className="px-5 py-3 text-slate-600">{rec.workingDays}</td>
                  <td className="px-5 py-3">
                    <span className={`px-2.5 py-0.5 rounded-full text-xs font-medium ${STATUS_COLORS[rec.status]}`}>
                      {rec.status.charAt(0) + rec.status.slice(1).toLowerCase()}
                    </span>
                  </td>
                  <td className="px-5 py-3 text-slate-500 text-xs max-w-xs truncate">{rec.remarks ?? '—'}</td>
                  <td className="px-5 py-3 text-slate-500">{new Date(rec.createdAt).toLocaleDateString()}</td>
                  <td className="px-5 py-3">
                    <Link to={`/employee/my-requests/${rec.id}`} className="text-indigo-600 hover:text-indigo-800 text-xs font-medium">
                      View
                    </Link>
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
          <span>Showing {((page - 1) * 15) + 1}–{Math.min(page * 15, data.meta.total)} of {data.meta.total}</span>
          <div className="flex gap-2">
            <button onClick={() => setPage((p) => Math.max(1, p - 1))} disabled={page === 1}
              className="px-3 py-1 rounded border border-slate-300 disabled:opacity-40 hover:bg-slate-50">
              Previous
            </button>
            <button onClick={() => setPage((p) => Math.min(data.meta.totalPages, p + 1))} disabled={page === data.meta.totalPages}
              className="px-3 py-1 rounded border border-slate-300 disabled:opacity-40 hover:bg-slate-50">
              Next
            </button>
          </div>
        </div>
      )}
    </div>
  )
}

export default LeaveHistory
