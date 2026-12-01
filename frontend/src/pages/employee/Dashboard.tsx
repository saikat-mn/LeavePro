import { useQuery } from '@tanstack/react-query'
import { apiClient } from '@/api/client'
import type { ApiResponse, DashboardStats } from '@/types'
import { useAuth } from '@/context/AuthContext'
import StatCard from '@/components/ui/StatCard'
import StatusBadge from '@/components/ui/StatusBadge'
import { Calendar, Clock, PieChart, FileText } from 'lucide-react'
import { Link } from 'react-router-dom'
import type { LeaveStatus } from '@/types'

function useDashboard() {
  return useQuery({
    queryKey: ['dashboard', 'employee'],
    queryFn: async () => {
      const res = await apiClient.get<ApiResponse<DashboardStats>>('/dashboard/employee')
      return res.data.data
    },
  })
}

export default function EmployeeDashboard() {
  const { user } = useAuth()
  const { data, isLoading } = useDashboard()
  const name = user?.employee ? `${user.employee.firstName} ${user.employee.lastName}` : user?.email

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-slate-900">Welcome back, {name?.split(' ')[0]} 👋</h2>
        <p className="text-slate-500 mt-1">Here's your leave summary for this year.</p>
      </div>

      {isLoading ? (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {[...Array(4)].map((_, i) => (
            <div key={i} className="bg-white rounded-xl border border-slate-200 h-28 animate-pulse" />
          ))}
        </div>
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <StatCard title="Available Days" value={data?.cards?.availableDays ?? '—'} icon={<PieChart className="h-5 w-5" />} color="indigo" />
          <StatCard title="Used Days" value={data?.cards?.usedDays ?? '—'} icon={<Calendar className="h-5 w-5" />} color="emerald" />
          <StatCard title="Pending Requests" value={data?.cards?.pendingRequests ?? '—'} icon={<Clock className="h-5 w-5" />} color="amber" />
          <StatCard title="Total Requests" value={data?.cards?.totalRequests ?? '—'} icon={<FileText className="h-5 w-5" />} color="sky" />
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Quick actions */}
        <div className="bg-white rounded-xl border border-slate-200 p-6">
          <h3 className="font-semibold text-slate-800 mb-4">Quick Actions</h3>
          <div className="grid grid-cols-2 gap-3">
            <Link to="/employee/apply" className="flex flex-col items-center gap-2 rounded-lg border border-indigo-100 bg-indigo-50 p-4 hover:bg-indigo-100 transition-colors text-center">
              <Calendar className="h-6 w-6 text-indigo-600" />
              <span className="text-sm font-medium text-indigo-700">Apply Leave</span>
            </Link>
            <Link to="/employee/balance" className="flex flex-col items-center gap-2 rounded-lg border border-emerald-100 bg-emerald-50 p-4 hover:bg-emerald-100 transition-colors text-center">
              <PieChart className="h-6 w-6 text-emerald-600" />
              <span className="text-sm font-medium text-emerald-700">View Balance</span>
            </Link>
            <Link to="/employee/requests" className="flex flex-col items-center gap-2 rounded-lg border border-amber-100 bg-amber-50 p-4 hover:bg-amber-100 transition-colors text-center">
              <FileText className="h-6 w-6 text-amber-600" />
              <span className="text-sm font-medium text-amber-700">My Requests</span>
            </Link>
            <Link to="/employee/calendar" className="flex flex-col items-center gap-2 rounded-lg border border-sky-100 bg-sky-50 p-4 hover:bg-sky-100 transition-colors text-center">
              <Clock className="h-6 w-6 text-sky-600" />
              <span className="text-sm font-medium text-sky-700">Calendar</span>
            </Link>
          </div>
        </div>

        {/* Recent requests */}
        <div className="bg-white rounded-xl border border-slate-200 p-6">
          <div className="flex items-center justify-between mb-4">
            <h3 className="font-semibold text-slate-800">Recent Requests</h3>
            <Link to="/employee/requests" className="text-xs text-indigo-600 font-medium hover:text-indigo-700">View all</Link>
          </div>
          {!data?.recentItems?.length ? (
            <div className="text-center py-8 text-slate-400 text-sm">No recent requests</div>
          ) : (
            <ul className="space-y-3">
              {data.recentItems.slice(0, 5).map((item, i) => (
                <li key={i} className="flex items-center justify-between text-sm">
                  <div>
                    <p className="font-medium text-slate-800">{String(item.leaveTypeName ?? 'Leave')}</p>
                    <p className="text-xs text-slate-500">{String(item.startDate ?? '')} – {String(item.endDate ?? '')}</p>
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
