from datetime import datetime
import json
from typing import Any

from app.database.prisma import Json, Prisma
from app.schemas.audit import AuditLogOut
from app.schemas.common import PaginatedData
from app.utils.pagination import build_meta, get_skip_take


def _to_json_safe(data: Any) -> Any:
    if data is None:
        return None
    return json.loads(json.dumps(data, default=str))


async def write_audit_log(
    client: Any,
    *,
    actor_user_id: str | None,
    action: str,
    entity_type: str,
    entity_id: str | None = None,
    before_state: Any = None,
    after_state: Any = None,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> None:
    safe_before = _to_json_safe(before_state)
    safe_after = _to_json_safe(after_state)
    data: dict[str, Any] = {
        "action": action,
        "entityType": entity_type,
    }
    if actor_user_id is not None:
        data["actorUserId"] = actor_user_id
    if entity_id is not None:
        data["entityId"] = entity_id
    if safe_before is not None:
        data["beforeState"] = Json(safe_before)
    if safe_after is not None:
        data["afterState"] = Json(safe_after)
    if ip_address is not None:
        data["ipAddress"] = ip_address
    if user_agent is not None:
        data["userAgent"] = user_agent[:300]
    await client.auditlog.create(data=data)


async def list_audit_logs(
    db: Prisma,
    *,
    page: int = 1,
    page_size: int = 20,
    search: str | None = None,
    entity_type: str | None = None,
    action: str | None = None,
    actor_user_id: str | None = None,
    sort_order: str = "desc",
) -> PaginatedData[AuditLogOut]:
    where: dict[str, Any] = {}
    if entity_type:
        where["entityType"] = entity_type
    if action:
        where["action"] = action
    if actor_user_id:
        where["actorUserId"] = actor_user_id
    if search:
        where["OR"] = [
            {"action": {"contains": search, "mode": "insensitive"}},
            {"entityType": {"contains": search, "mode": "insensitive"}},
            {"entityId": {"contains": search, "mode": "insensitive"}},
            {"actor": {"is": {"email": {"contains": search, "mode": "insensitive"}}}},
        ]

    skip, take = get_skip_take(page, page_size)
    order = "asc" if sort_order.lower() == "asc" else "desc"
    total = await db.auditlog.count(where=where)
    rows = await db.auditlog.find_many(
        where=where,
        include={"actor": True},
        order={"createdAt": order},
        skip=skip,
        take=take,
    )
    items = [
        AuditLogOut(
            id=r.id,
            actorUserId=r.actorUserId,
            actorEmail=r.actor.email if r.actor else None,
            action=r.action,
            entityType=r.entityType,
            entityId=r.entityId,
            beforeState=r.beforeState,
            afterState=r.afterState,
            ipAddress=r.ipAddress,
            userAgent=r.userAgent,
            createdAt=r.createdAt,
        )
        for r in rows
    ]
    return PaginatedData(items=items, meta=build_meta(total, page, page_size))
