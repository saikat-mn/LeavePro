import asyncio
from datetime import datetime, timezone
from decimal import Decimal
import os
import sys
from pathlib import Path

# Allow running directly as `python -m app.database.seed` or `python app/database/seed.py`
if __name__ == "__main__":
    backend_dir = str(Path(__file__).resolve().parent.parent.parent)
    if backend_dir not in sys.path:
        sys.path.insert(0, backend_dir)

from app.core.config import get_settings
from app.core.security import hash_password
from app.database.prisma import db, Json
from app.models.enums import (
    ApprovalDecision,
    BalanceTransactionType,
    DayPortion,
    EmploymentStatus,
    LeaveStatus,
    NotificationType,
    UserRole,
)


def _utc_date(year: int, month: int, day: int) -> datetime:
    return datetime(year, month, day, 0, 0, 0, tzinfo=timezone.utc)


async def seed_database(*, manage_connection: bool = True) -> dict[str, int]:
    settings = get_settings()
    seed_password = os.environ.get("SEED_PASSWORD") or settings.SEED_PASSWORD
    if not seed_password:
        raise ValueError(
            "SEED_PASSWORD environment variable is required to run the seed script."
        )

    did_connect = False
    if not db.is_connected():
        await db.connect()
        did_connect = True
    try:
        # 1. Organization Settings (singleton)
        org_settings = await db.organizationsettings.find_first()
        if not org_settings:
            org_settings = await db.organizationsettings.create(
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

        # 2. Departments
        dept_specs = [
            {"code": "ENG", "name": "Engineering", "description": "Software engineering and platform infrastructure"},
            {"code": "HR", "name": "Human Resources", "description": "People operations, talent, and compliance"},
            {"code": "PROD", "name": "Product & Design", "description": "Product management and UX design"},
            {"code": "FIN", "name": "Finance & Operations", "description": "Accounting, payroll, and business operations"},
        ]
        departments = {}
        for spec in dept_specs:
            dept = await db.department.upsert(
                where={"code": spec["code"]},
                data={
                    "create": spec,
                    "update": {"name": spec["name"], "description": spec["description"], "isActive": True, "deletedAt": None},
                },
            )
            departments[spec["code"]] = dept

        # 3. Designations
        desig_specs = [
            {"code": "SYS_ADMIN", "title": "System Administrator", "level": 5, "description": "Platform governance and security"},
            {"code": "HR_MGR", "title": "HR Manager", "level": 4, "description": "Leads human resources and leave policies"},
            {"code": "HR_SPEC", "title": "HR Specialist", "level": 2, "description": "People operations and onboarding"},
            {"code": "ENG_MGR", "title": "Engineering Manager", "level": 4, "description": "Leads engineering squads"},
            {"code": "SR_SWE", "title": "Senior Software Engineer", "level": 3, "description": "Senior backend and frontend development"},
            {"code": "SWE", "title": "Software Engineer", "level": 2, "description": "Full-stack application development"},
            {"code": "PD", "title": "Product Designer", "level": 2, "description": "User experience and interface design"},
            {"code": "OPS_LEAD", "title": "Operations Lead", "level": 3, "description": "Finance and operations coordination"},
        ]
        designations = {}
        for spec in desig_specs:
            desig = await db.designation.upsert(
                where={"code": spec["code"]},
                data={
                    "create": spec,
                    "update": {"title": spec["title"], "level": spec["level"], "description": spec["description"], "isActive": True, "deletedAt": None},
                },
            )
            designations[spec["code"]] = desig

        # 4. Users & Employees (12 employees with real manager hierarchy)
        pw_hash = hash_password(seed_password)
        user_specs = [
            {
                "email": "admin@leavepro.demo",
                "role": UserRole.SUPER_ADMIN.value,
                "code": "EMP-0001",
                "firstName": "Aarav",
                "lastName": "Mehta",
                "dept": "ENG",
                "desig": "SYS_ADMIN",
                "phone": "+1-555-0101",
                "joining": _utc_date(2022, 1, 10),
                "managerEmail": None,
            },
            {
                "email": "hr@leavepro.demo",
                "role": UserRole.HR_ADMIN.value,
                "code": "EMP-0002",
                "firstName": "Elena",
                "lastName": "Rostova",
                "dept": "HR",
                "desig": "HR_MGR",
                "phone": "+1-555-0102",
                "joining": _utc_date(2022, 3, 15),
                "managerEmail": "admin@leavepro.demo",
            },
            {
                "email": "manager@leavepro.demo",
                "role": UserRole.MANAGER.value,
                "code": "EMP-0003",
                "firstName": "Marcus",
                "lastName": "Vance",
                "dept": "ENG",
                "desig": "ENG_MGR",
                "phone": "+1-555-0103",
                "joining": _utc_date(2022, 6, 1),
                "managerEmail": "admin@leavepro.demo",
            },
            {
                "email": "prod.manager@leavepro.demo",
                "role": UserRole.MANAGER.value,
                "code": "EMP-0004",
                "firstName": "Sophia",
                "lastName": "Chen",
                "dept": "PROD",
                "desig": "OPS_LEAD",
                "phone": "+1-555-0104",
                "joining": _utc_date(2023, 2, 1),
                "managerEmail": "admin@leavepro.demo",
            },
            {
                "email": "employee@leavepro.demo",
                "role": UserRole.EMPLOYEE.value,
                "code": "EMP-0005",
                "firstName": "Liam",
                "lastName": "Carter",
                "dept": "ENG",
                "desig": "SWE",
                "phone": "+1-555-0105",
                "joining": _utc_date(2024, 1, 15),
                "managerEmail": "manager@leavepro.demo",
            },
            {
                "email": "priya.nair@leavepro.demo",
                "role": UserRole.EMPLOYEE.value,
                "code": "EMP-0006",
                "firstName": "Priya",
                "lastName": "Nair",
                "dept": "ENG",
                "desig": "SR_SWE",
                "phone": "+1-555-0106",
                "joining": _utc_date(2023, 5, 20),
                "managerEmail": "manager@leavepro.demo",
            },
            {
                "email": "noah.kim@leavepro.demo",
                "role": UserRole.EMPLOYEE.value,
                "code": "EMP-0007",
                "firstName": "Noah",
                "lastName": "Kim",
                "dept": "ENG",
                "desig": "SWE",
                "phone": "+1-555-0107",
                "joining": _utc_date(2024, 4, 8),
                "managerEmail": "manager@leavepro.demo",
            },
            {
                "email": "olivia.brooks@leavepro.demo",
                "role": UserRole.EMPLOYEE.value,
                "code": "EMP-0008",
                "firstName": "Olivia",
                "lastName": "Brooks",
                "dept": "ENG",
                "desig": "SR_SWE",
                "phone": "+1-555-0108",
                "joining": _utc_date(2023, 9, 12),
                "managerEmail": "manager@leavepro.demo",
            },
            {
                "email": "maya.patel@leavepro.demo",
                "role": UserRole.EMPLOYEE.value,
                "code": "EMP-0009",
                "firstName": "Maya",
                "lastName": "Patel",
                "dept": "PROD",
                "desig": "PD",
                "phone": "+1-555-0109",
                "joining": _utc_date(2024, 2, 19),
                "managerEmail": "prod.manager@leavepro.demo",
            },
            {
                "email": "daniel.ortiz@leavepro.demo",
                "role": UserRole.EMPLOYEE.value,
                "code": "EMP-0010",
                "firstName": "Daniel",
                "lastName": "Ortiz",
                "dept": "PROD",
                "desig": "PD",
                "phone": "+1-555-0110",
                "joining": _utc_date(2024, 7, 1),
                "managerEmail": "prod.manager@leavepro.demo",
            },
            {
                "email": "claire.bennett@leavepro.demo",
                "role": UserRole.EMPLOYEE.value,
                "code": "EMP-0011",
                "firstName": "Claire",
                "lastName": "Bennett",
                "dept": "HR",
                "desig": "HR_SPEC",
                "phone": "+1-555-0111",
                "joining": _utc_date(2024, 8, 5),
                "managerEmail": "hr@leavepro.demo",
            },
            {
                "email": "ethan.wright@leavepro.demo",
                "role": UserRole.EMPLOYEE.value,
                "code": "EMP-0012",
                "firstName": "Ethan",
                "lastName": "Wright",
                "dept": "FIN",
                "desig": "OPS_LEAD",
                "phone": "+1-555-0112",
                "joining": _utc_date(2023, 11, 6),
                "managerEmail": "hr@leavepro.demo",
            },
        ]

        employees_by_email = {}
        users_by_email = {}
        for spec in user_specs:
            existing_user = await db.user.find_unique(where={"email": spec["email"]})
            if existing_user:
                user = await db.user.update(
                    where={"id": existing_user.id},
                    data={"role": spec["role"], "isActive": True, "deletedAt": None},
                )
            else:
                user = await db.user.create(
                    data={
                        "email": spec["email"],
                        "passwordHash": pw_hash,
                        "role": spec["role"],
                        "isActive": True,
                    }
                )
            users_by_email[spec["email"]] = user

            emp = await db.employee.upsert(
                where={"userId": user.id},
                data={
                    "create": {
                        "userId": user.id,
                        "employeeCode": spec["code"],
                        "firstName": spec["firstName"],
                        "lastName": spec["lastName"],
                        "phone": spec["phone"],
                        "emergencyContact": "+1-555-9999",
                        "address": "100 Enterprise Way, Suite 400",
                        "dateOfJoining": spec["joining"],
                        "employmentStatus": EmploymentStatus.ACTIVE.value,
                        "departmentId": departments[spec["dept"]].id,
                        "designationId": designations[spec["desig"]].id,
                    },
                    "update": {
                        "firstName": spec["firstName"],
                        "lastName": spec["lastName"],
                        "departmentId": departments[spec["dept"]].id,
                        "designationId": designations[spec["desig"]].id,
                        "employmentStatus": EmploymentStatus.ACTIVE.value,
                        "deletedAt": None,
                    },
                },
            )
            employees_by_email[spec["email"]] = emp

        # Wire manager hierarchy in second pass
        for spec in user_specs:
            mgr_email = spec["managerEmail"]
            mgr_id = employees_by_email[mgr_email].id if mgr_email else None
            await db.employee.update(
                where={"id": employees_by_email[spec["email"]].id},
                data={"managerId": mgr_id},
            )

        # 5. Leave Types & Policies (6 leave types)
        leave_type_specs = [
            {
                "code": "AL",
                "name": "Annual Leave",
                "description": "Paid annual vacation leave",
                "color": "#1E3A8A",
                "isPaid": True,
                "requiresDocument": False,
                "maxDaysPerYear": Decimal("20.00"),
                "allowHalfDay": True,
                "allowCarryForward": True,
                "maxCarryForwardDays": Decimal("5.00"),
                "policy": {
                    "name": "Standard Annual Leave Policy",
                    "minNoticeDays": 0,
                    "maxConsecutiveDays": 15,
                    "requiresManagerApproval": True,
                    "requiresHrApproval": False,
                    "hrApprovalMinDays": Decimal("5.00"),
                    "allowBackdated": False,
                    "maxBackdatedDays": 0,
                    "requireDocumentAfterDays": None,
                },
            },
            {
                "code": "SL",
                "name": "Sick Leave",
                "description": "Paid medical and health recovery leave",
                "color": "#DC2626",
                "isPaid": True,
                "requiresDocument": False,
                "maxDaysPerYear": Decimal("12.00"),
                "allowHalfDay": True,
                "allowCarryForward": False,
                "maxCarryForwardDays": Decimal("0.00"),
                "policy": {
                    "name": "Standard Sick Leave Policy",
                    "minNoticeDays": 0,
                    "maxConsecutiveDays": 10,
                    "requiresManagerApproval": True,
                    "requiresHrApproval": False,
                    "hrApprovalMinDays": Decimal("4.00"),
                    "allowBackdated": True,
                    "maxBackdatedDays": 7,
                    "requireDocumentAfterDays": Decimal("2.00"),
                },
            },
            {
                "code": "CL",
                "name": "Casual Leave",
                "description": "Short-notice personal errands and time off",
                "color": "#4F46E5",
                "isPaid": True,
                "requiresDocument": False,
                "maxDaysPerYear": Decimal("8.00"),
                "allowHalfDay": True,
                "allowCarryForward": False,
                "maxCarryForwardDays": Decimal("0.00"),
                "policy": {
                    "name": "Casual Leave Policy",
                    "minNoticeDays": 0,
                    "maxConsecutiveDays": 3,
                    "requiresManagerApproval": True,
                    "requiresHrApproval": False,
                    "hrApprovalMinDays": None,
                    "allowBackdated": False,
                    "maxBackdatedDays": 0,
                    "requireDocumentAfterDays": None,
                },
            },
            {
                "code": "PL",
                "name": "Parental Leave",
                "description": "Maternity, paternity, and adoption leave",
                "color": "#059669",
                "isPaid": True,
                "requiresDocument": True,
                "maxDaysPerYear": Decimal("60.00"),
                "allowHalfDay": False,
                "allowCarryForward": False,
                "maxCarryForwardDays": Decimal("0.00"),
                "policy": {
                    "name": "Parental Leave Policy",
                    "minNoticeDays": 14,
                    "maxConsecutiveDays": 60,
                    "requiresManagerApproval": True,
                    "requiresHrApproval": True,
                    "hrApprovalMinDays": None,
                    "allowBackdated": False,
                    "maxBackdatedDays": 0,
                    "requireDocumentAfterDays": Decimal("1.00"),
                },
            },
            {
                "code": "BL",
                "name": "Bereavement Leave",
                "description": "Compassionate leave for family loss",
                "color": "#64748B",
                "isPaid": True,
                "requiresDocument": False,
                "maxDaysPerYear": Decimal("5.00"),
                "allowHalfDay": False,
                "allowCarryForward": False,
                "maxCarryForwardDays": Decimal("0.00"),
                "policy": {
                    "name": "Bereavement Leave Policy",
                    "minNoticeDays": 0,
                    "maxConsecutiveDays": 5,
                    "requiresManagerApproval": True,
                    "requiresHrApproval": False,
                    "hrApprovalMinDays": None,
                    "allowBackdated": True,
                    "maxBackdatedDays": 5,
                    "requireDocumentAfterDays": None,
                },
            },
            {
                "code": "UL",
                "name": "Unpaid Leave",
                "description": "Approved leave without pay",
                "color": "#D97706",
                "isPaid": False,
                "requiresDocument": False,
                "maxDaysPerYear": Decimal("30.00"),
                "allowHalfDay": True,
                "allowCarryForward": False,
                "maxCarryForwardDays": Decimal("0.00"),
                "policy": {
                    "name": "Unpaid Leave Policy",
                    "minNoticeDays": 3,
                    "maxConsecutiveDays": 30,
                    "requiresManagerApproval": True,
                    "requiresHrApproval": True,
                    "hrApprovalMinDays": None,
                    "allowBackdated": False,
                    "maxBackdatedDays": 0,
                    "requireDocumentAfterDays": None,
                },
            },
        ]

        leave_types = {}
        for lt_spec in leave_type_specs:
            policy_spec = lt_spec["policy"]
            lt_data = {k: v for k, v in lt_spec.items() if k != "policy"}
            lt = await db.leavetype.upsert(
                where={"code": lt_data["code"]},
                data={
                    "create": lt_data,
                    "update": {**lt_data, "isActive": True, "deletedAt": None},
                },
            )
            leave_types[lt.code] = lt

            existing_policy = await db.leavepolicy.find_first(where={"leaveTypeId": lt.id})
            if existing_policy:
                await db.leavepolicy.update(
                    where={"id": existing_policy.id},
                    data={**policy_spec, "isActive": True},
                )
            else:
                await db.leavepolicy.create(
                    data={"leaveTypeId": lt.id, **policy_spec, "isActive": True}
                )

        # 6. Public Holidays (2026 & 2027)
        holiday_specs = [
            ("New Year's Day", _utc_date(2026, 1, 1), "New Year public holiday", True),
            ("Presidents' Day", _utc_date(2026, 2, 16), "Federal public holiday", False),
            ("Spring Holiday", _utc_date(2026, 4, 3), "Spring seasonal holiday", False),
            ("Memorial Day", _utc_date(2026, 5, 25), "National remembrance day", False),
            ("Independence Day (Observed)", _utc_date(2026, 7, 3), "Independence Day observed", False),
            ("Labor Day", _utc_date(2026, 9, 7), "Labor Day holiday", False),
            ("Mid-Week Wellness Day", _utc_date(2026, 12, 9), "Company-wide Wednesday wellness holiday", False),
            ("Christmas Day", _utc_date(2026, 12, 25), "Christmas public holiday", True),
            ("New Year's Day 2027", _utc_date(2027, 1, 1), "New Year 2027 public holiday", True),
            ("Republic Holiday 2027", _utc_date(2027, 1, 26), "Mid-week January holiday", True),
        ]
        for name, dt, desc, recurring in holiday_specs:
            existing_h = await db.holiday.find_first(where={"date": dt, "name": name})
            if not existing_h:
                await db.holiday.create(
                    data={
                        "name": name,
                        "date": dt,
                        "description": desc,
                        "isRecurring": recurring,
                        "isActive": True,
                    }
                )

        # 7. Leave Balances for 2026 and 2027 for all seeded employees
        hr_user = users_by_email["hr@leavepro.demo"]
        for year in (2026, 2027):
            for emp in employees_by_email.values():
                for lt in leave_types.values():
                    existing_bal = await db.leavebalance.find_unique(
                        where={
                            "employeeId_leaveTypeId_leaveYear": {
                                "employeeId": emp.id,
                                "leaveTypeId": lt.id,
                                "leaveYear": year,
                            }
                        }
                    )
                    if not existing_bal:
                        carry = Decimal("2.00") if lt.code == "AL" and year == 2026 else Decimal("0.00")
                        bal = await db.leavebalance.create(
                            data={
                                "employeeId": emp.id,
                                "leaveTypeId": lt.id,
                                "leaveYear": year,
                                "allocatedDays": lt.maxDaysPerYear,
                                "carryForwardDays": carry,
                                "adjustmentDays": Decimal("0.00"),
                                "usedDays": Decimal("0.00"),
                                "pendingReservedDays": Decimal("0.00"),
                            }
                        )
                        total_avail = lt.maxDaysPerYear + carry
                        await db.leavebalancetransaction.create(
                            data={
                                "leaveBalanceId": bal.id,
                                "employeeId": emp.id,
                                "transactionType": BalanceTransactionType.ALLOCATION.value,
                                "days": total_avail,
                                "balanceBefore": Decimal("0.00"),
                                "balanceAfter": total_avail,
                                "reason": f"Initial {year} annual leave allocation",
                                "performedById": hr_user.id,
                            }
                        )

        # 8. Sample Leave Requests (idempotent check: only create if employee@leavepro.demo has 0 requests)
        emp_liam = employees_by_email["employee@leavepro.demo"]
        emp_priya = employees_by_email["priya.nair@leavepro.demo"]
        emp_noah = employees_by_email["noah.kim@leavepro.demo"]
        emp_maya = employees_by_email["maya.patel@leavepro.demo"]
        mgr_marcus_user = users_by_email["manager@leavepro.demo"]
        mgr_sophia_user = users_by_email["prod.manager@leavepro.demo"]

        existing_requests_count = await db.leaverequest.count()
        if existing_requests_count == 0:
            # Sample 1: Approved AL for Liam (2 days in Oct 2026)
            al = leave_types["AL"]
            sl = leave_types["SL"]
            cl = leave_types["CL"]

            liam_al_bal = await db.leavebalance.find_unique(
                where={"employeeId_leaveTypeId_leaveYear": {"employeeId": emp_liam.id, "leaveTypeId": al.id, "leaveYear": 2026}}
            )
            if liam_al_bal:
                req1 = await db.leaverequest.create(
                    data={
                        "employeeId": emp_liam.id,
                        "leaveTypeId": al.id,
                        "startDate": _utc_date(2026, 10, 12),
                        "endDate": _utc_date(2026, 10, 13),
                        "dayPortion": DayPortion.FULL.value,
                        "totalDays": Decimal("2.00"),
                        "reason": "Family autumn trip out of town",
                        "contactDuringLeave": "+1-555-0105",
                        "status": LeaveStatus.APPROVED.value,
                        "currentApprovalStep": 1,
                        "requiresManagerApproval": True,
                        "requiresHrApproval": False,
                        "managerApprovedAt": _utc_date(2026, 10, 5),
                        "finalDecisionAt": _utc_date(2026, 10, 5),
                    }
                )
                await db.approval.create(
                    data={
                        "leaveRequestId": req1.id,
                        "approverUserId": mgr_marcus_user.id,
                        "stepOrder": 1,
                        "approverRole": UserRole.MANAGER.value,
                        "decision": ApprovalDecision.APPROVED.value,
                        "remarks": "Enjoy your time off, sprint handover is covered.",
                        "decidedAt": _utc_date(2026, 10, 5),
                    }
                )
                before_avail = liam_al_bal.allocatedDays + liam_al_bal.carryForwardDays
                after_avail = before_avail - Decimal("2.00")
                await db.leavebalance.update(
                    where={"id": liam_al_bal.id},
                    data={"usedDays": Decimal("2.00")},
                )
                await db.leavebalancetransaction.create(
                    data={
                        "leaveBalanceId": liam_al_bal.id,
                        "employeeId": emp_liam.id,
                        "leaveRequestId": req1.id,
                        "transactionType": BalanceTransactionType.DEDUCT.value,
                        "days": Decimal("2.00"),
                        "balanceBefore": before_avail,
                        "balanceAfter": after_avail,
                        "reason": "Approved Annual Leave (Oct 12-13, 2026)",
                        "performedById": mgr_marcus_user.id,
                    }
                )

            # Sample 2: Pending AL for Liam (Dec 14-15, 2026 = 2 days)
            liam_al_bal = await db.leavebalance.find_unique(
                where={"employeeId_leaveTypeId_leaveYear": {"employeeId": emp_liam.id, "leaveTypeId": al.id, "leaveYear": 2026}}
            )
            if liam_al_bal:
                req2 = await db.leaverequest.create(
                    data={
                        "employeeId": emp_liam.id,
                        "leaveTypeId": al.id,
                        "startDate": _utc_date(2026, 12, 14),
                        "endDate": _utc_date(2026, 12, 15),
                        "dayPortion": DayPortion.FULL.value,
                        "totalDays": Decimal("2.00"),
                        "reason": "Year-end personal travel",
                        "contactDuringLeave": "+1-555-0105",
                        "status": LeaveStatus.PENDING.value,
                        "currentApprovalStep": 1,
                        "requiresManagerApproval": True,
                        "requiresHrApproval": False,
                    }
                )
                before_avail = liam_al_bal.allocatedDays + liam_al_bal.carryForwardDays - liam_al_bal.usedDays
                after_avail = before_avail - Decimal("2.00")
                await db.leavebalance.update(
                    where={"id": liam_al_bal.id},
                    data={"pendingReservedDays": Decimal("2.00")},
                )
                await db.leavebalancetransaction.create(
                    data={
                        "leaveBalanceId": liam_al_bal.id,
                        "employeeId": emp_liam.id,
                        "leaveRequestId": req2.id,
                        "transactionType": BalanceTransactionType.RESERVE.value,
                        "days": Decimal("2.00"),
                        "balanceBefore": before_avail,
                        "balanceAfter": after_avail,
                        "reason": "Reserved pending Annual Leave (Dec 14-15, 2026)",
                        "performedById": users_by_email["employee@leavepro.demo"].id,
                    }
                )

            # Sample 3: Pending Sick Leave for Priya (Dec 7, 2026 = 1 day)
            priya_sl_bal = await db.leavebalance.find_unique(
                where={"employeeId_leaveTypeId_leaveYear": {"employeeId": emp_priya.id, "leaveTypeId": sl.id, "leaveYear": 2026}}
            )
            if priya_sl_bal:
                req3 = await db.leaverequest.create(
                    data={
                        "employeeId": emp_priya.id,
                        "leaveTypeId": sl.id,
                        "startDate": _utc_date(2026, 12, 7),
                        "endDate": _utc_date(2026, 12, 7),
                        "dayPortion": DayPortion.FULL.value,
                        "totalDays": Decimal("1.00"),
                        "reason": "Scheduled dental procedure and recovery",
                        "contactDuringLeave": "+1-555-0106",
                        "status": LeaveStatus.PENDING.value,
                        "currentApprovalStep": 1,
                        "requiresManagerApproval": True,
                        "requiresHrApproval": False,
                    }
                )
                await db.leavebalance.update(
                    where={"id": priya_sl_bal.id},
                    data={"pendingReservedDays": Decimal("1.00")},
                )
                await db.leavebalancetransaction.create(
                    data={
                        "leaveBalanceId": priya_sl_bal.id,
                        "employeeId": emp_priya.id,
                        "leaveRequestId": req3.id,
                        "transactionType": BalanceTransactionType.RESERVE.value,
                        "days": Decimal("1.00"),
                        "balanceBefore": Decimal("12.00"),
                        "balanceAfter": Decimal("11.00"),
                        "reason": "Reserved pending Sick Leave",
                        "performedById": users_by_email["priya.nair@leavepro.demo"].id,
                    }
                )

            # Sample 4: Rejected Casual Leave for Noah
            await db.leaverequest.create(
                data={
                    "employeeId": emp_noah.id,
                    "leaveTypeId": cl.id,
                    "startDate": _utc_date(2026, 11, 18),
                    "endDate": _utc_date(2026, 11, 19),
                    "dayPortion": DayPortion.FULL.value,
                    "totalDays": Decimal("2.00"),
                    "reason": "Personal errands",
                    "status": LeaveStatus.REJECTED.value,
                    "currentApprovalStep": 1,
                    "requiresManagerApproval": True,
                    "requiresHrApproval": False,
                    "finalDecisionAt": _utc_date(2026, 11, 16),
                }
            )
            # Sample 5: Cancelled Casual Leave for Maya
            await db.leaverequest.create(
                data={
                    "employeeId": emp_maya.id,
                    "leaveTypeId": cl.id,
                    "startDate": _utc_date(2026, 11, 23),
                    "endDate": _utc_date(2026, 11, 23),
                    "dayPortion": DayPortion.FIRST_HALF.value,
                    "totalDays": Decimal("0.50"),
                    "reason": "Morning appointment",
                    "status": LeaveStatus.CANCELLED.value,
                    "currentApprovalStep": 1,
                    "requiresManagerApproval": True,
                    "requiresHrApproval": False,
                    "cancelledAt": _utc_date(2026, 11, 20),
                    "cancellationReason": "Appointment rescheduled",
                }
            )
            # Sample 6: Pending AL >= 5 days for Noah requiring Manager + HR approval (Dec 21-28, 2026 -> 5 working days because Dec 25 is holiday & Dec 26-27 weekend)
            noah_al_bal = await db.leavebalance.find_unique(
                where={"employeeId_leaveTypeId_leaveYear": {"employeeId": emp_noah.id, "leaveTypeId": al.id, "leaveYear": 2026}}
            )
            if noah_al_bal:
                req6 = await db.leaverequest.create(
                    data={
                        "employeeId": emp_noah.id,
                        "leaveTypeId": al.id,
                        "startDate": _utc_date(2026, 12, 21),
                        "endDate": _utc_date(2026, 12, 28),
                        "dayPortion": DayPortion.FULL.value,
                        "totalDays": Decimal("5.00"),
                        "reason": "Holiday week family travel",
                        "status": LeaveStatus.PENDING.value,
                        "currentApprovalStep": 2,
                        "requiresManagerApproval": True,
                        "requiresHrApproval": True,
                        "managerApprovedAt": _utc_date(2026, 11, 29),
                    }
                )
                await db.approval.create(
                    data={
                        "leaveRequestId": req6.id,
                        "approverUserId": mgr_marcus_user.id,
                        "stepOrder": 1,
                        "approverRole": UserRole.MANAGER.value,
                        "decision": ApprovalDecision.APPROVED.value,
                        "remarks": "Manager approved; forwarded to HR per 5-day policy.",
                    }
                )
                await db.leavebalance.update(
                    where={"id": noah_al_bal.id},
                    data={"pendingReservedDays": Decimal("5.00")},
                )
                await db.leavebalancetransaction.create(
                    data={
                        "leaveBalanceId": noah_al_bal.id,
                        "employeeId": emp_noah.id,
                        "leaveRequestId": req6.id,
                        "transactionType": BalanceTransactionType.RESERVE.value,
                        "days": Decimal("5.00"),
                        "balanceBefore": Decimal("22.00"),
                        "balanceAfter": Decimal("17.00"),
                        "reason": "Reserved pending Annual Leave (Dec 21-28, 2026)",
                        "performedById": users_by_email["noah.kim@leavepro.demo"].id,
                    }
                )

            # Seed sample notifications
            await db.notification.create(
                data={
                    "userId": users_by_email["employee@leavepro.demo"].id,
                    "title": "Leave Request Approved",
                    "message": "Your Annual Leave request (Oct 12-13, 2026) was approved by Marcus Vance.",
                    "type": NotificationType.LEAVE_APPROVED.value,
                }
            )
            await db.notification.create(
                data={
                    "userId": mgr_marcus_user.id,
                    "title": "New Leave Approval Pending",
                    "message": "Liam Carter submitted an Annual Leave request for Dec 14-15, 2026 (2.00 days).",
                    "type": NotificationType.LEAVE_SUBMITTED.value,
                }
            )
            await db.notification.create(
                data={
                    "userId": mgr_marcus_user.id,
                    "title": "New Sick Leave Approval Pending",
                    "message": "Priya Nair submitted a Sick Leave request for Dec 7, 2026 (1.00 day).",
                    "type": NotificationType.LEAVE_SUBMITTED.value,
                }
            )
            await db.notification.create(
                data={
                    "userId": hr_user.id,
                    "title": "HR Approval Required",
                    "message": "Noah Kim's 5-day Annual Leave request was approved by Manager and awaits HR review.",
                    "type": NotificationType.LEAVE_SUBMITTED.value,
                }
            )
            await db.notification.create(
                data={
                    "userId": users_by_email["employee@leavepro.demo"].id,
                    "title": "Company Holiday Reminder",
                    "message": "Mid-Week Wellness Day is scheduled for December 9, 2026.",
                    "type": NotificationType.ANNOUNCEMENT.value,
                }
            )
            await db.auditlog.create(
                data={
                    "actorUserId": users_by_email["admin@leavepro.demo"].id,
                    "action": "SYSTEM_SEED",
                    "entityType": "OrganizationSettings",
                    "entityId": org_settings.id,
                    "afterState": Json({"employees": len(employees_by_email), "leaveTypes": len(leave_types)}),
                    "ipAddress": "127.0.0.1",
                }
            )

        return {
            "departments": await db.department.count(),
            "designations": await db.designation.count(),
            "employees": await db.employee.count(),
            "leave_types": await db.leavetype.count(),
            "holidays": await db.holiday.count(),
            "leave_requests": await db.leaverequest.count(),
        }
    finally:
        if manage_connection and did_connect and db.is_connected():
            await db.disconnect()


if __name__ == "__main__":
    summary = asyncio.run(seed_database())
    print("Seed completed:", summary)
