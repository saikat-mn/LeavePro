from decimal import Decimal
from typing import Any

from app.core.exceptions import BadRequestError, NotFoundError
from app.database.prisma import Prisma
from app.models.enums import BalanceTransactionType
from app.schemas.balance import (
    BalanceAdjustRequest,
    BalanceAllocateRequest,
    BalanceEmployeeSummary,
    BalanceTransactionOut,
    LeaveBalanceOut,
    LeaveTypeSummary,
)
from app.schemas.common import PaginatedData
from app.services.audit_service import write_audit_log
from app.utils.pagination import build_meta, get_skip_take


def compute_available_days(bal: Any) -> Decimal:
    return (
        Decimal(bal.allocatedDays)
        + Decimal(bal.carryForwardDays)
        + Decimal(bal.adjustmentDays)
        - Decimal(bal.usedDays)
        - Decimal(bal.pendingReservedDays)
    ).quantize(Decimal("0.01"))


def _map_balance(bal: Any) -> LeaveBalanceOut:
    lt = getattr(bal, "leaveType", None)
    emp = getattr(bal, "employee", None)
    dept = getattr(emp, "department", None) if emp else None
    return LeaveBalanceOut(
        id=bal.id,
        employeeId=bal.employeeId,
        leaveTypeId=bal.leaveTypeId,
        leaveYear=bal.leaveYear,
        allocatedDays=Decimal(bal.allocatedDays).quantize(Decimal("0.01")),
        carryForwardDays=Decimal(bal.carryForwardDays).quantize(Decimal("0.01")),
        adjustmentDays=Decimal(bal.adjustmentDays).quantize(Decimal("0.01")),
        usedDays=Decimal(bal.usedDays).quantize(Decimal("0.01")),
        pendingReservedDays=Decimal(bal.pendingReservedDays).quantize(Decimal("0.01")),
        availableDays=compute_available_days(bal),
        leaveType=LeaveTypeSummary(
            id=lt.id, name=lt.name, code=lt.code, color=lt.color, isPaid=lt.isPaid
        )
        if lt
        else None,
        employee=BalanceEmployeeSummary(
            id=emp.id,
            employeeCode=emp.employeeCode,
            firstName=emp.firstName,
            lastName=emp.lastName,
            departmentName=dept.name if dept else None,
        )
        if emp
        else None,
        updatedAt=bal.updatedAt,
    )


async def lock_and_get_balance_in_tx(
    tx: Any,
    employee_id: str,
    leave_type_id: str,
    leave_year: int,
) -> Any:
    """Lock the LeaveBalance row with SELECT ... FOR UPDATE inside an active transaction."""
    await tx.query_raw(
        'SELECT id::text FROM "LeaveBalance" WHERE "employeeId" = $1::uuid AND "leaveTypeId" = $2::uuid AND "leaveYear" = $3 FOR UPDATE',
        employee_id,
        leave_type_id,
        leave_year,
    )
    bal = await tx.leavebalance.find_unique(
        where={
            "employeeId_leaveTypeId_leaveYear": {
                "employeeId": employee_id,
                "leaveTypeId": leave_type_id,
                "leaveYear": leave_year,
            }
        }
    )
    return bal


async def reserve_balance_in_tx(
    tx: Any,
    *,
    employee_id: str,
    leave_type_id: str,
    leave_year: int,
    days: Decimal,
    leave_request_id: str,
    performed_by_user_id: str,
    reason: str,
) -> Any:
    bal = await lock_and_get_balance_in_tx(tx, employee_id, leave_type_id, leave_year)
    if not bal:
        raise BadRequestError(f"No leave balance allocated for year {leave_year}")
    avail_before = compute_available_days(bal)
    if avail_before < days:
        raise BadRequestError(
            f"Insufficient leave balance. Available: {avail_before} days, requested: {days} days"
        )
    new_reserved = (Decimal(bal.pendingReservedDays) + days).quantize(Decimal("0.01"))
    updated = await tx.leavebalance.update(
        where={"id": bal.id},
        data={"pendingReservedDays": new_reserved},
    )
    avail_after = compute_available_days(updated)
    await tx.leavebalancetransaction.create(
        data={
            "leaveBalanceId": bal.id,
            "employeeId": employee_id,
            "leaveRequestId": leave_request_id,
            "transactionType": BalanceTransactionType.RESERVE.value,
            "days": days,
            "balanceBefore": avail_before,
            "balanceAfter": avail_after,
            "reason": reason,
            "performedById": performed_by_user_id,
        }
    )
    return updated


