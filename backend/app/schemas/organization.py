from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field


class DepartmentCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    code: str = Field(min_length=2, max_length=20)
    description: str | None = Field(default=None, max_length=500)


class DepartmentUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=100)
    code: str | None = Field(default=None, min_length=2, max_length=20)
    description: str | None = Field(default=None, max_length=500)
    isActive: bool | None = None


class DepartmentOut(BaseModel):
    id: str
    name: str
    code: str
    description: str | None = None
    isActive: bool
    employeeCount: int = 0
    createdAt: datetime
    updatedAt: datetime


class DesignationCreate(BaseModel):
    title: str = Field(min_length=2, max_length=100)
    code: str = Field(min_length=2, max_length=20)
    level: int = Field(default=1, ge=1, le=20)
    description: str | None = Field(default=None, max_length=500)


class DesignationUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=100)
    code: str | None = Field(default=None, min_length=2, max_length=20)
    level: int | None = Field(default=None, ge=1, le=20)
    description: str | None = Field(default=None, max_length=500)
    isActive: bool | None = None


class DesignationOut(BaseModel):
    id: str
    title: str
    code: str
    level: int
    description: str | None = None
    isActive: bool
    employeeCount: int = 0
    createdAt: datetime
    updatedAt: datetime


class LeaveTypeCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    code: str = Field(min_length=2, max_length=20)
    description: str | None = Field(default=None, max_length=500)
    color: str = Field(default="#3B82F6", pattern=r"^#[0-9A-Fa-f]{6}$")
    isPaid: bool = True
    requiresDocument: bool = False
    maxDaysPerYear: Decimal = Field(gt=Decimal("0"), le=Decimal("365"))
    allowHalfDay: bool = True
    allowCarryForward: bool = False
    maxCarryForwardDays: Decimal = Field(default=Decimal("0.00"), ge=Decimal("0"), le=Decimal("365"))


class LeaveTypeUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=100)
    code: str | None = Field(default=None, min_length=2, max_length=20)
    description: str | None = Field(default=None, max_length=500)
    color: str | None = Field(default=None, pattern=r"^#[0-9A-Fa-f]{6}$")
    isPaid: bool | None = None
    requiresDocument: bool | None = None
    maxDaysPerYear: Decimal | None = Field(default=None, gt=Decimal("0"), le=Decimal("365"))
    allowHalfDay: bool | None = None
    allowCarryForward: bool | None = None
    maxCarryForwardDays: Decimal | None = Field(default=None, ge=Decimal("0"), le=Decimal("365"))
    isActive: bool | None = None


class LeaveTypeOut(BaseModel):
    id: str
    name: str
    code: str
    description: str | None = None
    color: str
    isPaid: bool
    requiresDocument: bool
    maxDaysPerYear: Decimal
    allowHalfDay: bool
    allowCarryForward: bool
    maxCarryForwardDays: Decimal
    isActive: bool
    createdAt: datetime
    updatedAt: datetime


class LeavePolicyCreate(BaseModel):
    leaveTypeId: str
    name: str = Field(min_length=2, max_length=120)
    minNoticeDays: int = Field(default=0, ge=0, le=365)
    maxConsecutiveDays: int = Field(default=30, ge=1, le=365)
    requiresManagerApproval: bool = True
    requiresHrApproval: bool = False
    hrApprovalMinDays: Decimal | None = Field(default=None, ge=Decimal("0"), le=Decimal("365"))
    allowBackdated: bool = False
    maxBackdatedDays: int = Field(default=0, ge=0, le=365)
    requireDocumentAfterDays: Decimal | None = Field(default=None, ge=Decimal("0"), le=Decimal("365"))
    isActive: bool = True


class LeavePolicyUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    minNoticeDays: int | None = Field(default=None, ge=0, le=365)
    maxConsecutiveDays: int | None = Field(default=None, ge=1, le=365)
    requiresManagerApproval: bool | None = None
    requiresHrApproval: bool | None = None
    hrApprovalMinDays: Decimal | None = Field(default=None, ge=Decimal("0"), le=Decimal("365"))
    allowBackdated: bool | None = None
    maxBackdatedDays: int | None = Field(default=None, ge=0, le=365)
    requireDocumentAfterDays: Decimal | None = Field(default=None, ge=Decimal("0"), le=Decimal("365"))
    isActive: bool | None = None


class LeavePolicyOut(BaseModel):
    id: str
    leaveTypeId: str
    leaveTypeName: str | None = None
    leaveTypeCode: str | None = None
    name: str
    minNoticeDays: int
    maxConsecutiveDays: int
    requiresManagerApproval: bool
    requiresHrApproval: bool
    hrApprovalMinDays: Decimal | None = None
    allowBackdated: bool
    maxBackdatedDays: int
    requireDocumentAfterDays: Decimal | None = None
    isActive: bool
    createdAt: datetime
    updatedAt: datetime


class OrganizationSettingsUpdate(BaseModel):
    organizationName: str | None = Field(default=None, min_length=2, max_length=120)
    weekendDays: list[int] | None = None
    leaveYearStartMonth: int | None = Field(default=None, ge=1, le=12)
    leaveYearStartDay: int | None = Field(default=None, ge=1, le=31)
    currentLeaveYear: int | None = Field(default=None, ge=2020, le=2100)
    maxLoginAttempts: int | None = Field(default=None, ge=1, le=20)
    lockoutMinutes: int | None = Field(default=None, ge=1, le=1440)
    sessionTimeoutMinutes: int | None = Field(default=None, ge=5, le=1440)
    enforceCsrf: bool | None = None
    allowSelfRegistration: bool | None = None


class OrganizationSettingsOut(BaseModel):
    id: str
    organizationName: str
    weekendDays: list[int]
    leaveYearStartMonth: int
    leaveYearStartDay: int
    currentLeaveYear: int
    maxLoginAttempts: int
    lockoutMinutes: int
    sessionTimeoutMinutes: int
    enforceCsrf: bool
    allowSelfRegistration: bool
    createdAt: datetime
    updatedAt: datetime
