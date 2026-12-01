import React, { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { apiClient } from '@/api/client'
import type { ApiResponse } from '@/types'
import { useToast } from '@/context/ToastContext'

interface LeaveType {
  id: string
  name: string
  code: string
  description?: string
}

interface LeaveBalance {
  leaveTypeId: string
  leaveTypeName: string
  allocated: number
  used: number
  pending: number
  available: number
}

interface PreviewResult {
  totalDays: number
  workingDays: number
  holidays: number
  weekends: number
}

const ApplyLeave: React.FC = () => {
  const navigate = useNavigate()
  const { showToast } = useToast()
  const queryClient = useQueryClient()

  const [form, setForm] = useState({
    leaveTypeId: '',
    startDate: '',
    endDate: '',
    dayPortion: 'FULL',
    reason: '',
    contactDuringLeave: '',
  })
  const [attachment, setAttachment] = useState<File | null>(null)
  const [preview, setPreview] = useState<PreviewResult | null>(null)
  const [previewLoading, setPreviewLoading] = useState(false)

  const { data: leaveTypesData, isLoading: typesLoading } = useQuery({
    queryKey: ['leave-types'],
    queryFn: async () => {
      const res = await apiClient.get<ApiResponse<{ items: LeaveType[] }>>('/leave-types')
      return res.data.data?.items ?? []
    },
  })

  const { data: balancesData } = useQuery({
    queryKey: ['balances', 'me'],
    queryFn: async () => {
      const res = await apiClient.get<ApiResponse<Array<{
        leaveTypeId: string
        allocatedDays: string | number
        usedDays: string | number
        pendingReservedDays: string | number
        availableDays: string | number
        leaveType?: { name: string }
      }>>>('/balances/me')
      return (res.data.data ?? []).map((b) => ({
        leaveTypeId: b.leaveTypeId,
        leaveTypeName: b.leaveType?.name ?? '',
        allocated: Number(b.allocatedDays),
        used: Number(b.usedDays),
        pending: Number(b.pendingReservedDays),
        available: Number(b.availableDays),
      }))
    },
  })

  const selectedBalance = balancesData?.find((b) => b.leaveTypeId === form.leaveTypeId)

  useEffect(() => {
    if (form.startDate && form.endDate && form.leaveTypeId) {
      fetchPreview()
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [form.startDate, form.endDate, form.dayPortion, form.leaveTypeId])

  const fetchPreview = async () => {
    setPreviewLoading(true)
    try {
      const res = await apiClient.post<ApiResponse<PreviewResult>>('/leaves/preview', {
        leaveTypeId: form.leaveTypeId,
        startDate: form.startDate,
        endDate: form.endDate,
        dayPortion: form.dayPortion,
      })
      setPreview(res.data.data ?? null)
    } catch {
      setPreview(null)
    } finally {
      setPreviewLoading(false)
    }
  }

  const mutation = useMutation({
    mutationFn: async () => {
      const formData = new FormData()
      Object.entries(form).forEach(([k, v]) => formData.append(k, v))
      if (attachment) formData.append('attachment', attachment)
      const res = await apiClient.post<ApiResponse<unknown>>('/leaves', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      })
      return res.data
    },
    onSuccess: () => {
      showToast('Leave application submitted successfully', 'success')
      queryClient.invalidateQueries({ queryKey: ['leaves'] })
      queryClient.invalidateQueries({ queryKey: ['balances'] })
      navigate('/employee/my-requests')
    },
    onError: (err: any) => {
      showToast(err?.response?.data?.message ?? 'Failed to submit leave application', 'error')
    },
  })

  const handleChange = (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement | HTMLTextAreaElement>) => {
    setForm((prev) => ({ ...prev, [e.target.name]: e.target.value }))
  }

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0] ?? null
    setAttachment(file)
  }

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    if (!form.leaveTypeId || !form.startDate || !form.endDate || !form.reason) {
      showToast('Please fill in all required fields', 'error')
      return
    }
    mutation.mutate()
  }

  return (
    <div className="max-w-2xl mx-auto py-8 px-4">
      <h1 className="text-2xl font-bold text-slate-800 mb-6">Apply for Leave</h1>

      <form onSubmit={handleSubmit} className="bg-white rounded-xl shadow-sm border border-slate-200 p-6 space-y-6">
        {/* Leave Type */}
        <div>
          <label className="block text-sm font-medium text-slate-700 mb-1">
            Leave Type <span className="text-red-500">*</span>
          </label>
          {typesLoading ? (
            <div className="h-10 bg-slate-100 rounded animate-pulse" />
          ) : (
            <select
              name="leaveTypeId"
              value={form.leaveTypeId}
              onChange={handleChange}
              required
              className="w-full border border-slate-300 rounded-lg px-3 py-2 text-slate-800 focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 outline-none"
            >
              <option value="">Select leave type</option>
              {leaveTypesData?.map((lt) => (
                <option key={lt.id} value={lt.id}>{lt.name}</option>
              ))}
            </select>
          )}
        </div>

        {/* Balance Info */}
        {selectedBalance && (
          <div className="bg-indigo-50 border border-indigo-200 rounded-lg p-4 grid grid-cols-4 gap-3 text-center text-sm">
            <div>
              <div className="text-slate-500">Allocated</div>
              <div className="font-semibold text-slate-800">{selectedBalance.allocated}</div>
            </div>
            <div>
              <div className="text-slate-500">Used</div>
              <div className="font-semibold text-slate-800">{selectedBalance.used}</div>
            </div>
            <div>
              <div className="text-slate-500">Pending</div>
              <div className="font-semibold text-amber-600">{selectedBalance.pending}</div>
            </div>
            <div>
              <div className="text-slate-500">Available</div>
              <div className="font-semibold text-green-600">{selectedBalance.available}</div>
            </div>
          </div>
        )}

        {/* Dates */}
        <div className="grid grid-cols-2 gap-4">
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">
              Start Date <span className="text-red-500">*</span>
            </label>
            <input
              type="date"
              name="startDate"
              value={form.startDate}
              onChange={handleChange}
              required
              className="w-full border border-slate-300 rounded-lg px-3 py-2 text-slate-800 focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 outline-none"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">
              End Date <span className="text-red-500">*</span>
            </label>
            <input
              type="date"
              name="endDate"
              value={form.endDate}
              onChange={handleChange}
              required
              className="w-full border border-slate-300 rounded-lg px-3 py-2 text-slate-800 focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 outline-none"
            />
          </div>
        </div>

        {/* Day Portion */}
        <div>
          <label className="block text-sm font-medium text-slate-700 mb-1">Day Portion</label>
          <select
            name="dayPortion"
            value={form.dayPortion}
            onChange={handleChange}
            className="w-full border border-slate-300 rounded-lg px-3 py-2 text-slate-800 focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 outline-none"
          >
            <option value="FULL">Full Day</option>
            <option value="FIRST_HALF">First Half</option>
            <option value="SECOND_HALF">Second Half</option>
          </select>
        </div>

        {/* Preview */}
        {(previewLoading || preview) && (
          <div className="bg-slate-50 border border-slate-200 rounded-lg p-4">
            <div className="text-sm font-medium text-slate-600 mb-2">Duration Preview</div>
            {previewLoading ? (
              <div className="h-5 bg-slate-200 rounded animate-pulse" />
            ) : preview ? (
              <div className="grid grid-cols-2 gap-2 text-sm">
                <span className="text-slate-500">Working Days:</span>
                <span className="font-semibold text-indigo-700">{preview.workingDays}</span>
                <span className="text-slate-500">Total Calendar Days:</span>
                <span className="font-semibold text-slate-800">{preview.totalDays}</span>
                <span className="text-slate-500">Weekends Excluded:</span>
                <span className="text-slate-800">{preview.weekends}</span>
                <span className="text-slate-500">Holidays Excluded:</span>
                <span className="text-slate-800">{preview.holidays}</span>
              </div>
            ) : null}
          </div>
        )}

        {/* Reason */}
        <div>
          <label className="block text-sm font-medium text-slate-700 mb-1">
            Reason <span className="text-red-500">*</span>
          </label>
          <textarea
            name="reason"
            value={form.reason}
            onChange={handleChange}
            required
            rows={3}
            placeholder="Please provide reason for leave..."
            className="w-full border border-slate-300 rounded-lg px-3 py-2 text-slate-800 focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 outline-none resize-none"
          />
        </div>

        {/* Contact During Leave */}
        <div>
          <label className="block text-sm font-medium text-slate-700 mb-1">Contact During Leave</label>
          <input
            type="text"
            name="contactDuringLeave"
            value={form.contactDuringLeave}
            onChange={handleChange}
            placeholder="Phone number or email"
            className="w-full border border-slate-300 rounded-lg px-3 py-2 text-slate-800 focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 outline-none"
          />
        </div>

        {/* File Upload */}
        <div>
          <label className="block text-sm font-medium text-slate-700 mb-1">Supporting Document</label>
          <input
            type="file"
            accept=".pdf,.jpg,.jpeg,.png"
            onChange={handleFileChange}
            className="w-full text-sm text-slate-600 file:mr-4 file:py-2 file:px-4 file:rounded-lg file:border-0 file:text-sm file:font-medium file:bg-indigo-50 file:text-indigo-700 hover:file:bg-indigo-100"
          />
          <p className="mt-1 text-xs text-slate-400">PDF, JPG, PNG up to 5MB</p>
        </div>

        {/* Actions */}
        <div className="flex gap-3 pt-2">
          <button
            type="button"
            onClick={() => navigate(-1)}
            className="flex-1 border border-slate-300 text-slate-700 rounded-lg py-2 font-medium hover:bg-slate-50 transition-colors"
          >
            Cancel
          </button>
          <button
            type="submit"
            disabled={mutation.isPending}
            className="flex-1 bg-indigo-600 text-white rounded-lg py-2 font-medium hover:bg-indigo-700 disabled:opacity-50 transition-colors"
          >
            {mutation.isPending ? 'Submitting...' : 'Submit Application'}
          </button>
        </div>
      </form>
    </div>
  )
}

export default ApplyLeave
