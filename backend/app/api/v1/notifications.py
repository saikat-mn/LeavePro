from fastapi import APIRouter, Depends, Query, Request

from app.api.deps import CurrentUser, get_client_ip, get_current_user, require_hr_or_admin
from app.database.prisma import Prisma, get_db
from app.models.enums import NotificationType
from app.schemas.common import ApiResponse, MessageResponse, PaginatedData
from app.schemas.notification import AnnouncementCreateRequest, NotificationOut
from app.services import notification_service


router = APIRouter(prefix="/notifications", tags=["Notifications"])


@router.get("", response_model=ApiResponse[PaginatedData[NotificationOut]])
async def list_notifications(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    is_read: bool | None = None,
    notif_type: NotificationType | None = None,
    search: str | None = None,
    sort_order: str = "desc",
    current_user: CurrentUser = Depends(get_current_user),
    db: Prisma = Depends(get_db),
):
    data = await notification_service.list_notifications(
        db,
        user_id=current_user.id,
        page=page,
        page_size=page_size,
        is_read=is_read,
        notif_type=notif_type,
        search=search,
        sort_order=sort_order,
    )
    return ApiResponse(data=data)


@router.get("/unread-count", response_model=ApiResponse[dict[str, int]])
async def get_unread_count(
    current_user: CurrentUser = Depends(get_current_user),
    db: Prisma = Depends(get_db),
):
    count = await notification_service.unread_count(db, current_user.id)
    return ApiResponse(data={"count": count})


@router.patch("/{notification_id}/read", response_model=ApiResponse[NotificationOut])
async def mark_read(
    notification_id: str,
    current_user: CurrentUser = Depends(get_current_user),
    db: Prisma = Depends(get_db),
):
    data = await notification_service.mark_notification_read(db, notification_id, current_user.id)
    return ApiResponse(data=data)


@router.post("/read-all", response_model=ApiResponse[dict[str, int]])
async def mark_all_read(
    current_user: CurrentUser = Depends(get_current_user),
    db: Prisma = Depends(get_db),
):
    updated = await notification_service.mark_all_notifications_read(db, current_user.id)
    return ApiResponse(data={"updated": updated}, message="All notifications marked as read")


@router.post("/announcements", response_model=ApiResponse[MessageResponse], status_code=201)
async def create_announcement(
    payload: AnnouncementCreateRequest,
    request: Request,
    current_user: CurrentUser = Depends(require_hr_or_admin),
    db: Prisma = Depends(get_db),
):
    sent = await notification_service.broadcast_announcement(
        db,
        payload,
        actor_user_id=current_user.id,
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    return ApiResponse(data=MessageResponse(message=f"Announcement sent to {sent} user(s)"))
