# Environment Reference — EduNova ERP backend

**Document:** Environment / Configuration Reference

**Program:** EduNova ERP

**Version:** 1.0

**Status:** APPROVED (RELEASE HARDENING PHASE 2 — P4)

**Applies To:** `backend/` (config source: `backend/app/core/config.py`)

---

# Purpose

Authoritative reference for every environment variable the backend reads.
The application uses `pydantic-settings` (`app/core/config.py`) with
`case_sensitive=False`, reading from the process environment first and then
from a `.env` file located in the current working directory (`backend/`).

A safe template is provided at `backend/.env.example` — **placeholders
only, no credentials or secrets**.

---

# Required variables

The application **fails to import** without these (no defaults exist):

| Variable | Example (placeholder) | Purpose |
|---|---|---|
| `DATABASE_URL` | `postgresql+psycopg://USER:PASSWORD@HOST:PORT/DBNAME` | Application PostgreSQL DSN (dialect `postgresql+psycopg`). |
| `TEST_DATABASE_URL` | `postgresql+psycopg://USER:PASSWORD@HOST:PORT/DBNAME_test` | Test-suite PostgreSQL DSN (the pytest root conftest creates/drops schema against it; required at import time). |
| `SECRET_KEY` | `<generate-a-long-random-string>` | HS256 JWT signing key. Generate per environment (`secrets.token_hex(32)`); never reuse dev values in production, never commit. |

# Optional variables (defaults)

| Variable | Default | Purpose |
|---|---|---|
| `APP_NAME` | `EduNova ERP` | Application display name (exposed by `GET /`). |
| `APP_VERSION` | `1.0.0` | Version string (exposed by `GET /`). |
| `DEBUG` | `True` | SQLAlchemy engine `echo` (SQL logging). Set `False` for production. |
| `ALGORITHM` | `HS256` | JWT signing algorithm. |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `30` | Access-token lifetime. |
| `REFRESH_TOKEN_EXPIRE_DAYS` | `7` | Refresh-token lifetime. |
| `JWT_ISSUER` | `EduNova` | JWT `iss` claim. |
| `JWT_AUDIENCE` | `EduNovaAPI` | JWT `aud` claim. |

---

# Database configuration

- Dialect: **PostgreSQL** via `postgresql+psycopg://` (psycopg 3, pinned in
  `requirements.txt`). SQLite is used only for unit/infrastructure tests.
- Schema is built **exclusively** by Alembic: `alembic upgrade head`
  (see `docs/operations/DEPLOYMENT_RUNBOOK.md` §3). The app never runs
  `create_all` at startup.
- The `TEST_DATABASE_URL` database must exist before `pytest tests/` runs;
  the test conftest creates/drops **tables** (not the database itself).
- `backend/alembic.ini` carries a development `sqlalchemy.url`; the
  migrations honor it unless overridden for throwaway verification runs.

# Application startup requirements

- Python 3.14, dependencies from `backend/requirements.txt`.
- The three required variables above present in the environment
  (or `backend/.env`).
- Start: `uvicorn app.main:app --host 0.0.0.0 --port 8000`.
- Liveness probe: `GET /health` → `200 {"status":"OK","database":"Configured"}`.

# Migration requirements

- `alembic upgrade head` against an empty database creates the full schema
  (single-head chain — verify with `alembic heads`).
- Order matters: **migrations → seed → start** (the seed reads the
  identity tables created by the migration chain).
- No schema migration may be introduced without the governing
  change-control process (ADR policy).

# Seed requirements

- `python scripts/seed_identity_roles.py` — canonical Identity RBAC
  baseline. Convergent and idempotent (RELEASE HARDENING PHASE 2): the
  baseline roles end at exactly 90 role-permission rows
  (super_admin 27 · School Admin 55 · Teacher 8).
- Runs ONLY against the `DATABASE_URL` database — never against a test
  database unless explicitly intended.

# Development vs production considerations

| Aspect | Development | Production |
|---|---|---|
| Config source | `backend/.env` (gitignored) | process environment (secrets manager, not files) |
| `SECRET_KEY` | local random value | fresh strong random value, rotated per environment |
| `DEBUG` | `True` (SQL echo) | `False` |
| Database | local PostgreSQL (or SQLite for unit tests) | dedicated PostgreSQL, migrated via Alembic |
| Seeding | `seed_identity_roles.py` re-run freely (idempotent) | explicit deploy step per runbook §4; verify 90 rows |
| Deploy | n/a | runbook sequence only; no container/orchestration exists in-repo |

# Hygiene

- `backend/.env` is gitignored (`# Environment` block of `.gitignore`).
- `backend/.env.example` contains placeholders ONLY — never credentials.
- There is no production environment today; every deploy target is either
  the dev database or a throwaway verification database.