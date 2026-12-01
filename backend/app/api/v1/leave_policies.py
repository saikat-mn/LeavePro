from fastapi import APIRouter, Depends, Query, Request

from app.api.deps import CurrentUser, get_client_ip, get_current_user, require_hr_or_admin
from app.database.prisma import Prisma, get_db
from app.schemas.common import ApiResponse, PaginatedData
from app.schemas.organization import LeavePolicyCreate, LeavePolicyOut, LeavePolicyUpdate
from app.services import organization_service


router = APIRouter(prefix="/leave-policies", tags=["Leave Policies"])


@router.get("", response_model=ApiResponse[PaginatedData[LeavePolicyOut]])
async def list_leave_policies(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: str | None = None,
    leave_type_id: str | None = None,
    is_active: bool | None = None,
    sort_order: str = "asc",
    _current_user: CurrentUser = Depends(get_current_user),
    db: Prisma = Depends(get_db),
):
    data = await organization_service.list_leave_policies(
        db,
        page=page,
        page_size=page_size,
        search=search,
        leave_type_id=leave_type_id,
        is_active=is_active,
        sort_order=sort_order,
    )
    return ApiResponse(data=data)


@router.post("", response_model=ApiResponse[LeavePolicyOut], status_code=201)
async def create_leave_policy(
    payload: LeavePolicyCreate,
    request: Request,
    current_user: CurrentUser = Depends(require_hr_or_admin),
    db: Prisma = Depends(get_db),
):
    data = await organization_service.create_leave_policy(
        db, payload, actor_user_id=current_user.id, ip_address=get_client_ip(request)
    )
    return ApiResponse(data=data, message="Leave policy created")


@router.put("/{policy_id}", response_model=ApiResponse[LeavePolicyOut])
async def update_leave_policy(
    policy_id: str,
    payload: LeavePolicyUpdate,
    request: Request,
    current_user: CurrentUser = Depends(require_hr_or_admin),
    db: Prisma = Depends(get_db),
):
    data = await organization_service.update_leave_policy(
        db, policy_id, payload, actor_user_id=current_user.id, ip_address=get_client_ip(request)
    )
    return ApiResponse(data=data, message="Leave policy updated")
