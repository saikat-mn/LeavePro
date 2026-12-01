import os
import sys
from pathlib import Path

# Point DATABASE_URL to TEST_DATABASE_URL before importing app modules
BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

test_db_url = os.environ.get("TEST_DATABASE_URL")
if not test_db_url:
    raise RuntimeError(
        "TEST_DATABASE_URL must be set to a separate test database/schema before running pytest."
    )

os.environ["DATABASE_URL"] = test_db_url
os.environ.setdefault("SEED_PASSWORD", "TestSeedPass!2026")
os.environ["COOKIE_SECURE"] = "false"
os.environ["UPLOAD_DIR"] = str(BACKEND_DIR / "tests" / ".test_uploads")

import shutil
import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from app.core.config import get_settings
from app.database.prisma import db
from app.database.seed import seed_database
from app.main import create_app
from app.services.auth_service import reset_rate_limiter_for_tests


get_settings.cache_clear()


async def _truncate_all_tables() -> None:
    if not db.is_connected():
        await db.connect()
    await db.execute_raw(
        '''
        TRUNCATE TABLE
            "AuditLog",
            "Notification",
            "RefreshToken",
            "Approval",
            "LeaveBalanceTransaction",
            "LeaveRequest",
            "LeaveBalance",
            "LeavePolicy",
            "LeaveType",
            "Holiday",
            "Employee",
            "Designation",
            "Department",
            "User",
            "OrganizationSettings"
        RESTART IDENTITY CASCADE
        '''
    )


@pytest_asyncio.fixture(scope="session", autouse=True)
async def prisma_session_lifecycle():
    if not db.is_connected():
        await db.connect()
    yield
    if db.is_connected():
        await db.disconnect()


@pytest_asyncio.fixture(scope="function")
async def app_client():
    """Freshly reset and seeded test database + AsyncClient per test function."""
    reset_rate_limiter_for_tests()
    await _truncate_all_tables()
    await seed_database(manage_connection=False)

    app = create_app()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as client:
        yield client

    upload_dir = BACKEND_DIR / "tests" / ".test_uploads"
    if upload_dir.exists():
        shutil.rmtree(upload_dir, ignore_errors=True)


async def login_as(client: AsyncClient, email: str, password: str | None = None) -> tuple[dict[str, str], dict]:
    pw = password or os.environ["SEED_PASSWORD"]
    resp = await client.post("/api/v1/auth/login", json={"email": email, "password": pw})
    assert resp.status_code == 200, resp.text
    body = resp.json()["data"]
    headers = {"Authorization": f"Bearer {body['accessToken']}"}
    return headers, body
