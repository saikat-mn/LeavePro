import calendar
import csv
from datetime import date, datetime, timezone
from decimal import Decimal
import io
from typing import Any

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.database.prisma import Prisma
from app.models.enums import LeaveStatus
from app.schemas.balance import LeaveBalanceOut
from app.schemas.leave import LeaveRequestOut
from app.schemas.report import (
    AnnualReportRow,
    DepartmentReportRow,
    EmployeeReportRow,
    LeaveTypeReportRow,
    MonthlyReportRow,
)
from app.services.balance_service import compute_available_days, _map_balance
from app.services.leave_service import map_leave_request


def _to_date(val: Any) -> date:
    return val.date() if isinstance(val, datetime) else val


def _year_bounds(year: int) -> tuple[datetime, datetime]:
    return (
        datetime(year, 1, 1, 0, 0, 0, tzinfo=timezone.utc),
        datetime(year, 12, 31, 23, 59, 59, tzinfo=timezone.utc),
    )


async def get_monthly_report(db: Prisma, year: int) -> list[MonthlyReportRow]:
    start_dt, end_dt = _year_bounds(year)
    rows = await db.leaverequest.find_many(
        where={"startDate": {"gte": start_dt, "lte": end_dt}}
    )
    buckets: dict[int, dict[str, Any]] = {
        m: {
            "total": 0,
            "approved": 0,
            "rejected": 0,
            "pending": 0,
            "days": Decimal("0.00"),
        }
        for m in range(1, 13)
    }
    for r in rows:
        m = _to_date(r.startDate).month
        b = buckets[m]
        b["total"] += 1
        if r.status == LeaveStatus.APPROVED.value:
            b["approved"] += 1
            b["days"] += Decimal(r.totalDays)
        elif r.status == LeaveStatus.REJECTED.value:
            b["rejected"] += 1
        elif r.status == LeaveStatus.PENDING.value:
            b["pending"] += 1

    return [
        MonthlyReportRow(
            month=m,
            monthName=calendar.month_abbr[m],
            totalRequests=buckets[m]["total"],
            approvedRequests=buckets[m]["approved"],
            rejectedRequests=buckets[m]["rejected"],
            pendingRequests=buckets[m]["pending"],
            totalApprovedDays=buckets[m]["days"].quantize(Decimal("0.01")),
        )
        for m in range(1, 13)
    ]


async def get_annual_report(db: Prisma) -> list[AnnualReportRow]:
    rows = await db.leaverequest.find_many()
    by_year: dict[int, dict[str, Any]] = {}
    for r in rows:
        yr = _to_date(r.startDate).year
        if yr not in by_year:
            by_year[yr] = {
                "total": 0,
                "approved": 0,
                "rejected": 0,
                "cancelled": 0,
                "pending": 0,
                "days": Decimal("0.00"),
            }
        b = by_year[yr]
        b["total"] += 1
        if r.status == LeaveStatus.APPROVED.value:
            b["approved"] += 1
            b["days"] += Decimal(r.totalDays)
        elif r.status == LeaveStatus.REJECTED.value:
            b["rejected"] += 1
        elif r.status == LeaveStatus.CANCELLED.value:
            b["cancelled"] += 1
        elif r.status == LeaveStatus.PENDING.value:
            b["pending"] += 1

    return [
        AnnualReportRow(
            leaveYear=yr,
            totalRequests=d["total"],
            approvedRequests=d["approved"],
            rejectedRequests=d["rejected"],
            cancelledRequests=d["cancelled"],
            pendingRequests=d["pending"],
            totalApprovedDays=d["days"].quantize(Decimal("0.01")),
        )
        for yr, d in sorted(by_year.items(), reverse=True)
    ]


