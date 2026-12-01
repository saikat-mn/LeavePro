from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response

from app.api.deps import CurrentUser, require_hr_or_admin
from app.database.prisma import Prisma, get_db
from app.schemas.balance import LeaveBalanceOut
from app.schemas.common import ApiResponse
from app.schemas.leave import LeaveRequestOut
from app.schemas.report import (
    AnnualReportRow,
    DepartmentReportRow,
    EmployeeReportRow,
    LeaveTypeReportRow,
    MonthlyReportRow,
)
from app.services import report_service


router = APIRouter(prefix="/reports", tags=["Reports"])


@router.get("/monthly", response_model=ApiResponse[list[MonthlyReportRow]])
async def monthly_report(
    year: int = Query(2026, ge=2020, le=2100),
    _current_user: CurrentUser = Depends(require_hr_or_admin),
    db: Prisma = Depends(get_db),
):
    data = await report_service.get_monthly_report(db, year)
    return ApiResponse(data=data)


@router.get("/annual", response_model=ApiResponse[list[AnnualReportRow]])
async def annual_report(
    _current_user: CurrentUser = Depends(require_hr_or_admin),
    db: Prisma = Depends(get_db),
):
    data = await report_service.get_annual_report(db)
    return ApiResponse(data=data)


@router.get("/department", response_model=ApiResponse[list[DepartmentReportRow]])
async def department_report(
    year: int = Query(2026, ge=2020, le=2100),
    _current_user: CurrentUser = Depends(require_hr_or_admin),
    db: Prisma = Depends(get_db),
):
    data = await report_service.get_department_report(db, year)
    return ApiResponse(data=data)


@router.get("/employee", response_model=ApiResponse[list[EmployeeReportRow]])
async def employee_report(
    year: int = Query(2026, ge=2020, le=2100),
    _current_user: CurrentUser = Depends(require_hr_or_admin),
    db: Prisma = Depends(get_db),
):
    data = await report_service.get_employee_report(db, year)
    return ApiResponse(data=data)


@router.get("/leave-types", response_model=ApiResponse[list[LeaveTypeReportRow]])
async def leave_types_report(
    year: int = Query(2026, ge=2020, le=2100),
    _current_user: CurrentUser = Depends(require_hr_or_admin),
    db: Prisma = Depends(get_db),
):
    data = await report_service.get_leave_type_report(db, year)
    return ApiResponse(data=data)


@router.get("/pending", response_model=ApiResponse[list[LeaveRequestOut]])
async def pending_report(
    _current_user: CurrentUser = Depends(require_hr_or_admin),
    db: Prisma = Depends(get_db),
):
    data = await report_service.get_pending_report(db)
    return ApiResponse(data=data)


@router.get("/balances", response_model=ApiResponse[list[LeaveBalanceOut]])
async def balances_report(
    year: int = Query(2026, ge=2020, le=2100),
    _current_user: CurrentUser = Depends(require_hr_or_admin),
    db: Prisma = Depends(get_db),
):
    data = await report_service.get_balances_report(db, year)
    return ApiResponse(data=data)


@router.get("/export")
async def export_report(
    report: str = Query("employee", pattern="^(monthly|annual|department|employee|leave-types|pending|balances)$"),
    format: str = Query("csv", pattern="^(csv|pdf)$"),
    year: int = Query(2026, ge=2020, le=2100),
    _current_user: CurrentUser = Depends(require_hr_or_admin),
    db: Prisma = Depends(get_db),
):
    title, headers, rows = await report_service.build_export_rows(db, report, year)
    if format == "pdf":
        content = report_service.render_pdf_bytes(title, headers, rows)
        return Response(
            content=content,
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="olms_{report}_{year}.pdf"'},
        )
    content = report_service.render_csv_bytes(headers, rows)
    return Response(
        content=content,
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="olms_{report}_{year}.csv"'},
    )
