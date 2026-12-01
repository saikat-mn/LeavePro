import { useState } from 'react'
import { useQueryClient, useMutation } from '@tanstack/react-query'
import { useHolidays } from '@/hooks/useOrganization'
import { organizationService } from '@/services/organizationService'
import { useToast } from '@/context/ToastContext'
import { extractErrorMessage, formatDate } from '@/lib/utils'
import { Plus, Trash2 } from 'lucide-react'

export default function HolidaysPage() {
  const qc = useQueryClient()
  const { toast } = useToast()
  const [year, setYear] = useState(new Date().getFullYear())
  const { data, isLoading, isError } = useHolidays({ year, page_size: 100 })

  const [name, setName] = useState('')
  const [date, setDate] = useState('')
  const [description, setDescription] = useState('')
  const [isRecurring, setIsRecurring] = useState(false)

  const createMut = useMutation({
    mutationFn: organizationService.createHoliday,
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['holidays'] })
      setName('')
      setDate('')
      setDescription('')
      toast({ title: 'Holiday added', variant: 'success' })
    },
    onError: (err) => toast({ title: 'Failed', description: extractErrorMessage(err), variant: 'error' }),
  })

  const deleteMut = useMutation({
    mutationFn: organizationService.deleteHoliday,
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['holidays'] })
      toast({ title: 'Holiday deleted', variant: 'success' })
    },
    onError: (err) => toast({ title: 'Delete failed', description: extractErrorMessage(err), variant: 'error' }),
  })

  const handleCreate = (e: React.FormEvent) => {
    e.preventDefault()
    if (!name.trim() || !date) return
    createMut.mutate({ name: name.trim(), date, description: description.trim() || undefined, isRecurring })
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-slate-900">Public Holidays</h2>
          <p className="text-slate-500 mt-1">Holidays are automatically excluded from leave duration calculations.</p>
        </div>
        <select
          value={year}
          onChange={(e) => setYear(Number(e.target.value))}
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm bg-white"
        >
          {[year - 1, year, year + 1].map((y) => (
            <option key={y} value={y}>{y}</option>
          ))}
        </select>
      </div>

      <form onSubmit={handleCreate} className="bg-white rounded-xl border border-slate-200 p-5 flex flex-wrap gap-3 items-end">
        <div className="flex-1 min-w-[180px]">
          <label className="block text-xs font-medium text-slate-600 mb-1">Holiday Name *</label>
          <input
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="e.g. Independence Day"
            required
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
        </div>
        <div>
          <label className="block text-xs font-medium text-slate-600 mb-1">Date *</label>
          <input
            type="date"
            value={date}
            onChange={(e) => setDate(e.target.value)}
            required
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
        </div>
        <div className="flex-1 min-w-[180px]">
          <label className="block text-xs font-medium text-slate-600 mb-1">Description</label>
          <input
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            placeholder="Optional description"
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
        </div>
        <label className="inline-flex items-center gap-2 text-sm text-slate-700 pb-2">
          <input type="checkbox" checked={isRecurring} onChange={(e) => setIsRecurring(e.target.checked)} />
          Recurring
        </label>
        <button
          type="submit"
          disabled={createMut.isPending}
          className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700"
        >
          <Plus className="h-4 w-4" /> Add Holiday
        </button>
      </form>

      <div className="bg-white rounded-xl border border-slate-200 overflow-hidden">
        {isLoading ? (
          <div className="p-8 text-center text-sm text-slate-500">Loading holidays...</div>
        ) : isError ? (
          <div className="p-8 text-center text-sm text-red-600">Failed to load holidays.</div>
        ) : !data?.items.length ? (
          <div className="p-8 text-center text-sm text-slate-500">No holidays configured for {year}.</div>
        ) : (
          <table className="w-full text-sm text-left">
            <thead className="bg-slate-50 text-slate-600 font-medium border-b border-slate-200">
              <tr>
                <th className="px-4 py-3">Date</th>
                <th className="px-4 py-3">Holiday Name</th>
                <th className="px-4 py-3">Description</th>
                <th className="px-4 py-3">Recurring</th>
                <th className="px-4 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {data.items.map((h) => (
                <tr key={h.id} className="hover:bg-slate-50">
                  <td className="px-4 py-3 font-medium text-slate-800">{formatDate(h.date)}</td>
                  <td className="px-4 py-3 font-medium text-slate-900">{h.name}</td>
                  <td className="px-4 py-3 text-slate-600">{h.description || '—'}</td>
                  <td className="px-4 py-3">{h.isRecurring ? 'Yes' : 'No'}</td>
                  <td className="px-4 py-3 text-right">
                    <button
                      type="button"
                      onClick={() => deleteMut.mutate(h.id)}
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
