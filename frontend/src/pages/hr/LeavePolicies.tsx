import { useState } from 'react'
import { useQueryClient, useMutation } from '@tanstack/react-query'
import { useLeavePolicies, useLeaveTypes } from '@/hooks/useOrganization'
import { organizationService } from '@/services/organizationService'
import { useToast } from '@/context/ToastContext'
import { extractErrorMessage } from '@/lib/utils'
import { Plus } from 'lucide-react'

export default function LeavePoliciesPage() {
  const qc = useQueryClient()
  const { toast } = useToast()
  const { data, isLoading, isError } = useLeavePolicies({ page_size: 100 })
  const { data: leaveTypes } = useLeaveTypes({ page_size: 100 })

  const [leaveTypeId, setLeaveTypeId] = useState('')
  const [name, setName] = useState('')
  const [minNoticeDays, setMinNoticeDays] = useState(0)
  const [maxConsecutiveDays, setMaxConsecutiveDays] = useState(15)
  const [requiresManagerApproval, setRequiresManagerApproval] = useState(true)
  const [requiresHrApproval, setRequiresHrApproval] = useState(false)

  const createMut = useMutation({
    mutationFn: organizationService.createLeavePolicy,
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['leavePolicies'] })
      setName('')
      toast({ title: 'Leave policy created', variant: 'success' })
    },
    onError: (err) => toast({ title: 'Failed', description: extractErrorMessage(err), variant: 'error' }),
  })

  const toggleMut = useMutation({
    mutationFn: ({ id, isActive }: { id: string; isActive: boolean }) =>
      organizationService.updateLeavePolicy(id, { isActive }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['leavePolicies'] })
      toast({ title: 'Policy updated', variant: 'success' })
    },
    onError: (err) => toast({ title: 'Update failed', description: extractErrorMessage(err), variant: 'error' }),
  })

  const handleCreate = (e: React.FormEvent) => {
    e.preventDefault()
    if (!leaveTypeId || !name.trim()) return
    createMut.mutate({
      leaveTypeId,
      name: name.trim(),
      minNoticeDays,
      maxConsecutiveDays,
      requiresManagerApproval,
      requiresHrApproval,
      allowBackdated: false,
      maxBackdatedDays: 0,
    })
  }

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-slate-900">Leave Policies</h2>
        <p className="text-slate-500 mt-1">Configure notice periods, consecutive limits, and approval chains.</p>
      </div>

      <form onSubmit={handleCreate} className="bg-white rounded-xl border border-slate-200 p-5 space-y-4">
        <div className="grid grid-cols-1 sm:grid-cols-4 gap-3">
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
            <label className="block text-xs font-medium text-slate-600 mb-1">Policy Name *</label>
            <input
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="Standard Policy"
              required
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-600 mb-1">Min Notice (Days)</label>
            <input
              type="number"
              min={0}
              value={minNoticeDays}
              onChange={(e) => setMinNoticeDays(Number(e.target.value))}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-600 mb-1">Max Consecutive (Days)</label>
            <input
              type="number"
              min={1}
              value={maxConsecutiveDays}
              onChange={(e) => setMaxConsecutiveDays(Number(e.target.value))}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-5 text-sm text-slate-700">
          <label className="inline-flex items-center gap-2">
            <input
              type="checkbox"
              checked={requiresManagerApproval}
              onChange={(e) => setRequiresManagerApproval(e.target.checked)}
            />
            Requires Manager Approval
          </label>
          <label className="inline-flex items-center gap-2">
            <input
              type="checkbox"
              checked={requiresHrApproval}
              onChange={(e) => setRequiresHrApproval(e.target.checked)}
            />
            Requires HR Approval
          </label>
          <button
            type="submit"
            disabled={createMut.isPending}
            className="ml-auto inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700"
          >
            <Plus className="h-4 w-4" /> Add Policy
          </button>
        </div>
      </form>

      <div className="bg-white rounded-xl border border-slate-200 overflow-hidden">
        {isLoading ? (
          <div className="p-8 text-center text-sm text-slate-500">Loading policies...</div>
        ) : isError ? (
          <div className="p-8 text-center text-sm text-red-600">Failed to load policies.</div>
        ) : !data?.items.length ? (
          <div className="p-8 text-center text-sm text-slate-500">No leave policies found.</div>
        ) : (
          <table className="w-full text-sm text-left">
            <thead className="bg-slate-50 text-slate-600 font-medium border-b border-slate-200">
              <tr>
                <th className="px-4 py-3">Policy Name</th>
                <th className="px-4 py-3">Leave Type</th>
                <th className="px-4 py-3">Min Notice</th>
                <th className="px-4 py-3">Max Consecutive</th>
                <th className="px-4 py-3">Approval Chain</th>
                <th className="px-4 py-3">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {data.items.map((p) => (
                <tr key={p.id} className="hover:bg-slate-50">
                  <td className="px-4 py-3 font-medium text-slate-900">{p.name}</td>
                  <td className="px-4 py-3 text-slate-700">{p.leaveTypeName ?? p.leaveTypeCode ?? p.leaveTypeId}</td>
                  <td className="px-4 py-3 text-slate-700">{p.minNoticeDays} days</td>
                  <td className="px-4 py-3 text-slate-700">{p.maxConsecutiveDays} days</td>
                  <td className="px-4 py-3 text-xs text-slate-600">
                    {[
                      p.requiresManagerApproval ? 'Manager' : null,
                      p.requiresHrApproval ? 'HR' : null,
                    ]
                      .filter(Boolean)
                      .join(' → ') || 'Auto-approve'}
                  </td>
                  <td className="px-4 py-3">
                    <button
                      type="button"
                      onClick={() => toggleMut.mutate({ id: p.id, isActive: !p.isActive })}
                      className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${
                        p.isActive ? 'bg-emerald-50 text-emerald-700' : 'bg-slate-100 text-slate-500'
                      }`}
                    >
                      {p.isActive ? 'Active' : 'Inactive'}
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
