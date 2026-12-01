import { useDashboardStats } from '@/hooks/useReports'
import StatCard from '@/components/ui/StatCard'
import StatusBadge from '@/components/ui/StatusBadge'
import { Users, Clock, CalendarCheck, Building2 } from 'lucide-react'
import { Link } from 'react-router-dom'
import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip, CartesianGrid } from 'recharts'
import type { LeaveStatus } from '@/types'

export default function HRDashboard() {
  const { data, isLoading, isError } = useDashboardStats('hr')

  if (isError) {
    return (
      <div className="rounded-xl border border-red-200 bg-red-50 p-6 text-red-700 text-sm">
        Failed to load HR dashboard statistics.
      </div>
    )
  }

  const monthlyChart = data?.charts?.monthlyTrend ?? []

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold text-slate-900">HR Overview</h2>
          <p className="text-slate-500 mt-1">Organization-wide leave metrics and employee activity.</p>
        </div>
        <div className="flex gap-2">
          <Link
            to="/hr/employees/add"
            className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700 transition-colors"
          >
            + Add Employee
          </Link>
          <Link
            to="/hr/reports"
            className="rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50 transition-colors"
          >
            View Reports
          </Link>
        </div>
      </div>

      {isLoading ? (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {[...Array(4)].map((_, i) => (
            <div key={i} className="bg-white rounded-xl border border-slate-200 h-28 animate-pulse" />
          ))}
        </div>
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <StatCard
            title="Active Employees"
            value={data?.cards?.activeEmployees ?? data?.cards?.totalEmployees ?? 0}
            icon={<Users className="h-5 w-5" />}
            color="indigo"
          />
          <StatCard
            title="Pending Requests"
            value={data?.cards?.pendingRequests ?? 0}
            icon={<Clock className="h-5 w-5" />}
            color="amber"
          />
          <StatCard
            title="Approved This Month"
            value={data?.cards?.approvedThisMonth ?? data?.cards?.approvedRequests ?? 0}
            icon={<CalendarCheck className="h-5 w-5" />}
            color="emerald"
          />
          <StatCard
            title="Departments"
            value={data?.cards?.departments ?? 0}
            icon={<Building2 className="h-5 w-5" />}
            color="sky"
          />
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white rounded-xl border border-slate-200 p-6">
          <h3 className="font-semibold text-slate-800 mb-4">Monthly Leave Trend</h3>
          {monthlyChart.length === 0 ? (
            <div className="h-64 flex items-center justify-center text-sm text-slate-400">
              No chart data available yet.
            </div>
          ) : (
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={monthlyChart}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="month" tick={{ fontSize: 12 }} />
                  <YAxis tick={{ fontSize: 12 }} />
                  <Tooltip />
                  <Bar dataKey="days" fill="#4f46e5" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>

        <div className="bg-white rounded-xl border border-slate-200 p-6">
          <div className="flex items-center justify-between mb-4">
            <h3 className="font-semibold text-slate-800">Recent Leave Requests</h3>
            <Link to="/hr/leave-requests" className="text-xs font-medium text-indigo-600 hover:text-indigo-700">
              View all
            </Link>
          </div>
          {!data?.recentItems?.length ? (
            <div className="py-10 text-center text-sm text-slate-400">No recent leave requests.</div>
          ) : (
            <ul className="divide-y divide-slate-100">
              {data.recentItems.slice(0, 6).map((item, idx) => (
                <li key={idx} className="py-3 flex items-center justify-between text-sm">
                  <div>
                    <p className="font-medium text-slate-800">
                      {String(item.employeeName ?? 'Employee')} — {String(item.leaveTypeName ?? 'Leave')}
                    </p>
                    <p className="text-xs text-slate-500">
                      {String(item.startDate ?? '')} to {String(item.endDate ?? '')} ({String(item.totalDays ?? '')}d)
                    </p>
                  </div>
                  <StatusBadge status={(item.status as LeaveStatus) ?? 'PENDING'} />
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>
    </div>
  )
}
