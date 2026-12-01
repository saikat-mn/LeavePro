from fastapi import APIRouter, Depends, Query, Request

from app.api.deps import CurrentUser, get_client_ip, get_current_user, require_hr_or_admin
from app.database.prisma import Prisma, get_db
from app.schemas.common import ApiResponse, MessageResponse, PaginatedData
from app.schemas.organization import DepartmentCreate, DepartmentOut, DepartmentUpdate
from app.services import organization_service


router = APIRouter(prefix="/departments", tags=["Departments"])


@router.get("", response_model=ApiResponse[PaginatedData[DepartmentOut]])
async def list_departments(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: str | None = None,
    is_active: bool | None = None,
    sort_by: str = "name",
    sort_order: str = "asc",
    _current_user: CurrentUser = Depends(get_current_user),
    db: Prisma = Depends(get_db),
):
    data = await organization_service.list_departments(
        db,
        page=page,
        page_size=page_size,
        search=search,
        is_active=is_active,
        sort_by=sort_by,
        sort_order=sort_order,
    )
    return ApiResponse(data=data)


@router.post("", response_model=ApiResponse[DepartmentOut], status_code=201)
async def create_department(
    payload: DepartmentCreate,
    request: Request,
    current_user: CurrentUser = Depends(require_hr_or_admin),
    db: Prisma = Depends(get_db),
):
    data = await organization_service.create_department(
        db, payload, actor_user_id=current_user.id, ip_address=get_client_ip(request)
    )
    return ApiResponse(data=data, message="Department created")


@router.put("/{dept_id}", response_model=ApiResponse[DepartmentOut])
async def update_department(
    dept_id: str,
    payload: DepartmentUpdate,
    request: Request,
    current_user: CurrentUser = Depends(require_hr_or_admin),
    db: Prisma = Depends(get_db),
):
    data = await organization_service.update_department(
        db, dept_id, payload, actor_user_id=current_user.id, ip_address=get_client_ip(request)
    )
    return ApiResponse(data=data, message="Department updated")


@router.delete("/{dept_id}", response_model=ApiResponse[MessageResponse])
async def delete_department(
    dept_id: str,
    request: Request,
    current_user: CurrentUser = Depends(require_hr_or_admin),
    db: Prisma = Depends(get_db),
):
    await organization_service.delete_department(
        db, dept_id, actor_user_id=current_user.id, ip_address=get_client_ip(request)
    )
    return ApiResponse(data=MessageResponse(message="Department deleted"))
