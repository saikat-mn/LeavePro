export type UserRole = 'EMPLOYEE' | 'MANAGER' | 'HR_ADMIN' | 'SUPER_ADMIN'
export type EmploymentStatus = 'ACTIVE' | 'ON_LEAVE' | 'INACTIVE' | 'TERMINATED'
export type LeaveStatus = 'PENDING' | 'APPROVED' | 'REJECTED' | 'CANCELLED'
export type DayPortion = 'FULL' | 'FIRST_HALF' | 'SECOND_HALF'
export type ApprovalDecision = 'APPROVED' | 'REJECTED'
export type NotificationType =
  | 'LEAVE_SUBMITTED'
  | 'LEAVE_APPROVED'
  | 'LEAVE_REJECTED'
  | 'LEAVE_CANCELLED'
  | 'ANNOUNCEMENT'
  | 'SYSTEM'

export interface PaginationMeta {
  page: number
  page_size: number
  total: number
  total_pages: number
}

export interface PaginatedData<T> {
  items: T[]
  meta: PaginationMeta
}

export interface ApiResponse<T> {
  success: boolean
  data: T
  message?: string | null
}

export interface DepartmentSummary {
  id: string
  name: string
  code: string
}

export interface DesignationSummary {
  id: string
  title: string
  code: string
}

export interface ManagerSummary {
  id: string
  employeeCode: string
  firstName: string
  lastName: string
}

export interface EmployeeBrief {
  id: string
  employeeCode: string
  firstName: string
  lastName: string
  phone?: string | null
  dateOfJoining: string
  employmentStatus: EmploymentStatus
  department?: DepartmentSummary | null
  designation?: DesignationSummary | null
  manager?: ManagerSummary | null
}

export interface AuthUser {
  id: string
  email: string
  role: UserRole
  isActive: boolean
  lastLoginAt?: string | null
  employee?: EmployeeBrief | null
}

export interface TokenResponse {
  accessToken: string
  tokenType: string
  expiresIn: number
  csrfToken: string
  user: AuthUser
}

export interface Employee {
  id: string
  userId: string
  email: string
  role: UserRole
  isActive: boolean
  employeeCode: string
  firstName: string
  lastName: string
  phone?: string | null
  emergencyContact?: string | null
  address?: string | null
  dateOfJoining: string
  employmentStatus: EmploymentStatus
  departmentId: string
  designationId: string
  managerId?: string | null
  department?: DepartmentSummary | null
  designation?: DesignationSummary | null
  manager?: ManagerSummary | null
  createdAt: string
  updatedAt: string
}

export interface UserRecord {
  id: string
  email: string
  role: UserRole
  isActive: boolean
  lastLoginAt?: string | null
  failedLoginAttempts: number
  lockedUntil?: string | null
  employee?: ManagerSummary | null
  createdAt: string
  updatedAt: string
}

export interface Department {
  id: string
  name: string
  code: string
  description?: string | null
  isActive: boolean
  employeeCount: number
  createdAt: string
  updatedAt: string
}

export interface Designation {
  id: string
  title: string
  code: string
  level: number
  description?: string | null
  isActive: boolean
  employeeCount: number
  createdAt: string
  updatedAt: string
}

export interface LeaveType {
  id: string
  name: string
  code: string
  description?: string | null
  color: string
  isPaid: boolean
  requiresDocument: boolean
  maxDaysPerYear: string
  allowHalfDay: boolean
  allowCarryForward: boolean
  maxCarryForwardDays: string
  isActive: boolean
  createdAt: string
  updatedAt: string
}

export interface LeavePolicy {
  id: string
  leaveTypeId: string
  leaveTypeName?: string | null
  leaveTypeCode?: string | null
  name: string
  minNoticeDays: number
  maxConsecutiveDays: number
  requiresManagerApproval: boolean
  requiresHrApproval: boolean
  hrApprovalMinDays?: string | null
  allowBackdated: boolean
  maxBackdatedDays: number
  requireDocumentAfterDays?: string | null
  isActive: boolean
  createdAt: string
  updatedAt: string
}

export interface OrganizationSettings {
  id: string
  organizationName: string
  weekendDays: number[]
  leaveYearStartMonth: number
  leaveYearStartDay: number
  currentLeaveYear: number
  maxLoginAttempts: number
  lockoutMinutes: number
  sessionTimeoutMinutes: number
  enforceCsrf: boolean
  allowSelfRegistration: boolean
  createdAt: string
  updatedAt: string
}

