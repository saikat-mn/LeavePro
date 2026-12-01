from decimal import Decimal
import pytest

from app.database.prisma import db
from tests.conftest import login_as


async def _get_leave_type_id(client, headers, code: str) -> str:
    resp = await client.get("/api/v1/leave-types", headers=headers)
    assert resp.status_code == 200
    for item in resp.json()["data"]["items"]:
        if item["code"] == code:
            return item["id"]
    raise AssertionError(f"Leave type {code} not found")


@pytest.mark.asyncio
async def test_duration_calculation_excludes_weekends_and_midweek_holiday(app_client):
    headers, _ = await login_as(app_client, "employee@leavepro.demo")
    # Dec 7 (Mon) - Dec 11 (Fri), 2026 has Dec 9 (Wed) Mid-Week Wellness Day holiday -> 4.00 days
    prev = await app_client.post(
        "/api/v1/leaves/preview",
        headers=headers,
        json={"startDate": "2026-12-07", "endDate": "2026-12-11", "dayPortion": "FULL"},
    )
    assert prev.status_code == 200
    data = prev.json()["data"]
    assert Decimal(data["totalDays"]) == Decimal("4.00")
    assert data["excludedHolidays"] == 1
    assert "Mid-Week Wellness Day" in data["holidayNames"]

    # Half day preview on a working day -> 0.50
    half = await app_client.post(
        "/api/v1/leaves/preview",
        headers=headers,
        json={"startDate": "2026-12-08", "endDate": "2026-12-08", "dayPortion": "FIRST_HALF"},
    )
    assert half.status_code == 200
    assert Decimal(half.json()["data"]["totalDays"]) == Decimal("0.50")


@pytest.mark.asyncio
async def test_leave_apply_reserves_balance_and_prevents_overlap_and_insufficient(app_client):
    headers, _ = await login_as(app_client, "employee@leavepro.demo")
    al_id = await _get_leave_type_id(app_client, headers, "AL")
    cl_id = await _get_leave_type_id(app_client, headers, "CL")

    # Check initial AL balance (seeded: 20 allocated + 2 carry - 2 used - 2 reserved = 18 available)
    bal_before = await app_client.get("/api/v1/balances/me", headers=headers)
    al_before = [b for b in bal_before.json()["data"] if b["leaveType"]["code"] == "AL"][0]
    assert Decimal(al_before["availableDays"]) == Decimal("18.00")

    # Apply 3 working days (2026-12-07 to 2026-12-10 -> Mon, Tue, [Wed holiday], Thu = 3.00)
    create_resp = await app_client.post(
        "/api/v1/leaves",
        headers=headers,
        json={
            "leaveTypeId": al_id,
            "startDate": "2026-12-07",
            "endDate": "2026-12-10",
            "dayPortion": "FULL",
            "reason": "Winter break",
        },
    )
    assert create_resp.status_code == 201, create_resp.text
    created = create_resp.json()["data"]
    assert Decimal(created["totalDays"]) == Decimal("3.00")
    assert created["status"] == "PENDING"

    # Available should drop from 18.00 to 15.00 and pendingReserved increase by 3.00
    bal_after = await app_client.get("/api/v1/balances/me", headers=headers)
    al_after = [b for b in bal_after.json()["data"] if b["leaveType"]["code"] == "AL"][0]
    assert Decimal(al_after["availableDays"]) == Decimal("15.00")
    assert Decimal(al_after["pendingReservedDays"]) == Decimal("5.00")

    # Overlapping / duplicate request should fail with 409
    overlap_resp = await app_client.post(
        "/api/v1/leaves",
        headers=headers,
        json={
            "leaveTypeId": cl_id,
            "startDate": "2026-12-08",
            "endDate": "2026-12-08",
            "dayPortion": "FULL",
            "reason": "Duplicate date",
        },
    )
    assert overlap_resp.status_code == 409

    # Start > End should fail
    invalid_dates = await app_client.post(
        "/api/v1/leaves",
        headers=headers,
        json={
            "leaveTypeId": cl_id,
            "startDate": "2026-12-20",
            "endDate": "2026-12-18",
            "dayPortion": "FULL",
            "reason": "Bad range",
        },
    )
    assert invalid_dates.status_code == 400

    # Weekend-only request (non-positive working duration) should fail
    weekend_req = await app_client.post(
        "/api/v1/leaves",
        headers=headers,
        json={
            "leaveTypeId": cl_id,
            "startDate": "2026-12-05",
            "endDate": "2026-12-06",
            "dayPortion": "FULL",
            "reason": "Weekend",
        },
    )
    assert weekend_req.status_code == 400

    # Insufficient balance: CL has 8 maxDaysPerYear and maxConsecutiveDays=3; let's test AL > 15 days
    # First adjust AL down to 1 day left
    hr_headers, _ = await login_as(app_client, "hr@leavepro.demo")
    emp_id = created["employeeId"]
    await app_client.post(
        "/api/v1/balances/adjust",
        headers=hr_headers,
        json={
            "employeeId": emp_id,
            "leaveTypeId": al_id,
            "leaveYear": 2026,
            "adjustmentDelta": -14.0,
            "reason": "Reduce for test",
        },
    )
    insuff = await app_client.post(
        "/api/v1/leaves",
        headers=headers,
        json={
            "leaveTypeId": al_id,
            "startDate": "2026-12-21",
            "endDate": "2026-12-22",
            "dayPortion": "FULL",
            "reason": "Needs 2 days but only 1 left",
        },
    )
    assert insuff.status_code == 400
    assert "Insufficient" in insuff.json()["error"]["message"]


