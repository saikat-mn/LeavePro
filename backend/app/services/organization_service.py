from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Any

from app.core.exceptions import BadRequestError, ConflictError, NotFoundError
from app.database.prisma import Prisma
from app.schemas.common import PaginatedData
from app.schemas.holiday import HolidayCreate, HolidayOut, HolidayUpdate
from app.schemas.organization import (
    DepartmentCreate,
    DepartmentOut,
    DepartmentUpdate,
    DesignationCreate,
    DesignationOut,
    DesignationUpdate,
    LeavePolicyCreate,
    LeavePolicyOut,
    LeavePolicyUpdate,
    LeaveTypeCreate,
    LeaveTypeOut,
    LeaveTypeUpdate,
    OrganizationSettingsOut,
    OrganizationSettingsUpdate,
)
from app.services.audit_service import write_audit_log
from app.utils.pagination import build_meta, get_skip_take


def _to_utc_dt(d: date) -> datetime:
    return datetime(d.year, d.month, d.day, 0, 0, 0, tzinfo=timezone.utc)


def _to_date(val: Any) -> date:
    return val.date() if isinstance(val, datetime) else val


# ---------------- Departments ----------------

async def list_departments(
    db: Prisma,
    *,
    page: int = 1,
    page_size: int = 20,
    search: str | None = None,
    is_active: bool | None = None,
    sort_by: str = "name",
    sort_order: str = "asc",
) -> PaginatedData[DepartmentOut]:
    where: dict[str, Any] = {"deletedAt": None}
    if is_active is not None:
        where["isActive"] = is_active
    if search:
        where["OR"] = [
            {"name": {"contains": search, "mode": "insensitive"}},
            {"code": {"contains": search, "mode": "insensitive"}},
        ]
    skip, take = get_skip_take(page, page_size)
    allowed_sort = {"name", "code", "createdAt"}
    order_field = sort_by if sort_by in allowed_sort else "name"
    order_dir = "desc" if sort_order.lower() == "desc" else "asc"
    total = await db.department.count(where=where)
    rows = await db.department.find_many(
        where=where,
        include={"employees": {"where": {"deletedAt": None}}},
        order={order_field: order_dir},
        skip=skip,
        take=take,
    )
    items = [
        DepartmentOut(
            id=r.id,
            name=r.name,
            code=r.code,
            description=r.description,
            isActive=r.isActive,
            employeeCount=len(r.employees) if r.employees else 0,
            createdAt=r.createdAt,
            updatedAt=r.updatedAt,
        )
        for r in rows
    ]
    return PaginatedData(items=items, meta=build_meta(total, page, page_size))


async def create_department(
    db: Prisma, payload: DepartmentCreate, *, actor_user_id: str, ip_address: str | None = None
) -> DepartmentOut:
    code = payload.code.strip().upper()
    name = payload.name.strip()
    dup = await db.department.find_first(where={"OR": [{"code": code}, {"name": name}]})
    if dup:
        raise ConflictError("Department with this name or code already exists")
    async with db.tx() as tx:
        dept = await tx.department.create(
            data={"name": name, "code": code, "description": payload.description}
        )
        await write_audit_log(
            tx,
            actor_user_id=actor_user_id,
            action="CREATE_DEPARTMENT",
            entity_type="Department",
            entity_id=dept.id,
            after_state={"name": dept.name, "code": dept.code},
            ip_address=ip_address,
        )
    return DepartmentOut(
        id=dept.id,
        name=dept.name,
        code=dept.code,
        description=dept.description,
        isActive=dept.isActive,
        employeeCount=0,
        createdAt=dept.createdAt,
        updatedAt=dept.updatedAt,
    )


