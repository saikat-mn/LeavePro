from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from typing import Any

from app.core.exceptions import BadRequestError, ConflictError, ForbiddenError, NotFoundError
from app.database.prisma import Prisma
from app.models.enums import (
    ApprovalDecision,
    DayPortion,
    EmploymentStatus,
    LeaveStatus,
    NotificationType,
    UserRole,
)
from app.schemas.balance import LeaveTypeSummary
from app.schemas.common import PaginatedData
from app.schemas.leave import (
    ApprovalRecordOut,
    CalendarEventOut,
    LeaveCancelRequest,
    LeaveCreateRequest,
    LeaveEmployeeOut,
    LeavePreviewOut,
    LeavePreviewRequest,
    LeaveRequestOut,
    LeaveUpdateRequest,
)
from app.services.audit_service import write_audit_log
from app.services.balance_service import (
    release_reserved_in_tx,
    reserve_balance_in_tx,
    reverse_used_in_tx,
)
from app.services.notification_service import create_notification_in_tx, send_email_best_effort
from app.utils.date_calculator import calculate_leave_duration
from app.utils.pagination import build_meta, get_skip_take


def _to_date(val: Any) -> date:
    return val.date() if isinstance(val, datetime) else val


def _to_utc_dt(d: date) -> datetime:
    return datetime(d.year, d.month, d.day, 0, 0, 0, tzinfo=timezone.utc)


def map_leave_request(req: Any) -> LeaveRequestOut:
    emp = getattr(req, "employee", None)
    lt = getattr(req, "leaveType", None)
    approvals_raw = getattr(req, "approvals", None) or []

    emp_out = None
    if emp:
        dept = getattr(emp, "department", None)
        desig = getattr(emp, "designation", None)
        emp_out = LeaveEmployeeOut(
            id=emp.id,
            employeeCode=emp.employeeCode,
            firstName=emp.firstName,
            lastName=emp.lastName,
            departmentName=dept.name if dept else None,
            designationTitle=desig.title if desig else None,
            managerId=emp.managerId,
        )

    approvals_out = []
    for a in sorted(approvals_raw, key=lambda x: x.stepOrder):
        approver = getattr(a, "approver", None)
        approver_emp = getattr(approver, "employee", None) if approver else None
        approver_name = (
            f"{approver_emp.firstName} {approver_emp.lastName}"
            if approver_emp
            else (approver.email if approver else None)
        )
        approvals_out.append(
            ApprovalRecordOut(
                id=a.id,
                leaveRequestId=a.leaveRequestId,
                approverUserId=a.approverUserId,
                approverName=approver_name,
                approverEmail=approver.email if approver else None,
                stepOrder=a.stepOrder,
                approverRole=UserRole(a.approverRole),
                decision=ApprovalDecision(a.decision),
                remarks=a.remarks,
                decidedAt=a.decidedAt,
            )
        )

    return LeaveRequestOut(
        id=req.id,
        employeeId=req.employeeId,
        leaveTypeId=req.leaveTypeId,
        startDate=_to_date(req.startDate),
        endDate=_to_date(req.endDate),
        dayPortion=DayPortion(req.dayPortion),
        totalDays=Decimal(req.totalDays).quantize(Decimal("0.01")),
        reason=req.reason,
        contactDuringLeave=req.contactDuringLeave,
        attachmentOriginalName=req.attachmentOriginalName,
        attachmentMimeType=req.attachmentMimeType,
        hasAttachment=bool(req.attachmentPath),
        status=LeaveStatus(req.status),
        currentApprovalStep=req.currentApprovalStep,
        requiresManagerApproval=req.requiresManagerApproval,
        requiresHrApproval=req.requiresHrApproval,
        managerApprovedAt=req.managerApprovedAt,
        hrApprovedAt=req.hrApprovedAt,
        finalDecisionAt=req.finalDecisionAt,
        cancelledAt=req.cancelledAt,
        cancellationReason=req.cancellationReason,
        createdAt=req.createdAt,
        updatedAt=req.updatedAt,
        employee=emp_out,
        leaveType=LeaveTypeSummary(
            id=lt.id, name=lt.name, code=lt.code, color=lt.color, isPaid=lt.isPaid
        )
        if lt
        else None,
        approvals=approvals_out,
    )


