from datetime import datetime, timezone
from decimal import Decimal
from typing import Any

from app.core.exceptions import BadRequestError, ConflictError, ForbiddenError, NotFoundError
from app.database.prisma import Prisma
from app.models.enums import (
    ApprovalDecision,
    LeaveStatus,
    NotificationType,
    UserRole,
)
from app.schemas.approval import ApproveRequest, RejectRequest
from app.schemas.common import PaginatedData
from app.schemas.employee import EmployeeOut
from app.schemas.leave import LeaveRequestOut
from app.services.audit_service import write_audit_log
from app.services.balance_service import commit_reserved_to_used_in_tx, release_reserved_in_tx
from app.services.employee_service import _map_employee
from app.services.leave_service import map_leave_request
from app.services.notification_service import create_notification_in_tx, send_email_best_effort
from app.utils.pagination import build_meta, get_skip_take


def _to_date(val: Any):
    return val.date() if isinstance(val, datetime) else val


async def list_pending_approvals(
    db: Prisma,
    *,
    actor_user_id: str,
    actor_role: UserRole,
    page: int = 1,
    page_size: int = 20,
    search: str | None = None,
    sort_order: str = "asc",
) -> PaginatedData[LeaveRequestOut]:
    actor_emp = await db.employee.find_unique(where={"userId": actor_user_id})
    where: dict[str, Any] = {"status": LeaveStatus.PENDING.value}

    if actor_role == UserRole.MANAGER:
        if not actor_emp:
            return PaginatedData(items=[], meta=build_meta(0, page, page_size))
        where["currentApprovalStep"] = 1
        where["requiresManagerApproval"] = True
        where["employee"] = {"is": {"managerId": actor_emp.id}}
    elif actor_role in (UserRole.HR_ADMIN, UserRole.SUPER_ADMIN):
        hr_conditions: list[dict[str, Any]] = [
            {"currentApprovalStep": 2, "requiresHrApproval": True},
            {"currentApprovalStep": 1, "requiresManagerApproval": False},
        ]
        # Also if HR/Super Admin is directly a manager of someone at step 1
        if actor_emp:
            hr_conditions.append(
                {
                    "currentApprovalStep": 1,
                    "requiresManagerApproval": True,
                    "employee": {"is": {"managerId": actor_emp.id}},
                }
            )
        where["OR"] = hr_conditions
        if actor_emp:
            where["employeeId"] = {"not": actor_emp.id}
    else:
        raise ForbiddenError("Only managers, HR admins, or super admins can view pending approvals")

    if search:
        search_cond = [
            {"employee": {"is": {"firstName": {"contains": search, "mode": "insensitive"}}}},
            {"employee": {"is": {"lastName": {"contains": search, "mode": "insensitive"}}}},
            {"leaveType": {"is": {"name": {"contains": search, "mode": "insensitive"}}}},
        ]
        if "OR" in where:
            where["AND"] = [{"OR": where.pop("OR")}, {"OR": search_cond}]
        else:
            where["OR"] = search_cond

    skip, take = get_skip_take(page, page_size)
    order_dir = "desc" if sort_order.lower() == "desc" else "asc"
    total = await db.leaverequest.count(where=where)
    rows = await db.leaverequest.find_many(
        where=where,
        include={
            "employee": {"include": {"department": True, "designation": True}},
            "leaveType": True,
            "approvals": {"include": {"approver": {"include": {"employee": True}}}},
        },
        order={"createdAt": order_dir},
        skip=skip,
        take=take,
    )
    return PaginatedData(items=[map_leave_request(r) for r in rows], meta=build_meta(total, page, page_size))


