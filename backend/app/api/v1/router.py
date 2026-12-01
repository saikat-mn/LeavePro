from fastapi import APIRouter

from app.api.v1 import (
    approvals,
    audit_logs,
    auth,
    balances,
    dashboard,
    departments,
    designations,
    employees,
    files,
    holidays,
    leave_policies,
    leave_types,
    leaves,
    notifications,
    reports,
    settings,
    users,
)


api_v1_router = APIRouter(prefix="/api/v1")

api_v1_router.include_router(auth.router)
api_v1_router.include_router(employees.router)
api_v1_router.include_router(users.router)
api_v1_router.include_router(departments.router)
api_v1_router.include_router(designations.router)
api_v1_router.include_router(leave_types.router)
api_v1_router.include_router(leave_policies.router)
api_v1_router.include_router(leaves.router)
api_v1_router.include_router(approvals.router)
api_v1_router.include_router(balances.router)
api_v1_router.include_router(holidays.router)
api_v1_router.include_router(notifications.router)
api_v1_router.include_router(reports.router)
api_v1_router.include_router(audit_logs.router)
api_v1_router.include_router(files.router)
api_v1_router.include_router(settings.router)
api_v1_router.include_router(dashboard.router)
