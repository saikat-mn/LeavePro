import React, { useState } from 'react'
import { useMutation } from '@tanstack/react-query'
import { apiClient } from '@/api/client'
import type { ApiResponse } from '@/types'
import { useAuth } from '@/context/AuthContext'
import { useToast } from '@/context/ToastContext'

interface ProfileForm {
  phone: string
  emergencyContactName: string
  emergencyContactPhone: string
  address: string
}

interface PasswordForm {
  currentPassword: string
  newPassword: string
  confirmPassword: string
}

const Profile: React.FC = () => {
  const { user } = useAuth()
  const { showToast } = useToast()

  const [profileForm, setProfileForm] = useState<ProfileForm>({
    phone: (user as any)?.phone ?? '',
    emergencyContactName: (user as any)?.emergencyContactName ?? '',
    emergencyContactPhone: (user as any)?.emergencyContactPhone ?? '',
    address: (user as any)?.address ?? '',
  })

  const [passwordForm, setPasswordForm] = useState<PasswordForm>({
    currentPassword: '',
    newPassword: '',
    confirmPassword: '',
  })

  const [activeTab, setActiveTab] = useState<'profile' | 'password'>('profile')

  const profileMutation = useMutation({
    mutationFn: async (data: ProfileForm) => {
      const res = await apiClient.put<ApiResponse<unknown>>('/employees/me', {
        phone: data.phone,
        emergencyContact: data.emergencyContactName || data.emergencyContactPhone || undefined,
        address: data.address,
      })
      return res.data
    },
    onSuccess: () => showToast('Profile updated successfully', 'success'),
    onError: (err: any) => showToast(err?.response?.data?.message ?? 'Failed to update profile', 'error'),
  })

  const passwordMutation = useMutation({
    mutationFn: async (data: PasswordForm) => {
      const res = await apiClient.post<ApiResponse<unknown>>('/auth/change-password', {
        currentPassword: data.currentPassword,
        newPassword: data.newPassword,
      })
      return res.data
    },
    onSuccess: () => {
      showToast('Password changed successfully', 'success')
      setPasswordForm({ currentPassword: '', newPassword: '', confirmPassword: '' })
    },
    onError: (err: any) => showToast(err?.response?.data?.message ?? 'Failed to change password', 'error'),
  })

  const handleProfileSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    profileMutation.mutate(profileForm)
  }

  const handlePasswordSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    if (passwordForm.newPassword !== passwordForm.confirmPassword) {
      showToast('New passwords do not match', 'error')
      return
    }
    if (passwordForm.newPassword.length < 8) {
      showToast('Password must be at least 8 characters', 'error')
      return
    }
    passwordMutation.mutate(passwordForm)
  }

  const initials = user?.employee
    ? `${user.employee.firstName?.charAt(0) ?? ''}${user.employee.lastName?.charAt(0) ?? ''}`
    : user?.email?.charAt(0).toUpperCase() ?? '?'

  return (
    <div className="max-w-2xl mx-auto py-8 px-4">
      <h1 className="text-2xl font-bold text-slate-800 mb-6">My Profile</h1>

      {/* User Info Card */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-6 mb-6">
        <div className="flex items-center gap-5">
          <div className="w-16 h-16 rounded-full bg-indigo-600 flex items-center justify-center text-white text-2xl font-bold">
            {initials}
          </div>
          <div>
            <h2 className="text-xl font-semibold text-slate-800">
              {user?.employee ? `${user.employee.firstName} ${user.employee.lastName}` : user?.email}
            </h2>
            <p className="text-slate-500 text-sm">{user?.email}</p>
            <span className="inline-block mt-1 px-2.5 py-0.5 bg-indigo-100 text-indigo-700 text-xs font-medium rounded-full">
              {(user as any)?.role ?? 'Employee'}
            </span>
          </div>
        </div>
        {(user as any)?.employeeCode && (
          <div className="mt-4 pt-4 border-t border-slate-100 grid grid-cols-2 gap-4 text-sm">
            <div><span className="text-slate-500">Employee Code:</span> <span className="font-medium text-slate-700">{(user as any).employeeCode}</span></div>
            <div><span className="text-slate-500">Department:</span> <span className="font-medium text-slate-700">{(user as any).department ?? '—'}</span></div>
            <div><span className="text-slate-500">Designation:</span> <span className="font-medium text-slate-700">{(user as any).designation ?? '—'}</span></div>
            <div><span className="text-slate-500">Join Date:</span> <span className="font-medium text-slate-700">{(user as any).joinDate ? new Date((user as any).joinDate).toLocaleDateString() : '—'}</span></div>
          </div>
        )}
      </div>

      {/* Tabs */}
      <div className="flex gap-1 bg-slate-100 rounded-lg p-1 mb-5 w-fit">
        <button onClick={() => setActiveTab('profile')}
          className={`px-5 py-1.5 rounded-md text-sm font-medium transition-colors ${activeTab === 'profile' ? 'bg-white text-indigo-700 shadow-sm' : 'text-slate-600'}`}>
          Edit Profile
        </button>
        <button onClick={() => setActiveTab('password')}
          className={`px-5 py-1.5 rounded-md text-sm font-medium transition-colors ${activeTab === 'password' ? 'bg-white text-indigo-700 shadow-sm' : 'text-slate-600'}`}>
          Change Password
        </button>
      </div>

      {/* Profile Form */}
      {activeTab === 'profile' && (
        <form onSubmit={handleProfileSubmit} className="bg-white rounded-xl border border-slate-200 shadow-sm p-6 space-y-4">
          <FormField
            label="Phone Number"
            type="tel"
            value={profileForm.phone}
            onChange={(v) => setProfileForm((p) => ({ ...p, phone: v }))}
            placeholder="+1-555-0100"
          />
          <FormField
            label="Emergency Contact Name"
            type="text"
            value={profileForm.emergencyContactName}
            onChange={(v) => setProfileForm((p) => ({ ...p, emergencyContactName: v }))}
            placeholder="Contact person name"
          />
          <FormField
            label="Emergency Contact Phone"
            type="tel"
            value={profileForm.emergencyContactPhone}
            onChange={(v) => setProfileForm((p) => ({ ...p, emergencyContactPhone: v }))}
            placeholder="+1-555-0101"
          />
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">Address</label>
            <textarea
              value={profileForm.address}
              onChange={(e) => setProfileForm((p) => ({ ...p, address: e.target.value }))}
              rows={3}
              placeholder="Street, City, State, ZIP"
              className="w-full border border-slate-300 rounded-lg px-3 py-2 text-slate-800 text-sm focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 outline-none resize-none"
            />
          </div>
          <button
            type="submit"
            disabled={profileMutation.isPending}
            className="w-full bg-indigo-600 text-white rounded-lg py-2.5 font-medium hover:bg-indigo-700 disabled:opacity-50 transition-colors text-sm"
          >
            {profileMutation.isPending ? 'Saving...' : 'Save Changes'}
          </button>
        </form>
      )}

      {/* Password Form */}
      {activeTab === 'password' && (
        <form onSubmit={handlePasswordSubmit} className="bg-white rounded-xl border border-slate-200 shadow-sm p-6 space-y-4">
          <FormField
            label="Current Password"
            type="password"
            value={passwordForm.currentPassword}
            onChange={(v) => setPasswordForm((p) => ({ ...p, currentPassword: v }))}
            placeholder="Enter current password"
            required
          />
          <FormField
            label="New Password"
            type="password"
            value={passwordForm.newPassword}
            onChange={(v) => setPasswordForm((p) => ({ ...p, newPassword: v }))}
            placeholder="Minimum 8 characters"
            required
          />
          <FormField
            label="Confirm New Password"
            type="password"
            value={passwordForm.confirmPassword}
            onChange={(v) => setPasswordForm((p) => ({ ...p, confirmPassword: v }))}
            placeholder="Re-enter new password"
            required
          />
          <button
            type="submit"
            disabled={passwordMutation.isPending}
            className="w-full bg-indigo-600 text-white rounded-lg py-2.5 font-medium hover:bg-indigo-700 disabled:opacity-50 transition-colors text-sm"
          >
            {passwordMutation.isPending ? 'Changing...' : 'Change Password'}
          </button>
        </form>
      )}
    </div>
  )
}

const FormField: React.FC<{
  label: string; type: string; value: string;
  onChange: (v: string) => void; placeholder?: string; required?: boolean
}> = ({ label, type, value, onChange, placeholder, required }) => (
  <div>
    <label className="block text-sm font-medium text-slate-700 mb-1">{label}</label>
    <input
      type={type}
      value={value}
      onChange={(e) => onChange(e.target.value)}
      placeholder={placeholder}
      required={required}
      className="w-full border border-slate-300 rounded-lg px-3 py-2 text-slate-800 text-sm focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 outline-none"
    />
  </div>
)

export default Profile
