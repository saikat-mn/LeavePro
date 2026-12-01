from fastapi import APIRouter, Depends, Query, Request

from app.api.deps import CurrentUser, get_client_ip, require_manager_or_above
from app.database.prisma import Prisma, get_db
from app.models.enums import LeaveStatus
from app.schemas.approval import ApproveRequest, RejectRequest
from app.schemas.common import ApiResponse, PaginatedData
from app.schemas.employee import EmployeeOut
from app.schemas.leave import LeaveRequestOut
from app.services import approval_service


router = APIRouter(prefix="/approvals", tags=["Approvals"])


@router.get("/pending", response_model=ApiResponse[PaginatedData[LeaveRequestOut]])
async def list_pending_approvals(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: str | None = None,
    sort_order: str = "asc",
    current_user: CurrentUser = Depends(require_manager_or_above),
    db: Prisma = Depends(get_db),
):
    data = await approval_service.list_pending_approvals(
        db,
        actor_user_id=current_user.id,
        actor_role=current_user.role,
        page=page,
        page_size=page_size,
        search=search,
        sort_order=sort_order,
    )
    return ApiResponse(data=data)


@router.post("/{request_id}/approve", response_model=ApiResponse[LeaveRequestOut])
async def approve_leave_request(
    request_id: str,
    request: Request,
    payload: ApproveRequest | None = None,
    current_user: CurrentUser = Depends(require_manager_or_above),
    db: Prisma = Depends(get_db),
):
    data = await approval_service.approve_leave_request(
        db,
        request_id,
        payload or ApproveRequest(),
        actor_user_id=current_user.id,
        actor_role=current_user.role,
        ip_address=get_client_ip(request),
    )
    return ApiResponse(data=data, message="Leave request approved")


@router.post("/{request_id}/reject", response_model=ApiResponse[LeaveRequestOut])
async def reject_leave_request(
    request_id: str,
    payload: RejectRequest,
    request: Request,
    current_user: CurrentUser = Depends(require_manager_or_above),
    db: Prisma = Depends(get_db),
):
    data = await approval_service.reject_leave_request(
        db,
        request_id,
        payload,
        actor_user_id=current_user.id,
        actor_role=current_user.role,
        ip_address=get_client_ip(request),
    )
    return ApiResponse(data=data, message="Leave request rejected")


@router.get("/history", response_model=ApiResponse[PaginatedData[LeaveRequestOut]])
async def list_approval_history(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: str | None = None,
    sort_order: str = "desc",
    current_user: CurrentUser = Depends(require_manager_or_above),
    db: Prisma = Depends(get_db),
):
    data = await approval_service.list_approval_history(
        db,
        actor_user_id=current_user.id,
        actor_role=current_user.role,
        page=page,
        page_size=page_size,
        search=search,
        sort_order=sort_order,
    )
    return ApiResponse(data=data)


@router.get("/team", response_model=ApiResponse[PaginatedData[LeaveRequestOut]])
async def list_team_requests(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status: LeaveStatus | None = None,
    search: str | None = None,
    sort_order: str = "desc",
    current_user: CurrentUser = Depends(require_manager_or_above),
    db: Prisma = Depends(get_db),
):
    data = await approval_service.list_team_requests(
        db,
        actor_user_id=current_user.id,
        actor_role=current_user.role,
        status=status,
        search=search,
        page=page,
        page_size=page_size,
        sort_order=sort_order,
    )
    return ApiResponse(data=data)


@router.get("/team-members", response_model=ApiResponse[PaginatedData[EmployeeOut]])
async def list_team_members(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: str | None = None,
    current_user: CurrentUser = Depends(require_manager_or_above),
    db: Prisma = Depends(get_db),
):
    data = await approval_service.list_team_members(
        db,
        actor_user_id=current_user.id,
        actor_role=current_user.role,
        page=page,
        page_size=page_size,
        search=search,
    )
    return ApiResponse(data=data)


@router.get("/{request_id}/overlaps", response_model=ApiResponse[list[LeaveRequestOut]])
async def get_team_overlaps(
    request_id: str,
    _current_user: CurrentUser = Depends(require_manager_or_above),
    db: Prisma = Depends(get_db),
):
    data = await approval_service.check_team_overlaps(db, request_id)
    return ApiResponse(data=data)