async def update_department(
    db: Prisma, dept_id: str, payload: DepartmentUpdate, *, actor_user_id: str, ip_address: str | None = None
) -> DepartmentOut:
    existing = await db.department.find_unique(where={"id": dept_id})
    if not existing or existing.deletedAt is not None:
        raise NotFoundError("Department not found")
    data = payload.model_dump(exclude_none=True)
    if "code" in data:
        data["code"] = data["code"].strip().upper()
    if "name" in data:
        data["name"] = data["name"].strip()
    async with db.tx() as tx:
        updated = await tx.department.update(where={"id": dept_id}, data=data)
        await write_audit_log(
            tx,
            actor_user_id=actor_user_id,
            action="UPDATE_DEPARTMENT",
            entity_type="Department",
            entity_id=dept_id,
            before_state={"name": existing.name, "code": existing.code, "isActive": existing.isActive},
            after_state=data,
            ip_address=ip_address,
        )
    emp_count = await db.employee.count(where={"departmentId": dept_id, "deletedAt": None})
    return DepartmentOut(
        id=updated.id,
        name=updated.name,
        code=updated.code,
        description=updated.description,
        isActive=updated.isActive,
        employeeCount=emp_count,
        createdAt=updated.createdAt,
        updatedAt=updated.updatedAt,
    )


async def delete_department(
    db: Prisma, dept_id: str, *, actor_user_id: str, ip_address: str | None = None
) -> None:
    existing = await db.department.find_unique(where={"id": dept_id})
    if not existing or existing.deletedAt is not None:
        raise NotFoundError("Department not found")
    active_emps = await db.employee.count(where={"departmentId": dept_id, "deletedAt": None})
    if active_emps > 0:
        raise ConflictError("Cannot delete a department with assigned employees")
    async with db.tx() as tx:
        await tx.department.update(
            where={"id": dept_id},
            data={"deletedAt": datetime.now(timezone.utc), "isActive": False},
        )
        await write_audit_log(
            tx,
            actor_user_id=actor_user_id,
            action="DELETE_DEPARTMENT",
            entity_type="Department",
            entity_id=dept_id,
            before_state={"name": existing.name, "code": existing.code},
            ip_address=ip_address,
        )


# ---------------- Designations ----------------

async def list_designations(
    db: Prisma,
    *,
    page: int = 1,
    page_size: int = 20,
    search: str | None = None,
    is_active: bool | None = None,
    sort_by: str = "level",
    sort_order: str = "asc",
) -> PaginatedData[DesignationOut]:
    where: dict[str, Any] = {"deletedAt": None}
    if is_active is not None:
        where["isActive"] = is_active
    if search:
        where["OR"] = [
            {"title": {"contains": search, "mode": "insensitive"}},
            {"code": {"contains": search, "mode": "insensitive"}},
        ]
    skip, take = get_skip_take(page, page_size)
    allowed_sort = {"title", "code", "level", "createdAt"}
    order_field = sort_by if sort_by in allowed_sort else "level"
    order_dir = "desc" if sort_order.lower() == "desc" else "asc"
    total = await db.designation.count(where=where)
    rows = await db.designation.find_many(
        where=where,
        include={"employees": {"where": {"deletedAt": None}}},
        order={order_field: order_dir},
        skip=skip,
        take=take,
    )
    items = [
        DesignationOut(
            id=r.id,
            title=r.title,
            code=r.code,
            level=r.level,
            description=r.description,
            isActive=r.isActive,
            employeeCount=len(r.employees) if r.employees else 0,
            createdAt=r.createdAt,
            updatedAt=r.updatedAt,
        )
        for r in rows
    ]
    return PaginatedData(items=items, meta=build_meta(total, page, page_size))


async def create_designation(
    db: Prisma, payload: DesignationCreate, *, actor_user_id: str, ip_address: str | None = None
) -> DesignationOut:
    code = payload.code.strip().upper()
    title = payload.title.strip()
    dup = await db.designation.find_first(where={"OR": [{"code": code}, {"title": title}]})
    if dup:
        raise ConflictError("Designation with this title or code already exists")
    async with db.tx() as tx:
        desig = await tx.designation.create(
            data={
                "title": title,
                "code": code,
                "level": payload.level,
                "description": payload.description,
            }
        )
        await write_audit_log(
            tx,
            actor_user_id=actor_user_id,
            action="CREATE_DESIGNATION",
            entity_type="Designation",
            entity_id=desig.id,
            after_state={"title": desig.title, "code": desig.code},
            ip_address=ip_address,
        )
    return DesignationOut(
        id=desig.id,
        title=desig.title,
        code=desig.code,
        level=desig.level,
        description=desig.description,
        isActive=desig.isActive,
        employeeCount=0,
        createdAt=desig.createdAt,
        updatedAt=desig.updatedAt,
    )


