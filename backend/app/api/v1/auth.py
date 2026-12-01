from fastapi import APIRouter, Depends, Request, Response

from app.api.deps import CurrentUser, get_client_ip, get_current_user
from app.core.config import get_settings
from app.database.prisma import Prisma, get_db
from app.schemas.auth import (
    AuthUserOut,
    ChangePasswordRequest,
    ForgotPasswordRequest,
    LoginRequest,
    ResetPasswordRequest,
    TokenResponse,
)
from app.schemas.common import ApiResponse, MessageResponse
from app.services import auth_service


router = APIRouter(prefix="/auth", tags=["Auth"])

REFRESH_COOKIE_NAME = "olms_refresh_token"
CSRF_COOKIE_NAME = "olms_csrf_token"


def _set_auth_cookies(response: Response, refresh_token: str, csrf_token: str) -> None:
    settings = get_settings()
    max_age = settings.REFRESH_TOKEN_EXPIRE_DAYS * 24 * 60 * 60
    response.set_cookie(
        key=REFRESH_COOKIE_NAME,
        value=refresh_token,
        httponly=True,
        secure=settings.effective_cookie_secure,
        samesite=settings.COOKIE_SAMESITE,
        max_age=max_age,
        path="/api/v1/auth",
    )
    response.set_cookie(
        key=CSRF_COOKIE_NAME,
        value=csrf_token,
        httponly=False,
        secure=settings.effective_cookie_secure,
        samesite=settings.COOKIE_SAMESITE,
        max_age=max_age,
        path="/",
    )


def _clear_auth_cookies(response: Response) -> None:
    settings = get_settings()
    response.delete_cookie(key=REFRESH_COOKIE_NAME, path="/api/v1/auth", samesite=settings.COOKIE_SAMESITE)
    response.delete_cookie(key=CSRF_COOKIE_NAME, path="/", samesite=settings.COOKIE_SAMESITE)


@router.post("/login", response_model=ApiResponse[TokenResponse])
async def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: Prisma = Depends(get_db),
):
    token_resp, raw_refresh = await auth_service.login_user(
        db,
        payload,
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    _set_auth_cookies(response, raw_refresh, token_resp.csrfToken)
    return ApiResponse(data=token_resp, message="Login successful")


@router.post("/refresh", response_model=ApiResponse[TokenResponse])
async def refresh(
    request: Request,
    response: Response,
    db: Prisma = Depends(get_db),
):
    raw_refresh = request.cookies.get(REFRESH_COOKIE_NAME)
    csrf_cookie = request.cookies.get(CSRF_COOKIE_NAME)
    csrf_header = request.headers.get("x-csrf-token")
    token_resp, new_raw_refresh = await auth_service.refresh_session(
        db,
        raw_refresh_token=raw_refresh,
        csrf_cookie=csrf_cookie,
        csrf_header=csrf_header,
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    _set_auth_cookies(response, new_raw_refresh, token_resp.csrfToken)
    return ApiResponse(data=token_resp, message="Session refreshed")


@router.post("/logout", response_model=ApiResponse[MessageResponse])
async def logout(
    request: Request,
    response: Response,
    db: Prisma = Depends(get_db),
):
    raw_refresh = request.cookies.get(REFRESH_COOKIE_NAME)
    csrf_cookie = request.cookies.get(CSRF_COOKIE_NAME)
    csrf_header = request.headers.get("x-csrf-token")
    await auth_service.logout_user(
        db,
        raw_refresh_token=raw_refresh,
        csrf_cookie=csrf_cookie,
        csrf_header=csrf_header,
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    _clear_auth_cookies(response)
    return ApiResponse(data=MessageResponse(message="Logged out successfully"))


@router.get("/me", response_model=ApiResponse[AuthUserOut])
async def me(
    current_user: CurrentUser = Depends(get_current_user),
    db: Prisma = Depends(get_db),
):
    profile = await auth_service.get_current_user_profile(db, current_user.id)
    return ApiResponse(data=profile)


@router.post("/forgot-password", response_model=ApiResponse[MessageResponse])
async def forgot_password(
    payload: ForgotPasswordRequest,
    request: Request,
    db: Prisma = Depends(get_db),
):
    await auth_service.request_password_reset(db, payload, ip_address=get_client_ip(request))
    return ApiResponse(
        data=MessageResponse(
            message="If an active account exists for that email, reset instructions have been sent."
        )
    )


@router.post("/reset-password", response_model=ApiResponse[MessageResponse])
async def reset_password(
    payload: ResetPasswordRequest,
    request: Request,
    db: Prisma = Depends(get_db),
):
    await auth_service.reset_password_with_token(db, payload, ip_address=get_client_ip(request))
    return ApiResponse(data=MessageResponse(message="Password has been reset successfully"))


@router.post("/change-password", response_model=ApiResponse[MessageResponse])
async def change_password(
    payload: ChangePasswordRequest,
    request: Request,
    current_user: CurrentUser = Depends(get_current_user),
    db: Prisma = Depends(get_db),
):
    await auth_service.change_password(db, current_user.id, payload, ip_address=get_client_ip(request))
    return ApiResponse(data=MessageResponse(message="Password changed successfully"))
