from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, Field

from app.models.enums import ApprovalDecision, DayPortion, LeaveStatus, UserRole
from app.schemas.balance import LeaveTypeSummary


class LeavePreviewRequest(BaseModel):
    startDate: date
    endDate: date
    dayPortion: DayPortion = DayPortion.FULL


class LeavePreviewOut(BaseModel):
    totalDays: Decimal
    workingDays: int
    excludedWeekends: int
    excludedHolidays: int
    holidayNames: list[str]


class LeaveCreateRequest(BaseModel):
    leaveTypeId: str
    startDate: date
    endDate: date
    dayPortion: DayPortion = DayPortion.FULL
    reason: str = Field(min_length=3, max_length=1000)
    contactDuringLeave: str | None = Field(default=None, max_length=100)


class LeaveUpdateRequest(BaseModel):
    startDate: date | None = None
    endDate: date | None = None
    dayPortion: DayPortion | None = None
    reason: str | None = Field(default=None, min_length=3, max_length=1000)
    contactDuringLeave: str | None = Field(default=None, max_length=100)


class LeaveCancelRequest(BaseModel):
    reason: str | None = Field(default=None, max_length=500)


class ApprovalRecordOut(BaseModel):
    id: str
    leaveRequestId: str
    approverUserId: str
    approverName: str | None = None
    approverEmail: str | None = None
    stepOrder: int
    approverRole: UserRole
    decision: ApprovalDecision
    remarks: str | None = None
    decidedAt: datetime


class LeaveEmployeeOut(BaseModel):
    id: str
    employeeCode: str
    firstName: str
    lastName: str
    departmentName: str | None = None
    designationTitle: str | None = None
    managerId: str | None = None


class LeaveRequestOut(BaseModel):
    id: str
    employeeId: str
    leaveTypeId: str
    startDate: date
    endDate: date
    dayPortion: DayPortion
    totalDays: Decimal
    reason: str
    contactDuringLeave: str | None = None
    attachmentOriginalName: str | None = None
    attachmentMimeType: str | None = None
    hasAttachment: bool = False
    status: LeaveStatus
    currentApprovalStep: int
    requiresManagerApproval: bool
    requiresHrApproval: bool
    managerApprovedAt: datetime | None = None
    hrApprovedAt: datetime | None = None
    finalDecisionAt: datetime | None = None
    cancelledAt: datetime | None = None
    cancellationReason: str | None = None
    createdAt: datetime
    updatedAt: datetime
    employee: LeaveEmployeeOut | None = None
    leaveType: LeaveTypeSummary | None = None
    approvals: list[ApprovalRecordOut] = []


class CalendarEventOut(BaseModel):
    id: str
    employeeId: str
    employeeName: str
    departmentName: str | None = None
    leaveTypeId: str
    leaveTypeName: str
    leaveTypeColor: str
    startDate: date
    endDate: date
    totalDays: Decimal
    dayPortion: DayPortion
    status: LeaveStatus
