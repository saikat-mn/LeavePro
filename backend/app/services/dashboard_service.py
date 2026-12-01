from datetime import datetime, timezone
from decimal import Decimal
from typing import Any

from app.database.prisma import Prisma
from app.models.enums import LeaveStatus, UserRole
from app.schemas.report import DashboardStatsOut
from app.services.balance_service import compute_available_days
from app.services.report_service import get_department_report, get_monthly_report


async def get_employee_dashboard(db: Prisma, user_id: str) -> DashboardStatsOut:
    org = await db.organizationsettings.find_first()
    year = org.currentLeaveYear if org else datetime.now(timezone.utc).year
    emp = await db.employee.find_unique(where={"userId": user_id})
    if not emp:
        return DashboardStatsOut(role=UserRole.EMPLOYEE.value, cards={}, charts={}, recentItems=[])

    balances = await db.leavebalance.find_many(
        where={"employeeId": emp.id, "leaveYear": year},
        include={"leaveType": True},
    )
    total_available = sum((compute_available_days(b) for b in balances), Decimal("0.00"))
    total_used = sum((Decimal(b.usedDays) for b in balances), Decimal("0.00"))
    total_reserved = sum((Decimal(b.pendingReservedDays) for b in balances), Decimal("0.00"))

    pending_count = await db.leaverequest.count(
        where={"employeeId": emp.id, "status": LeaveStatus.PENDING.value}
    )
    approved_count = await db.leaverequest.count(
        where={"employeeId": emp.id, "status": LeaveStatus.APPROVED.value}
    )
    unread_notifs = await db.notification.count(where={"userId": user_id, "isRead": False})

    recent_reqs = await db.leaverequest.find_many(
        where={"employeeId": emp.id},
        include={"leaveType": True},
        order={"createdAt": "desc"},
        take=5,
    )
    upcoming_holidays = await db.holiday.find_many(
        where={"isActive": True, "date": {"gte": datetime.now(timezone.utc)}},
        order={"date": "asc"},
        take=5,
    )

    return DashboardStatsOut(
        role=UserRole.EMPLOYEE.value,
        cards={
            "availableDays": str(total_available.quantize(Decimal("0.01"))),
            "usedDays": str(total_used.quantize(Decimal("0.01"))),
            "pendingReservedDays": str(total_reserved.quantize(Decimal("0.01"))),
            "pendingRequests": pending_count,
            "approvedRequests": approved_count,
            "unreadNotifications": unread_notifs,
        },
        charts={
            "balancesByType": [
                {
                    "name": b.leaveType.name if b.leaveType else "",
                    "code": b.leaveType.code if b.leaveType else "",
                    "color": b.leaveType.color if b.leaveType else "#3B82F6",
                    "available": float(compute_available_days(b)),
                    "used": float(b.usedDays),
                    "reserved": float(b.pendingReservedDays),
                }
                for b in balances
            ]
        },
        recentItems=[
            {
                "id": r.id,
                "leaveTypeName": r.leaveType.name if r.leaveType else "",
                "startDate": r.startDate.date().isoformat() if isinstance(r.startDate, datetime) else str(r.startDate),
                "endDate": r.endDate.date().isoformat() if isinstance(r.endDate, datetime) else str(r.endDate),
                "totalDays": str(r.totalDays),
                "status": r.status,
            }
            for r in recent_reqs
        ],
    )


async def get_manager_dashboard(db: Prisma, user_id: str) -> DashboardStatsOut:
    emp = await db.employee.find_unique(where={"userId": user_id})
    if not emp:
        return DashboardStatsOut(role=UserRole.MANAGER.value, cards={}, charts={}, recentItems=[])

    team_count = await db.employee.count(where={"managerId": emp.id, "deletedAt": None})
    pending_approvals = await db.leaverequest.count(
        where={
            "status": LeaveStatus.PENDING.value,
            "currentApprovalStep": 1,
            "requiresManagerApproval": True,
            "employee": {"is": {"managerId": emp.id}},
        }
    )
    now = datetime.now(timezone.utc)
    today_dt = datetime(now.year, now.month, now.day, 0, 0, 0, tzinfo=timezone.utc)
    on_leave_today = await db.leaverequest.count(
        where={
            "status": LeaveStatus.APPROVED.value,
            "startDate": {"lte": today_dt},
            "endDate": {"gte": today_dt},
            "employee": {"is": {"managerId": emp.id}},
        }
    )
    approved_total = await db.approval.count(
        where={"approverUserId": user_id, "decision": "APPROVED"}
    )

    recent_pending = await db.leaverequest.find_many(
        where={
            "status": LeaveStatus.PENDING.value,
            "currentApprovalStep": 1,
            "requiresManagerApproval": True,
            "employee": {"is": {"managerId": emp.id}},
        },
        include={"employee": True, "leaveType": True},
        order={"createdAt": "asc"},
        take=5,
    )
    monthly = await get_monthly_report(db, now.year)

    return DashboardStatsOut(
        role=UserRole.MANAGER.value,
        cards={
            "teamMembers": team_count,
            "pendingApprovals": pending_approvals,
            "onLeaveToday": on_leave_today,
            "approvalsCompleted": approved_total,
        },
        charts={
            "monthlyTrend": [
                {"month": m.monthName, "approvedDays": float(m.totalApprovedDays), "requests": m.totalRequests}
                for m in monthly
            ]
        },
        recentItems=[
            {
                "id": r.id,
                "employeeName": f"{r.employee.firstName} {r.employee.lastName}" if r.employee else "",
                "leaveTypeName": r.leaveType.name if r.leaveType else "",
                "startDate": r.startDate.date().isoformat() if isinstance(r.startDate, datetime) else str(r.startDate),
                "endDate": r.endDate.date().isoformat() if isinstance(r.endDate, datetime) else str(r.endDate),
                "totalDays": str(r.totalDays),
                "status": r.status,
            }
            for r in recent_pending
        ],
    )