async def _get_weekend_and_holidays(db: Prisma, start_date: date, end_date: date) -> tuple[list[int], set[date], list[str]]:
    org = await db.organizationsettings.find_first()
    weekend_days = list(org.weekendDays) if org else [5, 6]
    holidays = await db.holiday.find_many(
        where={
            "isActive": True,
            "date": {
                "gte": _to_utc_dt(start_date),
                "lte": _to_utc_dt(end_date),
            },
        }
    )
    holiday_dates = {_to_date(h.date) for h in holidays}
    holiday_names = [h.name for h in holidays]
    return weekend_days, holiday_dates, holiday_names


async def preview_leave_duration(db: Prisma, payload: LeavePreviewRequest) -> LeavePreviewOut:
    weekend_days, holiday_dates, holiday_names = await _get_weekend_and_holidays(
        db, payload.startDate, payload.endDate
    )
    total_days = calculate_leave_duration(
        payload.startDate, payload.endDate, payload.dayPortion, weekend_days, holiday_dates
    )
    weekend_set = set(weekend_days)
    excluded_weekends = 0
    excluded_holidays = 0
    working_days = 0
    cur = payload.startDate
    while cur <= payload.endDate:
        if cur.weekday() in weekend_set:
            excluded_weekends += 1
        elif cur in holiday_dates:
            excluded_holidays += 1
        else:
            working_days += 1
        cur += timedelta(days=1)

    return LeavePreviewOut(
        totalDays=total_days,
        workingDays=working_days,
        excludedWeekends=excluded_weekends,
        excludedHolidays=excluded_holidays,
        holidayNames=holiday_names,
    )


def _has_portion_overlap(portion_a: str, portion_b: str, start_a: date, end_a: date, start_b: date, end_b: date) -> bool:
    if start_a != end_a or start_b != end_b or start_a != start_b:
        return True
    if portion_a == DayPortion.FULL.value or portion_b == DayPortion.FULL.value:
        return True
    return portion_a == portion_b


async def _validate_policy_and_duration(
    db: Prisma,
    *,
    leave_type: Any,
    policy: Any,
    start_date: date,
    end_date: date,
    day_portion: DayPortion,
    has_attachment: bool,
) -> Decimal:
    if day_portion != DayPortion.FULL and not leave_type.allowHalfDay:
        raise BadRequestError(f"Half-day requests are not allowed for {leave_type.name}")

    weekend_days, holiday_dates, _ = await _get_weekend_and_holidays(db, start_date, end_date)
    total_days = calculate_leave_duration(start_date, end_date, day_portion, weekend_days, holiday_dates)
    if total_days <= Decimal("0.00"):
        raise BadRequestError("Leave duration must be greater than 0 working days (selected dates fall only on weekends/holidays)")

    today = datetime.now(timezone.utc).date()
    if policy:
        if start_date < today:
            if not policy.allowBackdated:
                raise BadRequestError("Backdated leave requests are not allowed for this leave type")
            days_past = (today - start_date).days
            if days_past > policy.maxBackdatedDays:
                raise BadRequestError(
                    f"Backdated leave cannot exceed {policy.maxBackdatedDays} days in the past"
                )
        elif policy.minNoticeDays > 0:
            notice_days = (start_date - today).days
            if notice_days < policy.minNoticeDays:
                raise BadRequestError(
                    f"At least {policy.minNoticeDays} days advance notice is required for {leave_type.name}"
                )

        if total_days > Decimal(policy.maxConsecutiveDays):
            raise BadRequestError(
                f"Requested duration ({total_days} days) exceeds policy maximum of {policy.maxConsecutiveDays} consecutive days"
            )

        if policy.requireDocumentAfterDays is not None and total_days > Decimal(policy.requireDocumentAfterDays) and not has_attachment:
            raise BadRequestError(
                f"Supporting document is required when requesting more than {policy.requireDocumentAfterDays} days"
            )

    if leave_type.requiresDocument and not has_attachment:
        raise BadRequestError(f"Supporting document attachment is required for {leave_type.name}")

    return total_days