async def update_designation(
    db: Prisma, desig_id: str, payload: DesignationUpdate, *, actor_user_id: str, ip_address: str | None = None
) -> DesignationOut:
    existing = await db.designation.find_unique(where={"id": desig_id})
    if not existing or existing.deletedAt is not None:
        raise NotFoundError("Designation not found")
    data = payload.model_dump(exclude_none=True)
    if "code" in data:
        data["code"] = data["code"].strip().upper()
    if "title" in data:
        data["title"] = data["title"].strip()
    async with db.tx() as tx:
        updated = await tx.designation.update(where={"id": desig_id}, data=data)
        await write_audit_log(
            tx,
            actor_user_id=actor_user_id,
            action="UPDATE_DESIGNATION",
            entity_type="Designation",
            entity_id=desig_id,
            before_state={"title": existing.title, "code": existing.code},
            after_state=data,
            ip_address=ip_address,
        )
    emp_count = await db.employee.count(where={"designationId": desig_id, "deletedAt": None})
    return DesignationOut(
        id=updated.id,
        title=updated.title,
        code=updated.code,
        level=updated.level,
        description=updated.description,
        isActive=updated.isActive,
        employeeCount=emp_count,
        createdAt=updated.createdAt,
        updatedAt=updated.updatedAt,
    )


async def delete_designation(
    db: Prisma, desig_id: str, *, actor_user_id: str, ip_address: str | None = None
) -> None:
    existing = await db.designation.find_unique(where={"id": desig_id})
    if not existing or existing.deletedAt is not None:
        raise NotFoundError("Designation not found")
    active_emps = await db.employee.count(where={"designationId": desig_id, "deletedAt": None})
    if active_emps > 0:
        raise ConflictError("Cannot delete a designation with assigned employees")
    async with db.tx() as tx:
        await tx.designation.update(
            where={"id": desig_id},
            data={"deletedAt": datetime.now(timezone.utc), "isActive": False},
        )
        await write_audit_log(
            tx,
            actor_user_id=actor_user_id,
            action="DELETE_DESIGNATION",
            entity_type="Designation",
            entity_id=desig_id,
            before_state={"title": existing.title, "code": existing.code},
            ip_address=ip_address,
        )


# ---------------- Leave Types ----------------

def _map_leave_type(lt: Any) -> LeaveTypeOut:
    return LeaveTypeOut(
        id=lt.id,
        name=lt.name,
        code=lt.code,
        description=lt.description,
        color=lt.color,
        isPaid=lt.isPaid,
        requiresDocument=lt.requiresDocument,
        maxDaysPerYear=lt.maxDaysPerYear,
        allowHalfDay=lt.allowHalfDay,
        allowCarryForward=lt.allowCarryForward,
        maxCarryForwardDays=lt.maxCarryForwardDays,
        isActive=lt.isActive,
        createdAt=lt.createdAt,
        updatedAt=lt.updatedAt,
    )


async def list_leave_types(
    db: Prisma,
    *,
    page: int = 1,
    page_size: int = 20,
    search: str | None = None,
    is_active: bool | None = None,
    sort_by: str = "name",
    sort_order: str = "asc",
) -> PaginatedData[LeaveTypeOut]:
    where: dict[str, Any] = {"deletedAt": None}
    if is_active is not None:
        where["isActive"] = is_active
    if search:
        where["OR"] = [
            {"name": {"contains": search, "mode": "insensitive"}},
            {"code": {"contains": search, "mode": "insensitive"}},
        ]
    skip, take = get_skip_take(page, page_size)
    allowed_sort = {"name", "code", "maxDaysPerYear", "createdAt"}
    order_field = sort_by if sort_by in allowed_sort else "name"
    order_dir = "desc" if sort_order.lower() == "desc" else "asc"
    total = await db.leavetype.count(where=where)
    rows = await db.leavetype.find_many(
        where=where,
        order={order_field: order_dir},
        skip=skip,
        take=take,
    )
    return PaginatedData(items=[_map_leave_type(r) for r in rows], meta=build_meta(total, page, page_size))


