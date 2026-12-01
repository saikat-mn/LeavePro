import { useState } from 'react'
import { useQueryClient, useMutation } from '@tanstack/react-query'
import { useDesignations } from '@/hooks/useOrganization'
import { organizationService } from '@/services/organizationService'
import { useToast } from '@/context/ToastContext'
import { extractErrorMessage } from '@/lib/utils'
import { Plus, Trash2, Pencil, Check, X } from 'lucide-react'

export default function DesignationsPage() {
  const qc = useQueryClient()
  const { toast } = useToast()
  const { data, isLoading, isError } = useDesignations({ page_size: 100 })

  const [title, setTitle] = useState('')
  const [code, setCode] = useState('')
  const [level, setLevel] = useState(1)
  const [editingId, setEditingId] = useState<string | null>(null)
  const [editTitle, setEditTitle] = useState('')
  const [editLevel, setEditLevel] = useState(1)

  const createMut = useMutation({
    mutationFn: organizationService.createDesignation,
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['designations'] })
      setTitle('')
      setCode('')
      setLevel(1)
      toast({ title: 'Designation created', variant: 'success' })
    },
    onError: (err) => toast({ title: 'Failed', description: extractErrorMessage(err), variant: 'error' }),
  })

  const updateMut = useMutation({
    mutationFn: ({ id, payload }: { id: string; payload: { title: string; level: number } }) =>
      organizationService.updateDesignation(id, payload),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['designations'] })
      setEditingId(null)
      toast({ title: 'Designation updated', variant: 'success' })
    },
    onError: (err) => toast({ title: 'Update failed', description: extractErrorMessage(err), variant: 'error' }),
  })

  const deleteMut = useMutation({
    mutationFn: organizationService.deleteDesignation,
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['designations'] })
      toast({ title: 'Designation deleted', variant: 'success' })
    },
    onError: (err) => toast({ title: 'Delete failed', description: extractErrorMessage(err), variant: 'error' }),
  })

  const handleCreate = (e: React.FormEvent) => {
    e.preventDefault()
    if (!title.trim() || !code.trim()) return
    createMut.mutate({ title: title.trim(), code: code.trim().toUpperCase(), level })
  }

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-slate-900">Designations</h2>
        <p className="text-slate-500 mt-1">Manage job titles and hierarchy levels.</p>
      </div>

      <form onSubmit={handleCreate} className="bg-white rounded-xl border border-slate-200 p-5 flex flex-wrap gap-3 items-end">
        <div className="flex-1 min-w-[200px]">
          <label className="block text-xs font-medium text-slate-600 mb-1">Title *</label>
          <input
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="e.g. Senior Engineer"
            required
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
        </div>
        <div className="w-36">
          <label className="block text-xs font-medium text-slate-600 mb-1">Code *</label>
          <input
            value={code}
            onChange={(e) => setCode(e.target.value)}
            placeholder="SR-ENG"
            required
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm uppercase"
          />
        </div>
        <div className="w-28">
          <label className="block text-xs font-medium text-slate-600 mb-1">Level</label>
          <input
            type="number"
            min={1}
            max={20}
            value={level}
            onChange={(e) => setLevel(Number(e.target.value))}
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
        </div>
        <button
          type="submit"
          disabled={createMut.isPending}
          className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-60"
        >
          <Plus className="h-4 w-4" /> Add
        </button>
      </form>

      <div className="bg-white rounded-xl border border-slate-200 overflow-hidden">
        {isLoading ? (
          <div className="p-8 text-center text-sm text-slate-500">Loading designations...</div>
        ) : isError ? (
          <div className="p-8 text-center text-sm text-red-600">Failed to load designations.</div>
        ) : !data?.items.length ? (
          <div className="p-8 text-center text-sm text-slate-500">No designations found.</div>
        ) : (
          <table className="w-full text-sm text-left">
            <thead className="bg-slate-50 text-slate-600 font-medium border-b border-slate-200">
              <tr>
                <th className="px-4 py-3">Code</th>
                <th className="px-4 py-3">Title</th>
                <th className="px-4 py-3">Level</th>
                <th className="px-4 py-3">Employees</th>
                <th className="px-4 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {data.items.map((des) => (
                <tr key={des.id} className="hover:bg-slate-50">
                  <td className="px-4 py-3 font-mono text-xs text-slate-600">{des.code}</td>
                  <td className="px-4 py-3 font-medium text-slate-900">
                    {editingId === des.id ? (
                      <input
                        value={editTitle}
                        onChange={(e) => setEditTitle(e.target.value)}
                        className="rounded border border-slate-300 px-2 py-1 text-sm w-full"
                      />
                    ) : (
                      des.title
                    )}
                  </td>
                  <td className="px-4 py-3 text-slate-700">
                    {editingId === des.id ? (
                      <input
                        type="number"
                        min={1}
                        value={editLevel}
                        onChange={(e) => setEditLevel(Number(e.target.value))}
                        className="rounded border border-slate-300 px-2 py-1 text-sm w-20"
                      />
                    ) : (
                      `Level ${des.level}`
                    )}
                  </td>
                  <td className="px-4 py-3 text-slate-700">{des.employeeCount}</td>
                  <td className="px-4 py-3 text-right space-x-2">
                    {editingId === des.id ? (
                      <>
                        <button
                          type="button"
                          onClick={() => updateMut.mutate({ id: des.id, payload: { title: editTitle, level: editLevel } })}
                          className="inline-flex items-center gap-1 rounded border border-emerald-200 px-2 py-1 text-xs text-emerald-700 hover:bg-emerald-50"
                        >
                          <Check className="h-3.5 w-3.5" /> Save
                        </button>
                        <button
                          type="button"
                          onClick={() => setEditingId(null)}
                          className="inline-flex items-center gap-1 rounded border border-slate-200 px-2 py-1 text-xs text-slate-600 hover:bg-slate-100"
                        >
                          <X className="h-3.5 w-3.5" /> Cancel
                        </button>
                      </>
                    ) : (
                      <>
                        <button
                          type="button"
                          onClick={() => {
                            setEditingId(des.id)
                            setEditTitle(des.title)
                            setEditLevel(des.level)
                          }}
                          className="inline-flex items-center gap-1 rounded border border-slate-200 px-2 py-1 text-xs text-slate-700 hover:bg-slate-100"
                        >
                          <Pencil className="h-3.5 w-3.5" /> Edit
                        </button>
                        <button
                          type="button"
                          onClick={() => deleteMut.mutate(des.id)}
                          className="inline-flex items-center gap-1 rounded border border-red-200 px-2 py-1 text-xs text-red-700 hover:bg-red-50"
                        >
                          <Trash2 className="h-3.5 w-3.5" /> Delete
                        </button>
                      </>
                    )}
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