async def create_leave_request(
    db: Prisma,
    *,
    actor_user_id: str,
    payload: LeaveCreateRequest,
    attachment_info: tuple[str, str, str] | None = None,
    ip_address: str | None = None,
) -> LeaveRequestOut:
    emp = await db.employee.find_unique(
        where={"userId": actor_user_id},
        include={"user": True, "manager": {"include": {"user": True}}},
    )
    if not emp or emp.deletedAt is not None:
        raise NotFoundError("Employee profile not found")
    if emp.employmentStatus in (EmploymentStatus.INACTIVE.value, EmploymentStatus.TERMINATED.value):
        raise ForbiddenError("Inactive or terminated employees cannot submit leave requests")

    lt = await db.leavetype.find_unique(where={"id": payload.leaveTypeId})
    if not lt or lt.deletedAt is not None or not lt.isActive:
        raise NotFoundError("Leave type not found or inactive")

    policy = await db.leavepolicy.find_first(
        where={"leaveTypeId": lt.id, "isActive": True}
    )

    has_attachment = attachment_info is not None
    total_days = await _validate_policy_and_duration(
        db,
        leave_type=lt,
        policy=policy,
        start_date=payload.startDate,
        end_date=payload.endDate,
        day_portion=payload.dayPortion,
        has_attachment=has_attachment,
    )

    # Multi-level approval chain driven by LeavePolicy
    req_mgr = policy.requiresManagerApproval if policy else True
    req_hr = policy.requiresHrApproval if policy else False
    if policy and policy.hrApprovalMinDays is not None and total_days >= Decimal(policy.hrApprovalMinDays):
        req_hr = True

    if req_mgr and emp.managerId is None:
        req_mgr = False
        req_hr = True
    if not req_mgr and not req_hr:
        req_hr = True

    current_step = 1 if req_mgr else 2
    leave_year = payload.startDate.year
    if payload.startDate.year != payload.endDate.year:
        raise BadRequestError("Leave requests cannot span across two different calendar/leave years; please split into separate requests")

    email_targets: list[tuple[str, str, str]] = []

    async with db.tx() as tx:
        # Serialize concurrent submissions by locking employee row
        await tx.query_raw('SELECT id::text FROM "Employee" WHERE id = $1::uuid FOR UPDATE', emp.id)

        overlapping = await tx.leaverequest.find_many(
            where={
                "employeeId": emp.id,
                "status": {"in": [LeaveStatus.PENDING.value, LeaveStatus.APPROVED.value]},
                "startDate": {"lte": _to_utc_dt(payload.endDate)},
                "endDate": {"gte": _to_utc_dt(payload.startDate)},
            }
        )
        for ov in overlapping:
            if _has_portion_overlap(
                ov.dayPortion,
                payload.dayPortion.value,
                _to_date(ov.startDate),
                _to_date(ov.endDate),
                payload.startDate,
                payload.endDate,
            ):
                raise ConflictError(
                    f"Leave request overlaps with an existing {ov.status.lower()} request ({_to_date(ov.startDate)} to {_to_date(ov.endDate)})"
                )

        req = await tx.leaverequest.create(
            data={
                "employeeId": emp.id,
                "leaveTypeId": lt.id,
                "startDate": _to_utc_dt(payload.startDate),
                "endDate": _to_utc_dt(payload.endDate),
                "dayPortion": payload.dayPortion.value,
                "totalDays": total_days,
                "reason": payload.reason.strip(),
                "contactDuringLeave": payload.contactDuringLeave,
                "attachmentPath": attachment_info[0] if attachment_info else None,
                "attachmentOriginalName": attachment_info[1] if attachment_info else None,
                "attachmentMimeType": attachment_info[2] if attachment_info else None,
                "status": LeaveStatus.PENDING.value,
                "currentApprovalStep": current_step,
                "requiresManagerApproval": req_mgr,
                "requiresHrApproval": req_hr,
            }
        )

        await reserve_balance_in_tx(
            tx,
            employee_id=emp.id,
            leave_type_id=lt.id,
            leave_year=leave_year,
            days=total_days,
            leave_request_id=req.id,
            performed_by_user_id=actor_user_id,
            reason=f"Reserved pending {lt.name} ({payload.startDate} to {payload.endDate})",
        )

        # Notify next approver(s) inside transaction
        if current_step == 1 and emp.manager and emp.manager.user:
            title = "New Leave Approval Pending"
            msg = f"{emp.firstName} {emp.lastName} requested {total_days} day(s) of {lt.name} ({payload.startDate} to {payload.endDate})."
            await create_notification_in_tx(
                tx,
                user_id=emp.manager.user.id,
                title=title,
                message=msg,
                notif_type=NotificationType.LEAVE_SUBMITTED,
                related_entity_type="LeaveRequest",
                related_entity_id=req.id,
            )
            email_targets.append((emp.manager.user.email, title, msg))
        else:
            hr_users = await tx.user.find_many(
                where={"role": {"in": [UserRole.HR_ADMIN.value, UserRole.SUPER_ADMIN.value]}, "isActive": True, "deletedAt": None}
            )
            title = "HR Leave Approval Pending"
            msg = f"{emp.firstName} {emp.lastName} requested {total_days} day(s) of {lt.name} ({payload.startDate} to {payload.endDate})."
            for hr_u in hr_users:
                if hr_u.id != actor_user_id:
                    await create_notification_in_tx(
                        tx,
                        user_id=hr_u.id,
                        title=title,
                        message=msg,
                        notif_type=NotificationType.LEAVE_SUBMITTED,
                        related_entity_type="LeaveRequest",
                        related_entity_id=req.id,
                    )
                    email_targets.append((hr_u.email, title, msg))

        await write_audit_log(
            tx,
            actor_user_id=actor_user_id,
            action="SUBMIT_LEAVE_REQUEST",
            entity_type="LeaveRequest",
            entity_id=req.id,
            after_state={
                "leaveType": lt.code,
                "startDate": payload.startDate.isoformat(),
                "endDate": payload.endDate.isoformat(),
                "totalDays": str(total_days),
                "status": LeaveStatus.PENDING.value,
            },
            ip_address=ip_address,
        )

    for to_email, subj, body in email_targets:
        send_email_best_effort(to_email, subj, body)

    return await get_leave_request_by_id(db, req.id, actor_user_id=actor_user_id, actor_role=UserRole(emp.user.role))