async def release_reserved_in_tx(
    tx: Any,
    *,
    employee_id: str,
    leave_type_id: str,
    leave_year: int,
    days: Decimal,
    leave_request_id: str,
    performed_by_user_id: str,
    reason: str,
) -> Any:
    bal = await lock_and_get_balance_in_tx(tx, employee_id, leave_type_id, leave_year)
    if not bal:
        raise BadRequestError(f"No leave balance record found for year {leave_year}")
    avail_before = compute_available_days(bal)
    new_reserved = max(Decimal("0.00"), (Decimal(bal.pendingReservedDays) - days).quantize(Decimal("0.01")))
    updated = await tx.leavebalance.update(
        where={"id": bal.id},
        data={"pendingReservedDays": new_reserved},
    )
    avail_after = compute_available_days(updated)
    await tx.leavebalancetransaction.create(
        data={
            "leaveBalanceId": bal.id,
            "employeeId": employee_id,
            "leaveRequestId": leave_request_id,
            "transactionType": BalanceTransactionType.RELEASE_RESERVE.value,
            "days": days,
            "balanceBefore": avail_before,
            "balanceAfter": avail_after,
            "reason": reason,
            "performedById": performed_by_user_id,
        }
    )
    return updated


async def commit_reserved_to_used_in_tx(
    tx: Any,
    *,
    employee_id: str,
    leave_type_id: str,
    leave_year: int,
    days: Decimal,
    leave_request_id: str,
    performed_by_user_id: str,
    reason: str,
) -> Any:
    bal = await lock_and_get_balance_in_tx(tx, employee_id, leave_type_id, leave_year)
    if not bal:
        raise BadRequestError(f"No leave balance record found for year {leave_year}")
    avail_before = compute_available_days(bal)
    new_reserved = max(Decimal("0.00"), (Decimal(bal.pendingReservedDays) - days).quantize(Decimal("0.01")))
    new_used = (Decimal(bal.usedDays) + days).quantize(Decimal("0.01"))
    updated = await tx.leavebalance.update(
        where={"id": bal.id},
        data={"pendingReservedDays": new_reserved, "usedDays": new_used},
    )
    avail_after = compute_available_days(updated)
    await tx.leavebalancetransaction.create(
        data={
            "leaveBalanceId": bal.id,
            "employeeId": employee_id,
            "leaveRequestId": leave_request_id,
            "transactionType": BalanceTransactionType.DEDUCT.value,
            "days": days,
            "balanceBefore": avail_before,
            "balanceAfter": avail_after,
            "reason": reason,
            "performedById": performed_by_user_id,
        }
    )
    return updated


async def reverse_used_in_tx(
    tx: Any,
    *,
    employee_id: str,
    leave_type_id: str,
    leave_year: int,
    days: Decimal,
    leave_request_id: str,
    performed_by_user_id: str,
    reason: str,
) -> Any:
    bal = await lock_and_get_balance_in_tx(tx, employee_id, leave_type_id, leave_year)
    if not bal:
        raise BadRequestError(f"No leave balance record found for year {leave_year}")
    avail_before = compute_available_days(bal)
    new_used = max(Decimal("0.00"), (Decimal(bal.usedDays) - days).quantize(Decimal("0.01")))
    updated = await tx.leavebalance.update(
        where={"id": bal.id},
        data={"usedDays": new_used},
    )
    avail_after = compute_available_days(updated)
    await tx.leavebalancetransaction.create(
        data={
            "leaveBalanceId": bal.id,
            "employeeId": employee_id,
            "leaveRequestId": leave_request_id,
            "transactionType": BalanceTransactionType.REVERSAL.value,
            "days": days,
            "balanceBefore": avail_before,
            "balanceAfter": avail_after,
            "reason": reason,
            "performedById": performed_by_user_id,
        }
    )
    return updated