async def create_leave_type(
    db: Prisma, payload: LeaveTypeCreate, *, actor_user_id: str, ip_address: str | None = None
) -> LeaveTypeOut:
    code = payload.code.strip().upper()
    name = payload.name.strip()
    dup = await db.leavetype.find_first(where={"OR": [{"code": code}, {"name": name}]})
    if dup:
        raise ConflictError("Leave type with this name or code already exists")
    async with db.tx() as tx:
        lt = await tx.leavetype.create(
            data={
                "name": name,
                "code": code,
                "description": payload.description,
                "color": payload.color,
                "isPaid": payload.isPaid,
                "requiresDocument": payload.requiresDocument,
                "maxDaysPerYear": payload.maxDaysPerYear,
                "allowHalfDay": payload.allowHalfDay,
                "allowCarryForward": payload.allowCarryForward,
                "maxCarryForwardDays": payload.maxCarryForwardDays,
            }
        )
        await tx.leavepolicy.create(
            data={
                "leaveTypeId": lt.id,
                "name": f"{name} Default Policy",
                "requiresManagerApproval": True,
                "requiresHrApproval": False,
                "isActive": True,
            }
        )
        await write_audit_log(
            tx,
            actor_user_id=actor_user_id,
            action="CREATE_LEAVE_TYPE",
            entity_type="LeaveType",
            entity_id=lt.id,
            after_state={"name": lt.name, "code": lt.code},
            ip_address=ip_address,
        )
    return _map_leave_type(lt)


async def update_leave_type(
    db: Prisma, lt_id: str, payload: LeaveTypeUpdate, *, actor_user_id: str, ip_address: str | None = None
) -> LeaveTypeOut:
    existing = await db.leavetype.find_unique(where={"id": lt_id})
    if not existing or existing.deletedAt is not None:
        raise NotFoundError("Leave type not found")
    data = payload.model_dump(exclude_none=True)
    if "code" in data:
        data["code"] = data["code"].strip().upper()
    if "name" in data:
        data["name"] = data["name"].strip()
    async with db.tx() as tx:
        updated = await tx.leavetype.update(where={"id": lt_id}, data=data)
        await write_audit_log(
            tx,
            actor_user_id=actor_user_id,
            action="UPDATE_LEAVE_TYPE",
            entity_type="LeaveType",
            entity_id=lt_id,
            before_state={"name": existing.name, "code": existing.code},
            after_state=data,
            ip_address=ip_address,
        )
    return _map_leave_type(updated)


async def delete_leave_type(
    db: Prisma, lt_id: str, *, actor_user_id: str, ip_address: str | None = None
) -> None:
    existing = await db.leavetype.find_unique(where={"id": lt_id})
    if not existing or existing.deletedAt is not None:
        raise NotFoundError("Leave type not found")
    pending_count = await db.leaverequest.count(where={"leaveTypeId": lt_id, "status": "PENDING"})
    if pending_count > 0:
        raise ConflictError("Cannot deactivate/delete leave type with pending leave requests")
    async with db.tx() as tx:
        await tx.leavetype.update(
            where={"id": lt_id},
            data={"deletedAt": datetime.now(timezone.utc), "isActive": False},
        )
        await write_audit_log(
            tx,
            actor_user_id=actor_user_id,
            action="DELETE_LEAVE_TYPE",
            entity_type="LeaveType",
            entity_id=lt_id,
            before_state={"name": existing.name, "code": existing.code},
            ip_address=ip_address,
        )


# ---------------- Leave Policies ----------------