async def get_leave_request_by_id(
    db: Prisma,
    request_id: str,
    *,
    actor_user_id: str,
    actor_role: UserRole,
) -> LeaveRequestOut:
    req = await db.leaverequest.find_unique(
        where={"id": request_id},
        include={
            "employee": {"include": {"department": True, "designation": True, "user": True}},
            "leaveType": True,
            "approvals": {"include": {"approver": {"include": {"employee": True}}}},
        },
    )
    if not req:
        raise NotFoundError("Leave request not found")

    # Enforce data isolation
    if actor_role in (UserRole.HR_ADMIN, UserRole.SUPER_ADMIN):
        return map_leave_request(req)

    actor_emp = await db.employee.find_unique(where={"userId": actor_user_id})
    is_owner = req.employee and req.employee.userId == actor_user_id
    is_manager_of_owner = (
        actor_role == UserRole.MANAGER
        and actor_emp is not None
        and req.employee is not None
        and req.employee.managerId == actor_emp.id
    )
    if not is_owner and not is_manager_of_owner:
        raise ForbiddenError("You do not have permission to view this leave request")

    return map_leave_request(req)


async def update_leave_request(
    db: Prisma,
    request_id: str,
    payload: LeaveUpdateRequest,
    *,
    actor_user_id: str,
    actor_role: UserRole,
    ip_address: str | None = None,
) -> LeaveRequestOut:
    existing = await db.leaverequest.find_unique(
        where={"id": request_id},
        include={"employee": True, "leaveType": True},
    )
    if not existing:
        raise NotFoundError("Leave request not found")
    if not existing.employee or existing.employee.userId != actor_user_id:
        raise ForbiddenError("Only the request owner can edit this leave request")
    if existing.status != LeaveStatus.PENDING.value or existing.managerApprovedAt is not None:
        raise BadRequestError("Only pending requests with no approvals yet can be updated")

    new_start = payload.startDate or _to_date(existing.startDate)
    new_end = payload.endDate or _to_date(existing.endDate)
    new_portion = payload.dayPortion or DayPortion(existing.dayPortion)
    if new_start.year != new_end.year:
        raise BadRequestError("Leave requests cannot span across two different years")

    policy = await db.leavepolicy.find_first(where={"leaveTypeId": existing.leaveTypeId, "isActive": True})
    new_days = await _validate_policy_and_duration(
        db,
        leave_type=existing.leaveType,
        policy=policy,
        start_date=new_start,
        end_date=new_end,
        day_portion=new_portion,
        has_attachment=bool(existing.attachmentPath),
    )

    old_days = Decimal(existing.totalDays).quantize(Decimal("0.01"))
    old_year = _to_date(existing.startDate).year

    async with db.tx() as tx:
        await tx.query_raw('SELECT id::text FROM "LeaveRequest" WHERE id = $1::uuid FOR UPDATE', request_id)
        overlapping = await tx.leaverequest.find_many(
            where={
                "employeeId": existing.employeeId,
                "id": {"not": request_id},
                "status": {"in": [LeaveStatus.PENDING.value, LeaveStatus.APPROVED.value]},
                "startDate": {"lte": _to_utc_dt(new_end)},
                "endDate": {"gte": _to_utc_dt(new_start)},
            }
        )
        for ov in overlapping:
            if _has_portion_overlap(
                ov.dayPortion, new_portion.value, _to_date(ov.startDate), _to_date(ov.endDate), new_start, new_end
            ):
                raise ConflictError("Updated dates overlap with another active leave request")

        if old_days != new_days or old_year != new_start.year:
            await release_reserved_in_tx(
                tx,
                employee_id=existing.employeeId,
                leave_type_id=existing.leaveTypeId,
                leave_year=old_year,
                days=old_days,
                leave_request_id=request_id,
                performed_by_user_id=actor_user_id,
                reason="Released prior reservation during leave request edit",
            )
            await reserve_balance_in_tx(
                tx,
                employee_id=existing.employeeId,
                leave_type_id=existing.leaveTypeId,
                leave_year=new_start.year,
                days=new_days,
                leave_request_id=request_id,
                performed_by_user_id=actor_user_id,
                reason="Reserved updated leave duration during edit",
            )

        await tx.leaverequest.update(
            where={"id": request_id},
            data={
                "startDate": _to_utc_dt(new_start),
                "endDate": _to_utc_dt(new_end),
                "dayPortion": new_portion.value,
                "totalDays": new_days,
                "reason": payload.reason.strip() if payload.reason else existing.reason,
                "contactDuringLeave": (
                    payload.contactDuringLeave if payload.contactDuringLeave is not None else existing.contactDuringLeave
                ),
            },
        )
        await write_audit_log(
            tx,
            actor_user_id=actor_user_id,
            action="UPDATE_LEAVE_REQUEST",
            entity_type="LeaveRequest",
            entity_id=request_id,
            before_state={"totalDays": str(old_days), "startDate": _to_date(existing.startDate).isoformat()},
            after_state={"totalDays": str(new_days), "startDate": new_start.isoformat()},
            ip_address=ip_address,
        )

    return await get_leave_request_by_id(db, request_id, actor_user_id=actor_user_id, actor_role=actor_role)


