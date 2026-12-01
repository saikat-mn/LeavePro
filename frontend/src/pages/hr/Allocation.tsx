import { useState } from 'react'
import { useAllBalances, useAllocateBalance, useAdjustBalance } from '@/hooks/useBalances'
import { useEmployees } from '@/hooks/useEmployees'
import { useLeaveTypes } from '@/hooks/useOrganization'
import { useToast } from '@/context/ToastContext'
import { extractErrorMessage } from '@/lib/utils'
import { Loader2 } from 'lucide-react'

export default function AllocationPage() {
  const { toast } = useToast()
  const currentYear = new Date().getFullYear()
  const [leaveYear, setLeaveYear] = useState(currentYear)
  const [search, setSearch] = useState('')
  const [page, setPage] = useState(1)

  const { data: balances, isLoading } = useAllBalances({ page, page_size: 10, leave_year: leaveYear, search: search || undefined })
  const { data: employees } = useEmployees({ page_size: 100 })
  const { data: leaveTypes } = useLeaveTypes({ page_size: 100 })

  const allocateMut = useAllocateBalance()
  const adjustMut = useAdjustBalance()

  const [mode, setMode] = useState<'allocate' | 'adjust'>('allocate')
  const [employeeId, setEmployeeId] = useState('')
  const [leaveTypeId, setLeaveTypeId] = useState('')
  const [days, setDays] = useState(10)
  const [carryForward, setCarryForward] = useState(0)
  const [reason, setReason] = useState('')

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!employeeId || !leaveTypeId || !reason.trim()) return
    try {
      if (mode === 'allocate') {
        await allocateMut.mutateAsync({
          employeeId,
          leaveTypeId,
          leaveYear,
          allocatedDays: days,
          carryForwardDays: carryForward,
          reason: reason.trim(),
        })
        toast({ title: 'Balance allocated', variant: 'success' })
      } else {
        await adjustMut.mutateAsync({
          employeeId,
          leaveTypeId,
          leaveYear,
          adjustmentDelta: days,
          reason: reason.trim(),
        })
        toast({ title: 'Balance adjusted', variant: 'success' })
      }
      setReason('')
    } catch (err) {
      toast({ title: 'Operation failed', description: extractErrorMessage(err), variant: 'error' })
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-slate-900">Leave Allocation & Adjustments</h2>
        <p className="text-slate-500 mt-1">Allocate annual leave quotas or apply manual balance adjustments.</p>
      </div>

      <form onSubmit={handleSubmit} className="bg-white rounded-xl border border-slate-200 p-5 space-y-4">
        <div className="flex gap-2">
          <button
            type="button"
            onClick={() => setMode('allocate')}
            className={`rounded-lg px-4 py-1.5 text-sm font-medium ${
              mode === 'allocate' ? 'bg-indigo-600 text-white' : 'bg-slate-100 text-slate-700'
            }`}
          >
            Allocate Quota
          </button>
          <button
            type="button"
            onClick={() => setMode('adjust')}
            className={`rounded-lg px-4 py-1.5 text-sm font-medium ${
              mode === 'adjust' ? 'bg-indigo-600 text-white' : 'bg-slate-100 text-slate-700'
            }`}
          >
            Adjust Balance (+/-)
          </button>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3">
          <div>
            <label className="block text-xs font-medium text-slate-600 mb-1">Employee *</label>
            <select
              value={employeeId}
              onChange={(e) => setEmployeeId(e.target.value)}
              required
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm bg-white"
            >
              <option value="">Select employee</option>
              {employees?.items.map((emp) => (
                <option key={emp.id} value={emp.id}>
                  {emp.firstName} {emp.lastName} ({emp.employeeCode})
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-600 mb-1">Leave Type *</label>
            <select
              value={leaveTypeId}
              onChange={(e) => setLeaveTypeId(e.target.value)}
              required
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm bg-white"
            >
              <option value="">Select type</option>
              {leaveTypes?.items.map((lt) => (
                <option key={lt.id} value={lt.id}>{lt.name}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-600 mb-1">Year *</label>
            <input
              type="number"
              value={leaveYear}
              onChange={(e) => setLeaveYear(Number(e.target.value))}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-600 mb-1">
              {mode === 'allocate' ? 'Allocated Days *' : 'Delta Days (+/-) *'}
            </label>
            <input
              type="number"
              step="0.5"
              value={days}
              onChange={(e) => setDays(Number(e.target.value))}
              required
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          {mode === 'allocate' && (
            <div>
              <label className="block text-xs font-medium text-slate-600 mb-1">Carry Forward</label>
              <input
                type="number"
                step="0.5"
                min={0}
                value={carryForward}
                onChange={(e) => setCarryForward(Number(e.target.value))}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
          )}
        </div>

        <div className="flex flex-wrap gap-3 items-end">
          <div className="flex-1 min-w-[240px]">
            <label className="block text-xs font-medium text-slate-600 mb-1">Reason *</label>
            <input
              value={reason}
              onChange={(e) => setReason(e.target.value)}
              placeholder="e.g. Annual quota 2026 or compensatory credit"
              required
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <button
            type="submit"
            disabled={allocateMut.isPending || adjustMut.isPending}
            className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-5 py-2 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-60"
          >
            {(allocateMut.isPending || adjustMut.isPending) && <Loader2 className="h-4 w-4 animate-spin" />}
            {mode === 'allocate' ? 'Allocate' : 'Apply Adjustment'}
          </button>
        </div>
      </form>

      <div className="bg-white rounded-xl border border-slate-200 overflow-hidden">
        <div className="p-4 border-b border-slate-200 flex flex-wrap items-center justify-between gap-3">
          <h3 className="font-semibold text-slate-800">Current Balances ({leaveYear})</h3>
          <input
            value={search}
            onChange={(e) => { setSearch(e.target.value); setPage(1) }}
            placeholder="Search employee..."
            className="rounded-lg border border-slate-300 px-3 py-1.5 text-sm w-60"
          />
        </div>
        {isLoading ? (
          <div className="p-8 text-center text-sm text-slate-500">Loading balances...</div>
        ) : !balances?.items.length ? (
          <div className="p-8 text-center text-sm text-slate-500">No balance records found.</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead className="bg-slate-50 text-slate-600 font-medium border-b border-slate-200">
                <tr>
                  <th className="px-4 py-3">Employee</th>
                  <th className="px-4 py-3">Leave Type</th>
                  <th className="px-4 py-3">Allocated</th>
                  <th className="px-4 py-3">Carry Fwd</th>
                  <th className="px-4 py-3">Adjusted</th>
                  <th className="px-4 py-3">Used</th>
                  <th className="px-4 py-3">Pending</th>
                  <th className="px-4 py-3">Available</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {balances.items.map((b) => (
                  <tr key={b.id} className="hover:bg-slate-50">
                    <td className="px-4 py-3 font-medium text-slate-900">
                      {b.employee ? `${b.employee.firstName} ${b.employee.lastName} (${b.employee.employeeCode})` : b.employeeId}
                    </td>
                    <td className="px-4 py-3 text-slate-700">{b.leaveType?.name ?? b.leaveTypeId}</td>
                    <td className="px-4 py-3">{b.allocatedDays}</td>
                    <td className="px-4 py-3">{b.carryForwardDays}</td>
                    <td className="px-4 py-3">{b.adjustmentDays}</td>
                    <td className="px-4 py-3">{b.usedDays}</td>
                    <td className="px-4 py-3 text-amber-600">{b.pendingReservedDays}</td>
                    <td className="px-4 py-3 font-bold text-emerald-700">{b.availableDays}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        {balances && balances.meta.total_pages > 1 && (
          <div className="flex items-center justify-between px-4 py-3 border-t border-slate-200 text-sm">
            <span className="text-slate-500">Page {balances.meta.page} of {balances.meta.total_pages}</span>
            <div className="flex gap-2">
              <button type="button" disabled={page <= 1} onClick={() => setPage((p) => p - 1)} className="rounded border px-3 py-1 disabled:opacity-50">Prev</button>
              <button type="button" disabled={page >= balances.meta.total_pages} onClick={() => setPage((p) => p + 1)} className="rounded border px-3 py-1 disabled:opacity-50">Next</button>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
