from datetime import datetime, timezone
from email.message import EmailMessage
import logging
import smtplib
from typing import Any

from app.core.config import get_settings
from app.core.exceptions import ForbiddenError, NotFoundError
from app.database.prisma import Prisma
from app.models.enums import NotificationType
from app.schemas.common import PaginatedData
from app.schemas.notification import AnnouncementCreateRequest, NotificationOut
from app.services.audit_service import write_audit_log
from app.utils.pagination import build_meta, get_skip_take


logger = logging.getLogger("olms.notifications")


def send_email_best_effort(to_email: str, subject: str, body: str) -> None:
    """Send email via SMTP if configured; otherwise log to console. Never raises."""
    settings = get_settings()
    try:
        if not settings.SMTP_HOST:
            logger.info("[EMAIL CONSOLE FALLBACK] To=%s | Subject=%s | Body=%s", to_email, subject, body)
            return

        msg = EmailMessage()
        msg["Subject"] = subject
        msg["From"] = settings.SMTP_FROM_EMAIL
        msg["To"] = to_email
        msg.set_content(body)

        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=10) as server:
            if settings.SMTP_USE_TLS:
                server.starttls()
            if settings.SMTP_USER and settings.SMTP_PASSWORD:
                server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            server.send_message(msg)
    except Exception as exc:
        logger.warning("Email delivery failed for %s: %s", to_email, exc)


async def create_notification_in_tx(
    tx: Any,
    *,
    user_id: str,
    title: str,
    message: str,
    notif_type: NotificationType,
    related_entity_type: str | None = None,
    related_entity_id: str | None = None,
) -> Any:
    return await tx.notification.create(
        data={
            "userId": user_id,
            "title": title,
            "message": message,
            "type": notif_type.value,
            "relatedEntityType": related_entity_type,
            "relatedEntityId": related_entity_id,
        }
    )


def _map_notification(n: Any) -> NotificationOut:
    return NotificationOut(
        id=n.id,
        userId=n.userId,
        title=n.title,
        message=n.message,
        type=NotificationType(n.type),
        relatedEntityType=n.relatedEntityType,
        relatedEntityId=n.relatedEntityId,
        isRead=n.isRead,
        readAt=n.readAt,
        createdAt=n.createdAt,
    )


async def list_notifications(
    db: Prisma,
    *,
    user_id: str,
    page: int = 1,
    page_size: int = 20,
    is_read: bool | None = None,
    notif_type: NotificationType | None = None,
    search: str | None = None,
    sort_order: str = "desc",
) -> PaginatedData[NotificationOut]:
    where: dict[str, Any] = {"userId": user_id}
    if is_read is not None:
        where["isRead"] = is_read
    if notif_type is not None:
        where["type"] = notif_type.value
    if search:
        where["OR"] = [
            {"title": {"contains": search, "mode": "insensitive"}},
            {"message": {"contains": search, "mode": "insensitive"}},
        ]

    skip, take = get_skip_take(page, page_size)
    order = "asc" if sort_order.lower() == "asc" else "desc"
    total = await db.notification.count(where=where)
    rows = await db.notification.find_many(
        where=where,
        order={"createdAt": order},
        skip=skip,
        take=take,
    )
    return PaginatedData(
        items=[_map_notification(r) for r in rows],
        meta=build_meta(total, page, page_size),
    )


async def unread_count(db: Prisma, user_id: str) -> int:
    return await db.notification.count(where={"userId": user_id, "isRead": False})


async def mark_notification_read(db: Prisma, notification_id: str, user_id: str) -> NotificationOut:
    existing = await db.notification.find_unique(where={"id": notification_id})
    if not existing:
        raise NotFoundError("Notification not found")
    if existing.userId != user_id:
        raise ForbiddenError("Cannot access another user's notification")
    updated = await db.notification.update(
        where={"id": notification_id},
        data={"isRead": True, "readAt": datetime.now(timezone.utc)},
    )
    return _map_notification(updated)


async def mark_all_notifications_read(db: Prisma, user_id: str) -> int:
    count = await db.notification.update_many(
        where={"userId": user_id, "isRead": False},
        data={"isRead": True, "readAt": datetime.now(timezone.utc)},
    )
    return int(count)


async def broadcast_announcement(
    db: Prisma,
    payload: AnnouncementCreateRequest,
    *,
    actor_user_id: str,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> int:
    if payload.departmentId:
        employees = await db.employee.find_many(
            where={"departmentId": payload.departmentId, "deletedAt": None},
            include={"user": True},
        )
        target_users = [e.user for e in employees if e.user and e.user.isActive and e.user.deletedAt is None]
    else:
        target_users = await db.user.find_many(where={"isActive": True, "deletedAt": None})

    async with db.tx() as tx:
        for user in target_users:
            await create_notification_in_tx(
                tx,
                user_id=user.id,
                title=payload.title,
                message=payload.message,
                notif_type=NotificationType.ANNOUNCEMENT,
                related_entity_type="Announcement",
                related_entity_id=payload.departmentId,
            )
        await write_audit_log(
            tx,
            actor_user_id=actor_user_id,
            action="BROADCAST_ANNOUNCEMENT",
            entity_type="Notification",
            entity_id=payload.departmentId,
            after_state={"title": payload.title, "recipientCount": len(target_users)},
            ip_address=ip_address,
            user_agent=user_agent,
        )

    for user in target_users:
        send_email_best_effort(user.email, f"[OLMS Announcement] {payload.title}", payload.message)

    return len(target_users)