async def cancel_leave_request(
    db: Prisma,
    request_id: str,
    payload: LeaveCancelRequest,
    *,
    actor_user_id: str,
    actor_role: UserRole,
    ip_address: str | None = None,
) -> LeaveRequestOut:
    existing = await db.leaverequest.find_unique(
        where={"id": request_id},
        include={"employee": {"include": {"manager": {"include": {"user": True}}, "user": True}}, "leaveType": True},
    )
    if not existing:
        raise NotFoundError("Leave request not found")

    is_owner = existing.employee and existing.employee.userId == actor_user_id
    is_admin = actor_role in (UserRole.HR_ADMIN, UserRole.SUPER_ADMIN)
    if not is_owner and not is_admin:
        raise ForbiddenError("You do not have permission to cancel this leave request")

    email_targets: list[tuple[str, str, str]] = []
    now = datetime.now(timezone.utc)

    async with db.tx() as tx:
        locked = await tx.query_raw(
            'SELECT id::text, status::text FROM "LeaveRequest" WHERE id = $1::uuid FOR UPDATE',
            request_id,
        )
        if not locked:
            raise NotFoundError("Leave request not found")
        current_status = locked[0]["status"]
        if current_status not in (LeaveStatus.PENDING.value, LeaveStatus.APPROVED.value):
            raise BadRequestError(f"Cannot cancel a leave request in {current_status} status")

        leave_year = _to_date(existing.startDate).year
        days = Decimal(existing.totalDays).quantize(Decimal("0.01"))
        if current_status == LeaveStatus.PENDING.value:
            await release_reserved_in_tx(
                tx,
                employee_id=existing.employeeId,
                leave_type_id=existing.leaveTypeId,
                leave_year=leave_year,
                days=days,
                leave_request_id=request_id,
                performed_by_user_id=actor_user_id,
                reason=payload.reason or "Cancelled pending leave request",
            )
        else:
            if not is_admin and _to_date(existing.endDate) < now.date():
                raise BadRequestError("Past completed approved leave cannot be self-cancelled; contact HR")
            await reverse_used_in_tx(
                tx,
                employee_id=existing.employeeId,
                leave_type_id=existing.leaveTypeId,
                leave_year=leave_year,
                days=days,
                leave_request_id=request_id,
                performed_by_user_id=actor_user_id,
                reason=payload.reason or "Cancelled approved leave request",
            )

        await tx.leaverequest.update(
            where={"id": request_id},
            data={
                "status": LeaveStatus.CANCELLED.value,
                "cancelledAt": now,
                "cancellationReason": payload.reason,
            },
        )

        # Notify manager or employee
        if existing.employee and existing.employee.manager and existing.employee.manager.user and is_owner:
            title = "Leave Request Cancelled"
            msg = f"{existing.employee.firstName} {existing.employee.lastName} cancelled their {existing.leaveType.name} request ({_to_date(existing.startDate)} to {_to_date(existing.endDate)})."
            await create_notification_in_tx(
                tx,
                user_id=existing.employee.manager.user.id,
                title=title,
                message=msg,
                notif_type=NotificationType.LEAVE_CANCELLED,
                related_entity_type="LeaveRequest",
                related_entity_id=request_id,
            )
            email_targets.append((existing.employee.manager.user.email, title, msg))
        elif not is_owner and existing.employee and existing.employee.user:
            title = "Leave Request Cancelled by HR"
            msg = f"Your {existing.leaveType.name} request ({_to_date(existing.startDate)} to {_to_date(existing.endDate)}) was cancelled."
            await create_notification_in_tx(
                tx,
                user_id=existing.employee.user.id,
                title=title,
                message=msg,
                notif_type=NotificationType.LEAVE_CANCELLED,
                related_entity_type="LeaveRequest",
                related_entity_id=request_id,
            )
            email_targets.append((existing.employee.user.email, title, msg))

        await write_audit_log(
            tx,
            actor_user_id=actor_user_id,
            action="CANCEL_LEAVE_REQUEST",
            entity_type="LeaveRequest",
            entity_id=request_id,
            before_state={"status": current_status},
            after_state={"status": LeaveStatus.CANCELLED.value, "reason": payload.reason},
            ip_address=ip_address,
        )

    for to_email, subj, body in email_targets:
        send_email_best_effort(to_email, subj, body)

    return await get_leave_request_by_id(db, request_id, actor_user_id=actor_user_id, actor_role=actor_role)


