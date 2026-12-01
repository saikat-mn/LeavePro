from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone
import logging
import time
from typing import Any
import uuid

from app.core.config import get_settings
from app.core.exceptions import (
    BadRequestError,
    ForbiddenError,
    RateLimitError,
    UnauthorizedError,
)
from app.core.security import (
    create_access_token,
    generate_csrf_token,
    generate_opaque_token,
    hash_password,
    hash_token,
    verify_csrf_token,
    verify_password,
)
from app.database.prisma import Prisma
from app.models.enums import EmploymentStatus, UserRole
from app.schemas.auth import (
    AuthUserOut,
    ChangePasswordRequest,
    DepartmentSummary,
    DesignationSummary,
    EmployeeBriefOut,
    ForgotPasswordRequest,
    LoginRequest,
    ManagerSummary,
    ResetPasswordRequest,
    TokenResponse,
)
from app.services.audit_service import write_audit_log
from app.services.notification_service import send_email_best_effort


logger = logging.getLogger("olms.auth")

# In-memory sliding-window rate limiter per (ip, email) for login endpoint
_LOGIN_ATTEMPTS: dict[str, deque[float]] = defaultdict(deque)
_RATE_WINDOW_SECONDS = 60.0
_RATE_MAX_ATTEMPTS = 10


def _check_sliding_rate_limit(key: str) -> None:
    now = time.monotonic()
    dq = _LOGIN_ATTEMPTS[key]
    while dq and (now - dq[0]) > _RATE_WINDOW_SECONDS:
        dq.popleft()
    if len(dq) >= _RATE_MAX_ATTEMPTS:
        raise RateLimitError("Too many login attempts from this address. Please wait a minute.")
    dq.append(now)


def reset_rate_limiter_for_tests() -> None:
    _LOGIN_ATTEMPTS.clear()


def _map_auth_user(user: Any) -> AuthUserOut:
    emp_out: EmployeeBriefOut | None = None
    emp = getattr(user, "employee", None)
    if emp is not None and emp.deletedAt is None:
        dept = getattr(emp, "department", None)
        desig = getattr(emp, "designation", None)
        mgr = getattr(emp, "manager", None)
        emp_out = EmployeeBriefOut(
            id=emp.id,
            employeeCode=emp.employeeCode,
            firstName=emp.firstName,
            lastName=emp.lastName,
            phone=emp.phone,
            dateOfJoining=emp.dateOfJoining.date() if isinstance(emp.dateOfJoining, datetime) else emp.dateOfJoining,
            employmentStatus=EmploymentStatus(emp.employmentStatus),
            department=DepartmentSummary(id=dept.id, name=dept.name, code=dept.code) if dept else None,
            designation=DesignationSummary(id=desig.id, title=desig.title, code=desig.code) if desig else None,
            manager=ManagerSummary(
                id=mgr.id,
                employeeCode=mgr.employeeCode,
                firstName=mgr.firstName,
                lastName=mgr.lastName,
            )
            if mgr
            else None,
        )
    return AuthUserOut(
        id=user.id,
        email=user.email,
        role=UserRole(user.role),
        isActive=user.isActive,
        lastLoginAt=user.lastLoginAt,
        employee=emp_out,
    )


async def _load_user_with_profile(db: Prisma, user_id: str | None = None, email: str | None = None) -> Any:
    where = {"id": user_id} if user_id else {"email": email}
    return await db.user.find_unique(
        where=where,
        include={
            "employee": {
                "include": {
                    "department": True,
                    "designation": True,
                    "manager": True,
                }
            }
        },
    )


