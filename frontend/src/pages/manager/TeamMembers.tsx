import React from 'react'
import { useQuery } from '@tanstack/react-query'
import { apiClient } from '@/api/client'
import type { ApiResponse } from '@/types'

interface TeamMember {
  id: string
  employeeCode: string
  name: string
  email: string
  designation: string
  status: 'ACTIVE' | 'INACTIVE'
  currentLeaveStatus?: 'ON_LEAVE' | 'AVAILABLE'
  balances: { leaveTypeName: string; available: number }[]
}

const TeamMembers: React.FC = () => {
  const { data: members, isLoading, isError } = useQuery({
    queryKey: ['team', 'members'],
    queryFn: async () => {
      const res = await apiClient.get<ApiResponse<{ items: TeamMember[] }>>('/manager/team')
      return res.data.data?.items ?? []
    },
  })

  return (
    <div className="max-w-6xl mx-auto py-8 px-4">
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-bold text-slate-800">Team Members</h1>
        {members && (
          <span className="text-sm text-slate-500 bg-slate-100 px-3 py-1 rounded-full">{members.length} member{members.length !== 1 ? 's' : ''}</span>
        )}
      </div>

      {isLoading ? (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {[1, 2, 3, 4].map((i) => (
            <div key={i} className="bg-white rounded-xl border border-slate-200 p-6 animate-pulse h-40" />
          ))}
        </div>
      ) : isError ? (
        <div className="text-center text-red-500 py-8">Failed to load team members.</div>
      ) : !members?.length ? (
        <div className="text-center text-slate-400 py-12">No team members found.</div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {members.map((member) => (
            <div key={member.id} className="bg-white rounded-xl border border-slate-200 shadow-sm p-5 hover:shadow-md transition-shadow">
              <div className="flex items-start gap-4">
                <div className="w-12 h-12 rounded-full bg-indigo-100 flex items-center justify-center text-indigo-700 font-bold text-lg flex-shrink-0">
                  {member.name.charAt(0)}
                </div>
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2 flex-wrap">
                    <h3 className="font-semibold text-slate-800">{member.name}</h3>
                    <span className={`text-xs px-2 py-0.5 rounded-full font-medium ${
                      member.currentLeaveStatus === 'ON_LEAVE'
                        ? 'bg-amber-100 text-amber-700'
                        : 'bg-green-100 text-green-700'
                    }`}>
                      {member.currentLeaveStatus === 'ON_LEAVE' ? 'On Leave' : 'Available'}
                    </span>
                    <span className={`text-xs px-2 py-0.5 rounded-full font-medium ${
                      member.status === 'ACTIVE' ? 'bg-slate-100 text-slate-600' : 'bg-red-100 text-red-600'
                    }`}>
                      {member.status.charAt(0) + member.status.slice(1).toLowerCase()}
                    </span>
                  </div>
                  <p className="text-sm text-slate-500">{member.designation} · {member.employeeCode}</p>
                  <p className="text-xs text-slate-400 mt-0.5">{member.email}</p>

                  {member.balances?.length > 0 && (
                    <div className="mt-3 flex flex-wrap gap-2">
                      {member.balances.map((b) => (
                        <div key={b.leaveTypeName} className="text-xs bg-slate-50 border border-slate-200 rounded-lg px-2.5 py-1">
                          <span className="text-slate-500">{b.leaveTypeName}: </span>
                          <span className={`font-semibold ${b.available <= 2 ? 'text-red-600' : 'text-green-700'}`}>{b.available}</span>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}

export default TeamMembers