export interface LeaveBalance {
  id: string
  employeeId: string
  leaveTypeId: string
  leaveYear: number
  allocatedDays: string
  carryForwardDays: string
  adjustmentDays: string
  usedDays: string
  pendingReservedDays: string
  availableDays: string
  leaveType?: {
    id: string
    name: string
    code: string
    color: string
    isPaid: boolean
  } | null
  employee?: {
    id: string
    employeeCode: string
    firstName: string
    lastName: string
    departmentName?: string | null
  } | null
  updatedAt: string
}

export interface BalanceTransaction {
  id: string
  leaveBalanceId: string
  employeeId: string
  leaveRequestId?: string | null
  transactionType: string
  days: string
  balanceBefore: string
  balanceAfter: string
  reason: string
  performedById: string
  performedByEmail?: string | null
  leaveTypeName?: string | null
  createdAt: string
}

export interface LeavePreview {
  totalDays: string
  workingDays: number
  excludedWeekends: number
  excludedHolidays: number
  holidayNames: string[]
}

export interface ApprovalRecord {
  id: string
  leaveRequestId: string
  approverUserId: string
  approverName?: string | null
  approverEmail?: string | null
  stepOrder: number
  approverRole: UserRole
  decision: ApprovalDecision
  remarks?: string | null
  decidedAt: string
}

export interface LeaveRequest {
  id: string
  employeeId: string
  leaveTypeId: string
  startDate: string
  endDate: string
  dayPortion: DayPortion
  totalDays: string
  reason: string
  contactDuringLeave?: string | null
  attachmentOriginalName?: string | null
  attachmentMimeType?: string | null
  hasAttachment: boolean
  status: LeaveStatus
  currentApprovalStep: number
  requiresManagerApproval: boolean
  requiresHrApproval: boolean
  managerApprovedAt?: string | null
  hrApprovedAt?: string | null
  finalDecisionAt?: string | null
  cancelledAt?: string | null
  cancellationReason?: string | null
  createdAt: string
  updatedAt: string
  employee?: {
    id: string
    employeeCode: string
    firstName: string
    lastName: string
    departmentName?: string | null
    designationTitle?: string | null
    managerId?: string | null
  } | null
  leaveType?: {
    id: string
    name: string
    code: string
    color: string
    isPaid: boolean
  } | null
  approvals: ApprovalRecord[]
}

export interface CalendarEvent {
  id: string
  employeeId: string
  employeeName: string
  departmentName?: string | null
  leaveTypeId: string
  leaveTypeName: string
  leaveTypeColor: string
  startDate: string
  endDate: string
  totalDays: string
  dayPortion: DayPortion
  status: LeaveStatus
}

export interface Holiday {
  id: string
  name: string
  date: string
  description?: string | null
  isRecurring: boolean
  isActive: boolean
  createdAt: string
  updatedAt: string
}

export interface NotificationItem {
  id: string
  userId: string
  title: string
  message: string
  type: NotificationType
  relatedEntityType?: string | null
  relatedEntityId?: string | null
  isRead: boolean
  readAt?: string | null
  createdAt: string
}

export interface AuditLogItem {
  id: string
  actorUserId?: string | null
  actorEmail?: string | null
  action: string
  entityType: string
  entityId?: string | null
  beforeState?: unknown
  afterState?: unknown
  ipAddress?: string | null
  userAgent?: string | null
  createdAt: string
}

export interface DashboardStats {
  role: string
  cards: Record<string, string | number>
  charts: Record<string, Array<Record<string, string | number>>>
  recentItems: Array<Record<string, string | number>>
}

export interface MonthlyReportRow {
  month: number
  monthName: string
  totalRequests: number
  approvedRequests: number
  rejectedRequests: number
  pendingRequests: number
  totalApprovedDays: string
}

export interface DepartmentReportRow {
  departmentId: string
  departmentName: string
  departmentCode: string
  employeeCount: number
  totalRequests: number
  approvedRequests: number
  totalApprovedDays: string
}

export interface EmployeeReportRow {
  employeeId: string
  employeeCode: string
  employeeName: string
  departmentName: string
  totalRequests: number
  approvedRequests: number
  totalApprovedDays: string
  totalAvailableDays: string
}

export interface LeaveTypeReportRow {
  leaveTypeId: string
  leaveTypeName: string
  leaveTypeCode: string
  color: string
  totalRequests: number
  approvedRequests: number
  totalApprovedDays: string
}