def _map_policy(p: Any) -> LeavePolicyOut:
    lt = getattr(p, "leaveType", None)
    return LeavePolicyOut(
        id=p.id,
        leaveTypeId=p.leaveTypeId,
        leaveTypeName=lt.name if lt else None,
        leaveTypeCode=lt.code if lt else None,
        name=p.name,
        minNoticeDays=p.minNoticeDays,
        maxConsecutiveDays=p.maxConsecutiveDays,
        requiresManagerApproval=p.requiresManagerApproval,
        requiresHrApproval=p.requiresHrApproval,
        hrApprovalMinDays=p.hrApprovalMinDays,
        allowBackdated=p.allowBackdated,
        maxBackdatedDays=p.maxBackdatedDays,
        requireDocumentAfterDays=p.requireDocumentAfterDays,
        isActive=p.isActive,
        createdAt=p.createdAt,
        updatedAt=p.updatedAt,
    )


async def list_leave_policies(
    db: Prisma,
    *,
    page: int = 1,
    page_size: int = 20,
    search: str | None = None,
    leave_type_id: str | None = None,
    is_active: bool | None = None,
    sort_order: str = "asc",
) -> PaginatedData[LeavePolicyOut]:
    where: dict[str, Any] = {}
    if leave_type_id:
        where["leaveTypeId"] = leave_type_id
    if is_active is not None:
        where["isActive"] = is_active
    if search:
        where["OR"] = [
            {"name": {"contains": search, "mode": "insensitive"}},
            {"leaveType": {"is": {"name": {"contains": search, "mode": "insensitive"}}}},
        ]
    skip, take = get_skip_take(page, page_size)
    order_dir = "desc" if sort_order.lower() == "desc" else "asc"
    total = await db.leavepolicy.count(where=where)
    rows = await db.leavepolicy.find_many(
        where=where,
        include={"leaveType": True},
        order={"name": order_dir},
        skip=skip,
        take=take,
    )
    return PaginatedData(items=[_map_policy(r) for r in rows], meta=build_meta(total, page, page_size))


async def create_leave_policy(
    db: Prisma, payload: LeavePolicyCreate, *, actor_user_id: str, ip_address: str | None = None
) -> LeavePolicyOut:
    lt = await db.leavetype.find_unique(where={"id": payload.leaveTypeId})
    if not lt or lt.deletedAt is not None:
        raise NotFoundError("Leave type not found")
    async with db.tx() as tx:
        if payload.isActive:
            await tx.leavepolicy.update_many(
                where={"leaveTypeId": payload.leaveTypeId, "isActive": True},
                data={"isActive": False},
            )
        policy = await tx.leavepolicy.create(
            data={
                "leaveTypeId": payload.leaveTypeId,
                "name": payload.name.strip(),
                "minNoticeDays": payload.minNoticeDays,
                "maxConsecutiveDays": payload.maxConsecutiveDays,
                "requiresManagerApproval": payload.requiresManagerApproval,
                "requiresHrApproval": payload.requiresHrApproval,
                "hrApprovalMinDays": payload.hrApprovalMinDays,
                "allowBackdated": payload.allowBackdated,
                "maxBackdatedDays": payload.maxBackdatedDays,
                "requireDocumentAfterDays": payload.requireDocumentAfterDays,
                "isActive": payload.isActive,
            }
        )
        await write_audit_log(
            tx,
            actor_user_id=actor_user_id,
            action="CREATE_LEAVE_POLICY",
            entity_type="LeavePolicy",
            entity_id=policy.id,
            after_state={"name": policy.name, "leaveTypeId": policy.leaveTypeId},
            ip_address=ip_address,
        )
    full = await db.leavepolicy.find_unique(where={"id": policy.id}, include={"leaveType": True})
    return _map_policy(full)