async def approve_leave_request(
    db: Prisma,
    request_id: str,
    payload: ApproveRequest,
    *,
    actor_user_id: str,
    actor_role: UserRole,
    ip_address: str | None = None,
) -> LeaveRequestOut:
    actor_emp = await db.employee.find_unique(where={"userId": actor_user_id})
    email_targets: list[tuple[str, str, str]] = []
    now = datetime.now(timezone.utc)

    async with db.tx() as tx:
        locked = await tx.query_raw(
            'SELECT id::text, status::text, "currentApprovalStep" FROM "LeaveRequest" WHERE id = $1::uuid FOR UPDATE',
            request_id,
        )
        if not locked:
            raise NotFoundError("Leave request not found")

        req = await tx.leaverequest.find_unique(
            where={"id": request_id},
            include={"employee": {"include": {"user": True}}, "leaveType": True},
        )
        if not req:
            raise NotFoundError("Leave request not found")

        if req.status != LeaveStatus.PENDING.value:
            raise ConflictError(f"Leave request has already been finalized with status {req.status}")

        if req.employee and req.employee.userId == actor_user_id:
            raise ForbiddenError("You cannot approve your own leave request")

        step = req.currentApprovalStep
        if step == 1 and req.requiresManagerApproval:
            if not actor_emp or not req.employee or req.employee.managerId != actor_emp.id:
                raise ForbiddenError("You can only approve leave requests for your direct reporting team")
        elif step == 2 or (step == 1 and not req.requiresManagerApproval):
            if actor_role not in (UserRole.HR_ADMIN, UserRole.SUPER_ADMIN):
                raise ForbiddenError("HR Admin or Super Admin role is required for this approval step")
        else:
            raise BadRequestError("Invalid approval workflow step")

        existing_step = await tx.approval.find_unique(
            where={"leaveRequestId_stepOrder": {"leaveRequestId": request_id, "stepOrder": step}}
        )
        if existing_step:
            raise ConflictError("This approval step has already been recorded")

        await tx.approval.create(
            data={
                "leaveRequestId": request_id,
                "approverUserId": actor_user_id,
                "stepOrder": step,
                "approverRole": actor_role.value,
                "decision": ApprovalDecision.APPROVED.value,
                "remarks": payload.remarks,
                "decidedAt": now,
            }
        )

        leave_year = _to_date(req.startDate).year
        days = Decimal(req.totalDays).quantize(Decimal("0.01"))
        emp_name = f"{req.employee.firstName} {req.employee.lastName}" if req.employee else "Employee"

        if step == 1 and req.requiresHrApproval:
            await tx.leaverequest.update(
                where={"id": request_id},
                data={
                    "currentApprovalStep": 2,
                    "managerApprovedAt": now,
                },
            )
            hr_users = await tx.user.find_many(
                where={"role": {"in": [UserRole.HR_ADMIN.value, UserRole.SUPER_ADMIN.value]}, "isActive": True, "deletedAt": None}
            )
            title = "HR Final Approval Required"
            msg = f"Manager approved {emp_name}'s {req.leaveType.name} ({days} days). Final HR review is pending."
            for hr_u in hr_users:
                if hr_u.id != actor_user_id and (not req.employee or hr_u.id != req.employee.userId):
                    await create_notification_in_tx(
                        tx,
                        user_id=hr_u.id,
                        title=title,
                        message=msg,
                        notif_type=NotificationType.LEAVE_SUBMITTED,
                        related_entity_type="LeaveRequest",
                        related_entity_id=request_id,
                    )
                    email_targets.append((hr_u.email, title, msg))
            new_status = LeaveStatus.PENDING.value
        else:
            update_fields: dict[str, Any] = {
                "status": LeaveStatus.APPROVED.value,
                "finalDecisionAt": now,
            }
            if step == 1:
                update_fields["managerApprovedAt"] = now
            else:
                update_fields["hrApprovedAt"] = now

            await tx.leaverequest.update(where={"id": request_id}, data=update_fields)
            await commit_reserved_to_used_in_tx(
                tx,
                employee_id=req.employeeId,
                leave_type_id=req.leaveTypeId,
                leave_year=leave_year,
                days=days,
                leave_request_id=request_id,
                performed_by_user_id=actor_user_id,
                reason=f"Approved {req.leaveType.name} ({_to_date(req.startDate)} to {_to_date(req.endDate)})",
            )
            if req.employee and req.employee.user:
                title = "Leave Request Approved"
                msg = f"Your {req.leaveType.name} request ({_to_date(req.startDate)} to {_to_date(req.endDate)}, {days} days) has been approved."
                await create_notification_in_tx(
                    tx,
                    user_id=req.employee.user.id,
                    title=title,
                    message=msg,
                    notif_type=NotificationType.LEAVE_APPROVED,
                    related_entity_type="LeaveRequest",
                    related_entity_id=request_id,
                )
                email_targets.append((req.employee.user.email, title, msg))
            new_status = LeaveStatus.APPROVED.value

        await write_audit_log(
            tx,
            actor_user_id=actor_user_id,
            action="APPROVE_LEAVE_REQUEST",
            entity_type="LeaveRequest",
            entity_id=request_id,
            before_state={"status": LeaveStatus.PENDING.value, "step": step},
            after_state={"status": new_status, "step": step, "remarks": payload.remarks},
            ip_address=ip_address,
        )

    for to_email, subj, body in email_targets:
        send_email_best_effort(to_email, subj, body)

    full = await db.leaverequest.find_unique(
        where={"id": request_id},
        include={
            "employee": {"include": {"department": True, "designation": True}},
            "leaveType": True,
            "approvals": {"include": {"approver": {"include": {"employee": True}}}},
        },
    )
    return map_leave_request(full)


