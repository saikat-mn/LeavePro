import asyncio
from decimal import Decimal
import pytest

from app.database.prisma import db
from tests.conftest import login_as


@pytest.mark.asyncio
async def test_manager_approve_reject_and_self_and_hierarchy_isolation(app_client):
    emp_headers, _ = await login_as(app_client, "employee@leavepro.demo")
    mgr_headers, _ = await login_as(app_client, "manager@leavepro.demo")
    other_mgr_headers, _ = await login_as(app_client, "prod.manager@leavepro.demo")

    # Liam's seeded pending request (Dec 14-15, 2026)
    my_reqs = await app_client.get("/api/v1/leaves/my-requests?status=PENDING", headers=emp_headers)
    liam_req_id = my_reqs.json()["data"]["items"][0]["id"]

    # Another department manager (Sophia) CANNOT approve Liam's leave
    outside_resp = await app_client.post(
        f"/api/v1/approvals/{liam_req_id}/approve",
        headers=other_mgr_headers,
        json={"remarks": "Unauthorized try"},
    )
    assert outside_resp.status_code == 403

    # Manager Marcus rejects Priya's seeded Sick Leave (requires non-empty remarks)
    pending_mgr = await app_client.get("/api/v1/approvals/pending", headers=mgr_headers)
    priya_req = [r for r in pending_mgr.json()["data"]["items"] if r["employee"]["firstName"] == "Priya"][0]

    bad_reject = await app_client.post(
        f"/api/v1/approvals/{priya_req['id']}/reject",
        headers=mgr_headers,
        json={"remarks": ""},
    )
    assert bad_reject.status_code == 422

    good_reject = await app_client.post(
        f"/api/v1/approvals/{priya_req['id']}/reject",
        headers=mgr_headers,
        json={"remarks": "Critical release day, please reschedule"},
    )
    assert good_reject.status_code == 200
    assert good_reject.json()["data"]["status"] == "REJECTED"

    # Manager applies own leave -> cannot self-approve
    lts = await app_client.get("/api/v1/leave-types", headers=mgr_headers)
    cl_id = [t["id"] for t in lts.json()["data"]["items"] if t["code"] == "CL"][0]
    mgr_leave = await app_client.post(
        "/api/v1/leaves",
        headers=mgr_headers,
        json={
            "leaveTypeId": cl_id,
            "startDate": "2026-12-16",
            "endDate": "2026-12-16",
            "dayPortion": "FULL",
            "reason": "Manager personal errand",
        },
    )
    assert mgr_leave.status_code == 201
    self_app = await app_client.post(
        f"/api/v1/approvals/{mgr_leave.json()['data']['id']}/approve",
        headers=mgr_headers,
        json={"remarks": "Self approve"},
    )
    assert self_app.status_code == 403


@pytest.mark.asyncio
async def test_multi_level_hr_approval_and_notifications(app_client):
    hr_headers, _ = await login_as(app_client, "hr@leavepro.demo")
    noah_headers, _ = await login_as(app_client, "noah.kim@leavepro.demo")

    # Seeded request #6 is Noah's 5-day AL at currentApprovalStep=2 (Manager approved, waiting HR)
    pending_hr = await app_client.get("/api/v1/approvals/pending", headers=hr_headers)
    assert pending_hr.status_code == 200
    noah_reqs = [r for r in pending_hr.json()["data"]["items"] if r["employee"]["firstName"] == "Noah"]
    assert len(noah_reqs) == 1
    req_id = noah_reqs[0]["id"]

    # HR approves step 2 -> finalizes request, deducts balance, creates notification
    hr_app = await app_client.post(
        f"/api/v1/approvals/{req_id}/approve",
        headers=hr_headers,
        json={"remarks": "HR verified balance and holiday rules"},
    )
    assert hr_app.status_code == 200
    assert hr_app.json()["data"]["status"] == "APPROVED"

    noah_bal = await app_client.get("/api/v1/balances/me", headers=noah_headers)
    al = [b for b in noah_bal.json()["data"] if b["leaveType"]["code"] == "AL"][0]
    assert Decimal(al["usedDays"]) == Decimal("5.00")
    assert Decimal(al["pendingReservedDays"]) == Decimal("0.00")

    notifs = await app_client.get("/api/v1/notifications", headers=noah_headers)
    assert any("Approved" in n["title"] for n in notifs.json()["data"]["items"])


