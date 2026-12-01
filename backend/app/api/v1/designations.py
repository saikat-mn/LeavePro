from fastapi import APIRouter, Depends, Query, Request

from app.api.deps import CurrentUser, get_client_ip, get_current_user, require_hr_or_admin
from app.database.prisma import Prisma, get_db
from app.schemas.common import ApiResponse, MessageResponse, PaginatedData
from app.schemas.organization import DesignationCreate, DesignationOut, DesignationUpdate
from app.services import organization_service


router = APIRouter(prefix="/designations", tags=["Designations"])


@router.get("", response_model=ApiResponse[PaginatedData[DesignationOut]])
async def list_designations(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: str | None = None,
    is_active: bool | None = None,
    sort_by: str = "level",
    sort_order: str = "asc",
    _current_user: CurrentUser = Depends(get_current_user),
    db: Prisma = Depends(get_db),
):
    data = await organization_service.list_designations(
        db,
        page=page,
        page_size=page_size,
        search=search,
        is_active=is_active,
        sort_by=sort_by,
        sort_order=sort_order,
    )
    return ApiResponse(data=data)


@router.post("", response_model=ApiResponse[DesignationOut], status_code=201)
async def create_designation(
    payload: DesignationCreate,
    request: Request,
    current_user: CurrentUser = Depends(require_hr_or_admin),
    db: Prisma = Depends(get_db),
):
    data = await organization_service.create_designation(
        db, payload, actor_user_id=current_user.id, ip_address=get_client_ip(request)
    )
    return ApiResponse(data=data, message="Designation created")


@router.put("/{desig_id}", response_model=ApiResponse[DesignationOut])
async def update_designation(
    desig_id: str,
    payload: DesignationUpdate,
    request: Request,
    current_user: CurrentUser = Depends(require_hr_or_admin),
    db: Prisma = Depends(get_db),
):
    data = await organization_service.update_designation(
        db, desig_id, payload, actor_user_id=current_user.id, ip_address=get_client_ip(request)
    )
    return ApiResponse(data=data, message="Designation updated")


@router.delete("/{desig_id}", response_model=ApiResponse[MessageResponse])
async def delete_designation(
    desig_id: str,
    request: Request,
    current_user: CurrentUser = Depends(require_hr_or_admin),
    db: Prisma = Depends(get_db),
):
    await organization_service.delete_designation(
        db, desig_id, actor_user_id=current_user.id, ip_address=get_client_ip(request)
    )
    return ApiResponse(data=MessageResponse(message="Designation deleted"))
