import { Routes, Route, Navigate } from 'react-router-dom'
import { useAuth } from './context/AuthContext'
import { type UserRole } from './types'

// Layouts
import AppLayout from './components/layout/AppLayout'

// Public pages
import LoginPage from './pages/auth/LoginPage'
import ForgotPasswordPage from './pages/auth/ForgotPasswordPage'
import ResetPasswordPage from './pages/auth/ResetPasswordPage'
import UnauthorizedPage from './pages/misc/UnauthorizedPage'
import NotFoundPage from './pages/misc/NotFoundPage'

// Employee pages
import EmployeeDashboard from './pages/employee/Dashboard'
import ApplyLeave from './pages/employee/ApplyLeave'
import MyRequests from './pages/employee/MyRequests'
import RequestDetails from './pages/employee/RequestDetails'
import LeaveBalance from './pages/employee/LeaveBalance'
import LeaveCalendar from './pages/employee/LeaveCalendar'
import LeaveHistory from './pages/employee/LeaveHistory'
import NotificationsPage from './pages/shared/Notifications'
import ProfilePage from './pages/shared/Profile'

// Manager pages
import ManagerDashboard from './pages/manager/Dashboard'
import PendingApprovals from './pages/manager/PendingApprovals'
import TeamRequests from './pages/manager/TeamRequests'
import ApprovalDetails from './pages/manager/ApprovalDetails'
import TeamCalendar from './pages/manager/TeamCalendar'
import TeamMembers from './pages/manager/TeamMembers'
import ApprovalHistory from './pages/manager/ApprovalHistory'

// HR pages
import HRDashboard from './pages/hr/Dashboard'
import EmployeesPage from './pages/hr/Employees'
import AddEmployee from './pages/hr/AddEmployee'
import EditEmployee from './pages/hr/EditEmployee'
import DepartmentsPage from './pages/hr/Departments'
import DesignationsPage from './pages/hr/Designations'
import LeaveTypesPage from './pages/hr/LeaveTypes'
import LeavePoliciesPage from './pages/hr/LeavePolicies'
import AllocationPage from './pages/hr/Allocation'
import HRLeaveRequests from './pages/hr/LeaveRequests'
import HolidaysPage from './pages/hr/Holidays'
import ReportsPage from './pages/hr/Reports'
import AuditLogsPage from './pages/hr/AuditLogs'

// Admin pages
import AdminDashboard from './pages/admin/Dashboard'
import UsersPage from './pages/admin/Users'
import OrgSettingsPage from './pages/admin/OrgSettings'
import SystemSettingsPage from './pages/admin/SystemSettings'

function LoadingScreen() {
  return (
    <div className="min-h-screen flex items-center justify-center bg-slate-50">
      <div className="flex flex-col items-center gap-4">
        <div className="h-10 w-10 rounded-full border-4 border-indigo-600 border-t-transparent animate-spin" />
        <p className="text-slate-500 text-sm font-medium">Loading LeavePro…</p>
      </div>
    </div>
  )
}

function ProtectedRoute({
  children,
  roles,
}: {
  children: React.ReactNode
  roles?: UserRole[]
}) {
  const { isAuthenticated, isLoading, user } = useAuth()
  if (isLoading) return <LoadingScreen />
  if (!isAuthenticated) return <Navigate to="/login" replace />
  if (roles && user && !roles.includes(user.role)) return <Navigate to="/unauthorized" replace />
  return <>{children}</>
}

function RoleHome() {
  const { user } = useAuth()
  if (!user) return <Navigate to="/login" replace />
  switch (user.role) {
    case 'SUPER_ADMIN': return <Navigate to="/admin/dashboard" replace />
    case 'HR_ADMIN': return <Navigate to="/hr/dashboard" replace />
    case 'MANAGER': return <Navigate to="/manager/dashboard" replace />
    default: return <Navigate to="/employee/dashboard" replace />
  }
}

export default function App() {
  return (
    <Routes>
      {/* Public */}
      <Route path="/login" element={<LoginPage />} />
      <Route path="/forgot-password" element={<ForgotPasswordPage />} />
      <Route path="/reset-password" element={<ResetPasswordPage />} />
      <Route path="/unauthorized" element={<UnauthorizedPage />} />

      {/* Root redirect */}
      <Route path="/" element={<ProtectedRoute><RoleHome /></ProtectedRoute>} />

      {/* Employee */}
      <Route element={<ProtectedRoute roles={['EMPLOYEE','MANAGER','HR_ADMIN','SUPER_ADMIN']}><AppLayout /></ProtectedRoute>}>
        <Route path="/employee/dashboard" element={<EmployeeDashboard />} />
        <Route path="/employee/apply" element={<ApplyLeave />} />
        <Route path="/employee/requests" element={<MyRequests />} />
        <Route path="/employee/requests/:id" element={<RequestDetails />} />
        <Route path="/employee/balance" element={<LeaveBalance />} />
        <Route path="/employee/calendar" element={<LeaveCalendar />} />
        <Route path="/employee/history" element={<LeaveHistory />} />
        <Route path="/notifications" element={<NotificationsPage />} />
        <Route path="/profile" element={<ProfilePage />} />
      </Route>

      {/* Manager */}
      <Route element={<ProtectedRoute roles={['MANAGER','HR_ADMIN','SUPER_ADMIN']}><AppLayout /></ProtectedRoute>}>
        <Route path="/manager/dashboard" element={<ManagerDashboard />} />
        <Route path="/manager/approvals" element={<PendingApprovals />} />
        <Route path="/manager/approvals/:id" element={<ApprovalDetails />} />
        <Route path="/manager/team-requests" element={<TeamRequests />} />
        <Route path="/manager/calendar" element={<TeamCalendar />} />
        <Route path="/manager/team" element={<TeamMembers />} />
        <Route path="/manager/history" element={<ApprovalHistory />} />
      </Route>

      {/* HR */}
      <Route element={<ProtectedRoute roles={['HR_ADMIN','SUPER_ADMIN']}><AppLayout /></ProtectedRoute>}>
        <Route path="/hr/dashboard" element={<HRDashboard />} />
        <Route path="/hr/employees" element={<EmployeesPage />} />
        <Route path="/hr/employees/add" element={<AddEmployee />} />
        <Route path="/hr/employees/:id/edit" element={<EditEmployee />} />
        <Route path="/hr/departments" element={<DepartmentsPage />} />
        <Route path="/hr/designations" element={<DesignationsPage />} />
        <Route path="/hr/leave-types" element={<LeaveTypesPage />} />
        <Route path="/hr/leave-policies" element={<LeavePoliciesPage />} />
        <Route path="/hr/allocation" element={<AllocationPage />} />
        <Route path="/hr/leave-requests" element={<HRLeaveRequests />} />
        <Route path="/hr/holidays" element={<HolidaysPage />} />
        <Route path="/hr/reports" element={<ReportsPage />} />
        <Route path="/hr/audit-logs" element={<AuditLogsPage />} />
      </Route>

      {/* Admin */}
      <Route element={<ProtectedRoute roles={['SUPER_ADMIN']}><AppLayout /></ProtectedRoute>}>
        <Route path="/admin/dashboard" element={<AdminDashboard />} />
        <Route path="/admin/users" element={<UsersPage />} />
        <Route path="/admin/org-settings" element={<OrgSettingsPage />} />
        <Route path="/admin/system-settings" element={<SystemSettingsPage />} />
      </Route>

      <Route path="*" element={<NotFoundPage />} />
    </Routes>
  )
}
