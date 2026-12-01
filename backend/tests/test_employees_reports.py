import pytest

from tests.conftest import login_as


@pytest.mark.asyncio
async def test_employee_crud_and_profile_update(app_client):
    hr_headers, _ = await login_as(app_client, "hr@leavepro.demo")

    depts = (await app_client.get("/api/v1/departments", headers=hr_headers)).json()["data"]["items"]
    desigs = (await app_client.get("/api/v1/designations", headers=hr_headers)).json()["data"]["items"]

    create_resp = await app_client.post(
        "/api/v1/employees",
        headers=hr_headers,
        json={
            "email": "new.hire@leavepro.demo",
            "password": "NewHirePass!2026",
            "role": "EMPLOYEE",
            "employeeCode": "EMP-0999",
            "firstName": "Zara",
            "lastName": "Khan",
            "dateOfJoining": "2026-11-01",
            "departmentId": depts[0]["id"],
            "designationId": desigs[0]["id"],
        },
    )
    assert create_resp.status_code == 201, create_resp.text
    new_emp = create_resp.json()["data"]
    assert new_emp["employeeCode"] == "EMP-0999"

    upd_resp = await app_client.put(
        f"/api/v1/employees/{new_emp['id']}",
        headers=hr_headers,
        json={"firstName": "Zara-Updated"},
    )
    assert upd_resp.status_code == 200
    assert upd_resp.json()["data"]["firstName"] == "Zara-Updated"

    # New employee can log in and update own profile
    new_headers, _ = await login_as(app_client, "new.hire@leavepro.demo", "NewHirePass!2026")
    prof = await app_client.put(
        "/api/v1/employees/me",
        headers=new_headers,
        json={"phone": "+1-555-7777"},
    )
    assert prof.status_code == 200
    assert prof.json()["data"]["phone"] == "+1-555-7777"


@pytest.mark.asyncio
async def test_reports_and_csv_pdf_exports(app_client):
    hr_headers, _ = await login_as(app_client, "hr@leavepro.demo")

    for ep in [
        "/api/v1/reports/monthly?year=2026",
        "/api/v1/reports/annual",
        "/api/v1/reports/department?year=2026",
        "/api/v1/reports/employee?year=2026",
        "/api/v1/reports/leave-types?year=2026",
        "/api/v1/reports/pending",
        "/api/v1/reports/balances?year=2026",
    ]:
        r = await app_client.get(ep, headers=hr_headers)
        assert r.status_code == 200, f"{ep} failed: {r.text}"

    csv_resp = await app_client.get("/api/v1/reports/export?report=employee&format=csv&year=2026", headers=hr_headers)
    assert csv_resp.status_code == 200
    assert "text/csv" in csv_resp.headers["content-type"]
    assert b"Employee" in csv_resp.content

    pdf_resp = await app_client.get("/api/v1/reports/export?report=department&format=pdf&year=2026", headers=hr_headers)
    assert pdf_resp.status_code == 200
    assert pdf_resp.headers["content-type"] == "application/pdf"
    assert pdf_resp.content.startswith(b"%PDF-")


@pytest.mark.asyncio
async def test_super_admin_settings_and_dashboards(app_client):
    admin_headers, _ = await login_as(app_client, "admin@leavepro.demo")
    hr_headers, _ = await login_as(app_client, "hr@leavepro.demo")
    mgr_headers, _ = await login_as(app_client, "manager@leavepro.demo")
    emp_headers, _ = await login_as(app_client, "employee@leavepro.demo")

    assert (await app_client.get("/api/v1/dashboard/employee", headers=emp_headers)).status_code == 200
    assert (await app_client.get("/api/v1/dashboard/manager", headers=mgr_headers)).status_code == 200
    assert (await app_client.get("/api/v1/dashboard/hr", headers=hr_headers)).status_code == 200
    assert (await app_client.get("/api/v1/dashboard/admin", headers=admin_headers)).status_code == 200

    # Only Super Admin can update org settings
    assert (
        await app_client.put(
            "/api/v1/settings/organization",
            headers=hr_headers,
            json={"organizationName": "Blocked"},
        )
    ).status_code == 403

    upd = await app_client.put(
        "/api/v1/settings/organization",
        headers=admin_headers,
        json={"organizationName": "LeavePro Global"},
    )
    assert upd.status_code == 200
    assert upd.json()["data"]["organizationName"] == "LeavePro Global"
