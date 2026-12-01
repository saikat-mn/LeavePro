import pytest

from app.core.security import hash_token
from app.database.prisma import db
from tests.conftest import login_as


@pytest.mark.asyncio
async def test_login_success_and_me(app_client):
    headers, data = await login_as(app_client, "employee@leavepro.demo")
    assert data["user"]["email"] == "employee@leavepro.demo"
    assert data["user"]["role"] == "EMPLOYEE"
    assert data["csrfToken"]

    me_resp = await app_client.get("/api/v1/auth/me", headers=headers)
    assert me_resp.status_code == 200
    assert me_resp.json()["data"]["employee"]["employeeCode"] == "EMP-0005"


@pytest.mark.asyncio
async def test_invalid_login_and_lockout(app_client):
    for _ in range(4):
        resp = await app_client.post(
            "/api/v1/auth/login",
            json={"email": "employee@leavepro.demo", "password": "WrongPassword123"},
        )
        assert resp.status_code == 401

    locked_resp = await app_client.post(
        "/api/v1/auth/login",
        json={"email": "employee@leavepro.demo", "password": "WrongPassword123"},
    )
    assert locked_resp.status_code == 429


@pytest.mark.asyncio
async def test_refresh_token_rotation_csrf_and_reuse_detection(app_client):
    _, login_data = await login_as(app_client, "employee@leavepro.demo")
    csrf = login_data["csrfToken"]
    old_refresh_cookie = app_client.cookies.get("olms_refresh_token")
    assert old_refresh_cookie

    # Missing CSRF header should fail
    no_csrf = await app_client.post("/api/v1/auth/refresh")
    assert no_csrf.status_code == 403

    # Valid refresh rotates token
    ref_resp = await app_client.post("/api/v1/auth/refresh", headers={"x-csrf-token": csrf})
    assert ref_resp.status_code == 200
    new_csrf = ref_resp.json()["data"]["csrfToken"]
    new_refresh_cookie = app_client.cookies.get("olms_refresh_token")
    assert new_refresh_cookie != old_refresh_cookie

    # Reuse of old token should be rejected and invalidate the token family
    app_client.cookies.set("olms_refresh_token", old_refresh_cookie)
    app_client.cookies.set("olms_csrf_token", new_csrf)
    reuse_resp = await app_client.post("/api/v1/auth/refresh", headers={"x-csrf-token": new_csrf})
    assert reuse_resp.status_code == 401

    # Even the previously rotated token in the same family is now revoked
    app_client.cookies.set("olms_refresh_token", new_refresh_cookie)
    after_reuse = await app_client.post("/api/v1/auth/refresh", headers={"x-csrf-token": new_csrf})
    assert after_reuse.status_code == 401


@pytest.mark.asyncio
async def test_forgot_and_reset_password(app_client):
    forgot = await app_client.post(
        "/api/v1/auth/forgot-password",
        json={"email": "employee@leavepro.demo"},
    )
    assert forgot.status_code == 200

    # Set a known reset token hash directly on user to verify reset endpoint end-to-end
    raw_token = "test-reset-token-1234567890"
    user = await db.user.find_unique(where={"email": "employee@leavepro.demo"})
    await db.user.update(
        where={"id": user.id},
        data={"passwordResetTokenHash": hash_token(raw_token)},
    )

    reset = await app_client.post(
        "/api/v1/auth/reset-password",
        json={"token": raw_token, "newPassword": "NewStrongPassword!99"},
    )
    assert reset.status_code == 200

    _, new_login = await login_as(app_client, "employee@leavepro.demo", "NewStrongPassword!99")
    assert new_login["user"]["email"] == "employee@leavepro.demo"


@pytest.mark.asyncio
async def test_deactivated_account_cannot_login(app_client):
    hr_headers, _ = await login_as(app_client, "hr@leavepro.demo")
    emps = await app_client.get("/api/v1/employees?search=Liam", headers=hr_headers)
    liam_id = emps.json()["data"]["items"][0]["id"]

    deact = await app_client.patch(
        f"/api/v1/employees/{liam_id}/status",
        headers=hr_headers,
        json={"isActive": False},
    )
    assert deact.status_code == 200

    login_attempt = await app_client.post(
        "/api/v1/auth/login",
        json={"email": "employee@leavepro.demo", "password": "TestSeedPass!2026"},
    )
    assert login_attempt.status_code == 403
