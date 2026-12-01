from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Any

from app.core.exceptions import BadRequestError, ConflictError, ForbiddenError, NotFoundError
from app.core.security import hash_password
from app.database.prisma import Prisma
from app.models.enums import BalanceTransactionType, EmploymentStatus, UserRole
from app.schemas.auth import DepartmentSummary, DesignationSummary, ManagerSummary
from app.schemas.common import PaginatedData
from app.schemas.employee import (
    EmployeeCreate,
    EmployeeOut,
    EmployeeProfileUpdate,
    EmployeeStatusUpdate,
    EmployeeUpdate,
)
from app.services.audit_service import write_audit_log
from app.utils.pagination import build_meta, get_skip_take


def _to_date(val: Any) -> date:
    return val.date() if isinstance(val, datetime) else val


def _to_utc_dt(d: date) -> datetime:
    return datetime(d.year, d.month, d.day, 0, 0, 0, tzinfo=timezone.utc)


def _map_employee(emp: Any) -> EmployeeOut:
    user = emp.user
    dept = getattr(emp, "department", None)
    desig = getattr(emp, "designation", None)
    mgr = getattr(emp, "manager", None)
    return EmployeeOut(
        id=emp.id,
        userId=emp.userId,
        email=user.email if user else "",
        role=UserRole(user.role) if user else UserRole.EMPLOYEE,
        isActive=user.isActive if user else False,
        employeeCode=emp.employeeCode,
        firstName=emp.firstName,
        lastName=emp.lastName,
        phone=emp.phone,
        emergencyContact=emp.emergencyContact,
        address=emp.address,
        dateOfJoining=_to_date(emp.dateOfJoining),
        employmentStatus=EmploymentStatus(emp.employmentStatus),
        departmentId=emp.departmentId,
        designationId=emp.designationId,
        managerId=emp.managerId,
        department=DepartmentSummary(id=dept.id, name=dept.name, code=dept.code) if dept else None,
        designation=DesignationSummary(id=desig.id, title=desig.title, code=desig.code) if desig else None,
        manager=ManagerSummary(
            id=mgr.id, employeeCode=mgr.employeeCode, firstName=mgr.firstName, lastName=mgr.lastName
        )
        if mgr
        else None,
        createdAt=emp.createdAt,
        updatedAt=emp.updatedAt,
    )


async def list_employees(
    db: Prisma,
    *,
    page: int = 1,
    page_size: int = 20,
    search: str | None = None,
    department_id: str | None = None,
    designation_id: str | None = None,
    manager_id: str | None = None,
    employment_status: EmploymentStatus | None = None,
    is_active: bool | None = None,
    sort_by: str = "firstName",
    sort_order: str = "asc",
) -> PaginatedData[EmployeeOut]:
    where: dict[str, Any] = {"deletedAt": None}
    if department_id:
        where["departmentId"] = department_id
    if designation_id:
        where["designationId"] = designation_id
    if manager_id:
        where["managerId"] = manager_id
    if employment_status is not None:
        where["employmentStatus"] = employment_status.value
    if is_active is not None:
        where["user"] = {"is": {"isActive": is_active}}
    if search:
        where["OR"] = [
            {"firstName": {"contains": search, "mode": "insensitive"}},
            {"lastName": {"contains": search, "mode": "insensitive"}},
            {"employeeCode": {"contains": search, "mode": "insensitive"}},
            {"user": {"is": {"email": {"contains": search, "mode": "insensitive"}}}},
        ]

    skip, take = get_skip_take(page, page_size)
    allowed_sort = {"firstName", "lastName", "employeeCode", "dateOfJoining", "createdAt"}
    order_field = sort_by if sort_by in allowed_sort else "firstName"
    order_dir = "desc" if sort_order.lower() == "desc" else "asc"
    total = await db.employee.count(where=where)
    rows = await db.employee.find_many(
        where=where,
        include={"user": True, "department": True, "designation": True, "manager": True},
        order={order_field: order_dir},
        skip=skip,
        take=take,
    )
    return PaginatedData(items=[_map_employee(r) for r in rows], meta=build_meta(total, page, page_size))


async def get_employee_by_id(db: Prisma, employee_id: str) -> EmployeeOut:
    emp = await db.employee.find_unique(
        where={"id": employee_id},
        include={"user": True, "department": True, "designation": True, "manager": True},
    )
    if not emp or emp.deletedAt is not None:
        raise NotFoundError("Employee not found")
    return _map_employee(emp)


async def get_my_employee(db: Prisma, user_id: str) -> EmployeeOut:
    emp = await db.employee.find_unique(
        where={"userId": user_id},
        include={"user": True, "department": True, "designation": True, "manager": True},
    )
    if not emp or emp.deletedAt is not None:
        raise NotFoundError("Employee profile not found for current user")
    return _map_employee(emp)


