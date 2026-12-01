from datetime import date

from fastapi import APIRouter, Depends, Query, Request, UploadFile
from pydantic import ValidationError

from app.api.deps import CurrentUser, get_client_ip, get_current_user, require_hr_or_admin
from app.core.exceptions import BadRequestError, NotFoundError, UnprocessableError
from app.database.prisma import Prisma, get_db
from app.models.enums import DayPortion, LeaveStatus
from app.schemas.common import ApiResponse, PaginatedData
from app.schemas.leave import (
    CalendarEventOut,
    LeaveCancelRequest,
    LeaveCreateRequest,
    LeavePreviewOut,
    LeavePreviewRequest,
    LeaveRequestOut,
    LeaveUpdateRequest,
)
from app.services import leave_service
from app.utils.file_upload import save_uploaded_attachment


router = APIRouter(prefix="/leaves", tags=["Leaves"])


@router.post("/preview", response_model=ApiResponse[LeavePreviewOut])
async def preview_leave_duration(
    payload: LeavePreviewRequest,
    _current_user: CurrentUser = Depends(get_current_user),
    db: Prisma = Depends(get_db),
):
    data = await leave_service.preview_leave_duration(db, payload)
    return ApiResponse(data=data)


@router.get("", response_model=ApiResponse[PaginatedData[LeaveRequestOut]])
async def list_all_leaves(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    department_id: str | None = None,
    employee_id: str | None = None,
    leave_type_id: str | None = None,
    status: LeaveStatus | None = None,
    search: str | None = None,
    sort_by: str = "createdAt",
    sort_order: str = "desc",
    _current_user: CurrentUser = Depends(require_hr_or_admin),
    db: Prisma = Depends(get_db),
):
    data = await leave_service.list_leave_requests(
        db,
        employee_id=employee_id,
        department_id=department_id,
        leave_type_id=leave_type_id,
        status=status,
        search=search,
        page=page,
        page_size=page_size,
        sort_by=sort_by,
        sort_order=sort_order,
    )
    return ApiResponse(data=data)


@router.get("/my-requests", response_model=ApiResponse[PaginatedData[LeaveRequestOut]])
async def list_my_leaves(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    leave_type_id: str | None = None,
    status: LeaveStatus | None = None,
    search: str | None = None,
    sort_by: str = "createdAt",
    sort_order: str = "desc",
    current_user: CurrentUser = Depends(get_current_user),
    db: Prisma = Depends(get_db),
):
    emp = await db.employee.find_unique(where={"userId": current_user.id})
    if not emp:
        raise NotFoundError("Employee profile not found")
    data = await leave_service.list_leave_requests(
        db,
        employee_id=emp.id,
        leave_type_id=leave_type_id,
        status=status,
        search=search,
        page=page,
        page_size=page_size,
        sort_by=sort_by,
        sort_order=sort_order,
    )
    return ApiResponse(data=data)


@router.get("/calendar", response_model=ApiResponse[list[CalendarEventOut]])
async def get_leave_calendar(
    start_date: date | None = None,
    end_date: date | None = None,
    scope: str = Query("personal", pattern="^(personal|team|org)$"),
    current_user: CurrentUser = Depends(get_current_user),
    db: Prisma = Depends(get_db),
):
    data = await leave_service.list_calendar_events(
        db,
        actor_user_id=current_user.id,
        actor_role=current_user.role,
        start_date=start_date,
        end_date=end_date,
        scope=scope,
    )
    return ApiResponse(data=data)


@router.post("", response_model=ApiResponse[LeaveRequestOut], status_code=201)
async def create_leave_request(
    request: Request,
    current_user: CurrentUser = Depends(get_current_user),
    db: Prisma = Depends(get_db),
):
    content_type = (request.headers.get("content-type") or "").lower()
    attachment_info: tuple[str, str, str] | None = None

    if "multipart/form-data" in content_type:
        form = await request.form()
        raw_data = {
            "leaveTypeId": form.get("leaveTypeId"),
            "startDate": form.get("startDate"),
            "endDate": form.get("endDate"),
            "dayPortion": form.get("dayPortion") or DayPortion.FULL.value,
            "reason": form.get("reason"),
            "contactDuringLeave": form.get("contactDuringLeave") or None,
        }
        upload = form.get("attachment")
        if upload is not None and hasattr(upload, "filename") and upload.filename:
            attachment_info = await save_uploaded_attachment(upload)  # type: ignore[arg-type]
    else:
        try:
            raw_data = await request.json()
        except Exception:
            raise BadRequestError("Invalid request payload")

    try:
        payload = LeaveCreateRequest(**raw_data)
    except ValidationError as exc:
        raise UnprocessableError("Request validation failed", exc.errors())

    data = await leave_service.create_leave_request(
        db,
        actor_user_id=current_user.id,
        payload=payload,
        attachment_info=attachment_info,
        ip_address=get_client_ip(request),
    )
    return ApiResponse(data=data, message="Leave request submitted")


@router.get("/{request_id}", response_model=ApiResponse[LeaveRequestOut])
async def get_leave_request(
    request_id: str,
    current_user: CurrentUser = Depends(get_current_user),
    db: Prisma = Depends(get_db),
):
    data = await leave_service.get_leave_request_by_id(
        db, request_id, actor_user_id=current_user.id, actor_role=current_user.role
    )
    return ApiResponse(data=data)


@router.put("/{request_id}", response_model=ApiResponse[LeaveRequestOut])
async def update_leave_request(
    request_id: str,
    payload: LeaveUpdateRequest,
    request: Request,
    current_user: CurrentUser = Depends(get_current_user),
    db: Prisma = Depends(get_db),
):
    data = await leave_service.update_leave_request(
        db,
        request_id,
        payload,
        actor_user_id=current_user.id,
        actor_role=current_user.role,
        ip_address=get_client_ip(request),
    )
    return ApiResponse(data=data, message="Leave request updated")


@router.post("/{request_id}/cancel", response_model=ApiResponse[LeaveRequestOut])
async def cancel_leave_request(
    request_id: str,
    request: Request,
    payload: LeaveCancelRequest | None = None,
    current_user: CurrentUser = Depends(get_current_user),
    db: Prisma = Depends(get_db),
):
    data = await leave_service.cancel_leave_request(
        db,
        request_id,
        payload or LeaveCancelRequest(),
        actor_user_id=current_user.id,
        actor_role=current_user.role,
        ip_address=get_client_ip(request),
    )
    return ApiResponse(data=data, message="Leave request cancelled")
