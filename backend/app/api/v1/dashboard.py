from fastapi import APIRouter, Depends

from app.api.deps import (
    CurrentUser,
    get_current_user,
    require_hr_or_admin,
    require_manager_or_above,
    require_super_admin,
)
from app.database.prisma import Prisma, get_db
from app.schemas.common import ApiResponse
from app.schemas.report import DashboardStatsOut
from app.services import dashboard_service


router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/employee", response_model=ApiResponse[DashboardStatsOut])
async def employee_dashboard(
    current_user: CurrentUser = Depends(get_current_user),
    db: Prisma = Depends(get_db),
):
    data = await dashboard_service.get_employee_dashboard(db, current_user.id)
    return ApiResponse(data=data)


@router.get("/manager", response_model=ApiResponse[DashboardStatsOut])
async def manager_dashboard(
    current_user: CurrentUser = Depends(require_manager_or_above),
    db: Prisma = Depends(get_db),
):
    data = await dashboard_service.get_manager_dashboard(db, current_user.id)
    return ApiResponse(data=data)


@router.get("/hr", response_model=ApiResponse[DashboardStatsOut])
async def hr_dashboard(
    _current_user: CurrentUser = Depends(require_hr_or_admin),
    db: Prisma = Depends(get_db),
):
    data = await dashboard_service.get_hr_dashboard(db)
    return ApiResponse(data=data)


@router.get("/admin", response_model=ApiResponse[DashboardStatsOut])
async def admin_dashboard(
    _current_user: CurrentUser = Depends(require_super_admin),
    db: Prisma = Depends(get_db),
):
    data = await dashboard_service.get_admin_dashboard(db)
    return ApiResponse(data=data)
