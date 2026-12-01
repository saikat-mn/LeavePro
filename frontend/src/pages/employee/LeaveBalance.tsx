import React, { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { apiClient } from '@/api/client'
import type { ApiResponse } from '@/types'

interface LeaveBalance {
  leaveTypeId: string
  leaveTypeName: string
  leaveTypeCode: string
  allocated: number
  used: number
  pending: number
  available: number
  carriedOver?: number
}

interface BalanceHistory {
  id: string
  leaveTypeName: string
  changeType: string
  changeAmount: number
  balanceAfter: number
  note?: string
  createdAt: string
}

const LeaveBalance: React.FC = () => {
  const currentYear = new Date().getFullYear()
  const [year, setYear] = useState(currentYear)

  const { data: balances, isLoading, isError } = useQuery({
    queryKey: ['balances', 'me', year],
    queryFn: async () => {
      const res = await apiClient.get<ApiResponse<{ items: LeaveBalance[] }>>(`/balances/me?year=${year}`)
      return res.data.data?.items ?? []
    },
  })

  const { data: history, isLoading: histLoading } = useQuery({
    queryKey: ['balance-history', year],
    queryFn: async () => {
      const res = await apiClient.get<ApiResponse<{ items: BalanceHistory[] }>>(`/balances/me/history?year=${year}`)
      return res.data.data?.items ?? []
    },
  })

  const years = Array.from({ length: 5 }, (_, i) => currentYear - 2 + i)

  return (
    <div className="max-w-5xl mx-auto py-8 px-4">
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-bold text-slate-800">Leave Balance</h1>
        <select
          value={year}
          onChange={(e) => setYear(Number(e.target.value))}
          className="border border-slate-300 rounded-lg px-3 py-2 text-slate-700 text-sm focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 outline-none"
        >
          {years.map((y) => (
            <option key={y} value={y}>{y}</option>
          ))}
        </select>
      </div>

      {/* Balance Cards */}
      {isLoading ? (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4 mb-8">
          {[1, 2, 3].map((i) => (
            <div key={i} className="bg-white rounded-xl border border-slate-200 p-6 animate-pulse">
              <div className="h-5 bg-slate-200 rounded mb-4 w-1/2" />
              <div className="grid grid-cols-2 gap-3">
                {[1,2,3,4].map(j => <div key={j} className="h-10 bg-slate-100 rounded" />)}
              </div>
            </div>
          ))}
        </div>
      ) : isError ? (
        <div className="text-center text-red-500 py-8">Failed to load balances.</div>
      ) : !balances?.length ? (
        <div className="text-center text-slate-400 py-12">No leave balances found for {year}.</div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4 mb-8">
          {balances.map((balance) => {
            const pct = balance.allocated > 0 ? Math.round(((balance.used + balance.pending) / balance.allocated) * 100) : 0
            return (
              <div key={balance.leaveTypeId} className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm hover:shadow-md transition-shadow">
                <div className="flex items-center justify-between mb-4">
                  <h3 className="font-semibold text-slate-800">{balance.leaveTypeName}</h3>
                  <span className="text-xs bg-slate-100 text-slate-500 px-2 py-0.5 rounded font-mono">{balance.leaveTypeCode}</span>
                </div>
                <div className="grid grid-cols-2 gap-3 mb-4">
                  <StatBox label="Allocated" value={balance.allocated} color="text-slate-700" />
                  <StatBox label="Used" value={balance.used} color="text-red-600" />
                  <StatBox label="Pending" value={balance.pending} color="text-amber-600" />
                  <StatBox label="Available" value={balance.available} color="text-green-600" />
                </div>
                {/* Progress Bar */}
                <div>
                  <div className="flex justify-between text-xs text-slate-500 mb-1">
                    <span>Consumed</span>
                    <span>{pct}%</span>
                  </div>
                  <div className="w-full h-2 bg-slate-100 rounded-full overflow-hidden">
                    <div
                      className={`h-full rounded-full transition-all ${pct > 80 ? 'bg-red-500' : pct > 50 ? 'bg-amber-400' : 'bg-indigo-500'}`}
                      style={{ width: `${Math.min(100, pct)}%` }}
                    />
                  </div>
                </div>
                {(balance.carriedOver ?? 0) > 0 && (
                  <p className="mt-2 text-xs text-indigo-600">+{balance.carriedOver} carried over from last year</p>
                )}
              </div>
            )
          })}
        </div>
      )}

      {/* History Table */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="px-6 py-4 border-b border-slate-200">
          <h2 className="font-semibold text-slate-700">Balance History</h2>
        </div>
        {histLoading ? (
          <div className="p-6 text-center">
            <div className="inline-block w-6 h-6 border-4 border-indigo-600 border-t-transparent rounded-full animate-spin" />
          </div>
        ) : !history?.length ? (
          <div className="p-6 text-center text-slate-400 text-sm">No history found for {year}.</div>
        ) : (
          <table className="w-full text-sm">
            <thead className="bg-slate-50 border-b border-slate-200">
              <tr>
                <th className="text-left px-5 py-3 text-slate-600 font-medium">Leave Type</th>
                <th className="text-left px-5 py-3 text-slate-600 font-medium">Change Type</th>
                <th className="text-left px-5 py-3 text-slate-600 font-medium">Amount</th>
                <th className="text-left px-5 py-3 text-slate-600 font-medium">Balance After</th>
                <th className="text-left px-5 py-3 text-slate-600 font-medium">Note</th>
                <th className="text-left px-5 py-3 text-slate-600 font-medium">Date</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {history.map((h) => (
                <tr key={h.id} className="hover:bg-slate-50">
                  <td className="px-5 py-3 font-medium text-slate-800">{h.leaveTypeName}</td>
                  <td className="px-5 py-3 text-slate-600">{h.changeType}</td>
                  <td className={`px-5 py-3 font-medium ${h.changeAmount >= 0 ? 'text-green-600' : 'text-red-600'}`}>
                    {h.changeAmount >= 0 ? '+' : ''}{h.changeAmount}
                  </td>
                  <td className="px-5 py-3 text-slate-700">{h.balanceAfter}</td>
                  <td className="px-5 py-3 text-slate-500 text-xs">{h.note ?? '—'}</td>
                  <td className="px-5 py-3 text-slate-500">{new Date(h.createdAt).toLocaleDateString()}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  )
}

const StatBox: React.FC<{ label: string; value: number; color: string }> = ({ label, value, color }) => (
  <div className="bg-slate-50 rounded-lg p-3 text-center">
    <div className={`text-2xl font-bold ${color}`}>{value}</div>
    <div className="text-xs text-slate-500 mt-0.5">{label}</div>
  </div>
)

export default LeaveBalance
