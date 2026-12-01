from fastapi import APIRouter, Depends, Request

from app.api.deps import CurrentUser, get_client_ip, get_current_user, require_super_admin
from app.database.prisma import Prisma, get_db
from app.schemas.common import ApiResponse
from app.schemas.organization import OrganizationSettingsOut, OrganizationSettingsUpdate
from app.services import organization_service


router = APIRouter(prefix="/settings", tags=["Settings"])


@router.get("/organization", response_model=ApiResponse[OrganizationSettingsOut])
async def get_organization_settings(
    _current_user: CurrentUser = Depends(get_current_user),
    db: Prisma = Depends(get_db),
):
    data = await organization_service.get_or_create_org_settings(db)
    return ApiResponse(data=data)


@router.put("/organization", response_model=ApiResponse[OrganizationSettingsOut])
async def update_organization_settings(
    payload: OrganizationSettingsUpdate,
    request: Request,
    current_user: CurrentUser = Depends(require_super_admin),
    db: Prisma = Depends(get_db),
):
    data = await organization_service.update_org_settings(
        db, payload, actor_user_id=current_user.id, ip_address=get_client_ip(request)
    )
    return ApiResponse(data=data, message="Organization settings updated")
