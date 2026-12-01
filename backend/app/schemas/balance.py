from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field

from app.models.enums import BalanceTransactionType


class LeaveTypeSummary(BaseModel):
    id: str
    name: str
    code: str
    color: str
    isPaid: bool


class BalanceEmployeeSummary(BaseModel):
    id: str
    employeeCode: str
    firstName: str
    lastName: str
    departmentName: str | None = None


class LeaveBalanceOut(BaseModel):
    id: str
    employeeId: str
    leaveTypeId: str
    leaveYear: int
    allocatedDays: Decimal
    carryForwardDays: Decimal
    adjustmentDays: Decimal
    usedDays: Decimal
    pendingReservedDays: Decimal
    availableDays: Decimal
    leaveType: LeaveTypeSummary | None = None
    employee: BalanceEmployeeSummary | None = None
    updatedAt: datetime


class BalanceAllocateRequest(BaseModel):
    employeeId: str
    leaveTypeId: str
    leaveYear: int = Field(ge=2020, le=2100)
    allocatedDays: Decimal = Field(ge=Decimal("0"), le=Decimal("365"))
    carryForwardDays: Decimal = Field(default=Decimal("0.00"), ge=Decimal("0"), le=Decimal("365"))
    reason: str = Field(min_length=3, max_length=300)


class BalanceAdjustRequest(BaseModel):
    employeeId: str
    leaveTypeId: str
    leaveYear: int = Field(ge=2020, le=2100)
    adjustmentDelta: Decimal = Field(ge=Decimal("-365"), le=Decimal("365"))
    reason: str = Field(min_length=3, max_length=300)


class BalanceTransactionOut(BaseModel):
    id: str
    leaveBalanceId: str
    employeeId: str
    leaveRequestId: str | None = None
    transactionType: BalanceTransactionType
    days: Decimal
    balanceBefore: Decimal
    balanceAfter: Decimal
    reason: str
    performedById: str
    performedByEmail: str | None = None
    leaveTypeName: str | None = None
    createdAt: datetime
