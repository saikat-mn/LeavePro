import { useState } from 'react'
import { useQueryClient, useMutation } from '@tanstack/react-query'
import { useLeaveTypes } from '@/hooks/useOrganization'
import { organizationService } from '@/services/organizationService'
import { useToast } from '@/context/ToastContext'
import { extractErrorMessage } from '@/lib/utils'
import { Plus, Trash2 } from 'lucide-react'

export default function LeaveTypesPage() {
  const qc = useQueryClient()
  const { toast } = useToast()
  const { data, isLoading, isError } = useLeaveTypes({ page_size: 100 })

  const [name, setName] = useState('')
  const [code, setCode] = useState('')
  const [color, setColor] = useState('#4f46e5')
  const [maxDaysPerYear, setMaxDaysPerYear] = useState(12)
  const [isPaid, setIsPaid] = useState(true)
  const [requiresDocument, setRequiresDocument] = useState(false)
  const [allowHalfDay, setAllowHalfDay] = useState(true)
  const [allowCarryForward, setAllowCarryForward] = useState(false)
  const [maxCarryForwardDays, setMaxCarryForwardDays] = useState(0)

  const createMut = useMutation({
    mutationFn: organizationService.createLeaveType,
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['leaveTypes'] })
      setName('')
      setCode('')
      toast({ title: 'Leave type created', variant: 'success' })
    },
    onError: (err) => toast({ title: 'Failed', description: extractErrorMessage(err), variant: 'error' }),
  })

  const toggleActiveMut = useMutation({
    mutationFn: ({ id, isActive }: { id: string; isActive: boolean }) =>
      organizationService.updateLeaveType(id, { isActive }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['leaveTypes'] })
      toast({ title: 'Leave type updated', variant: 'success' })
    },
    onError: (err) => toast({ title: 'Update failed', description: extractErrorMessage(err), variant: 'error' }),
  })

  const deleteMut = useMutation({
    mutationFn: organizationService.deleteLeaveType,
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['leaveTypes'] })
      toast({ title: 'Leave type deleted', variant: 'success' })
    },
    onError: (err) => toast({ title: 'Delete failed', description: extractErrorMessage(err), variant: 'error' }),
  })

  const handleCreate = (e: React.FormEvent) => {
    e.preventDefault()
    if (!name.trim() || !code.trim()) return
    createMut.mutate({
      name: name.trim(),
      code: code.trim().toUpperCase(),
      color,
      isPaid,
      requiresDocument,
      maxDaysPerYear,
      allowHalfDay,
      allowCarryForward,
      maxCarryForwardDays: allowCarryForward ? maxCarryForwardDays : 0,
    })
  }

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-slate-900">Leave Types</h2>
        <p className="text-slate-500 mt-1">Configure available leave categories and entitlements.</p>
      </div>

      <form onSubmit={handleCreate} className="bg-white rounded-xl border border-slate-200 p-5 space-y-4">
        <div className="grid grid-cols-1 sm:grid-cols-4 gap-3">
          <div>
            <label className="block text-xs font-medium text-slate-600 mb-1">Name *</label>
            <input
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="e.g. Study Leave"
              required
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-600 mb-1">Code *</label>
            <input
              value={code}
              onChange={(e) => setCode(e.target.value)}
              placeholder="STUDY"
              required
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm uppercase"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-600 mb-1">Max Days / Year</label>
            <input
              type="number"
              min={0}
              value={maxDaysPerYear}
              onChange={(e) => setMaxDaysPerYear(Number(e.target.value))}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-600 mb-1">Badge Color</label>
            <input
              type="color"
              value={color}
              onChange={(e) => setColor(e.target.value)}
              className="h-9 w-full rounded-lg border border-slate-300 px-1 py-1 cursor-pointer"
            />
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-5 text-sm text-slate-700">
          <label className="inline-flex items-center gap-2">
            <input type="checkbox" checked={isPaid} onChange={(e) => setIsPaid(e.target.checked)} />
            Paid Leave
          </label>
          <label className="inline-flex items-center gap-2">
            <input type="checkbox" checked={allowHalfDay} onChange={(e) => setAllowHalfDay(e.target.checked)} />
            Allow Half-Day
          </label>
          <label className="inline-flex items-center gap-2">
            <input type="checkbox" checked={requiresDocument} onChange={(e) => setRequiresDocument(e.target.checked)} />
            Requires Attachment
          </label>
          <label className="inline-flex items-center gap-2">
            <input type="checkbox" checked={allowCarryForward} onChange={(e) => setAllowCarryForward(e.target.checked)} />
            Allow Carry Forward
          </label>
          {allowCarryForward && (
            <div className="inline-flex items-center gap-2">
              <span className="text-xs text-slate-600">Max CF Days:</span>
              <input
                type="number"
                min={0}
                value={maxCarryForwardDays}
                onChange={(e) => setMaxCarryForwardDays(Number(e.target.value))}
                className="w-20 rounded border border-slate-300 px-2 py-1 text-sm"
              />
            </div>
          )}
          <button
            type="submit"
            disabled={createMut.isPending}
            className="ml-auto inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700"
          >
            <Plus className="h-4 w-4" /> Create Leave Type
          </button>
        </div>
      </form>

      <div className="bg-white rounded-xl border border-slate-200 overflow-hidden">
        {isLoading ? (
          <div className="p-8 text-center text-sm text-slate-500">Loading leave types...</div>
        ) : isError ? (
          <div className="p-8 text-center text-sm text-red-600">Failed to load leave types.</div>
        ) : !data?.items.length ? (
          <div className="p-8 text-center text-sm text-slate-500">No leave types configured.</div>
        ) : (
          <table className="w-full text-sm text-left">
            <thead className="bg-slate-50 text-slate-600 font-medium border-b border-slate-200">
              <tr>
                <th className="px-4 py-3">Leave Type</th>
                <th className="px-4 py-3">Code</th>
                <th className="px-4 py-3">Max / Year</th>
                <th className="px-4 py-3">Paid</th>
                <th className="px-4 py-3">Half Day</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {data.items.map((lt) => (
                <tr key={lt.id} className="hover:bg-slate-50">
                  <td className="px-4 py-3 font-medium text-slate-900 flex items-center gap-2">
                    <span className="h-3 w-3 rounded-full shrink-0" style={{ backgroundColor: lt.color }} />
                    {lt.name}
                  </td>
                  <td className="px-4 py-3 font-mono text-xs text-slate-600">{lt.code}</td>
                  <td className="px-4 py-3 text-slate-700">{lt.maxDaysPerYear} days</td>
                  <td className="px-4 py-3">{lt.isPaid ? 'Yes' : 'No'}</td>
                  <td className="px-4 py-3">{lt.allowHalfDay ? 'Yes' : 'No'}</td>
                  <td className="px-4 py-3">
                    <button
                      type="button"
                      onClick={() => toggleActiveMut.mutate({ id: lt.id, isActive: !lt.isActive })}
                      className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${
                        lt.isActive ? 'bg-emerald-50 text-emerald-700' : 'bg-slate-100 text-slate-500'
                      }`}
                    >
                      {lt.isActive ? 'Active' : 'Inactive'}
                    </button>
                  </td>
                  <td className="px-4 py-3 text-right">
                    <button
                      type="button"
                      onClick={() => deleteMut.mutate(lt.id)}
                      className="inline-flex items-center gap-1 rounded border border-red-200 px-2 py-1 text-xs text-red-700 hover:bg-red-50"
                    >
                      <Trash2 className="h-3.5 w-3.5" /> Delete
                    </button>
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
