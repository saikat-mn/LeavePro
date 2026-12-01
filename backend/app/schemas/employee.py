from datetime import date, datetime

from pydantic import BaseModel, EmailStr, Field

from app.models.enums import EmploymentStatus, UserRole
from app.schemas.auth import DepartmentSummary, DesignationSummary, ManagerSummary


class EmployeeCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    role: UserRole = UserRole.EMPLOYEE
    employeeCode: str = Field(min_length=2, max_length=30)
    firstName: str = Field(min_length=1, max_length=80)
    lastName: str = Field(min_length=1, max_length=80)
    phone: str | None = Field(default=None, max_length=30)
    emergencyContact: str | None = Field(default=None, max_length=60)
    address: str | None = Field(default=None, max_length=300)
    dateOfJoining: date
    departmentId: str
    designationId: str
    managerId: str | None = None


class EmployeeUpdate(BaseModel):
    firstName: str | None = Field(default=None, min_length=1, max_length=80)
    lastName: str | None = Field(default=None, min_length=1, max_length=80)
    phone: str | None = Field(default=None, max_length=30)
    emergencyContact: str | None = Field(default=None, max_length=60)
    address: str | None = Field(default=None, max_length=300)
    dateOfJoining: date | None = None
    employmentStatus: EmploymentStatus | None = None
    departmentId: str | None = None
    designationId: str | None = None
    managerId: str | None = None
    role: UserRole | None = None


class EmployeeProfileUpdate(BaseModel):
    phone: str | None = Field(default=None, max_length=30)
    emergencyContact: str | None = Field(default=None, max_length=60)
    address: str | None = Field(default=None, max_length=300)


class EmployeeStatusUpdate(BaseModel):
    isActive: bool | None = None
    employmentStatus: EmploymentStatus | None = None


class EmployeeOut(BaseModel):
    id: str
    userId: str
    email: str
    role: UserRole
    isActive: bool
    employeeCode: str
    firstName: str
    lastName: str
    phone: str | None = None
    emergencyContact: str | None = None
    address: str | None = None
    dateOfJoining: date
    employmentStatus: EmploymentStatus
    departmentId: str
    designationId: str
    managerId: str | None = None
    department: DepartmentSummary | None = None
    designation: DesignationSummary | None = None
    manager: ManagerSummary | None = None
    createdAt: datetime
    updatedAt: datetime


class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    role: UserRole = UserRole.EMPLOYEE
    isActive: bool = True


class UserUpdate(BaseModel):
    email: EmailStr | None = None
    role: UserRole | None = None
    isActive: bool | None = None
    password: str | None = Field(default=None, min_length=8, max_length=128)


class UserRoleUpdate(BaseModel):
    role: UserRole


class UserStatusUpdate(BaseModel):
    isActive: bool


class UserOut(BaseModel):
    id: str
    email: str
    role: UserRole
    isActive: bool
    lastLoginAt: datetime | None = None
    failedLoginAttempts: int
    lockedUntil: datetime | None = None
    employee: ManagerSummary | None = None
    createdAt: datetime
    updatedAt: datetime
