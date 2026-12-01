import { useState } from 'react'
import { useQueryClient, useMutation } from '@tanstack/react-query'
import { useDepartments } from '@/hooks/useOrganization'
import { organizationService } from '@/services/organizationService'
import { useToast } from '@/context/ToastContext'
import { extractErrorMessage } from '@/lib/utils'
import { Plus, Trash2, Pencil, Check, X } from 'lucide-react'

export default function DepartmentsPage() {
  const qc = useQueryClient()
  const { toast } = useToast()
  const { data, isLoading, isError } = useDepartments({ page_size: 100 })

  const [name, setName] = useState('')
  const [code, setCode] = useState('')
  const [description, setDescription] = useState('')
  const [editingId, setEditingId] = useState<string | null>(null)
  const [editName, setEditName] = useState('')
  const [editDesc, setEditDesc] = useState('')

  const createMut = useMutation({
    mutationFn: organizationService.createDepartment,
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['departments'] })
      setName('')
      setCode('')
      setDescription('')
      toast({ title: 'Department created', variant: 'success' })
    },
    onError: (err) => toast({ title: 'Failed', description: extractErrorMessage(err), variant: 'error' }),
  })

  const updateMut = useMutation({
    mutationFn: ({ id, payload }: { id: string; payload: { name: string; description: string } }) =>
      organizationService.updateDepartment(id, payload),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['departments'] })
      setEditingId(null)
      toast({ title: 'Department updated', variant: 'success' })
    },
    onError: (err) => toast({ title: 'Update failed', description: extractErrorMessage(err), variant: 'error' }),
  })

  const deleteMut = useMutation({
    mutationFn: organizationService.deleteDepartment,
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['departments'] })
      toast({ title: 'Department deleted', variant: 'success' })
    },
    onError: (err) => toast({ title: 'Delete failed', description: extractErrorMessage(err), variant: 'error' }),
  })

  const handleCreate = (e: React.FormEvent) => {
    e.preventDefault()
    if (!name.trim() || !code.trim()) return
    createMut.mutate({ name: name.trim(), code: code.trim().toUpperCase(), description: description.trim() || undefined })
  }

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-slate-900">Departments</h2>
        <p className="text-slate-500 mt-1">Manage organizational departments.</p>
      </div>

      <form onSubmit={handleCreate} className="bg-white rounded-xl border border-slate-200 p-5 flex flex-wrap gap-3 items-end">
        <div className="flex-1 min-w-[180px]">
          <label className="block text-xs font-medium text-slate-600 mb-1">Department Name *</label>
          <input
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="e.g. Engineering"
            required
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
        </div>
        <div className="w-36">
          <label className="block text-xs font-medium text-slate-600 mb-1">Code *</label>
          <input
            value={code}
            onChange={(e) => setCode(e.target.value)}
            placeholder="ENG"
            required
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm uppercase"
          />
        </div>
        <div className="flex-1 min-w-[200px]">
          <label className="block text-xs font-medium text-slate-600 mb-1">Description</label>
          <input
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            placeholder="Optional description"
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
          <div className="p-8 text-center text-sm text-slate-500">Loading departments...</div>
        ) : isError ? (
          <div className="p-8 text-center text-sm text-red-600">Failed to load departments.</div>
        ) : !data?.items.length ? (
          <div className="p-8 text-center text-sm text-slate-500">No departments found.</div>
        ) : (
          <table className="w-full text-sm text-left">
            <thead className="bg-slate-50 text-slate-600 font-medium border-b border-slate-200">
              <tr>
                <th className="px-4 py-3">Code</th>
                <th className="px-4 py-3">Name</th>
                <th className="px-4 py-3">Description</th>
                <th className="px-4 py-3">Employees</th>
                <th className="px-4 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {data.items.map((dept) => (
                <tr key={dept.id} className="hover:bg-slate-50">
                  <td className="px-4 py-3 font-mono text-xs text-slate-600">{dept.code}</td>
                  <td className="px-4 py-3 font-medium text-slate-900">
                    {editingId === dept.id ? (
                      <input
                        value={editName}
                        onChange={(e) => setEditName(e.target.value)}
                        className="rounded border border-slate-300 px-2 py-1 text-sm w-full"
                      />
                    ) : (
                      dept.name
                    )}
                  </td>
                  <td className="px-4 py-3 text-slate-600">
                    {editingId === dept.id ? (
                      <input
                        value={editDesc}
                        onChange={(e) => setEditDesc(e.target.value)}
                        className="rounded border border-slate-300 px-2 py-1 text-sm w-full"
                      />
                    ) : (
                      dept.description || '—'
                    )}
                  </td>
                  <td className="px-4 py-3 text-slate-700">{dept.employeeCount}</td>
                  <td className="px-4 py-3 text-right space-x-2">
                    {editingId === dept.id ? (
                      <>
                        <button
                          type="button"
                          onClick={() => updateMut.mutate({ id: dept.id, payload: { name: editName, description: editDesc } })}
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
                            setEditingId(dept.id)
                            setEditName(dept.name)
                            setEditDesc(dept.description ?? '')
                          }}
                          className="inline-flex items-center gap-1 rounded border border-slate-200 px-2 py-1 text-xs text-slate-700 hover:bg-slate-100"
                        >
                          <Pencil className="h-3.5 w-3.5" /> Edit
                        </button>
                        <button
                          type="button"
                          onClick={() => deleteMut.mutate(dept.id)}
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
