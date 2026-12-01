import { useEffect, useState } from 'react'
import { useOrganizationSettings, useUpdateOrganizationSettings } from '@/hooks/useOrganization'
import { useToast } from '@/context/ToastContext'
import { extractErrorMessage } from '@/lib/utils'
import { Loader2, Save } from 'lucide-react'

const DAYS = [
  { label: 'Mon', value: 0 },
  { label: 'Tue', value: 1 },
  { label: 'Wed', value: 2 },
  { label: 'Thu', value: 3 },
  { label: 'Fri', value: 4 },
  { label: 'Sat', value: 5 },
  { label: 'Sun', value: 6 },
]

export default function OrgSettingsPage() {
  const { toast } = useToast()
  const { data, isLoading, isError } = useOrganizationSettings()
  const updateMut = useUpdateOrganizationSettings()

  const [organizationName, setOrganizationName] = useState('')
  const [weekendDays, setWeekendDays] = useState<number[]>([5, 6])
  const [leaveYearStartMonth, setLeaveYearStartMonth] = useState(1)
  const [leaveYearStartDay, setLeaveYearStartDay] = useState(1)
  const [currentLeaveYear, setCurrentLeaveYear] = useState(new Date().getFullYear())

  useEffect(() => {
    if (data) {
      setOrganizationName(data.organizationName)
      setWeekendDays(data.weekendDays)
      setLeaveYearStartMonth(data.leaveYearStartMonth)
      setLeaveYearStartDay(data.leaveYearStartDay)
      setCurrentLeaveYear(data.currentLeaveYear)
    }
  }, [data])

  const toggleDay = (val: number) => {
    setWeekendDays((prev) =>
      prev.includes(val) ? prev.filter((d) => d !== val) : [...prev, val].sort()
    )
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    try {
      await updateMut.mutateAsync({
        organizationName,
        weekendDays,
        leaveYearStartMonth,
        leaveYearStartDay,
        currentLeaveYear,
      })
      toast({ title: 'Organization settings saved', variant: 'success' })
    } catch (err) {
      toast({ title: 'Save failed', description: extractErrorMessage(err), variant: 'error' })
    }
  }

  if (isLoading) return <div className="p-8 text-sm text-slate-500">Loading settings...</div>
  if (isError) return <div className="p-8 text-sm text-red-600">Failed to load organization settings.</div>

  return (
    <div className="max-w-2xl space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-slate-900">Organization Settings</h2>
        <p className="text-slate-500 mt-1">Configure working days, weekend schedule, and leave year calendar.</p>
      </div>

      <form onSubmit={handleSubmit} className="bg-white rounded-xl border border-slate-200 p-6 space-y-5">
        <div>
          <label className="block text-sm font-medium text-slate-700 mb-1">Organization Name</label>
          <input
            value={organizationName}
            onChange={(e) => setOrganizationName(e.target.value)}
            required
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
        </div>

        <div>
          <label className="block text-sm font-medium text-slate-700 mb-2">Weekend Days (Excluded from Leave Duration)</label>
          <div className="flex flex-wrap gap-2">
            {DAYS.map((day) => {
              const active = weekendDays.includes(day.value)
              return (
                <button
                  key={day.value}
                  type="button"
                  onClick={() => toggleDay(day.value)}
                  className={`rounded-lg px-3.5 py-1.5 text-sm font-medium border transition-colors ${
                    active
                      ? 'bg-indigo-600 text-white border-indigo-600'
                      : 'bg-white text-slate-700 border-slate-300 hover:bg-slate-50'
                  }`}
                >
                  {day.label}
                </button>
              )
            })}
          </div>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">Current Leave Year</label>
            <input
              type="number"
              value={currentLeaveYear}
              onChange={(e) => setCurrentLeaveYear(Number(e.target.value))}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">Year Start Month</label>
            <input
              type="number"
              min={1}
              max={12}
              value={leaveYearStartMonth}
              onChange={(e) => setLeaveYearStartMonth(Number(e.target.value))}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">Year Start Day</label>
            <input
              type="number"
              min={1}
              max={31}
              value={leaveYearStartDay}
              onChange={(e) => setLeaveYearStartDay(Number(e.target.value))}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
        </div>

        <div className="flex justify-end pt-2">
          <button
            type="submit"
            disabled={updateMut.isPending}
            className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-5 py-2 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-60"
          >
            {updateMut.isPending ? <Loader2 className="h-4 w-4 animate-spin" /> : <Save className="h-4 w-4" />}
            Save Organization Settings
          </button>
        </div>
      </form>
    </div>
  )
}
