from dataclasses import dataclass
from typing import Callable

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
import jwt

from app.core.exceptions import ForbiddenError, UnauthorizedError
from app.core.permissions import has_any_role
from app.core.security import decode_access_token
from app.database.prisma import Prisma, get_db
from app.models.enums import UserRole


bearer_scheme = HTTPBearer(auto_error=False)


@dataclass
class CurrentUser:
    id: str
    email: str
    role: UserRole


def get_client_ip(request: Request) -> str | None:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else None


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Prisma = Depends(get_db),
) -> CurrentUser:
    if not credentials or not credentials.credentials:
        raise UnauthorizedError("Missing authentication token")
    try:
        payload = decode_access_token(credentials.credentials)
    except jwt.ExpiredSignatureError:
        raise UnauthorizedError("Access token expired")
    except jwt.InvalidTokenError:
        raise UnauthorizedError("Invalid access token")

    user_id = payload.get("sub")
    if not user_id:
        raise UnauthorizedError("Invalid token subject")

    user = await db.user.find_unique(where={"id": user_id})
    if not user or user.deletedAt is not None or not user.isActive:
        raise UnauthorizedError("User account is inactive or unavailable")

    return CurrentUser(
        id=user.id,
        email=user.email,
        role=UserRole(user.role),
    )


def require_roles(*allowed_roles: UserRole) -> Callable[[CurrentUser], CurrentUser]:
    async def _dependency(current_user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
        if not has_any_role(current_user.role, allowed_roles):
            raise ForbiddenError("You do not have permission to perform this action")
        return current_user

    return _dependency


require_manager_or_above = require_roles(UserRole.MANAGER, UserRole.HR_ADMIN, UserRole.SUPER_ADMIN)
require_hr_or_admin = require_roles(UserRole.HR_ADMIN, UserRole.SUPER_ADMIN)
require_super_admin = require_roles(UserRole.SUPER_ADMIN)