async def get_department_report(db: Prisma, year: int) -> list[DepartmentReportRow]:
    start_dt, end_dt = _year_bounds(year)
    depts = await db.department.find_many(
        where={"deletedAt": None},
        include={"employees": {"where": {"deletedAt": None}}},
    )
    reqs = await db.leaverequest.find_many(
        where={"startDate": {"gte": start_dt, "lte": end_dt}},
        include={"employee": True},
    )
    stats: dict[str, dict[str, Any]] = {
        d.id: {"total": 0, "approved": 0, "days": Decimal("0.00")} for d in depts
    }
    for r in reqs:
        if r.employee and r.employee.departmentId in stats:
            s = stats[r.employee.departmentId]
            s["total"] += 1
            if r.status == LeaveStatus.APPROVED.value:
                s["approved"] += 1
                s["days"] += Decimal(r.totalDays)

    return [
        DepartmentReportRow(
            departmentId=d.id,
            departmentName=d.name,
            departmentCode=d.code,
            employeeCount=len(d.employees) if d.employees else 0,
            totalRequests=stats[d.id]["total"],
            approvedRequests=stats[d.id]["approved"],
            totalApprovedDays=stats[d.id]["days"].quantize(Decimal("0.01")),
        )
        for d in depts
    ]


async def get_employee_report(db: Prisma, year: int) -> list[EmployeeReportRow]:
    start_dt, end_dt = _year_bounds(year)
    emps = await db.employee.find_many(
        where={"deletedAt": None},
        include={
            "department": True,
            "leaveBalances": {"where": {"leaveYear": year}},
            "leaveRequests": {"where": {"startDate": {"gte": start_dt, "lte": end_dt}}},
        },
        order={"firstName": "asc"},
    )
    rows: list[EmployeeReportRow] = []
    for e in emps:
        reqs = e.leaveRequests or []
        approved = [r for r in reqs if r.status == LeaveStatus.APPROVED.value]
        approved_days = sum((Decimal(r.totalDays) for r in approved), Decimal("0.00"))
        avail_days = sum((compute_available_days(b) for b in (e.leaveBalances or [])), Decimal("0.00"))
        rows.append(
            EmployeeReportRow(
                employeeId=e.id,
                employeeCode=e.employeeCode,
                employeeName=f"{e.firstName} {e.lastName}",
                departmentName=e.department.name if e.department else "",
                totalRequests=len(reqs),
                approvedRequests=len(approved),
                totalApprovedDays=approved_days.quantize(Decimal("0.01")),
                totalAvailableDays=avail_days.quantize(Decimal("0.01")),
            )
        )
    return rows


async def get_leave_type_report(db: Prisma, year: int) -> list[LeaveTypeReportRow]:
    start_dt, end_dt = _year_bounds(year)
    lts = await db.leavetype.find_many(
        where={"deletedAt": None},
        include={"leaveRequests": {"where": {"startDate": {"gte": start_dt, "lte": end_dt}}}},
        order={"name": "asc"},
    )
    rows: list[LeaveTypeReportRow] = []
    for lt in lts:
        reqs = lt.leaveRequests or []
        approved = [r for r in reqs if r.status == LeaveStatus.APPROVED.value]
        days = sum((Decimal(r.totalDays) for r in approved), Decimal("0.00"))
        rows.append(
            LeaveTypeReportRow(
                leaveTypeId=lt.id,
                leaveTypeName=lt.name,
                leaveTypeCode=lt.code,
                color=lt.color,
                totalRequests=len(reqs),
                approvedRequests=len(approved),
                totalApprovedDays=days.quantize(Decimal("0.01")),
            )
        )
    return rows


async def get_pending_report(db: Prisma) -> list[LeaveRequestOut]:
    rows = await db.leaverequest.find_many(
        where={"status": LeaveStatus.PENDING.value},
        include={
            "employee": {"include": {"department": True, "designation": True}},
            "leaveType": True,
            "approvals": {"include": {"approver": {"include": {"employee": True}}}},
        },
        order={"createdAt": "asc"},
    )
    return [map_leave_request(r) for r in rows]


async def get_balances_report(db: Prisma, year: int) -> list[LeaveBalanceOut]:
    rows = await db.leavebalance.find_many(
        where={"leaveYear": year},
        include={"leaveType": True, "employee": {"include": {"department": True}}},
        order={"employee": {"firstName": "asc"}},
    )
    return [_map_balance(r) for r in rows]