async def get_hr_dashboard(db: Prisma) -> DashboardStatsOut:
    org = await db.organizationsettings.find_first()
    year = org.currentLeaveYear if org else datetime.now(timezone.utc).year
    total_employees = await db.employee.count(where={"deletedAt": None})
    active_employees = await db.employee.count(where={"deletedAt": None, "user": {"is": {"isActive": True}}})
    total_departments = await db.department.count(where={"deletedAt": None, "isActive": True})
    pending_all = await db.leaverequest.count(where={"status": LeaveStatus.PENDING.value})
    pending_hr = await db.leaverequest.count(
        where={
            "status": LeaveStatus.PENDING.value,
            "OR": [
                {"currentApprovalStep": 2, "requiresHrApproval": True},
                {"currentApprovalStep": 1, "requiresManagerApproval": False},
            ],
        }
    )
    monthly = await get_monthly_report(db, year)
    dept_stats = await get_department_report(db, year)

    recent_requests = await db.leaverequest.find_many(
        include={"employee": True, "leaveType": True},
        order={"createdAt": "desc"},
        take=6,
    )
    return DashboardStatsOut(
        role=UserRole.HR_ADMIN.value,
        cards={
            "totalEmployees": total_employees,
            "activeEmployees": active_employees,
            "totalDepartments": total_departments,
            "pendingRequests": pending_all,
            "pendingHrApprovals": pending_hr,
        },
        charts={
            "monthlyTrend": [
                {"month": m.monthName, "approvedDays": float(m.totalApprovedDays), "requests": m.totalRequests}
                for m in monthly
            ],
            "byDepartment": [
                {"department": d.departmentName, "employees": d.employeeCount, "approvedDays": float(d.totalApprovedDays)}
                for d in dept_stats
            ],
        },
        recentItems=[
            {
                "id": r.id,
                "employeeName": f"{r.employee.firstName} {r.employee.lastName}" if r.employee else "",
                "leaveTypeName": r.leaveType.name if r.leaveType else "",
                "totalDays": str(r.totalDays),
                "status": r.status,
            }
            for r in recent_requests
        ],
    )


async def get_admin_dashboard(db: Prisma) -> DashboardStatsOut:
    total_users = await db.user.count(where={"deletedAt": None})
    active_users = await db.user.count(where={"deletedAt": None, "isActive": True})
    locked_users = await db.user.count(where={"lockedUntil": {"gt": datetime.now(timezone.utc)}})
    audit_count = await db.auditlog.count()
    org = await db.organizationsettings.find_first()
    recent_audits = await db.auditlog.find_many(
        include={"actor": True},
        order={"createdAt": "desc"},
        take=8,
    )
    roles_breakdown = {}
    for role in UserRole:
        roles_breakdown[role.value] = await db.user.count(where={"role": role.value, "deletedAt": None})

    return DashboardStatsOut(
        role=UserRole.SUPER_ADMIN.value,
        cards={
            "totalUsers": total_users,
            "activeUsers": active_users,
            "lockedUsers": locked_users,
            "totalAuditLogs": audit_count,
            "currentLeaveYear": org.currentLeaveYear if org else 2026,
        },
        charts={
            "usersByRole": [{"role": k, "count": v} for k, v in roles_breakdown.items()]
        },
        recentItems=[
            {
                "id": a.id,
                "action": a.action,
                "entityType": a.entityType,
                "actorEmail": a.actor.email if a.actor else "System",
                "createdAt": a.createdAt.isoformat(),
            }
            for a in recent_audits
        ],
    )
