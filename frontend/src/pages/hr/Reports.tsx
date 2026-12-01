import { useState } from 'react'
import { useMonthlyReport, useDepartmentReport, useLeaveTypeReport } from '@/hooks/useReports'
import { reportService } from '@/services/reportService'
import { useToast } from '@/context/ToastContext'
import { extractErrorMessage } from '@/lib/utils'
import { Download } from 'lucide-react'
import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip, CartesianGrid } from 'recharts'

export default function ReportsPage() {
  const { toast } = useToast()
  const [year, setYear] = useState(new Date().getFullYear())
  const [tab, setTab] = useState<'monthly' | 'department' | 'leave-types'>('monthly')

  const { data: monthly, isLoading: loadingM } = useMonthlyReport(year)
  const { data: dept, isLoading: loadingD } = useDepartmentReport(year)
  const { data: types, isLoading: loadingT } = useLeaveTypeReport(year)

  const handleExport = async (format: 'csv' | 'pdf') => {
    try {
      await reportService.downloadExport(tab, format, year)
      toast({ title: `Exported ${format.toUpperCase()}`, variant: 'success' })
    } catch (err) {
      toast({ title: 'Export failed', description: extractErrorMessage(err), variant: 'error' })
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold text-slate-900">Reports & Analytics</h2>
          <p className="text-slate-500 mt-1">Analyze leave trends and export CSV or PDF reports.</p>
        </div>
        <div className="flex items-center gap-2">
          <select
            value={year}
            onChange={(e) => setYear(Number(e.target.value))}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm bg-white"
          >
            {[year - 1, year, year + 1].map((y) => (
              <option key={y} value={y}>{y}</option>
            ))}
          </select>
          <button
            type="button"
            onClick={() => handleExport('csv')}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
          >
            <Download className="h-4 w-4" /> Export CSV
          </button>
          <button
            type="button"
            onClick={() => handleExport('pdf')}
            className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-3.5 py-2 text-sm font-semibold text-white hover:bg-indigo-700"
          >
            <Download className="h-4 w-4" /> Export PDF
          </button>
        </div>
      </div>

      <div className="flex gap-2 border-b border-slate-200 pb-2">
        {(['monthly', 'department', 'leave-types'] as const).map((t) => (
          <button
            key={t}
            type="button"
            onClick={() => setTab(t)}
            className={`rounded-lg px-4 py-2 text-sm font-medium capitalize ${
              tab === t ? 'bg-indigo-600 text-white' : 'text-slate-600 hover:bg-slate-100'
            }`}
          >
            {t.replace('-', ' ')}
          </button>
        ))}
      </div>

      {tab === 'monthly' && (
        <div className="space-y-6">
          <div className="bg-white rounded-xl border border-slate-200 p-6">
            <h3 className="font-semibold text-slate-800 mb-4">Monthly Approved Leave Days ({year})</h3>
            {loadingM ? (
              <div className="h-64 flex items-center justify-center text-sm text-slate-400">Loading...</div>
            ) : (
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={(monthly ?? []).map((m) => ({ ...m, daysNum: Number(m.totalApprovedDays) }))}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="monthName" tick={{ fontSize: 12 }} />
                    <YAxis tick={{ fontSize: 12 }} />
                    <Tooltip />
                    <Bar dataKey="daysNum" name="Approved Days" fill="#4f46e5" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            )}
          </div>

          <div className="bg-white rounded-xl border border-slate-200 overflow-hidden">
            <table className="w-full text-sm text-left">
              <thead className="bg-slate-50 text-slate-600 font-medium border-b border-slate-200">
                <tr>
                  <th className="px-4 py-3">Month</th>
                  <th className="px-4 py-3">Total Requests</th>
                  <th className="px-4 py-3">Approved</th>
                  <th className="px-4 py-3">Pending</th>
                  <th className="px-4 py-3">Rejected</th>
                  <th className="px-4 py-3">Approved Days</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {(monthly ?? []).map((row) => (
                  <tr key={row.month}>
                    <td className="px-4 py-3 font-medium text-slate-900">{row.monthName}</td>
                    <td className="px-4 py-3">{row.totalRequests}</td>
                    <td className="px-4 py-3 text-emerald-700">{row.approvedRequests}</td>
                    <td className="px-4 py-3 text-amber-600">{row.pendingRequests}</td>
                    <td className="px-4 py-3 text-red-600">{row.rejectedRequests}</td>
                    <td className="px-4 py-3 font-semibold">{row.totalApprovedDays}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {tab === 'department' && (
        <div className="bg-white rounded-xl border border-slate-200 overflow-hidden">
          {loadingD ? (
            <div className="p-8 text-center text-sm text-slate-500">Loading...</div>
          ) : (
            <table className="w-full text-sm text-left">
              <thead className="bg-slate-50 text-slate-600 font-medium border-b border-slate-200">
                <tr>
                  <th className="px-4 py-3">Department</th>
                  <th className="px-4 py-3">Code</th>
                  <th className="px-4 py-3">Employees</th>
                  <th className="px-4 py-3">Total Requests</th>
                  <th className="px-4 py-3">Approved Requests</th>
                  <th className="px-4 py-3">Approved Days</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {(dept ?? []).map((row) => (
                  <tr key={row.departmentId}>
                    <td className="px-4 py-3 font-medium text-slate-900">{row.departmentName}</td>
                    <td className="px-4 py-3 font-mono text-xs">{row.departmentCode}</td>
                    <td className="px-4 py-3">{row.employeeCount}</td>
                    <td className="px-4 py-3">{row.totalRequests}</td>
                    <td className="px-4 py-3 text-emerald-700">{row.approvedRequests}</td>
                    <td className="px-4 py-3 font-semibold">{row.totalApprovedDays}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      )}

      {tab === 'leave-types' && (
        <div className="bg-white rounded-xl border border-slate-200 overflow-hidden">
          {loadingT ? (
            <div className="p-8 text-center text-sm text-slate-500">Loading...</div>
          ) : (
            <table className="w-full text-sm text-left">
              <thead className="bg-slate-50 text-slate-600 font-medium border-b border-slate-200">
                <tr>
                  <th className="px-4 py-3">Leave Type</th>
                  <th className="px-4 py-3">Code</th>
                  <th className="px-4 py-3">Total Requests</th>
                  <th className="px-4 py-3">Approved Requests</th>
                  <th className="px-4 py-3">Approved Days</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {(types ?? []).map((row) => (
                  <tr key={row.leaveTypeId}>
                    <td className="px-4 py-3 font-medium text-slate-900 flex items-center gap-2">
                      <span className="h-3 w-3 rounded-full" style={{ backgroundColor: row.color }} />
                      {row.leaveTypeName}
                    </td>
                    <td className="px-4 py-3 font-mono text-xs">{row.leaveTypeCode}</td>
                    <td className="px-4 py-3">{row.totalRequests}</td>
                    <td className="px-4 py-3 text-emerald-700">{row.approvedRequests}</td>
                    <td className="px-4 py-3 font-semibold">{row.totalApprovedDays}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      )}
    </div>
  )
}