@pytest.mark.asyncio
async def test_attachment_validation_and_authenticated_download(app_client):
    emp_headers, _ = await login_as(app_client, "employee@leavepro.demo")
    pl_id = await _get_leave_type_id(app_client, emp_headers, "PL")

    # Parental Leave requires document -> submitting without file fails
    no_file = await app_client.post(
        "/api/v1/leaves",
        headers=emp_headers,
        json={
            "leaveTypeId": pl_id,
            "startDate": "2026-12-21",
            "endDate": "2026-12-22",
            "dayPortion": "FULL",
            "reason": "Parental leave without doc",
        },
    )
    assert no_file.status_code == 400

    # Spoofed magic bytes (text claiming to be PDF) must fail
    bad_pdf = await app_client.post(
        "/api/v1/leaves",
        headers=emp_headers,
        data={
            "leaveTypeId": pl_id,
            "startDate": "2026-12-21",
            "endDate": "2026-12-22",
            "dayPortion": "FULL",
            "reason": "Parental leave spoofed file",
        },
        files={"attachment": ("fake.pdf", b"NOT_A_PDF_FILE", "application/pdf")},
    )
    assert bad_pdf.status_code == 400

    # Valid PDF succeeds and can be downloaded by owner & manager, but NOT by unrelated employee
    valid_pdf = await app_client.post(
        "/api/v1/leaves",
        headers=emp_headers,
        data={
            "leaveTypeId": pl_id,
            "startDate": "2026-12-21",
            "endDate": "2026-12-22",
            "dayPortion": "FULL",
            "reason": "Valid parental leave with PDF",
        },
        files={"attachment": ("cert.pdf", b"%PDF-1.4\n1 0 obj\n<<>>\nendobj\n", "application/pdf")},
    )
    assert valid_pdf.status_code == 201, valid_pdf.text
    req_id = valid_pdf.json()["data"]["id"]

    own_dl = await app_client.get(f"/api/v1/files/leave-requests/{req_id}/attachment", headers=emp_headers)
    assert own_dl.status_code == 200
    assert own_dl.content.startswith(b"%PDF-1.4")

    other_headers, _ = await login_as(app_client, "maya.patel@leavepro.demo")
    other_dl = await app_client.get(f"/api/v1/files/leave-requests/{req_id}/attachment", headers=other_headers)
    assert other_dl.status_code == 403


@pytest.mark.asyncio
async def test_cancellation_releases_pending_and_reverses_approved(app_client):
    emp_headers, _ = await login_as(app_client, "employee@leavepro.demo")
    mgr_headers, _ = await login_as(app_client, "manager@leavepro.demo")
    al_id = await _get_leave_type_id(app_client, emp_headers, "AL")

    # Apply 2 days (Dec 17-18, 2026)
    req = await app_client.post(
        "/api/v1/leaves",
        headers=emp_headers,
        json={
            "leaveTypeId": al_id,
            "startDate": "2026-12-17",
            "endDate": "2026-12-18",
            "dayPortion": "FULL",
            "reason": "Short trip",
        },
    )
    assert req.status_code == 201
    req_id = req.json()["data"]["id"]

    # Approve by manager -> usedDays increases by 2.00 (from 2.00 to 4.00)
    app_resp = await app_client.post(
        f"/api/v1/approvals/{req_id}/approve",
        headers=mgr_headers,
        json={"remarks": "Approved"},
    )
    assert app_resp.status_code == 200
    bal_after_app = await app_client.get("/api/v1/balances/me", headers=emp_headers)
    al_after_app = [b for b in bal_after_app.json()["data"] if b["leaveType"]["code"] == "AL"][0]
    assert Decimal(al_after_app["usedDays"]) == Decimal("4.00")

    # Cancel approved leave -> reverses usedDays back to 2.00
    cancel_resp = await app_client.post(
        f"/api/v1/leaves/{req_id}/cancel",
        headers=emp_headers,
        json={"reason": "Trip postponed"},
    )
    assert cancel_resp.status_code == 200
    assert cancel_resp.json()["data"]["status"] == "CANCELLED"

    bal_after_cancel = await app_client.get("/api/v1/balances/me", headers=emp_headers)
    al_after_cancel = [b for b in bal_after_cancel.json()["data"] if b["leaveType"]["code"] == "AL"][0]
    assert Decimal(al_after_cancel["usedDays"]) == Decimal("2.00")
    assert Decimal(al_after_cancel["availableDays"]) == Decimal("18.00")
