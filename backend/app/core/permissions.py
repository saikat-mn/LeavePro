from typing import Iterable

from app.models.enums import UserRole


ROLE_HIERARCHY: dict[UserRole, int] = {
    UserRole.EMPLOYEE: 1,
    UserRole.MANAGER: 2,
    UserRole.HR_ADMIN: 3,
    UserRole.SUPER_ADMIN: 4,
}


def has_any_role(user_role: str | UserRole, allowed_roles: Iterable[UserRole]) -> bool:
    role_val = user_role.value if isinstance(user_role, UserRole) else str(user_role)
    return role_val in {r.value for r in allowed_roles}
