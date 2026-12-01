from datetime import date, datetime

from pydantic import BaseModel, EmailStr, Field

from app.models.enums import EmploymentStatus, UserRole


class DepartmentSummary(BaseModel):
    id: str
    name: str
    code: str


class DesignationSummary(BaseModel):
    id: str
    title: str
    code: str


class ManagerSummary(BaseModel):
    id: str
    employeeCode: str
    firstName: str
    lastName: str


class EmployeeBriefOut(BaseModel):
    id: str
    employeeCode: str
    firstName: str
    lastName: str
    phone: str | None = None
    dateOfJoining: date
    employmentStatus: EmploymentStatus
    department: DepartmentSummary | None = None
    designation: DesignationSummary | None = None
    manager: ManagerSummary | None = None


class AuthUserOut(BaseModel):
    id: str
    email: str
    role: UserRole
    isActive: bool
    lastLoginAt: datetime | None = None
    employee: EmployeeBriefOut | None = None


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class TokenResponse(BaseModel):
    accessToken: str
    tokenType: str = "bearer"
    expiresIn: int
    csrfToken: str
    user: AuthUserOut


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str = Field(min_length=10, max_length=256)
    newPassword: str = Field(min_length=8, max_length=128)


class ChangePasswordRequest(BaseModel):
    currentPassword: str = Field(min_length=1, max_length=128)
    newPassword: str = Field(min_length=8, max_length=128)
