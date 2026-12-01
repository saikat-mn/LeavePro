from fastapi import APIRouter, Depends, Query, Request

from app.api.deps import CurrentUser, get_client_ip, require_super_admin
from app.database.prisma import Prisma, get_db
from app.models.enums import UserRole
from app.schemas.common import ApiResponse, PaginatedData
from app.schemas.employee import UserCreate, UserOut, UserRoleUpdate, UserStatusUpdate, UserUpdate
from app.services import user_service


router = APIRouter(prefix="/users", tags=["Users"])


@router.get("", response_model=ApiResponse[PaginatedData[UserOut]])
async def list_users(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: str | None = None,
    role: UserRole | None = None,
    is_active: bool | None = None,
    sort_by: str = "createdAt",
    sort_order: str = "desc",
    _current_user: CurrentUser = Depends(require_super_admin),
    db: Prisma = Depends(get_db),
):
    data = await user_service.list_users(
        db,
        page=page,
        page_size=page_size,
        search=search,
        role=role,
        is_active=is_active,
        sort_by=sort_by,
        sort_order=sort_order,
    )
    return ApiResponse(data=data)


@router.post("", response_model=ApiResponse[UserOut], status_code=201)
async def create_user(
    payload: UserCreate,
    request: Request,
    current_user: CurrentUser = Depends(require_super_admin),
    db: Prisma = Depends(get_db),
):
    data = await user_service.create_user(
        db, payload, actor_user_id=current_user.id, ip_address=get_client_ip(request)
    )
    return ApiResponse(data=data, message="User created")


@router.put("/{user_id}", response_model=ApiResponse[UserOut])
async def update_user(
    user_id: str,
    payload: UserUpdate,
    request: Request,
    current_user: CurrentUser = Depends(require_super_admin),
    db: Prisma = Depends(get_db),
):
    data = await user_service.update_user(
        db, user_id, payload, actor_user_id=current_user.id, ip_address=get_client_ip(request)
    )
    return ApiResponse(data=data, message="User updated")


@router.patch("/{user_id}/role", response_model=ApiResponse[UserOut])
async def update_user_role(
    user_id: str,
    payload: UserRoleUpdate,
    request: Request,
    current_user: CurrentUser = Depends(require_super_admin),
    db: Prisma = Depends(get_db),
):
    data = await user_service.update_user_role(
        db, user_id, payload, actor_user_id=current_user.id, ip_address=get_client_ip(request)
    )
    return ApiResponse(data=data, message="User role updated")


@router.patch("/{user_id}/status", response_model=ApiResponse[UserOut])
async def update_user_status(
    user_id: str,
    payload: UserStatusUpdate,
    request: Request,
    current_user: CurrentUser = Depends(require_super_admin),
    db: Prisma = Depends(get_db),
):
    data = await user_service.update_user_status(
        db, user_id, payload, actor_user_id=current_user.id, ip_address=get_client_ip(request)
    )
    return ApiResponse(data=data, message="User status updated")
