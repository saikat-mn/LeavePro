import { Outlet, NavLink, useNavigate } from 'react-router-dom'
import { useState } from 'react'
import {
  LayoutDashboard, Calendar, FileText, Clock, PieChart,
  Bell, User, LogOut, Menu, X, Users, Building2,
  Briefcase, Settings, ShieldCheck, ChevronDown,
  CheckSquare, BarChart3, Globe, FilePlus, History,
  ListChecks, Landmark, Tag, Scale, Gift,
} from 'lucide-react'
import { useAuth } from '@/context/AuthContext'
import { cn } from '@/lib/utils'
import type { UserRole } from '@/types'

interface NavItem {
  label: string
  to: string
  icon: React.ReactNode
  roles: UserRole[]
}

const NAV_ITEMS: NavItem[] = [
  // Employee
  { label: 'Dashboard', to: '/employee/dashboard', icon: <LayoutDashboard className="h-4 w-4" />, roles: ['EMPLOYEE','MANAGER','HR_ADMIN','SUPER_ADMIN'] },
  { label: 'Apply Leave', to: '/employee/apply', icon: <FilePlus className="h-4 w-4" />, roles: ['EMPLOYEE','MANAGER','HR_ADMIN','SUPER_ADMIN'] },
  { label: 'My Requests', to: '/employee/requests', icon: <FileText className="h-4 w-4" />, roles: ['EMPLOYEE','MANAGER','HR_ADMIN','SUPER_ADMIN'] },
  { label: 'Leave Balance', to: '/employee/balance', icon: <PieChart className="h-4 w-4" />, roles: ['EMPLOYEE','MANAGER','HR_ADMIN','SUPER_ADMIN'] },
  { label: 'Calendar', to: '/employee/calendar', icon: <Calendar className="h-4 w-4" />, roles: ['EMPLOYEE','MANAGER','HR_ADMIN','SUPER_ADMIN'] },
  { label: 'History', to: '/employee/history', icon: <History className="h-4 w-4" />, roles: ['EMPLOYEE','MANAGER','HR_ADMIN','SUPER_ADMIN'] },
  // Manager
  { label: 'Manager Dashboard', to: '/manager/dashboard', icon: <LayoutDashboard className="h-4 w-4" />, roles: ['MANAGER','HR_ADMIN','SUPER_ADMIN'] },
  { label: 'Pending Approvals', to: '/manager/approvals', icon: <CheckSquare className="h-4 w-4" />, roles: ['MANAGER','HR_ADMIN','SUPER_ADMIN'] },
  { label: 'Team Requests', to: '/manager/team-requests', icon: <ListChecks className="h-4 w-4" />, roles: ['MANAGER','HR_ADMIN','SUPER_ADMIN'] },
  { label: 'Team Members', to: '/manager/team', icon: <Users className="h-4 w-4" />, roles: ['MANAGER','HR_ADMIN','SUPER_ADMIN'] },
  { label: 'Team Calendar', to: '/manager/calendar', icon: <Calendar className="h-4 w-4" />, roles: ['MANAGER','HR_ADMIN','SUPER_ADMIN'] },
  { label: 'Approval History', to: '/manager/history', icon: <Clock className="h-4 w-4" />, roles: ['MANAGER','HR_ADMIN','SUPER_ADMIN'] },
  // HR
  { label: 'HR Dashboard', to: '/hr/dashboard', icon: <LayoutDashboard className="h-4 w-4" />, roles: ['HR_ADMIN','SUPER_ADMIN'] },
  { label: 'Employees', to: '/hr/employees', icon: <Users className="h-4 w-4" />, roles: ['HR_ADMIN','SUPER_ADMIN'] },
  { label: 'Departments', to: '/hr/departments', icon: <Building2 className="h-4 w-4" />, roles: ['HR_ADMIN','SUPER_ADMIN'] },
  { label: 'Designations', to: '/hr/designations', icon: <Briefcase className="h-4 w-4" />, roles: ['HR_ADMIN','SUPER_ADMIN'] },
  { label: 'Leave Types', to: '/hr/leave-types', icon: <Tag className="h-4 w-4" />, roles: ['HR_ADMIN','SUPER_ADMIN'] },
  { label: 'Leave Policies', to: '/hr/leave-policies', icon: <Scale className="h-4 w-4" />, roles: ['HR_ADMIN','SUPER_ADMIN'] },
  { label: 'Allocation', to: '/hr/allocation', icon: <Landmark className="h-4 w-4" />, roles: ['HR_ADMIN','SUPER_ADMIN'] },
  { label: 'All Leave Requests', to: '/hr/leave-requests', icon: <ListChecks className="h-4 w-4" />, roles: ['HR_ADMIN','SUPER_ADMIN'] },
  { label: 'Holidays', to: '/hr/holidays', icon: <Gift className="h-4 w-4" />, roles: ['HR_ADMIN','SUPER_ADMIN'] },
  { label: 'Reports', to: '/hr/reports', icon: <BarChart3 className="h-4 w-4" />, roles: ['HR_ADMIN','SUPER_ADMIN'] },
  { label: 'Audit Logs', to: '/hr/audit-logs', icon: <ShieldCheck className="h-4 w-4" />, roles: ['HR_ADMIN','SUPER_ADMIN'] },
  // Admin
  { label: 'Admin Dashboard', to: '/admin/dashboard', icon: <LayoutDashboard className="h-4 w-4" />, roles: ['SUPER_ADMIN'] },
  { label: 'Users', to: '/admin/users', icon: <Users className="h-4 w-4" />, roles: ['SUPER_ADMIN'] },
  { label: 'Org Settings', to: '/admin/org-settings', icon: <Globe className="h-4 w-4" />, roles: ['SUPER_ADMIN'] },
  { label: 'System Settings', to: '/admin/system-settings', icon: <Settings className="h-4 w-4" />, roles: ['SUPER_ADMIN'] },
]