async def get_balances_for_employee(
    db: Prisma,
    employee_id: str,
    *,
    leave_year: int | None = None,
) -> list[LeaveBalanceOut]:
    if leave_year is None:
        org = await db.organizationsettings.find_first()
        leave_year = org.currentLeaveYear if org else 2026
    rows = await db.leavebalance.find_many(
        where={"employeeId": employee_id, "leaveYear": leave_year},
        include={"leaveType": True, "employee": {"include": {"department": True}}},
        order={"leaveType": {"name": "asc"}},
    )
    return [_map_balance(r) for r in rows]


async def list_all_balances(
    db: Prisma,
    *,
    page: int = 1,
    page_size: int = 20,
    leave_year: int | None = None,
    employee_id: str | None = None,
    leave_type_id: str | None = None,
    search: str | None = None,
    sort_order: str = "asc",
) -> PaginatedData[LeaveBalanceOut]:
    if leave_year is None:
        org = await db.organizationsettings.find_first()
        leave_year = org.currentLeaveYear if org else 2026
    where: dict[str, Any] = {"leaveYear": leave_year}
    if employee_id:
        where["employeeId"] = employee_id
    if leave_type_id:
        where["leaveTypeId"] = leave_type_id
    if search:
        where["OR"] = [
            {"employee": {"is": {"firstName": {"contains": search, "mode": "insensitive"}}}},
            {"employee": {"is": {"lastName": {"contains": search, "mode": "insensitive"}}}},
            {"employee": {"is": {"employeeCode": {"contains": search, "mode": "insensitive"}}}},
            {"leaveType": {"is": {"name": {"contains": search, "mode": "insensitive"}}}},
        ]
    skip, take = get_skip_take(page, page_size)
    order_dir = "desc" if sort_order.lower() == "desc" else "asc"
    total = await db.leavebalance.count(where=where)
    rows = await db.leavebalance.find_many(
        where=where,
        include={"leaveType": True, "employee": {"include": {"department": True}}},
        order={"updatedAt": order_dir},
        skip=skip,
        take=take,
    )
    return PaginatedData(items=[_map_balance(r) for r in rows], meta=build_meta(total, page, page_size))


async def allocate_balance(
    db: Prisma,
    payload: BalanceAllocateRequest,
    *,
    actor_user_id: str,
    ip_address: str | None = None,
) -> LeaveBalanceOut:
    emp = await db.employee.find_unique(where={"id": payload.employeeId})
    if not emp or emp.deletedAt is not None:
        raise NotFoundError("Employee not found")
    lt = await db.leavetype.find_unique(where={"id": payload.leaveTypeId})
    if not lt or lt.deletedAt is not None:
        raise NotFoundError("Leave type not found")

    async with db.tx() as tx:
        bal = await lock_and_get_balance_in_tx(tx, payload.employeeId, payload.leaveTypeId, payload.leaveYear)
        if bal:
            avail_before = compute_available_days(bal)
            projected = (
                payload.allocatedDays
                + payload.carryForwardDays
                + Decimal(bal.adjustmentDays)
                - Decimal(bal.usedDays)
                - Decimal(bal.pendingReservedDays)
            )
            if projected < Decimal("0.00"):
                raise BadRequestError("Allocation cannot be less than already used + pending reserved days")
            updated = await tx.leavebalance.update(
                where={"id": bal.id},
                data={
                    "allocatedDays": payload.allocatedDays,
                    "carryForwardDays": payload.carryForwardDays,
                },
            )
        else:
            avail_before = Decimal("0.00")
            updated = await tx.leavebalance.create(
                data={
                    "employeeId": payload.employeeId,
                    "leaveTypeId": payload.leaveTypeId,
                    "leaveYear": payload.leaveYear,
                    "allocatedDays": payload.allocatedDays,
                    "carryForwardDays": payload.carryForwardDays,
                    "adjustmentDays": Decimal("0.00"),
                    "usedDays": Decimal("0.00"),
                    "pendingReservedDays": Decimal("0.00"),
                }
            )
        avail_after = compute_available_days(updated)
        await tx.leavebalancetransaction.create(
            data={
                "leaveBalanceId": updated.id,
                "employeeId": payload.employeeId,
                "transactionType": BalanceTransactionType.ALLOCATION.value,
                "days": (avail_after - avail_before).quantize(Decimal("0.01")),
                "balanceBefore": avail_before,
                "balanceAfter": avail_after,
                "reason": payload.reason,
                "performedById": actor_user_id,
            }
        )
        await write_audit_log(
            tx,
            actor_user_id=actor_user_id,
            action="ALLOCATE_BALANCE",
            entity_type="LeaveBalance",
            entity_id=updated.id,
            before_state={"availableDays": str(avail_before)},
            after_state={"availableDays": str(avail_after), "reason": payload.reason},
            ip_address=ip_address,
        )

    full = await db.leavebalance.find_unique(
        where={"id": updated.id},
        include={"leaveType": True, "employee": {"include": {"department": True}}},
    )
    return _map_balance(full)


