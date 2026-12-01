import React from 'react'
import { Link } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { apiClient } from '@/api/client'
import type { ApiResponse } from '@/types'
import { useAuth } from '@/context/AuthContext'

interface DashboardStats {
  pendingApprovals: number
  teamSize: number
  approvedThisMonth: number
  rejectedThisMonth: number
}

interface PendingItem {
  id: string
  employeeName: string
  leaveTypeName: string
  startDate: string
  endDate: string
  workingDays: number
  submittedAt: string
}

const StatCard: React.FC<{ label: string; value: number | string; color: string; icon: React.ReactNode }> = ({ label, value, color, icon }) => (
  <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-6">
    <div className="flex items-center justify-between mb-3">
      <div className={`w-10 h-10 rounded-lg flex items-center justify-center ${color}`}>{icon}</div>
    </div>
    <div className="text-3xl font-bold text-slate-800 mb-1">{value}</div>
    <div className="text-sm text-slate-500">{label}</div>
  </div>
)

const ManagerDashboard: React.FC = () => {
  const { user } = useAuth()

  const { data: pendingData, isLoading: pendingLoading } = useQuery({
    queryKey: ['approvals', 'pending'],
    queryFn: async () => {
      const res = await apiClient.get<ApiResponse<{ items: PendingItem[]; meta: { total: number } }>>('/approvals/pending?page=1&page_size=5')
      return res.data.data
    },
  })

  const { data: stats, isLoading: statsLoading } = useQuery({
    queryKey: ['manager', 'stats'],
    queryFn: async () => {
      const res = await apiClient.get<ApiResponse<DashboardStats>>('/manager/stats')
      return res.data.data
    },
  })

  const isLoading = pendingLoading || statsLoading

  return (
    <div className="max-w-6xl mx-auto py-8 px-4">
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-slate-800">Manager Dashboard</h1>
        <p className="text-slate-500 text-sm mt-1">Welcome back, {user?.employee?.firstName ?? 'Manager'}</p>
      </div>

      {/* Stats */}
      {isLoading ? (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
          {[1, 2, 3, 4].map((i) => (
            <div key={i} className="bg-white rounded-xl border border-slate-200 p-6 animate-pulse h-32" />
          ))}
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
          <StatCard
            label="Pending Approvals"
            value={pendingData?.meta?.total ?? stats?.pendingApprovals ?? 0}
            color="bg-amber-100"
            icon={<svg className="w-5 h-5 text-amber-600" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" /></svg>}
          />
          <StatCard
            label="Team Size"
            value={stats?.teamSize ?? 0}
            color="bg-indigo-100"
            icon={<svg className="w-5 h-5 text-indigo-600" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17 20h5v-2a3 3 0 00-5.356-1.857M17 20H7m10 0v-2c0-.656-.126-1.283-.356-1.857M7 20H2v-2a3 3 0 015.356-1.857M7 20v-2c0-.656.126-1.283.356-1.857m0 0a5.002 5.002 0 019.288 0M15 7a3 3 0 11-6 0 3 3 0 016 0z" /></svg>}
          />
          <StatCard
            label="Approved This Month"
            value={stats?.approvedThisMonth ?? 0}
            color="bg-green-100"
            icon={<svg className="w-5 h-5 text-green-600" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" /></svg>}
          />
          <StatCard
            label="Rejected This Month"
            value={stats?.rejectedThisMonth ?? 0}
            color="bg-red-100"
            icon={<svg className="w-5 h-5 text-red-600" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10 14l2-2m0 0l2-2m-2 2l-2-2m2 2l2 2m7-2a9 9 0 11-18 0 9 9 0 0118 0z" /></svg>}
          />
        </div>
      )}

      {/* Quick Links */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-8">
        {[
          { to: '/manager/pending-approvals', label: 'Pending Approvals', desc: 'Review and act on team requests', color: 'border-amber-300 hover:bg-amber-50' },
          { to: '/manager/team-calendar', label: 'Team Calendar', desc: 'View team leave schedule', color: 'border-indigo-300 hover:bg-indigo-50' },
          { to: '/manager/team-members', label: 'Team Members', desc: 'View team and balances', color: 'border-slate-300 hover:bg-slate-50' },
        ].map((link) => (
          <Link key={link.to} to={link.to} className={`bg-white border-2 rounded-xl p-5 transition-colors ${link.color}`}>
            <h3 className="font-semibold text-slate-800 mb-1">{link.label}</h3>
            <p className="text-sm text-slate-500">{link.desc}</p>
          </Link>
        ))}
      </div>

      {/* Recent Pending */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="flex items-center justify-between px-6 py-4 border-b border-slate-200">
          <h2 className="font-semibold text-slate-700">Recent Pending Approvals</h2>
          <Link to="/manager/pending-approvals" className="text-sm text-indigo-600 hover:text-indigo-800 font-medium">
            View all →
          </Link>
        </div>
        {pendingLoading ? (
          <div className="p-6 text-center">
            <div className="inline-block w-6 h-6 border-4 border-indigo-600 border-t-transparent rounded-full animate-spin" />
          </div>
        ) : !pendingData?.items?.length ? (
          <div className="p-8 text-center text-slate-400 text-sm">No pending approvals 🎉</div>
        ) : (
          <table className="w-full text-sm">
            <thead className="bg-slate-50 border-b border-slate-200">
              <tr>
                <th className="text-left px-5 py-3 text-slate-600 font-medium">Employee</th>
                <th className="text-left px-5 py-3 text-slate-600 font-medium">Leave Type</th>
                <th className="text-left px-5 py-3 text-slate-600 font-medium">Dates</th>
                <th className="text-left px-5 py-3 text-slate-600 font-medium">Days</th>
                <th className="text-left px-5 py-3 text-slate-600 font-medium"></th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {pendingData.items.map((item) => (
                <tr key={item.id} className="hover:bg-slate-50">
                  <td className="px-5 py-3 font-medium text-slate-800">{item.employeeName}</td>
                  <td className="px-5 py-3 text-slate-600">{item.leaveTypeName}</td>
                  <td className="px-5 py-3 text-slate-600">
                    {new Date(item.startDate).toLocaleDateString()} – {new Date(item.endDate).toLocaleDateString()}
                  </td>
                  <td className="px-5 py-3 text-slate-600">{item.workingDays}</td>
                  <td className="px-5 py-3">
                    <Link to={`/manager/approvals/${item.id}`} className="text-indigo-600 hover:text-indigo-800 font-medium">
                      Review →
                    </Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  )
}

export default ManagerDashboard
