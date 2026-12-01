import React, { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { apiClient } from '@/api/client'
import type { ApiResponse } from '@/types'

interface CalendarEvent {
  id: string
  employeeName: string
  leaveTypeName: string
  startDate: string
  endDate: string
  status: string
}

const DAYS = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat']
const MONTHS = ['January', 'February', 'March', 'April', 'May', 'June',
  'July', 'August', 'September', 'October', 'November', 'December']

const MEMBER_COLORS = [
  'bg-indigo-200 text-indigo-900',
  'bg-green-200 text-green-900',
  'bg-pink-200 text-pink-900',
  'bg-amber-200 text-amber-900',
  'bg-purple-200 text-purple-900',
  'bg-teal-200 text-teal-900',
  'bg-orange-200 text-orange-900',
  'bg-cyan-200 text-cyan-900',
]

const TeamCalendar: React.FC = () => {
  const today = new Date()
  const [viewDate, setViewDate] = useState(new Date(today.getFullYear(), today.getMonth(), 1))
  const year = viewDate.getFullYear()
  const month = viewDate.getMonth()

  const { data: events, isLoading } = useQuery({
    queryKey: ['calendar', 'team', year, month],
    queryFn: async () => {
      const startDate = new Date(year, month, 1).toISOString().split('T')[0]
      const endDate = new Date(year, month + 1, 0).toISOString().split('T')[0]
      const res = await apiClient.get<ApiResponse<{ items: CalendarEvent[] }>>(
        `/leaves/calendar?scope=team&startDate=${startDate}&endDate=${endDate}`
      )
      return res.data.data?.items ?? []
    },
  })

  const prevMonth = () => setViewDate(new Date(year, month - 1, 1))
  const nextMonth = () => setViewDate(new Date(year, month + 1, 1))

  const firstDay = new Date(year, month, 1).getDay()
  const daysInMonth = new Date(year, month + 1, 0).getDate()

  // Build employee color map
  const empColorMap: Record<string, string> = {}
  let colorIdx = 0
  ;(events ?? []).forEach((e) => {
    if (!empColorMap[e.employeeName]) {
      empColorMap[e.employeeName] = MEMBER_COLORS[colorIdx % MEMBER_COLORS.length]
      colorIdx++
    }
  })

  const getEventsForDay = (day: number) => {
    const dateStr = `${year}-${String(month + 1).padStart(2, '0')}-${String(day).padStart(2, '0')}`
    return (events ?? []).filter((e) => {
      const start = e.startDate.split('T')[0]
      const end = e.endDate.split('T')[0]
      return dateStr >= start && dateStr <= end
    })
  }

  const cells: (number | null)[] = [
    ...Array(firstDay).fill(null),
    ...Array.from({ length: daysInMonth }, (_, i) => i + 1),
  ]
  while (cells.length % 7 !== 0) cells.push(null)

  return (
    <div className="max-w-5xl mx-auto py-8 px-4">
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-bold text-slate-800">Team Calendar</h1>
        <div className="flex items-center gap-4">
          <button onClick={prevMonth} className="p-2 rounded-lg hover:bg-slate-100 text-slate-600">
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 19l-7-7 7-7" />
            </svg>
          </button>
          <span className="text-lg font-semibold text-slate-700 w-44 text-center">{MONTHS[month]} {year}</span>
          <button onClick={nextMonth} className="p-2 rounded-lg hover:bg-slate-100 text-slate-600">
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
            </svg>
          </button>
        </div>
      </div>

      {/* Legend */}
      {Object.keys(empColorMap).length > 0 && (
        <div className="flex flex-wrap gap-3 mb-4">
          {Object.entries(empColorMap).map(([name, cls]) => (
            <div key={name} className="flex items-center gap-1.5 text-xs text-slate-600">
              <span className={`inline-block w-3 h-3 rounded-sm ${cls.split(' ')[0]}`} />
              {name}
            </div>
          ))}
        </div>
      )}

      <div className="bg-white rounded-xl shadow-sm border border-slate-200 overflow-hidden">
        <div className="grid grid-cols-7 border-b border-slate-200">
          {DAYS.map((d) => (
            <div key={d} className="text-center py-3 text-xs font-semibold text-slate-500 uppercase tracking-wide">{d}</div>
          ))}
        </div>
        {isLoading ? (
          <div className="p-12 text-center">
            <div className="inline-block w-8 h-8 border-4 border-indigo-600 border-t-transparent rounded-full animate-spin" />
            <p className="mt-2 text-slate-500 text-sm">Loading team calendar...</p>
          </div>
        ) : (
          <div className="grid grid-cols-7">
            {cells.map((day, idx) => {
              const dayEvents = day ? getEventsForDay(day) : []
              const isToday = day === today.getDate() && month === today.getMonth() && year === today.getFullYear()
              return (
                <div key={idx} className={`min-h-24 border-b border-r border-slate-100 p-1.5 ${!day ? 'bg-slate-50' : ''}`}>
                  {day && (
                    <>
                      <div className={`text-xs font-medium w-6 h-6 flex items-center justify-center rounded-full mb-1 ${
                        isToday ? 'bg-indigo-600 text-white' : 'text-slate-700'
                      }`}>{day}</div>
                      <div className="space-y-0.5">
                        {dayEvents.slice(0, 3).map((e) => (
                          <div
                            key={e.id}
                            title={`${e.employeeName} – ${e.leaveTypeName}`}
                            className={`text-xs px-1.5 py-0.5 rounded truncate font-medium ${empColorMap[e.employeeName] ?? 'bg-indigo-100 text-indigo-700'}`}
                          >
                            {e.employeeName.split(' ')[0]}
                          </div>
                        ))}
                        {dayEvents.length > 3 && (
                          <div className="text-xs text-slate-400 px-1">+{dayEvents.length - 3} more</div>
                        )}
                      </div>
                    </>
                  )}
                </div>
              )
            })}
          </div>
        )}
      </div>
    </div>
  )
}

export default TeamCalendar