const ROLE_LABELS: Record<UserRole, string> = {
  EMPLOYEE: 'Employee',
  MANAGER: 'Manager',
  HR_ADMIN: 'HR Admin',
  SUPER_ADMIN: 'Super Admin',
}

const ROLE_SECTIONS: { label: string; roles: UserRole[]; start: string }[] = [
  { label: 'My Leave', roles: ['EMPLOYEE','MANAGER','HR_ADMIN','SUPER_ADMIN'], start: '/employee' },
  { label: 'Manager', roles: ['MANAGER','HR_ADMIN','SUPER_ADMIN'], start: '/manager' },
  { label: 'HR Admin', roles: ['HR_ADMIN','SUPER_ADMIN'], start: '/hr' },
  { label: 'Admin', roles: ['SUPER_ADMIN'], start: '/admin' },
]

export default function AppLayout() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const [sidebarOpen, setSidebarOpen] = useState(true)
  const [userMenuOpen, setUserMenuOpen] = useState(false)

  const role = user?.role ?? 'EMPLOYEE'
  const displayName = user?.employee
    ? `${user.employee.firstName} ${user.employee.lastName}`
    : user?.email ?? ''

  const handleLogout = async () => {
    await logout()
    navigate('/login')
  }

  const visibleItems = NAV_ITEMS.filter((i) => i.roles.includes(role))

  return (
    <div className="flex h-screen bg-slate-50 overflow-hidden">
      {/* Sidebar */}
      <aside
        className={cn(
          'flex flex-col bg-navy-900 text-white transition-all duration-300 shrink-0',
          sidebarOpen ? 'w-64' : 'w-16'
        )}
        style={{ backgroundColor: '#0f172a' }}
      >
        {/* Logo */}
        <div className="flex items-center gap-3 px-4 py-5 border-b border-white/10">
          <div className="h-8 w-8 rounded-lg bg-indigo-600 flex items-center justify-center shrink-0">
            <Calendar className="h-5 w-5 text-white" />
          </div>
          {sidebarOpen && (
            <span className="font-bold text-lg tracking-tight">LeavePro</span>
          )}
        </div>

        {/* Nav */}
        <nav className="flex-1 overflow-y-auto py-4 px-2 space-y-6">
          {ROLE_SECTIONS.filter((s) => s.roles.includes(role)).map((section) => {
            const items = visibleItems.filter((i) => i.to.startsWith(section.start))
            if (!items.length) return null
            return (
              <div key={section.label}>
                {sidebarOpen && (
                  <p className="text-xs font-semibold text-slate-400 uppercase tracking-widest px-2 mb-2">
                    {section.label}
                  </p>
                )}
                <ul className="space-y-1">
                  {items.map((item) => (
                    <li key={item.to}>
                      <NavLink
                        to={item.to}
                        className={({ isActive }) =>
                          cn(
                            'flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition-colors',
                            isActive
                              ? 'bg-indigo-600 text-white'
                              : 'text-slate-300 hover:bg-white/10 hover:text-white'
                          )
                        }
                        title={!sidebarOpen ? item.label : undefined}
                      >
                        {item.icon}
                        {sidebarOpen && <span>{item.label}</span>}
                      </NavLink>
                    </li>
                  ))}
                </ul>
              </div>
            )
          })}
        </nav>

        {/* Collapse toggle */}
        <div className="border-t border-white/10 p-2">
          <button
            onClick={() => setSidebarOpen((v) => !v)}
            className="w-full flex items-center justify-center rounded-lg p-2 text-slate-400 hover:bg-white/10 hover:text-white transition-colors"
            aria-label="Toggle sidebar"
          >
            {sidebarOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
          </button>
        </div>
      </aside>

      {/* Main */}
      <div className="flex flex-col flex-1 overflow-hidden">
        {/* Top bar */}
        <header className="h-16 bg-white border-b border-slate-200 flex items-center justify-between px-6 shrink-0">
          <h1 className="text-lg font-semibold text-slate-800">
            {user?.role ? ROLE_LABELS[user.role] + ' Portal' : 'LeavePro'}
          </h1>

          <div className="flex items-center gap-3">
            {/* Notifications */}
            <NavLink
              to="/notifications"
              className="relative p-2 rounded-lg text-slate-500 hover:bg-slate-100 transition-colors"
              aria-label="Notifications"
            >
              <Bell className="h-5 w-5" />
            </NavLink>

            {/* User menu */}
            <div className="relative">
              <button
                onClick={() => setUserMenuOpen((v) => !v)}
                className="flex items-center gap-2 rounded-lg px-3 py-2 text-sm text-slate-700 hover:bg-slate-100 transition-colors"
              >
                <div className="h-7 w-7 rounded-full bg-indigo-100 flex items-center justify-center">
                  <User className="h-4 w-4 text-indigo-600" />
                </div>
                <span className="font-medium max-w-[120px] truncate">{displayName}</span>
                <ChevronDown className="h-4 w-4 text-slate-400" />
              </button>

              {userMenuOpen && (
                <div className="absolute right-0 mt-1 w-48 bg-white rounded-xl shadow-lg border border-slate-200 py-1 z-50">
                  <NavLink
                    to="/profile"
                    onClick={() => setUserMenuOpen(false)}
                    className="flex items-center gap-2 px-4 py-2 text-sm text-slate-700 hover:bg-slate-50"
                  >
                    <User className="h-4 w-4" /> Profile
                  </NavLink>
                  <hr className="my-1 border-slate-100" />
                  <button
                    onClick={handleLogout}
                    className="w-full flex items-center gap-2 px-4 py-2 text-sm text-red-600 hover:bg-red-50"
                  >
                    <LogOut className="h-4 w-4" /> Sign out
                  </button>
                </div>
              )}
            </div>
          </div>
        </header>

        {/* Page content */}
        <main className="flex-1 overflow-y-auto p-6">
          <Outlet />
        </main>
      </div>
    </div>
  )
}
