from fastapi import APIRouter, Depends, Query, Request

from app.api.deps import CurrentUser, get_client_ip, get_current_user, require_hr_or_admin
from app.database.prisma import Prisma, get_db
from app.schemas.common import ApiResponse, MessageResponse, PaginatedData
from app.schemas.holiday import HolidayCreate, HolidayOut, HolidayUpdate
from app.services import organization_service


router = APIRouter(prefix="/holidays", tags=["Holidays"])


@router.get("", response_model=ApiResponse[PaginatedData[HolidayOut]])
async def list_holidays(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    year: int | None = None,
    search: str | None = None,
    is_active: bool | None = None,
    sort_order: str = "asc",
    _current_user: CurrentUser = Depends(get_current_user),
    db: Prisma = Depends(get_db),
):
    data = await organization_service.list_holidays(
        db,
        page=page,
        page_size=page_size,
        year=year,
        search=search,
        is_active=is_active,
        sort_order=sort_order,
    )
    return ApiResponse(data=data)


@router.post("", response_model=ApiResponse[HolidayOut], status_code=201)
async def create_holiday(
    payload: HolidayCreate,
    request: Request,
    current_user: CurrentUser = Depends(require_hr_or_admin),
    db: Prisma = Depends(get_db),
):
    data = await organization_service.create_holiday(
        db, payload, actor_user_id=current_user.id, ip_address=get_client_ip(request)
    )
    return ApiResponse(data=data, message="Holiday created")


@router.put("/{holiday_id}", response_model=ApiResponse[HolidayOut])
async def update_holiday(
    holiday_id: str,
    payload: HolidayUpdate,
    request: Request,
    current_user: CurrentUser = Depends(require_hr_or_admin),
    db: Prisma = Depends(get_db),
):
    data = await organization_service.update_holiday(
        db, holiday_id, payload, actor_user_id=current_user.id, ip_address=get_client_ip(request)
    )
    return ApiResponse(data=data, message="Holiday updated")


@router.delete("/{holiday_id}", response_model=ApiResponse[MessageResponse])
async def delete_holiday(
    holiday_id: str,
    request: Request,
    current_user: CurrentUser = Depends(require_hr_or_admin),
    db: Prisma = Depends(get_db),
):
    await organization_service.delete_holiday(
        db, holiday_id, actor_user_id=current_user.id, ip_address=get_client_ip(request)
    )
    return ApiResponse(data=MessageResponse(message="Holiday deleted"))