async def login_user(
    db: Prisma,
    payload: LoginRequest,
    *,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> tuple[TokenResponse, str]:
    settings = get_settings()
    email_normalized = payload.email.strip().lower()
    _check_sliding_rate_limit(f"{ip_address or 'unknown'}:{email_normalized}")

    org = await db.organizationsettings.find_first()
    max_attempts = org.maxLoginAttempts if org else 5
    lockout_minutes = org.lockoutMinutes if org else 15
    access_minutes = org.sessionTimeoutMinutes if org else settings.ACCESS_TOKEN_EXPIRE_MINUTES

    user = await _load_user_with_profile(db, email=email_normalized)
    if not user or user.deletedAt is not None:
        raise UnauthorizedError("Invalid email or password")

    now = datetime.now(timezone.utc)
    if user.lockedUntil and user.lockedUntil > now:
        raise RateLimitError("Account is temporarily locked due to repeated failed login attempts.")

    if not user.isActive:
        raise ForbiddenError("Your account has been deactivated. Contact HR or Super Admin.")

    if not verify_password(payload.password, user.passwordHash):
        attempts = user.failedLoginAttempts + 1
        update_data: dict[str, Any] = {"failedLoginAttempts": attempts}
        if attempts >= max_attempts:
            update_data["lockedUntil"] = now + timedelta(minutes=lockout_minutes)
        await db.user.update(where={"id": user.id}, data=update_data)
        await write_audit_log(
            db,
            actor_user_id=user.id,
            action="LOGIN_FAILED",
            entity_type="User",
            entity_id=user.id,
            after_state={"failedLoginAttempts": attempts},
            ip_address=ip_address,
            user_agent=user_agent,
        )
        if attempts >= max_attempts:
            raise RateLimitError("Account locked due to too many failed login attempts.")
        raise UnauthorizedError("Invalid email or password")

    raw_refresh = generate_opaque_token(48)
    refresh_hash = hash_token(raw_refresh)
    family_id = str(uuid.uuid4())
    refresh_expires = now + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)

    async with db.tx() as tx:
        await tx.user.update(
            where={"id": user.id},
            data={
                "failedLoginAttempts": 0,
                "lockedUntil": None,
                "lastLoginAt": now,
            },
        )
        await tx.refreshtoken.create(
            data={
                "userId": user.id,
                "tokenHash": refresh_hash,
                "familyId": family_id,
                "expiresAt": refresh_expires,
                "ipAddress": ip_address,
                "userAgent": user_agent[:300] if user_agent else None,
            }
        )
        await write_audit_log(
            tx,
            actor_user_id=user.id,
            action="LOGIN_SUCCESS",
            entity_type="User",
            entity_id=user.id,
            ip_address=ip_address,
            user_agent=user_agent,
        )

    user.lastLoginAt = now
    access_token = create_access_token(user.id, user.role, user.email, expires_minutes=access_minutes)
    csrf_token = generate_csrf_token()
    token_resp = TokenResponse(
        accessToken=access_token,
        expiresIn=access_minutes * 60,
        csrfToken=csrf_token,
        user=_map_auth_user(user),
    )
    return token_resp, raw_refresh


async def refresh_session(
    db: Prisma,
    *,
    raw_refresh_token: str | None,
    csrf_cookie: str | None,
    csrf_header: str | None,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> tuple[TokenResponse, str]:
    settings = get_settings()
    org = await db.organizationsettings.find_first()
    enforce_csrf = org.enforceCsrf if org else True
    access_minutes = org.sessionTimeoutMinutes if org else settings.ACCESS_TOKEN_EXPIRE_MINUTES

    if enforce_csrf and not verify_csrf_token(csrf_cookie, csrf_header):
        raise ForbiddenError("Invalid or missing CSRF token")

    if not raw_refresh_token:
        raise UnauthorizedError("Missing refresh token")

    token_hash = hash_token(raw_refresh_token)
    existing = await db.refreshtoken.find_unique(where={"tokenHash": token_hash})
    now = datetime.now(timezone.utc)

    if not existing:
        raise UnauthorizedError("Invalid refresh token")

    # Reuse detection: if token was already revoked, invalidate entire token family
    if existing.revokedAt is not None:
        await db.refreshtoken.update_many(
            where={"familyId": existing.familyId, "revokedAt": None},
            data={"revokedAt": now},
        )
        raise UnauthorizedError("Refresh token reuse detected. Please log in again.")

    if existing.expiresAt <= now:
        raise UnauthorizedError("Refresh token has expired")

    user = await _load_user_with_profile(db, user_id=existing.userId)
    if not user or user.deletedAt is not None or not user.isActive:
        raise UnauthorizedError("Account is inactive or unavailable")

    new_raw_refresh = generate_opaque_token(48)
    new_hash = hash_token(new_raw_refresh)
    new_expires = now + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)

    async with db.tx() as tx:
        new_record = await tx.refreshtoken.create(
            data={
                "userId": user.id,
                "tokenHash": new_hash,
                "familyId": existing.familyId,
                "expiresAt": new_expires,
                "ipAddress": ip_address,
                "userAgent": user_agent[:300] if user_agent else None,
            }
        )
        await tx.refreshtoken.update(
            where={"id": existing.id},
            data={"revokedAt": now, "replacedByTokenId": new_record.id},
        )

    access_token = create_access_token(user.id, user.role, user.email, expires_minutes=access_minutes)
    csrf_token = generate_csrf_token()
    return (
        TokenResponse(
            accessToken=access_token,
            expiresIn=access_minutes * 60,
            csrfToken=csrf_token,
            user=_map_auth_user(user),
        ),
        new_raw_refresh,
    )


