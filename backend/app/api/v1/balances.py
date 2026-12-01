from fastapi import APIRouter, Depends, Query, Request

from app.api.deps import CurrentUser, get_client_ip, get_current_user, require_hr_or_admin
from app.core.exceptions import ForbiddenError, NotFoundError
from app.database.prisma import Prisma, get_db
from app.models.enums import UserRole
from app.schemas.balance import (
    BalanceAdjustRequest,
    BalanceAllocateRequest,
    BalanceTransactionOut,
    LeaveBalanceOut,
)
from app.schemas.common import ApiResponse, PaginatedData
from app.services import balance_service


router = APIRouter(prefix="/balances", tags=["Balances"])


@router.get("/me", response_model=ApiResponse[list[LeaveBalanceOut]])
async def get_my_balances(
    leave_year: int | None = None,
    current_user: CurrentUser = Depends(get_current_user),
    db: Prisma = Depends(get_db),
):
    emp = await db.employee.find_unique(where={"userId": current_user.id})
    if not emp:
        raise NotFoundError("Employee profile not found")
    data = await balance_service.get_balances_for_employee(db, emp.id, leave_year=leave_year)
    return ApiResponse(data=data)


@router.get("", response_model=ApiResponse[PaginatedData[LeaveBalanceOut]])
async def list_all_balances(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    leave_year: int | None = None,
    employee_id: str | None = None,
    leave_type_id: str | None = None,
    search: str | None = None,
    sort_order: str = "asc",
    _current_user: CurrentUser = Depends(require_hr_or_admin),
    db: Prisma = Depends(get_db),
):
    data = await balance_service.list_all_balances(
        db,
        page=page,
        page_size=page_size,
        leave_year=leave_year,
        employee_id=employee_id,
        leave_type_id=leave_type_id,
        search=search,
        sort_order=sort_order,
    )
    return ApiResponse(data=data)


@router.get("/history", response_model=ApiResponse[PaginatedData[BalanceTransactionOut]])
async def get_balance_history(
    employee_id: str | None = None,
    leave_type_id: str | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    sort_order: str = "desc",
    current_user: CurrentUser = Depends(get_current_user),
    db: Prisma = Depends(get_db),
):
    target_emp_id = employee_id
    if current_user.role in (UserRole.EMPLOYEE, UserRole.MANAGER):
        own_emp = await db.employee.find_unique(where={"userId": current_user.id})
        if not own_emp:
            raise NotFoundError("Employee profile not found")
        if employee_id and employee_id != own_emp.id:
            if current_user.role == UserRole.MANAGER:
                target = await db.employee.find_unique(where={"id": employee_id})
                if not target or target.managerId != own_emp.id:
                    raise ForbiddenError("Cannot view balance history outside your reporting hierarchy")
            else:
                raise ForbiddenError("Cannot view another employee's balance history")
        else:
            target_emp_id = own_emp.id

    data = await balance_service.list_balance_transactions(
        db,
        employee_id=target_emp_id,
        leave_type_id=leave_type_id,
        page=page,
        page_size=page_size,
        sort_order=sort_order,
    )
    return ApiResponse(data=data)


@router.get("/employee/{employee_id}", response_model=ApiResponse[list[LeaveBalanceOut]])
async def get_employee_balances(
    employee_id: str,
    leave_year: int | None = None,
    current_user: CurrentUser = Depends(get_current_user),
    db: Prisma = Depends(get_db),
):
    emp = await db.employee.find_unique(where={"id": employee_id})
    if not emp or emp.deletedAt is not None:
        raise NotFoundError("Employee not found")
    if current_user.role not in (UserRole.HR_ADMIN, UserRole.SUPER_ADMIN):
        actor_emp = await db.employee.find_unique(where={"userId": current_user.id})
        is_self = emp.userId == current_user.id
        is_mgr = current_user.role == UserRole.MANAGER and actor_emp and emp.managerId == actor_emp.id
        if not is_self and not is_mgr:
            raise ForbiddenError("You do not have permission to view this employee's leave balances")
    data = await balance_service.get_balances_for_employee(db, employee_id, leave_year=leave_year)
    return ApiResponse(data=data)


@router.post("/allocate", response_model=ApiResponse[LeaveBalanceOut])
async def allocate_balance(
    payload: BalanceAllocateRequest,
    request: Request,
    current_user: CurrentUser = Depends(require_hr_or_admin),
    db: Prisma = Depends(get_db),
):
    data = await balance_service.allocate_balance(
        db, payload, actor_user_id=current_user.id, ip_address=get_client_ip(request)
    )
    return ApiResponse(data=data, message="Leave balance allocated")


@router.post("/adjust", response_model=ApiResponse[LeaveBalanceOut])
async def adjust_balance(
    payload: BalanceAdjustRequest,
    request: Request,
    current_user: CurrentUser = Depends(require_hr_or_admin),
    db: Prisma = Depends(get_db),
):
    data = await balance_service.adjust_balance(
        db, payload, actor_user_id=current_user.id, ip_address=get_client_ip(request)
    )
    return ApiResponse(data=data, message="Leave balance adjusted")