async def update_leave_policy(
    db: Prisma, policy_id: str, payload: LeavePolicyUpdate, *, actor_user_id: str, ip_address: str | None = None
) -> LeavePolicyOut:
    existing = await db.leavepolicy.find_unique(where={"id": policy_id})
    if not existing:
        raise NotFoundError("Leave policy not found")
    data = payload.model_dump(exclude_unset=True)
    async with db.tx() as tx:
        if data.get("isActive") is True:
            await tx.leavepolicy.update_many(
                where={"leaveTypeId": existing.leaveTypeId, "isActive": True, "id": {"not": policy_id}},
                data={"isActive": False},
            )
        updated = await tx.leavepolicy.update(where={"id": policy_id}, data=data)
        await write_audit_log(
            tx,
            actor_user_id=actor_user_id,
            action="UPDATE_LEAVE_POLICY",
            entity_type="LeavePolicy",
            entity_id=policy_id,
            before_state={"name": existing.name, "requiresHrApproval": existing.requiresHrApproval},
            after_state=data,
            ip_address=ip_address,
        )
    full = await db.leavepolicy.find_unique(where={"id": updated.id}, include={"leaveType": True})
    return _map_policy(full)


# ---------------- Holidays ----------------

def _map_holiday(h: Any) -> HolidayOut:
    return HolidayOut(
        id=h.id,
        name=h.name,
        date=_to_date(h.date),
        description=h.description,
        isRecurring=h.isRecurring,
        isActive=h.isActive,
        createdAt=h.createdAt,
        updatedAt=h.updatedAt,
    )


async def list_holidays(
    db: Prisma,
    *,
    page: int = 1,
    page_size: int = 50,
    year: int | None = None,
    search: str | None = None,
    is_active: bool | None = None,
    sort_order: str = "asc",
) -> PaginatedData[HolidayOut]:
    where: dict[str, Any] = {}
    if is_active is not None:
        where["isActive"] = is_active
    if year is not None:
        where["date"] = {
            "gte": _to_utc_dt(date(year, 1, 1)),
            "lte": _to_utc_dt(date(year, 12, 31)),
        }
    if search:
        where["OR"] = [
            {"name": {"contains": search, "mode": "insensitive"}},
            {"description": {"contains": search, "mode": "insensitive"}},
        ]
    skip, take = get_skip_take(page, page_size)
    order_dir = "desc" if sort_order.lower() == "desc" else "asc"
    total = await db.holiday.count(where=where)
    rows = await db.holiday.find_many(
        where=where,
        order={"date": order_dir},
        skip=skip,
        take=take,
    )
    return PaginatedData(items=[_map_holiday(r) for r in rows], meta=build_meta(total, page, page_size))


async def create_holiday(
    db: Prisma, payload: HolidayCreate, *, actor_user_id: str, ip_address: str | None = None
) -> HolidayOut:
    dt = _to_utc_dt(payload.date)
    dup = await db.holiday.find_first(where={"date": dt, "name": payload.name.strip()})
    if dup:
        raise ConflictError("Holiday with this name and date already exists")
    async with db.tx() as tx:
        h = await tx.holiday.create(
            data={
                "name": payload.name.strip(),
                "date": dt,
                "description": payload.description,
                "isRecurring": payload.isRecurring,
                "isActive": payload.isActive,
            }
        )
        await write_audit_log(
            tx,
            actor_user_id=actor_user_id,
            action="CREATE_HOLIDAY",
            entity_type="Holiday",
            entity_id=h.id,
            after_state={"name": h.name, "date": payload.date.isoformat()},
            ip_address=ip_address,
        )
    return _map_holiday(h)


async def update_holiday(
    db: Prisma, holiday_id: str, payload: HolidayUpdate, *, actor_user_id: str, ip_address: str | None = None
) -> HolidayOut:
    existing = await db.holiday.find_unique(where={"id": holiday_id})
    if not existing:
        raise NotFoundError("Holiday not found")
    data = payload.model_dump(exclude_none=True)
    if "date" in data:
        data["date"] = _to_utc_dt(data["date"])
    if "name" in data:
        data["name"] = data["name"].strip()
    async with db.tx() as tx:
        updated = await tx.holiday.update(where={"id": holiday_id}, data=data)
        await write_audit_log(
            tx,
            actor_user_id=actor_user_id,
            action="UPDATE_HOLIDAY",
            entity_type="Holiday",
            entity_id=holiday_id,
            before_state={"name": existing.name},
            after_state=payload.model_dump(exclude_none=True),
            ip_address=ip_address,
        )
    return _map_holiday(updated)