async def logout_user(
    db: Prisma,
    *,
    raw_refresh_token: str | None,
    csrf_cookie: str | None,
    csrf_header: str | None,
    actor_user_id: str | None = None,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> None:
    org = await db.organizationsettings.find_first()
    enforce_csrf = org.enforceCsrf if org else True
    if raw_refresh_token and enforce_csrf:
        if not verify_csrf_token(csrf_cookie, csrf_header):
            raise ForbiddenError("Invalid or missing CSRF token")

    if raw_refresh_token:
        token_hash = hash_token(raw_refresh_token)
        existing = await db.refreshtoken.find_unique(where={"tokenHash": token_hash})
        if existing and existing.revokedAt is None:
            await db.refreshtoken.update(
                where={"id": existing.id},
                data={"revokedAt": datetime.now(timezone.utc)},
            )
            actor_user_id = actor_user_id or existing.userId

    if actor_user_id:
        await write_audit_log(
            db,
            actor_user_id=actor_user_id,
            action="LOGOUT",
            entity_type="User",
            entity_id=actor_user_id,
            ip_address=ip_address,
            user_agent=user_agent,
        )


async def get_current_user_profile(db: Prisma, user_id: str) -> AuthUserOut:
    user = await _load_user_with_profile(db, user_id=user_id)
    if not user or user.deletedAt is not None or not user.isActive:
        raise UnauthorizedError("User not found or inactive")
    return _map_auth_user(user)


async def request_password_reset(
    db: Prisma,
    payload: ForgotPasswordRequest,
    *,
    ip_address: str | None = None,
) -> None:
    email_normalized = payload.email.strip().lower()
    user = await db.user.find_unique(where={"email": email_normalized})
    if not user or user.deletedAt is not None or not user.isActive:
        # Never disclose account existence
        return

    raw_token = generate_opaque_token(32)
    token_hash = hash_token(raw_token)
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=30)

    await db.user.update(
        where={"id": user.id},
        data={
            "passwordResetTokenHash": token_hash,
            "passwordResetExpiresAt": expires_at,
        },
    )
    await write_audit_log(
        db,
        actor_user_id=user.id,
        action="PASSWORD_RESET_REQUESTED",
        entity_type="User",
        entity_id=user.id,
        ip_address=ip_address,
    )
    settings = get_settings()
    reset_url = f"{settings.FRONTEND_URL}/reset-password?token={raw_token}"
    send_email_best_effort(
        user.email,
        "OLMS Password Reset Request",
        f"Use the following token/link within 30 minutes to reset your password:\n{reset_url}",
    )


async def reset_password_with_token(
    db: Prisma,
    payload: ResetPasswordRequest,
    *,
    ip_address: str | None = None,
) -> None:
    token_hash = hash_token(payload.token.strip())
    now = datetime.now(timezone.utc)
    user = await db.user.find_first(
        where={
            "passwordResetTokenHash": token_hash,
            "passwordResetExpiresAt": {"gt": now},
            "deletedAt": None,
        }
    )
    if not user:
        raise BadRequestError("Invalid or expired password reset token")

    new_hash = hash_password(payload.newPassword)
    async with db.tx() as tx:
        await tx.user.update(
            where={"id": user.id},
            data={
                "passwordHash": new_hash,
                "passwordResetTokenHash": None,
                "passwordResetExpiresAt": None,
                "failedLoginAttempts": 0,
                "lockedUntil": None,
            },
        )
        await tx.refreshtoken.update_many(
            where={"userId": user.id, "revokedAt": None},
            data={"revokedAt": now},
        )
        await write_audit_log(
            tx,
            actor_user_id=user.id,
            action="PASSWORD_RESET_COMPLETED",
            entity_type="User",
            entity_id=user.id,
            ip_address=ip_address,
        )


async def change_password(
    db: Prisma,
    user_id: str,
    payload: ChangePasswordRequest,
    *,
    ip_address: str | None = None,
) -> None:
    user = await db.user.find_unique(where={"id": user_id})
    if not user or not verify_password(payload.currentPassword, user.passwordHash):
        raise BadRequestError("Current password is incorrect")
    now = datetime.now(timezone.utc)
    async with db.tx() as tx:
        await tx.user.update(
            where={"id": user_id},
            data={"passwordHash": hash_password(payload.newPassword)},
        )
        await tx.refreshtoken.update_many(
            where={"userId": user_id, "revokedAt": None},
            data={"revokedAt": now},
        )
        await write_audit_log(
            tx,
            actor_user_id=user_id,
            action="PASSWORD_CHANGED",
            entity_type="User",
            entity_id=user_id,
            ip_address=ip_address,
        )
