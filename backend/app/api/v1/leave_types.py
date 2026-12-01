from fastapi import APIRouter, Depends, Query, Request

from app.api.deps import CurrentUser, get_client_ip, get_current_user, require_hr_or_admin
from app.database.prisma import Prisma, get_db
from app.schemas.common import ApiResponse, MessageResponse, PaginatedData
from app.schemas.organization import LeaveTypeCreate, LeaveTypeOut, LeaveTypeUpdate
from app.services import organization_service


router = APIRouter(prefix="/leave-types", tags=["Leave Types"])


@router.get("", response_model=ApiResponse[PaginatedData[LeaveTypeOut]])
async def list_leave_types(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: str | None = None,
    is_active: bool | None = None,
    sort_by: str = "name",
    sort_order: str = "asc",
    _current_user: CurrentUser = Depends(get_current_user),
    db: Prisma = Depends(get_db),
):
    data = await organization_service.list_leave_types(
        db,
        page=page,
        page_size=page_size,
        search=search,
        is_active=is_active,
        sort_by=sort_by,
        sort_order=sort_order,
    )
    return ApiResponse(data=data)


@router.post("", response_model=ApiResponse[LeaveTypeOut], status_code=201)
async def create_leave_type(
    payload: LeaveTypeCreate,
    request: Request,
    current_user: CurrentUser = Depends(require_hr_or_admin),
    db: Prisma = Depends(get_db),
):
    data = await organization_service.create_leave_type(
        db, payload, actor_user_id=current_user.id, ip_address=get_client_ip(request)
    )
    return ApiResponse(data=data, message="Leave type created")


@router.put("/{lt_id}", response_model=ApiResponse[LeaveTypeOut])
async def update_leave_type(
    lt_id: str,
    payload: LeaveTypeUpdate,
    request: Request,
    current_user: CurrentUser = Depends(require_hr_or_admin),
    db: Prisma = Depends(get_db),
):
    data = await organization_service.update_leave_type(
        db, lt_id, payload, actor_user_id=current_user.id, ip_address=get_client_ip(request)
    )
    return ApiResponse(data=data, message="Leave type updated")


@router.delete("/{lt_id}", response_model=ApiResponse[MessageResponse])
async def delete_leave_type(
    lt_id: str,
    request: Request,
    current_user: CurrentUser = Depends(require_hr_or_admin),
    db: Prisma = Depends(get_db),
):
    await organization_service.delete_leave_type(
        db, lt_id, actor_user_id=current_user.id, ip_address=get_client_ip(request)
    )
    return ApiResponse(data=MessageResponse(message="Leave type deleted"))