async def delete_holiday(
    db: Prisma, holiday_id: str, *, actor_user_id: str, ip_address: str | None = None
) -> None:
    existing = await db.holiday.find_unique(where={"id": holiday_id})
    if not existing:
        raise NotFoundError("Holiday not found")
    async with db.tx() as tx:
        await tx.holiday.delete(where={"id": holiday_id})
        await write_audit_log(
            tx,
            actor_user_id=actor_user_id,
            action="DELETE_HOLIDAY",
            entity_type="Holiday",
            entity_id=holiday_id,
            before_state={"name": existing.name, "date": _to_date(existing.date).isoformat()},
            ip_address=ip_address,
        )


# ---------------- Organization Settings ----------------

async def get_or_create_org_settings(db: Prisma) -> OrganizationSettingsOut:
    row = await db.organizationsettings.find_first()
    if not row:
        row = await db.organizationsettings.create(
            data={
                "organizationName": "LeavePro Enterprise",
                "weekendDays": [5, 6],
                "leaveYearStartMonth": 1,
                "leaveYearStartDay": 1,
                "currentLeaveYear": 2026,
                "maxLoginAttempts": 5,
                "lockoutMinutes": 15,
                "sessionTimeoutMinutes": 15,
                "enforceCsrf": True,
                "allowSelfRegistration": False,
            }
        )
    return OrganizationSettingsOut(
        id=row.id,
        organizationName=row.organizationName,
        weekendDays=list(row.weekendDays),
        leaveYearStartMonth=row.leaveYearStartMonth,
        leaveYearStartDay=row.leaveYearStartDay,
        currentLeaveYear=row.currentLeaveYear,
        maxLoginAttempts=row.maxLoginAttempts,
        lockoutMinutes=row.lockoutMinutes,
        sessionTimeoutMinutes=row.sessionTimeoutMinutes,
        enforceCsrf=row.enforceCsrf,
        allowSelfRegistration=row.allowSelfRegistration,
        createdAt=row.createdAt,
        updatedAt=row.updatedAt,
    )


async def update_org_settings(
    db: Prisma,
    payload: OrganizationSettingsUpdate,
    *,
    actor_user_id: str,
    ip_address: str | None = None,
) -> OrganizationSettingsOut:
    current = await get_or_create_org_settings(db)
    data = payload.model_dump(exclude_none=True)
    if "weekendDays" in data:
        valid_days = sorted({d for d in data["weekendDays"] if 0 <= d <= 6})
        if len(valid_days) >= 7:
            raise BadRequestError("Cannot mark all 7 days of the week as weekends")
        data["weekendDays"] = valid_days
    async with db.tx() as tx:
        updated = await tx.organizationsettings.update(where={"id": current.id}, data=data)
        await write_audit_log(
            tx,
            actor_user_id=actor_user_id,
            action="UPDATE_ORG_SETTINGS",
            entity_type="OrganizationSettings",
            entity_id=current.id,
            before_state=current.model_dump(),
            after_state=data,
            ip_address=ip_address,
        )
    return OrganizationSettingsOut(
        id=updated.id,
        organizationName=updated.organizationName,
        weekendDays=list(updated.weekendDays),
        leaveYearStartMonth=updated.leaveYearStartMonth,
        leaveYearStartDay=updated.leaveYearStartDay,
        currentLeaveYear=updated.currentLeaveYear,
        maxLoginAttempts=updated.maxLoginAttempts,
        lockoutMinutes=updated.lockoutMinutes,
        sessionTimeoutMinutes=updated.sessionTimeoutMinutes,
        enforceCsrf=updated.enforceCsrf,
        allowSelfRegistration=updated.allowSelfRegistration,
        createdAt=updated.createdAt,
        updatedAt=updated.updatedAt,
    )