async def update_my_employee(
    db: Prisma,
    user_id: str,
    payload: EmployeeProfileUpdate,
    *,
    ip_address: str | None = None,
) -> EmployeeOut:
    emp = await db.employee.find_unique(where={"userId": user_id})
    if not emp or emp.deletedAt is not None:
        raise NotFoundError("Employee profile not found")
    data = payload.model_dump(exclude_unset=True)
    async with db.tx() as tx:
        await tx.employee.update(where={"id": emp.id}, data=data)
        await write_audit_log(
            tx,
            actor_user_id=user_id,
            action="UPDATE_OWN_PROFILE",
            entity_type="Employee",
            entity_id=emp.id,
            after_state=data,
            ip_address=ip_address,
        )
    return await get_employee_by_id(db, emp.id)


async def create_employee(
    db: Prisma,
    payload: EmployeeCreate,
    *,
    actor_user_id: str,
    actor_role: UserRole,
    ip_address: str | None = None,
) -> EmployeeOut:
    if payload.role == UserRole.SUPER_ADMIN and actor_role != UserRole.SUPER_ADMIN:
        raise ForbiddenError("Only Super Admin can assign the SUPER_ADMIN role")

    email = payload.email.strip().lower()
    emp_code = payload.employeeCode.strip().upper()

    if await db.user.find_unique(where={"email": email}):
        raise ConflictError("An account with this email already exists")
    if await db.employee.find_unique(where={"employeeCode": emp_code}):
        raise ConflictError("An employee with this employee code already exists")

    dept = await db.department.find_unique(where={"id": payload.departmentId})
    if not dept or dept.deletedAt is not None:
        raise NotFoundError("Department not found")
    desig = await db.designation.find_unique(where={"id": payload.designationId})
    if not desig or desig.deletedAt is not None:
        raise NotFoundError("Designation not found")

    if payload.managerId:
        mgr = await db.employee.find_unique(where={"id": payload.managerId})
        if not mgr or mgr.deletedAt is not None:
            raise NotFoundError("Assigned manager not found")

    org = await db.organizationsettings.find_first()
    leave_year = org.currentLeaveYear if org else datetime.now(timezone.utc).year
    leave_types = await db.leavetype.find_many(where={"isActive": True, "deletedAt": None})
    pw_hash = hash_password(payload.password)

    async with db.tx() as tx:
        user = await tx.user.create(
            data={
                "email": email,
                "passwordHash": pw_hash,
                "role": payload.role.value,
                "isActive": True,
            }
        )
        emp = await tx.employee.create(
            data={
                "userId": user.id,
                "employeeCode": emp_code,
                "firstName": payload.firstName.strip(),
                "lastName": payload.lastName.strip(),
                "phone": payload.phone,
                "emergencyContact": payload.emergencyContact,
                "address": payload.address,
                "dateOfJoining": _to_utc_dt(payload.dateOfJoining),
                "employmentStatus": EmploymentStatus.ACTIVE.value,
                "departmentId": payload.departmentId,
                "designationId": payload.designationId,
                "managerId": payload.managerId,
            }
        )
        for lt in leave_types:
            bal = await tx.leavebalance.create(
                data={
                    "employeeId": emp.id,
                    "leaveTypeId": lt.id,
                    "leaveYear": leave_year,
                    "allocatedDays": lt.maxDaysPerYear,
                    "carryForwardDays": Decimal("0.00"),
                    "adjustmentDays": Decimal("0.00"),
                    "usedDays": Decimal("0.00"),
                    "pendingReservedDays": Decimal("0.00"),
                }
            )
            await tx.leavebalancetransaction.create(
                data={
                    "leaveBalanceId": bal.id,
                    "employeeId": emp.id,
                    "transactionType": BalanceTransactionType.ALLOCATION.value,
                    "days": lt.maxDaysPerYear,
                    "balanceBefore": Decimal("0.00"),
                    "balanceAfter": lt.maxDaysPerYear,
                    "reason": f"Initial {leave_year} onboarding leave allocation",
                    "performedById": actor_user_id,
                }
            )
        await write_audit_log(
            tx,
            actor_user_id=actor_user_id,
            action="CREATE_EMPLOYEE",
            entity_type="Employee",
            entity_id=emp.id,
            after_state={"email": email, "employeeCode": emp_code, "role": payload.role.value},
            ip_address=ip_address,
        )

    return await get_employee_by_id(db, emp.id)