async def build_export_rows(db: Prisma, report_type: str, year: int) -> tuple[str, list[str], list[list[str]]]:
    if report_type == "monthly":
        data = await get_monthly_report(db, year)
        return (
            f"Monthly Leave Report ({year})",
            ["Month", "Total Requests", "Approved", "Rejected", "Pending", "Approved Days"],
            [
                [r.monthName, str(r.totalRequests), str(r.approvedRequests), str(r.rejectedRequests), str(r.pendingRequests), str(r.totalApprovedDays)]
                for r in data
            ],
        )
    if report_type == "annual":
        data = await get_annual_report(db)
        return (
            "Annual Leave Report",
            ["Year", "Total", "Approved", "Rejected", "Cancelled", "Pending", "Approved Days"],
            [
                [str(r.leaveYear), str(r.totalRequests), str(r.approvedRequests), str(r.rejectedRequests), str(r.cancelledRequests), str(r.pendingRequests), str(r.totalApprovedDays)]
                for r in data
            ],
        )
    if report_type == "department":
        data = await get_department_report(db, year)
        return (
            f"Department Leave Report ({year})",
            ["Code", "Department", "Employees", "Total Requests", "Approved", "Approved Days"],
            [
                [r.departmentCode, r.departmentName, str(r.employeeCount), str(r.totalRequests), str(r.approvedRequests), str(r.totalApprovedDays)]
                for r in data
            ],
        )
    if report_type == "leave-types":
        data = await get_leave_type_report(db, year)
        return (
            f"Leave Type Breakdown ({year})",
            ["Code", "Leave Type", "Total Requests", "Approved", "Approved Days"],
            [
                [r.leaveTypeCode, r.leaveTypeName, str(r.totalRequests), str(r.approvedRequests), str(r.totalApprovedDays)]
                for r in data
            ],
        )
    if report_type == "pending":
        data = await get_pending_report(db)
        return (
            "Pending Leave Requests Report",
            ["Employee", "Code", "Leave Type", "Start Date", "End Date", "Days", "Step"],
            [
                [
                    f"{r.employee.firstName} {r.employee.lastName}" if r.employee else "",
                    r.employee.employeeCode if r.employee else "",
                    r.leaveType.name if r.leaveType else "",
                    r.startDate.isoformat(),
                    r.endDate.isoformat(),
                    str(r.totalDays),
                    f"Step {r.currentApprovalStep}",
                ]
                for r in data
            ],
        )
    if report_type == "balances":
        data = await get_balances_report(db, year)
        return (
            f"Leave Balances Report ({year})",
            ["Employee", "Leave Type", "Allocated", "Carry Forward", "Adjustments", "Used", "Reserved", "Available"],
            [
                [
                    f"{r.employee.firstName} {r.employee.lastName}" if r.employee else "",
                    r.leaveType.name if r.leaveType else "",
                    str(r.allocatedDays),
                    str(r.carryForwardDays),
                    str(r.adjustmentDays),
                    str(r.usedDays),
                    str(r.pendingReservedDays),
                    str(r.availableDays),
                ]
                for r in data
            ],
        )
    # Default: employee report
    data = await get_employee_report(db, year)
    return (
        f"Employee Leave Report ({year})",
        ["Code", "Employee", "Department", "Total Requests", "Approved", "Approved Days", "Available Days"],
        [
            [r.employeeCode, r.employeeName, r.departmentName, str(r.totalRequests), str(r.approvedRequests), str(r.totalApprovedDays), str(r.totalAvailableDays)]
            for r in data
        ],
    )


def render_csv_bytes(headers: list[str], rows: list[list[str]]) -> bytes:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(headers)
    writer.writerows(rows)
    return buf.getvalue().encode("utf-8")


def render_pdf_bytes(title: str, headers: list[str], rows: list[list[str]]) -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=landscape(letter), topMargin=36, bottomMargin=36)
    styles = getSampleStyleSheet()
    elements = [
        Paragraph(f"<b>{title}</b>", styles["Title"]),
        Paragraph(f"Generated at {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}", styles["Normal"]),
        Spacer(1, 14),
    ]
    table_data = [headers] + (rows if rows else [["No records found"] + [""] * (len(headers) - 1)])
    table = Table(table_data, repeatRows=1)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E3A8A")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    elements.append(table)
    doc.build(elements)
    return buf.getvalue()
