import { useEffect, useState } from 'react'
import { useOrganizationSettings, useUpdateOrganizationSettings } from '@/hooks/useOrganization'
import { useToast } from '@/context/ToastContext'
import { extractErrorMessage } from '@/lib/utils'
import { Loader2, Save } from 'lucide-react'

export default function SystemSettingsPage() {
  const { toast } = useToast()
  const { data, isLoading, isError } = useOrganizationSettings()
  const updateMut = useUpdateOrganizationSettings()

  const [maxLoginAttempts, setMaxLoginAttempts] = useState(5)
  const [lockoutMinutes, setLockoutMinutes] = useState(15)
  const [sessionTimeoutMinutes, setSessionTimeoutMinutes] = useState(15)
  const [enforceCsrf, setEnforceCsrf] = useState(true)
  const [allowSelfRegistration, setAllowSelfRegistration] = useState(false)

  useEffect(() => {
    if (data) {
      setMaxLoginAttempts(data.maxLoginAttempts)
      setLockoutMinutes(data.lockoutMinutes)
      setSessionTimeoutMinutes(data.sessionTimeoutMinutes)
      setEnforceCsrf(data.enforceCsrf)
      setAllowSelfRegistration(data.allowSelfRegistration)
    }
  }, [data])

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    try {
      await updateMut.mutateAsync({
        maxLoginAttempts,
        lockoutMinutes,
        sessionTimeoutMinutes,
        enforceCsrf,
        allowSelfRegistration,
      })
      toast({ title: 'Security & system settings saved', variant: 'success' })
    } catch (err) {
      toast({ title: 'Save failed', description: extractErrorMessage(err), variant: 'error' })
    }
  }

  if (isLoading) return <div className="p-8 text-sm text-slate-500">Loading security settings...</div>
  if (isError) return <div className="p-8 text-sm text-red-600">Failed to load system settings.</div>

  return (
    <div className="max-w-2xl space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-slate-900">System & Security Settings</h2>
        <p className="text-slate-500 mt-1">Configure login rate limiting, lockout policies, and CSRF enforcement.</p>
      </div>

      <form onSubmit={handleSubmit} className="bg-white rounded-xl border border-slate-200 p-6 space-y-5">
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">Max Login Attempts</label>
            <input
              type="number"
              min={1}
              max={20}
              value={maxLoginAttempts}
              onChange={(e) => setMaxLoginAttempts(Number(e.target.value))}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">Lockout Duration (min)</label>
            <input
              type="number"
              min={1}
              max={1440}
              value={lockoutMinutes}
              onChange={(e) => setLockoutMinutes(Number(e.target.value))}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">Session Timeout (min)</label>
            <input
              type="number"
              min={5}
              max={1440}
              value={sessionTimeoutMinutes}
              onChange={(e) => setSessionTimeoutMinutes(Number(e.target.value))}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
        </div>

        <div className="space-y-3 pt-2">
          <label className="flex items-center gap-2.5 text-sm text-slate-700">
            <input
              type="checkbox"
              checked={enforceCsrf}
              onChange={(e) => setEnforceCsrf(e.target.checked)}
            />
            Enforce CSRF token validation on state-changing requests
          </label>
          <label className="flex items-center gap-2.5 text-sm text-slate-700">
            <input
              type="checkbox"
              checked={allowSelfRegistration}
              onChange={(e) => setAllowSelfRegistration(e.target.checked)}
            />
            Allow employee self-registration
          </label>
        </div>

        <div className="flex justify-end pt-2">
          <button
            type="submit"
            disabled={updateMut.isPending}
            className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-5 py-2 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-60"
          >
            {updateMut.isPending ? <Loader2 className="h-4 w-4 animate-spin" /> : <Save className="h-4 w-4" />}
            Save Security Settings
          </button>
        </div>
      </form>
    </div>
  )
}