async def list_leave_requests(
    db: Prisma,
    *,
    employee_id: str | None = None,
    department_id: str | None = None,
    leave_type_id: str | None = None,
    status: LeaveStatus | None = None,
    search: str | None = None,
    page: int = 1,
    page_size: int = 20,
    sort_by: str = "createdAt",
    sort_order: str = "desc",
) -> PaginatedData[LeaveRequestOut]:
    where: dict[str, Any] = {}
    if employee_id:
        where["employeeId"] = employee_id
    if leave_type_id:
        where["leaveTypeId"] = leave_type_id
    if status is not None:
        where["status"] = status.value
    if department_id:
        where["employee"] = {"is": {"departmentId": department_id}}
    if search:
        where["OR"] = [
            {"reason": {"contains": search, "mode": "insensitive"}},
            {"employee": {"is": {"firstName": {"contains": search, "mode": "insensitive"}}}},
            {"employee": {"is": {"lastName": {"contains": search, "mode": "insensitive"}}}},
            {"employee": {"is": {"employeeCode": {"contains": search, "mode": "insensitive"}}}},
            {"leaveType": {"is": {"name": {"contains": search, "mode": "insensitive"}}}},
        ]

    skip, take = get_skip_take(page, page_size)
    allowed_sort = {"createdAt", "startDate", "endDate", "totalDays", "status"}
    order_field = sort_by if sort_by in allowed_sort else "createdAt"
    order_dir = "asc" if sort_order.lower() == "asc" else "desc"
    total = await db.leaverequest.count(where=where)
    rows = await db.leaverequest.find_many(
        where=where,
        include={
            "employee": {"include": {"department": True, "designation": True}},
            "leaveType": True,
            "approvals": {"include": {"approver": {"include": {"employee": True}}}},
        },
        order={order_field: order_dir},
        skip=skip,
        take=take,
    )
    return PaginatedData(items=[map_leave_request(r) for r in rows], meta=build_meta(total, page, page_size))