async def adjust_balance(
    db: Prisma,
    payload: BalanceAdjustRequest,
    *,
    actor_user_id: str,
    ip_address: str | None = None,
) -> LeaveBalanceOut:
    async with db.tx() as tx:
        bal = await lock_and_get_balance_in_tx(tx, payload.employeeId, payload.leaveTypeId, payload.leaveYear)
        if not bal:
            raise NotFoundError("Leave balance not found for this employee, type, and year")
        avail_before = compute_available_days(bal)
        new_adj = (Decimal(bal.adjustmentDays) + payload.adjustmentDelta).quantize(Decimal("0.01"))
        if avail_before + payload.adjustmentDelta < Decimal("0.00"):
            raise BadRequestError("Adjustment would result in negative available leave balance")
        updated = await tx.leavebalance.update(
            where={"id": bal.id},
            data={"adjustmentDays": new_adj},
        )
        avail_after = compute_available_days(updated)
        await tx.leavebalancetransaction.create(
            data={
                "leaveBalanceId": bal.id,
                "employeeId": payload.employeeId,
                "transactionType": BalanceTransactionType.ADJUSTMENT.value,
                "days": payload.adjustmentDelta,
                "balanceBefore": avail_before,
                "balanceAfter": avail_after,
                "reason": payload.reason,
                "performedById": actor_user_id,
            }
        )
        await write_audit_log(
            tx,
            actor_user_id=actor_user_id,
            action="ADJUST_BALANCE",
            entity_type="LeaveBalance",
            entity_id=bal.id,
            before_state={"availableDays": str(avail_before)},
            after_state={"availableDays": str(avail_after), "delta": str(payload.adjustmentDelta), "reason": payload.reason},
            ip_address=ip_address,
        )

    full = await db.leavebalance.find_unique(
        where={"id": updated.id},
        include={"leaveType": True, "employee": {"include": {"department": True}}},
    )
    return _map_balance(full)


async def list_balance_transactions(
    db: Prisma,
    *,
    employee_id: str | None = None,
    leave_type_id: str | None = None,
    page: int = 1,
    page_size: int = 20,
    sort_order: str = "desc",
) -> PaginatedData[BalanceTransactionOut]:
    where: dict[str, Any] = {}
    if employee_id:
        where["employeeId"] = employee_id
    if leave_type_id:
        where["leaveBalance"] = {"is": {"leaveTypeId": leave_type_id}}
    skip, take = get_skip_take(page, page_size)
    order_dir = "asc" if sort_order.lower() == "asc" else "desc"
    total = await db.leavebalancetransaction.count(where=where)
    rows = await db.leavebalancetransaction.find_many(
        where=where,
        include={"performedBy": True, "leaveBalance": {"include": {"leaveType": True}}},
        order={"createdAt": order_dir},
        skip=skip,
        take=take,
    )
    items = [
        BalanceTransactionOut(
            id=r.id,
            leaveBalanceId=r.leaveBalanceId,
            employeeId=r.employeeId,
            leaveRequestId=r.leaveRequestId,
            transactionType=BalanceTransactionType(r.transactionType),
            days=Decimal(r.days).quantize(Decimal("0.01")),
            balanceBefore=Decimal(r.balanceBefore).quantize(Decimal("0.01")),
            balanceAfter=Decimal(r.balanceAfter).quantize(Decimal("0.01")),
            reason=r.reason,
            performedById=r.performedById,
            performedByEmail=r.performedBy.email if r.performedBy else None,
            leaveTypeName=r.leaveBalance.leaveType.name if r.leaveBalance and r.leaveBalance.leaveType else None,
            createdAt=r.createdAt,
        )
        for r in rows
    ]
    return PaginatedData(items=items, meta=build_meta(total, page, page_size))
