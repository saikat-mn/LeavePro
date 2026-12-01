import React, { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { apiClient } from '@/api/client'
import type { ApiResponse } from '@/types'

interface ApprovalHistoryItem {
  id: string
  employeeName: string
  employeeCode: string
  leaveTypeName: string
  startDate: string
  endDate: string
  workingDays: number
  action: 'APPROVED' | 'REJECTED'
  remarks?: string
  actionDate: string
}

const ApprovalHistory: React.FC = () => {
  const [page, setPage] = useState(1)

  const { data, isLoading, isError } = useQuery({
    queryKey: ['approvals', 'history', page],
    queryFn: async () => {
      const res = await apiClient.get<ApiResponse<{
        items: ApprovalHistoryItem[]
        meta: { total: number; page: number; totalPages: number }
      }>>(`/approvals/history?page=${page}&page_size=15`)
      return res.data.data
    },
  })

  return (
    <div className="max-w-6xl mx-auto py-8 px-4">
      <h1 className="text-2xl font-bold text-slate-800 mb-6">Approval History</h1>

      <div className="bg-white rounded-xl shadow-sm border border-slate-200 overflow-hidden">
        {isLoading ? (
          <div className="p-10 text-center">
            <div className="inline-block w-8 h-8 border-4 border-indigo-600 border-t-transparent rounded-full animate-spin" />
          </div>
        ) : isError ? (
          <div className="p-8 text-center text-red-500">Failed to load approval history.</div>
        ) : !data?.items?.length ? (
          <div className="p-12 text-center text-slate-400">No approval history found.</div>
        ) : (
          <table className="w-full text-sm">
            <thead className="bg-slate-50 border-b border-slate-200">
              <tr>
                <th className="text-left px-5 py-3 text-slate-600 font-medium">Employee</th>
                <th className="text-left px-5 py-3 text-slate-600 font-medium">Leave Type</th>
                <th className="text-left px-5 py-3 text-slate-600 font-medium">Dates</th>
                <th className="text-left px-5 py-3 text-slate-600 font-medium">Days</th>
                <th className="text-left px-5 py-3 text-slate-600 font-medium">Decision</th>
                <th className="text-left px-5 py-3 text-slate-600 font-medium">Remarks</th>
                <th className="text-left px-5 py-3 text-slate-600 font-medium">Date</th>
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
                  <td className="px-5 py-3 text-slate-600">{item.workingDays}</td>
                  <td className="px-5 py-3">
                    <span className={`px-2.5 py-0.5 rounded-full text-xs font-medium ${
                      item.action === 'APPROVED' ? 'bg-green-100 text-green-700' : 'bg-red-100 text-red-700'
                    }`}>
                      {item.action.charAt(0) + item.action.slice(1).toLowerCase()}
                    </span>
                  </td>
                  <td className="px-5 py-3 text-slate-500 text-xs max-w-xs truncate">{item.remarks ?? '—'}</td>
                  <td className="px-5 py-3 text-slate-500">{new Date(item.actionDate).toLocaleDateString()}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      {data && data.meta.totalPages > 1 && (
        <div className="flex items-center justify-between mt-4 text-sm text-slate-600">
          <span>{data.meta.total} total</span>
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

export default ApprovalHistory
