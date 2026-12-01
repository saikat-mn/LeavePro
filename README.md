# LeavePro — Online Leave Management System (OLMS)

Full-stack Online Leave Management System built with **FastAPI**, **Prisma Client Python (`prisma-client-py`)**, **PostgreSQL**, **React + TypeScript + Vite**, **Tailwind CSS**, **TanStack Query**, **React Hook Form + Zod**, and **Recharts**.

---

## Architecture & Tech Stack

- **Backend (`backend/`)**: Python 3.11+, FastAPI, Pydantic v2, Argon2 (`argon2-cffi`), PyJWT (15-min access token + rotating HttpOnly/SameSite refresh token cookie + CSRF double-submit protection), ReportLab (PDF export).
- **Database**: PostgreSQL via **Prisma Client Python (`prisma==0.15.0`)** only.
- **Frontend (`frontend/`)**: React 18, TypeScript, Vite, Tailwind CSS, React Router v6, Axios (with silent 401 token refresh), TanStack Query, React Hook Form + Zod, Recharts, Lucide React, Inter font.

---

## Prerequisites

- Python 3.11+
- Node.js 20+ and npm
- PostgreSQL database (`DATABASE_URL` configured in `backend/.env`, `TEST_DATABASE_URL` for isolated test runs)

---

## Quick Start (Local Development)

### 1. Backend Setup

```bash
cd backend
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# macOS/Linux:
# source .venv/bin/activate

pip install -r requirements.txt
```

Configure `backend/.env` (copy from `backend/.env.example` and fill in `DATABASE_URL`, `TEST_DATABASE_URL`, `JWT_SECRET_KEY`, `CSRF_SECRET_KEY`, and `SEED_PASSWORD`).

Generate Prisma Client, push schema, and run the idempotent seed:

```bash
prisma generate
prisma db push
python -m app.database.seed
```

Run the backend server on port `8000`:

```bash
uvicorn app.main:app --reload --port 8000
```

- Swagger UI: `http://localhost:8000/docs`
- Health check: `http://localhost:8000/health`

### 2. Frontend Setup

```bash
cd frontend
npm install
```

Copy `frontend/.env.example` to `frontend/.env` if customizing `VITE_API_BASE_URL` (defaults to `http://localhost:8000/api/v1`).

Run the frontend dev server on port `5173`:

```bash
# Note for Windows PowerShell if script execution is restricted:
# Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
npm run dev
```

Open `http://localhost:5173` in your browser.

---

## Seeded Demo Accounts

The seed script creates accounts using the password configured in `SEED_PASSWORD` (in `backend/.env`):

- **Super Admin**: `admin@leavepro.demo`
- **HR Admin**: `hr@leavepro.demo`
- **Manager**: `manager@leavepro.demo`
- **Employee**: `employee@leavepro.demo`

Re-running `python -m app.database.seed` is idempotent and safe.

---

## Running Tests

### Backend Tests (`pytest`)

Backend tests run against `TEST_DATABASE_URL` (separate database/schema — never the main database):

```bash
cd backend
pytest
```

### Frontend Tests (`Vitest + React Testing Library`)

```bash
cd frontend
npm test
```

### Production Frontend Type-Check & Build

```bash
cd frontend
npm run build
```

---

## Docker Usage

Run frontend + backend using `backend/.env`:

```bash
docker compose up --build
```

Run with the optional local PostgreSQL container profile:

```bash
docker compose --profile local-db up --build
```

- Frontend: `http://localhost:5173`
- Backend: `http://localhost:8000`

---

## Compatibility Notes (`prisma-client-py`)

- `prisma==0.15.0` (`prisma-client-py`) works with PostgreSQL over SSL (`sslmode=require`), `Decimal(5, 2)` fields, enums, and `client.tx()` interactive transactions.
- Row-level locking during concurrent leave approvals/cancellations is implemented inside `client.tx()` using `query_raw` (`SELECT id FROM leave_requests WHERE id = $1::uuid FOR UPDATE`) to prevent double approvals and race conditions on leave balances.
- For optional fields on models like `AuditLog`, fields with `None` values are omitted from the `create` payload dict to satisfy Prisma Python's generated TypedDict input validation.

---

## Assumptions & Production Notes

- **Password Reset / Email**: If `SMTP_HOST` is blank, password reset links and notification emails log cleanly to the server console without failing requests or transactions.
- **File Uploads**: Attachments (PDF/JPG/PNG) are validated by MIME type and magic bytes, stored with random UUID filenames in `backend/uploads/` (outside static web paths), and served only via authenticated permission-checked `/api/v1/files/...` endpoints.
- **Production Security**: Set `COOKIE_SECURE=true`, `COOKIE_SAMESITE=lax` (or `none` over HTTPS cross-origin), strong random `JWT_SECRET_KEY` and `CSRF_SECRET_KEY`, and restrict `FRONTEND_URL` to your production origin(s).