@pytest.mark.asyncio
async def test_concurrent_double_approval_prevented(app_client):
    emp_headers, _ = await login_as(app_client, "employee@leavepro.demo")
    mgr_headers, _ = await login_as(app_client, "manager@leavepro.demo")

    my_reqs = await app_client.get("/api/v1/leaves/my-requests?status=PENDING", headers=emp_headers)
    liam_req_id = my_reqs.json()["data"]["items"][0]["id"]

    # Fire two concurrent approvals for the same step
    res1, res2 = await asyncio.gather(
        app_client.post(f"/api/v1/approvals/{liam_req_id}/approve", headers=mgr_headers, json={"remarks": "First"}),
        app_client.post(f"/api/v1/approvals/{liam_req_id}/approve", headers=mgr_headers, json={"remarks": "Second"}),
    )
    statuses = sorted([res1.status_code, res2.status_code])
    assert statuses == [200, 409]

    # Balance must be deducted ONCE (2.00 prior used + 2.00 now = 4.00)
    bal = await app_client.get("/api/v1/balances/me", headers=emp_headers)
    al = [b for b in bal.json()["data"] if b["leaveType"]["code"] == "AL"][0]
    assert Decimal(al["usedDays"]) == Decimal("4.00")
    assert Decimal(al["pendingReservedDays"]) == Decimal("0.00")


@pytest.mark.asyncio
async def test_rbac_and_employee_data_isolation(app_client):
    emp_headers, _ = await login_as(app_client, "employee@leavepro.demo")
    priya_headers, _ = await login_as(app_client, "priya.nair@leavepro.demo")
    hr_headers, _ = await login_as(app_client, "hr@leavepro.demo")

    # Employee cannot access HR/Admin endpoints
    assert (await app_client.get("/api/v1/employees", headers=emp_headers)).status_code == 403
    assert (await app_client.get("/api/v1/approvals/pending", headers=emp_headers)).status_code == 403
    assert (await app_client.get("/api/v1/audit-logs", headers=emp_headers)).status_code == 403
    assert (await app_client.get("/api/v1/users", headers=emp_headers)).status_code == 403
    assert (await app_client.get("/api/v1/users", headers=hr_headers)).status_code == 403

    # Employee cannot view another employee's leave request
    priya_reqs = await app_client.get("/api/v1/leaves/my-requests", headers=priya_headers)
    priya_req_id = priya_reqs.json()["data"]["items"][0]["id"]
    iso_resp = await app_client.get(f"/api/v1/leaves/{priya_req_id}", headers=emp_headers)
    assert iso_resp.status_code == 403


@pytest.mark.asyncio
async def test_transaction_rollback_leaves_db_unchanged(app_client):
    emp_headers, _ = await login_as(app_client, "employee@leavepro.demo")
    bal_before = await app_client.get("/api/v1/balances/me", headers=emp_headers)
    al_before = [b for b in bal_before.json()["data"] if b["leaveType"]["code"] == "AL"][0]

    try:
        async with db.tx() as tx:
            await tx.leavebalance.update(
                where={"id": al_before["id"]},
                data={"adjustmentDays": Decimal("10.00")},
            )
            raise RuntimeError("Simulated transaction failure")
    except RuntimeError:
        pass

    bal_after = await app_client.get("/api/v1/balances/me", headers=emp_headers)
    al_after = [b for b in bal_after.json()["data"] if b["leaveType"]["code"] == "AL"][0]
    assert Decimal(al_after["adjustmentDays"]) == Decimal(al_before["adjustmentDays"])