async def reject_leave_request(
    db: Prisma,
    request_id: str,
    payload: RejectRequest,
    *,
    actor_user_id: str,
    actor_role: UserRole,
    ip_address: str | None = None,
) -> LeaveRequestOut:
    remarks = payload.remarks.strip()
    if len(remarks) < 3:
        raise BadRequestError("Rejection remarks are mandatory")

    actor_emp = await db.employee.find_unique(where={"userId": actor_user_id})
    email_targets: list[tuple[str, str, str]] = []
    now = datetime.now(timezone.utc)

    async with db.tx() as tx:
        locked = await tx.query_raw(
            'SELECT id::text, status::text, "currentApprovalStep" FROM "LeaveRequest" WHERE id = $1::uuid FOR UPDATE',
            request_id,
        )
        if not locked:
            raise NotFoundError("Leave request not found")

        req = await tx.leaverequest.find_unique(
            where={"id": request_id},
            include={"employee": {"include": {"user": True}}, "leaveType": True},
        )
        if not req:
            raise NotFoundError("Leave request not found")

        if req.status != LeaveStatus.PENDING.value:
            raise ConflictError(f"Leave request has already been finalized with status {req.status}")

        if req.employee and req.employee.userId == actor_user_id:
            raise ForbiddenError("You cannot reject your own leave request")

        step = req.currentApprovalStep
        if step == 1 and req.requiresManagerApproval:
            if not actor_emp or not req.employee or req.employee.managerId != actor_emp.id:
                raise ForbiddenError("You can only reject leave requests for your direct reporting team")
        elif step == 2 or (step == 1 and not req.requiresManagerApproval):
            if actor_role not in (UserRole.HR_ADMIN, UserRole.SUPER_ADMIN):
                raise ForbiddenError("HR Admin or Super Admin role is required for this approval step")

        existing_step = await tx.approval.find_unique(
            where={"leaveRequestId_stepOrder": {"leaveRequestId": request_id, "stepOrder": step}}
        )
        if existing_step:
            raise ConflictError("This approval step has already been recorded")

        await tx.approval.create(
            data={
                "leaveRequestId": request_id,
                "approverUserId": actor_user_id,
                "stepOrder": step,
                "approverRole": actor_role.value,
                "decision": ApprovalDecision.REJECTED.value,
                "remarks": remarks,
                "decidedAt": now,
            }
        )
        await tx.leaverequest.update(
            where={"id": request_id},
            data={"status": LeaveStatus.REJECTED.value, "finalDecisionAt": now},
        )

        leave_year = _to_date(req.startDate).year
        days = Decimal(req.totalDays).quantize(Decimal("0.01"))
        await release_reserved_in_tx(
            tx,
            employee_id=req.employeeId,
            leave_type_id=req.leaveTypeId,
            leave_year=leave_year,
            days=days,
            leave_request_id=request_id,
            performed_by_user_id=actor_user_id,
            reason=f"Released reservation after rejection: {remarks}",
        )

        if req.employee and req.employee.user:
            title = "Leave Request Rejected"
            msg = f"Your {req.leaveType.name} request ({_to_date(req.startDate)} to {_to_date(req.endDate)}) was rejected. Reason: {remarks}"
            await create_notification_in_tx(
                tx,
                user_id=req.employee.user.id,
                title=title,
                message=msg,
                notif_type=NotificationType.LEAVE_REJECTED,
                related_entity_type="LeaveRequest",
                related_entity_id=request_id,
            )
            email_targets.append((req.employee.user.email, title, msg))

        await write_audit_log(
            tx,
            actor_user_id=actor_user_id,
            action="REJECT_LEAVE_REQUEST",
            entity_type="LeaveRequest",
            entity_id=request_id,
            before_state={"status": LeaveStatus.PENDING.value, "step": step},
            after_state={"status": LeaveStatus.REJECTED.value, "remarks": remarks},
            ip_address=ip_address,
        )

    for to_email, subj, body in email_targets:
        send_email_best_effort(to_email, subj, body)

    full = await db.leaverequest.find_unique(
        where={"id": request_id},
        include={
            "employee": {"include": {"department": True, "designation": True}},
            "leaveType": True,
            "approvals": {"include": {"approver": {"include": {"employee": True}}}},
        },
    )
    return map_leave_request(full)


