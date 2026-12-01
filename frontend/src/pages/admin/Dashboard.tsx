import { useDashboardStats } from '@/hooks/useReports'
import StatCard from '@/components/ui/StatCard'
import { Users, ShieldCheck, Building2, Activity } from 'lucide-react'
import { Link } from 'react-router-dom'
import { formatDateTime } from '@/lib/utils'

export default function AdminDashboard() {
  const { data, isLoading, isError } = useDashboardStats('admin')

  if (isError) {
    return (
      <div className="rounded-xl border border-red-200 bg-red-50 p-6 text-red-700 text-sm">
        Failed to load system dashboard statistics.
      </div>
    )
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold text-slate-900">Super Admin Overview</h2>
          <p className="text-slate-500 mt-1">System-wide user, role, security, and organization controls.</p>
        </div>
        <div className="flex gap-2">
          <Link
            to="/admin/users"
            className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700"
          >
            Manage Users
          </Link>
          <Link
            to="/admin/org-settings"
            className="rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
          >
            Organization Settings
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
          <StatCard title="Total Users" value={data?.cards?.totalUsers ?? 0} icon={<Users className="h-5 w-5" />} color="indigo" />
          <StatCard title="Active Users" value={data?.cards?.activeUsers ?? 0} icon={<ShieldCheck className="h-5 w-5" />} color="emerald" />
          <StatCard title="Departments" value={data?.cards?.departments ?? 0} icon={<Building2 className="h-5 w-5" />} color="sky" />
          <StatCard title="Audit Events" value={data?.cards?.auditLogs ?? data?.cards?.totalRequests ?? 0} icon={<Activity className="h-5 w-5" />} color="amber" />
        </div>
      )}

      <div className="bg-white rounded-xl border border-slate-200 p-6">
        <div className="flex items-center justify-between mb-4">
          <h3 className="font-semibold text-slate-800">Recent System Activity</h3>
          <Link to="/hr/audit-logs" className="text-xs font-medium text-indigo-600 hover:text-indigo-700">
            Full Audit Log
          </Link>
        </div>
        {!data?.recentItems?.length ? (
          <div className="py-8 text-center text-sm text-slate-400">No recent activity logged.</div>
        ) : (
          <ul className="divide-y divide-slate-100">
            {data.recentItems.slice(0, 8).map((item, i) => (
              <li key={i} className="py-3 flex items-center justify-between text-sm">
                <div>
                  <p className="font-medium text-slate-800">
                    {String(item.action ?? 'ACTION')} — {String(item.entityType ?? '')}
                  </p>
                  <p className="text-xs text-slate-500">{String(item.actorEmail ?? 'System')}</p>
                </div>
                <span className="text-xs text-slate-400">
                  {item.createdAt ? formatDateTime(String(item.createdAt)) : ''}
                </span>
              </li>
            ))}
          </ul>
        )}
      </div>
    </div>
  )
}