async def list_calendar_events(
    db: Prisma,
    *,
    actor_user_id: str,
    actor_role: UserRole,
    start_date: date | None = None,
    end_date: date | None = None,
    scope: str = "personal",
) -> list[CalendarEventOut]:
    where: dict[str, Any] = {
        "status": {"in": [LeaveStatus.PENDING.value, LeaveStatus.APPROVED.value]}
    }
    if start_date and end_date:
        where["startDate"] = {"lte": _to_utc_dt(end_date)}
        where["endDate"] = {"gte": _to_utc_dt(start_date)}

    emp = await db.employee.find_unique(where={"userId": actor_user_id})
    if scope == "team" and actor_role == UserRole.MANAGER and emp:
        where["OR"] = [
            {"employeeId": emp.id},
            {"employee": {"is": {"managerId": emp.id}}},
        ]
    elif scope == "org" and actor_role in (UserRole.HR_ADMIN, UserRole.SUPER_ADMIN):
        pass
    elif emp:
        where["employeeId"] = emp.id

    rows = await db.leaverequest.find_many(
        where=where,
        include={"employee": {"include": {"department": True}}, "leaveType": True},
        order={"startDate": "asc"},
    )
    events = []
    for r in rows:
        dept = r.employee.department if r.employee else None
        events.append(
            CalendarEventOut(
                id=r.id,
                employeeId=r.employeeId,
                employeeName=f"{r.employee.firstName} {r.employee.lastName}" if r.employee else "",
                departmentName=dept.name if dept else None,
                leaveTypeId=r.leaveTypeId,
                leaveTypeName=r.leaveType.name if r.leaveType else "",
                leaveTypeColor=r.leaveType.color if r.leaveType else "#3B82F6",
                startDate=_to_date(r.startDate),
                endDate=_to_date(r.endDate),
                totalDays=Decimal(r.totalDays).quantize(Decimal("0.01")),
                dayPortion=DayPortion(r.dayPortion),
                status=LeaveStatus(r.status),
            )
        )
    return events
