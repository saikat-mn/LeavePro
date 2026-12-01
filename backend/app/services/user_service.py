from datetime import datetime, timezone
from typing import Any

from app.core.exceptions import BadRequestError, ConflictError, NotFoundError
from app.core.security import hash_password
from app.database.prisma import Prisma
from app.models.enums import UserRole
from app.schemas.auth import ManagerSummary
from app.schemas.common import PaginatedData
from app.schemas.employee import UserCreate, UserOut, UserRoleUpdate, UserStatusUpdate, UserUpdate
from app.services.audit_service import write_audit_log
from app.utils.pagination import build_meta, get_skip_take


def _map_user(u: Any) -> UserOut:
    emp = getattr(u, "employee", None)
    return UserOut(
        id=u.id,
        email=u.email,
        role=UserRole(u.role),
        isActive=u.isActive,
        lastLoginAt=u.lastLoginAt,
        failedLoginAttempts=u.failedLoginAttempts,
        lockedUntil=u.lockedUntil,
        employee=ManagerSummary(
            id=emp.id, employeeCode=emp.employeeCode, firstName=emp.firstName, lastName=emp.lastName
        )
        if emp and emp.deletedAt is None
        else None,
        createdAt=u.createdAt,
        updatedAt=u.updatedAt,
    )


async def list_users(
    db: Prisma,
    *,
    page: int = 1,
    page_size: int = 20,
    search: str | None = None,
    role: UserRole | None = None,
    is_active: bool | None = None,
    sort_by: str = "createdAt",
    sort_order: str = "desc",
) -> PaginatedData[UserOut]:
    where: dict[str, Any] = {"deletedAt": None}
    if role is not None:
        where["role"] = role.value
    if is_active is not None:
        where["isActive"] = is_active
    if search:
        where["OR"] = [
            {"email": {"contains": search, "mode": "insensitive"}},
            {"employee": {"is": {"firstName": {"contains": search, "mode": "insensitive"}}}},
            {"employee": {"is": {"lastName": {"contains": search, "mode": "insensitive"}}}},
        ]

    skip, take = get_skip_take(page, page_size)
    allowed_sort = {"email", "role", "createdAt", "lastLoginAt"}
    order_field = sort_by if sort_by in allowed_sort else "createdAt"
    order_dir = "asc" if sort_order.lower() == "asc" else "desc"
    total = await db.user.count(where=where)
    rows = await db.user.find_many(
        where=where,
        include={"employee": True},
        order={order_field: order_dir},
        skip=skip,
        take=take,
    )
    return PaginatedData(items=[_map_user(r) for r in rows], meta=build_meta(total, page, page_size))


async def create_user(
    db: Prisma, payload: UserCreate, *, actor_user_id: str, ip_address: str | None = None
) -> UserOut:
    email = payload.email.strip().lower()
    if await db.user.find_unique(where={"email": email}):
        raise ConflictError("User with this email already exists")
    async with db.tx() as tx:
        user = await tx.user.create(
            data={
                "email": email,
                "passwordHash": hash_password(payload.password),
                "role": payload.role.value,
                "isActive": payload.isActive,
            }
        )
        await write_audit_log(
            tx,
            actor_user_id=actor_user_id,
            action="CREATE_USER",
            entity_type="User",
            entity_id=user.id,
            after_state={"email": email, "role": payload.role.value},
            ip_address=ip_address,
        )
    full = await db.user.find_unique(where={"id": user.id}, include={"employee": True})
    return _map_user(full)


async def update_user(
    db: Prisma, user_id: str, payload: UserUpdate, *, actor_user_id: str, ip_address: str | None = None
) -> UserOut:
    existing = await db.user.find_unique(where={"id": user_id})
    if not existing or existing.deletedAt is not None:
        raise NotFoundError("User not found")
    if user_id == actor_user_id and payload.isActive is False:
        raise BadRequestError("Cannot deactivate your own Super Admin account")

    data: dict[str, Any] = {}
    if payload.email is not None:
        data["email"] = payload.email.strip().lower()
    if payload.role is not None:
        data["role"] = payload.role.value
    if payload.isActive is not None:
        data["isActive"] = payload.isActive
    if payload.password is not None:
        data["passwordHash"] = hash_password(payload.password)

    async with db.tx() as tx:
        await tx.user.update(where={"id": user_id}, data=data)
        if payload.isActive is False:
            await tx.refreshtoken.update_many(
                where={"userId": user_id, "revokedAt": None},
                data={"revokedAt": datetime.now(timezone.utc)},
            )
        await write_audit_log(
            tx,
            actor_user_id=actor_user_id,
            action="UPDATE_USER",
            entity_type="User",
            entity_id=user_id,
            before_state={"email": existing.email, "role": existing.role, "isActive": existing.isActive},
            after_state={k: v for k, v in data.items() if k != "passwordHash"},
            ip_address=ip_address,
        )
    full = await db.user.find_unique(where={"id": user_id}, include={"employee": True})
    return _map_user(full)


async def update_user_role(
    db: Prisma, user_id: str, payload: UserRoleUpdate, *, actor_user_id: str, ip_address: str | None = None
) -> UserOut:
    return await update_user(
        db, user_id, UserUpdate(role=payload.role), actor_user_id=actor_user_id, ip_address=ip_address
    )


async def update_user_status(
    db: Prisma, user_id: str, payload: UserStatusUpdate, *, actor_user_id: str, ip_address: str | None = None
) -> UserOut:
    return await update_user(
        db, user_id, UserUpdate(isActive=payload.isActive), actor_user_id=actor_user_id, ip_address=ip_address
    )
