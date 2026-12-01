from fastapi import APIRouter, Depends, Query

from app.api.deps import CurrentUser, require_hr_or_admin
from app.database.prisma import Prisma, get_db
from app.schemas.audit import AuditLogOut
from app.schemas.common import ApiResponse, PaginatedData
from app.services import audit_service


router = APIRouter(prefix="/audit-logs", tags=["Audit Logs"])


@router.get("", response_model=ApiResponse[PaginatedData[AuditLogOut]])
async def list_audit_logs(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: str | None = None,
    entity_type: str | None = None,
    action: str | None = None,
    actor_user_id: str | None = None,
    sort_order: str = "desc",
    _current_user: CurrentUser = Depends(require_hr_or_admin),
    db: Prisma = Depends(get_db),
):
    data = await audit_service.list_audit_logs(
        db,
        page=page,
        page_size=page_size,
        search=search,
        entity_type=entity_type,
        action=action,
        actor_user_id=actor_user_id,
        sort_order=sort_order,
    )
    return ApiResponse(data=data)
