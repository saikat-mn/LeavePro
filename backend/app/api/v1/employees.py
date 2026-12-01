from fastapi import APIRouter, Depends, Query, Request

from app.api.deps import (
    CurrentUser,
    get_client_ip,
    get_current_user,
    require_hr_or_admin,
)
from app.core.exceptions import ForbiddenError
from app.database.prisma import Prisma, get_db
from app.models.enums import EmploymentStatus, UserRole
from app.schemas.common import ApiResponse, PaginatedData
from app.schemas.employee import (
    EmployeeCreate,
    EmployeeOut,
    EmployeeProfileUpdate,
    EmployeeStatusUpdate,
    EmployeeUpdate,
)
from app.services import employee_service


router = APIRouter(prefix="/employees", tags=["Employees"])


@router.get("", response_model=ApiResponse[PaginatedData[EmployeeOut]])
async def list_employees(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: str | None = None,
    department_id: str | None = None,
    designation_id: str | None = None,
    manager_id: str | None = None,
    employment_status: EmploymentStatus | None = None,
    is_active: bool | None = None,
    sort_by: str = "firstName",
    sort_order: str = "asc",
    current_user: CurrentUser = Depends(require_hr_or_admin),
    db: Prisma = Depends(get_db),
):
    data = await employee_service.list_employees(
        db,
        page=page,
        page_size=page_size,
        search=search,
        department_id=department_id,
        designation_id=designation_id,
        manager_id=manager_id,
        employment_status=employment_status,
        is_active=is_active,
        sort_by=sort_by,
        sort_order=sort_order,
    )
    return ApiResponse(data=data)


@router.get("/me", response_model=ApiResponse[EmployeeOut])
async def get_my_profile(
    current_user: CurrentUser = Depends(get_current_user),
    db: Prisma = Depends(get_db),
):
    data = await employee_service.get_my_employee(db, current_user.id)
    return ApiResponse(data=data)


@router.put("/me", response_model=ApiResponse[EmployeeOut])
async def update_my_profile(
    payload: EmployeeProfileUpdate,
    request: Request,
    current_user: CurrentUser = Depends(get_current_user),
    db: Prisma = Depends(get_db),
):
    data = await employee_service.update_my_employee(
        db, current_user.id, payload, ip_address=get_client_ip(request)
    )
    return ApiResponse(data=data, message="Profile updated")


@router.get("/{employee_id}", response_model=ApiResponse[EmployeeOut])
async def get_employee(
    employee_id: str,
    current_user: CurrentUser = Depends(get_current_user),
    db: Prisma = Depends(get_db),
):
    emp = await employee_service.get_employee_by_id(db, employee_id)
    if current_user.role in (UserRole.HR_ADMIN, UserRole.SUPER_ADMIN):
        return ApiResponse(data=emp)
    if emp.userId == current_user.id:
        return ApiResponse(data=emp)
    if current_user.role == UserRole.MANAGER:
        mgr_emp = await db.employee.find_unique(where={"userId": current_user.id})
        if mgr_emp and emp.managerId == mgr_emp.id:
            return ApiResponse(data=emp)
    raise ForbiddenError("You do not have permission to view this employee")


@router.post("", response_model=ApiResponse[EmployeeOut], status_code=201)
async def create_employee(
    payload: EmployeeCreate,
    request: Request,
    current_user: CurrentUser = Depends(require_hr_or_admin),
    db: Prisma = Depends(get_db),
):
    data = await employee_service.create_employee(
        db,
        payload,
        actor_user_id=current_user.id,
        actor_role=current_user.role,
        ip_address=get_client_ip(request),
    )
    return ApiResponse(data=data, message="Employee created successfully")


@router.put("/{employee_id}", response_model=ApiResponse[EmployeeOut])
async def update_employee(
    employee_id: str,
    payload: EmployeeUpdate,
    request: Request,
    current_user: CurrentUser = Depends(require_hr_or_admin),
    db: Prisma = Depends(get_db),
):
    data = await employee_service.update_employee(
        db,
        employee_id,
        payload,
        actor_user_id=current_user.id,
        actor_role=current_user.role,
        ip_address=get_client_ip(request),
    )
    return ApiResponse(data=data, message="Employee updated successfully")


@router.patch("/{employee_id}/status", response_model=ApiResponse[EmployeeOut])
async def update_employee_status(
    employee_id: str,
    payload: EmployeeStatusUpdate,
    request: Request,
    current_user: CurrentUser = Depends(require_hr_or_admin),
    db: Prisma = Depends(get_db),
):
    data = await employee_service.update_employee_status(
        db,
        employee_id,
        payload,
        actor_user_id=current_user.id,
        actor_role=current_user.role,
        ip_address=get_client_ip(request),
    )
    return ApiResponse(data=data, message="Employee status updated")
