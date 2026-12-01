from decimal import Decimal
from typing import Any

from pydantic import BaseModel


class DashboardMetricItem(BaseModel):
    label: str
    value: Any


class DashboardStatsOut(BaseModel):
    role: str
    cards: dict[str, Any]
    charts: dict[str, Any] = {}
    recentItems: list[dict[str, Any]] = []


class MonthlyReportRow(BaseModel):
    month: int
    monthName: str
    totalRequests: int
    approvedRequests: int
    rejectedRequests: int
    pendingRequests: int
    totalApprovedDays: Decimal


class AnnualReportRow(BaseModel):
    leaveYear: int
    totalRequests: int
    approvedRequests: int
    rejectedRequests: int
    cancelledRequests: int
    pendingRequests: int
    totalApprovedDays: Decimal


class DepartmentReportRow(BaseModel):
    departmentId: str
    departmentName: str
    departmentCode: str
    employeeCount: int
    totalRequests: int
    approvedRequests: int
    totalApprovedDays: Decimal


class EmployeeReportRow(BaseModel):
    employeeId: str
    employeeCode: str
    employeeName: str
    departmentName: str
    totalRequests: int
    approvedRequests: int
    totalApprovedDays: Decimal
    totalAvailableDays: Decimal


class LeaveTypeReportRow(BaseModel):
    leaveTypeId: str
    leaveTypeName: str
    leaveTypeCode: str
    color: str
    totalRequests: int
    approvedRequests: int
    totalApprovedDays: Decimal