async def list_approval_history(
    db: Prisma,
    *,
    actor_user_id: str,
    actor_role: UserRole,
    page: int = 1,
    page_size: int = 20,
    search: str | None = None,
    sort_order: str = "desc",
) -> PaginatedData[LeaveRequestOut]:
    where: dict[str, Any] = {}
    if actor_role == UserRole.MANAGER:
        where["approvals"] = {"some": {"approverUserId": actor_user_id}}
    else:
        where["approvals"] = {"some": {}}

    if search:
        where["OR"] = [
            {"employee": {"is": {"firstName": {"contains": search, "mode": "insensitive"}}}},
            {"employee": {"is": {"lastName": {"contains": search, "mode": "insensitive"}}}},
            {"leaveType": {"is": {"name": {"contains": search, "mode": "insensitive"}}}},
        ]

    skip, take = get_skip_take(page, page_size)
    order_dir = "asc" if sort_order.lower() == "asc" else "desc"
    total = await db.leaverequest.count(where=where)
    rows = await db.leaverequest.find_many(
        where=where,
        include={
            "employee": {"include": {"department": True, "designation": True}},
            "leaveType": True,
            "approvals": {"include": {"approver": {"include": {"employee": True}}}},
        },
        order={"updatedAt": order_dir},
        skip=skip,
        take=take,
    )
    return PaginatedData(items=[map_leave_request(r) for r in rows], meta=build_meta(total, page, page_size))


async def list_team_requests(
    db: Prisma,
    *,
    actor_user_id: str,
    actor_role: UserRole,
    status: LeaveStatus | None = None,
    search: str | None = None,
    page: int = 1,
    page_size: int = 20,
    sort_order: str = "desc",
) -> PaginatedData[LeaveRequestOut]:
    actor_emp = await db.employee.find_unique(where={"userId": actor_user_id})
    where: dict[str, Any] = {}
    if actor_role == UserRole.MANAGER:
        if not actor_emp:
            return PaginatedData(items=[], meta=build_meta(0, page, page_size))
        where["employee"] = {"is": {"managerId": actor_emp.id}}
    if status is not None:
        where["status"] = status.value
    if search:
        where["OR"] = [
            {"employee": {"is": {"firstName": {"contains": search, "mode": "insensitive"}}}},
            {"employee": {"is": {"lastName": {"contains": search, "mode": "insensitive"}}}},
            {"leaveType": {"is": {"name": {"contains": search, "mode": "insensitive"}}}},
        ]

    skip, take = get_skip_take(page, page_size)
    order_dir = "asc" if sort_order.lower() == "asc" else "desc"
    total = await db.leaverequest.count(where=where)
    rows = await db.leaverequest.find_many(
        where=where,
        include={
            "employee": {"include": {"department": True, "designation": True}},
            "leaveType": True,
            "approvals": {"include": {"approver": {"include": {"employee": True}}}},
        },
        order={"createdAt": order_dir},
        skip=skip,
        take=take,
    )
    return PaginatedData(items=[map_leave_request(r) for r in rows], meta=build_meta(total, page, page_size))


async def list_team_members(
    db: Prisma,
    *,
    actor_user_id: str,
    actor_role: UserRole,
    page: int = 1,
    page_size: int = 20,
    search: str | None = None,
) -> PaginatedData[EmployeeOut]:
    actor_emp = await db.employee.find_unique(where={"userId": actor_user_id})
    where: dict[str, Any] = {"deletedAt": None}
    if actor_role == UserRole.MANAGER:
        if not actor_emp:
            return PaginatedData(items=[], meta=build_meta(0, page, page_size))
        where["managerId"] = actor_emp.id
    if search:
        where["OR"] = [
            {"firstName": {"contains": search, "mode": "insensitive"}},
            {"lastName": {"contains": search, "mode": "insensitive"}},
            {"employeeCode": {"contains": search, "mode": "insensitive"}},
        ]
    skip, take = get_skip_take(page, page_size)
    total = await db.employee.count(where=where)
    rows = await db.employee.find_many(
        where=where,
        include={"user": True, "department": True, "designation": True, "manager": True},
        order={"firstName": "asc"},
        skip=skip,
        take=take,
    )
    return PaginatedData(items=[_map_employee(r) for r in rows], meta=build_meta(total, page, page_size))


async def check_team_overlaps(db: Prisma, request_id: str) -> list[LeaveRequestOut]:
    req = await db.leaverequest.find_unique(
        where={"id": request_id},
        include={"employee": True},
    )
    if not req or not req.employee:
        raise NotFoundError("Leave request not found")

    where: dict[str, Any] = {
        "id": {"not": request_id},
        "status": {"in": [LeaveStatus.PENDING.value, LeaveStatus.APPROVED.value]},
        "startDate": {"lte": req.endDate},
        "endDate": {"gte": req.startDate},
    }
    if req.employee.managerId:
        where["employee"] = {"is": {"managerId": req.employee.managerId}}
    else:
        where["employee"] = {"is": {"departmentId": req.employee.departmentId}}

    rows = await db.leaverequest.find_many(
        where=where,
        include={
            "employee": {"include": {"department": True, "designation": True}},
            "leaveType": True,
            "approvals": {"include": {"approver": {"include": {"employee": True}}}},
        },
        order={"startDate": "asc"},
    )
    return [map_leave_request(r) for r in rows]