async def update_employee(
    db: Prisma,
    employee_id: str,
    payload: EmployeeUpdate,
    *,
    actor_user_id: str,
    actor_role: UserRole,
    ip_address: str | None = None,
) -> EmployeeOut:
    existing = await db.employee.find_unique(where={"id": employee_id}, include={"user": True})
    if not existing or existing.deletedAt is not None:
        raise NotFoundError("Employee not found")

    if payload.managerId == employee_id:
        raise BadRequestError("An employee cannot be their own manager")

    if payload.role is not None:
        if payload.role == UserRole.SUPER_ADMIN and actor_role != UserRole.SUPER_ADMIN:
            raise ForbiddenError("Only Super Admin can assign the SUPER_ADMIN role")
        if existing.user and existing.user.role == UserRole.SUPER_ADMIN.value and actor_role != UserRole.SUPER_ADMIN:
            raise ForbiddenError("Only Super Admin can modify a Super Admin user")

    if payload.departmentId:
        dept = await db.department.find_unique(where={"id": payload.departmentId})
        if not dept or dept.deletedAt is not None:
            raise NotFoundError("Department not found")
    if payload.designationId:
        desig = await db.designation.find_unique(where={"id": payload.designationId})
        if not desig or desig.deletedAt is not None:
            raise NotFoundError("Designation not found")
    if payload.managerId:
        mgr = await db.employee.find_unique(where={"id": payload.managerId})
        if not mgr or mgr.deletedAt is not None:
            raise NotFoundError("Manager not found")

    emp_data = payload.model_dump(exclude_unset=True, exclude={"role"})
    if "dateOfJoining" in emp_data and emp_data["dateOfJoining"] is not None:
        emp_data["dateOfJoining"] = _to_utc_dt(emp_data["dateOfJoining"])
    if "employmentStatus" in emp_data and emp_data["employmentStatus"] is not None:
        emp_data["employmentStatus"] = emp_data["employmentStatus"].value

    async with db.tx() as tx:
        if emp_data:
            await tx.employee.update(where={"id": employee_id}, data=emp_data)
        if payload.role is not None:
            await tx.user.update(where={"id": existing.userId}, data={"role": payload.role.value})
        await write_audit_log(
            tx,
            actor_user_id=actor_user_id,
            action="UPDATE_EMPLOYEE",
            entity_type="Employee",
            entity_id=employee_id,
            before_state={
                "firstName": existing.firstName,
                "lastName": existing.lastName,
                "departmentId": existing.departmentId,
                "managerId": existing.managerId,
            },
            after_state=payload.model_dump(exclude_unset=True),
            ip_address=ip_address,
        )

    return await get_employee_by_id(db, employee_id)


async def update_employee_status(
    db: Prisma,
    employee_id: str,
    payload: EmployeeStatusUpdate,
    *,
    actor_user_id: str,
    actor_role: UserRole,
    ip_address: str | None = None,
) -> EmployeeOut:
    existing = await db.employee.find_unique(where={"id": employee_id}, include={"user": True})
    if not existing or existing.deletedAt is not None:
        raise NotFoundError("Employee not found")
    if existing.userId == actor_user_id and payload.isActive is False:
        raise BadRequestError("You cannot deactivate your own account")
    if existing.user and existing.user.role == UserRole.SUPER_ADMIN.value and actor_role != UserRole.SUPER_ADMIN:
        raise ForbiddenError("Only Super Admin can change status of a Super Admin")

    now = datetime.now(timezone.utc)
    async with db.tx() as tx:
        if payload.isActive is not None:
            await tx.user.update(where={"id": existing.userId}, data={"isActive": payload.isActive})
            if not payload.isActive:
                await tx.refreshtoken.update_many(
                    where={"userId": existing.userId, "revokedAt": None},
                    data={"revokedAt": now},
                )
                if payload.employmentStatus is None:
                    await tx.employee.update(
                        where={"id": employee_id},
                        data={"employmentStatus": EmploymentStatus.INACTIVE.value},
                    )
            elif payload.employmentStatus is None and existing.employmentStatus == EmploymentStatus.INACTIVE.value:
                await tx.employee.update(
                    where={"id": employee_id},
                    data={"employmentStatus": EmploymentStatus.ACTIVE.value},
                )
        if payload.employmentStatus is not None:
            await tx.employee.update(
                where={"id": employee_id},
                data={"employmentStatus": payload.employmentStatus.value},
            )
        await write_audit_log(
            tx,
            actor_user_id=actor_user_id,
            action="UPDATE_EMPLOYEE_STATUS",
            entity_type="Employee",
            entity_id=employee_id,
            before_state={
                "isActive": existing.user.isActive if existing.user else None,
                "employmentStatus": existing.employmentStatus,
            },
            after_state=payload.model_dump(exclude_none=True),
            ip_address=ip_address,
        )

    return await get_employee_by_id(db, employee_id)
