# Deployment Runbook — EduNova ERP

**Document:** Deployment Operational Runbook

**Program:** EduNova ERP

**Version:** 1.0

**Status:** APPROVED (RELEASE HARDENING PHASE 2 — P3)

**Applies To:** backend (`backend/`) — the only deployable runtime today

---

# Purpose

This runbook documents the **actual supported deployment sequence** for the
EduNova ERP backend: environment preparation → database availability →
Alembic migration → canonical RBAC seed → application startup → health
verification, plus failure/rollback handling.

It documents what exists in this repository today. There is **no
Docker/Kubernetes pipeline, no container image build, no orchestration
platform, and no production environment** — this runbook is the operator
sequence for provisioning a database-backed instance from source.

Related documents:

- `docs/git/RELEASE_PROCESS.md` — release gates, tags, GitHub releases
  (release *process*, not runtime deployment)
- `docs/operations/authentication-runbook.md` — Identity auth subsystem
  operations
- `docs/operations/ENVIRONMENT.md` — environment variables and
  configuration reference
- `docs/operations/BACKUP_RESTORE_AND_OUTBOX.md` — backups, restore drill,
  outbox worker and monitoring
- `backend/scripts/seed_identity_roles.py` — canonical RBAC seed
  (convergent/idempotent)

---

# 1. Environment Preparation

## 1.1 Source and runtime

- Python **3.14** (the certified runtime).
- Dependencies are pinned in `backend/requirements.txt` (alembic,
  SQLAlchemy, FastAPI, psycopg, uvicorn, …).

```bash
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## 1.2 Configuration

All configuration comes from environment variables (see
`docs/operations/ENVIRONMENT.md`). The application reads them via
`app/core/config.py` (`pydantic-settings`); a `.env` file in `backend/` is
honored for local development but a deployment should pass real
environment variables.

Required variables (the application refuses to start without them):

| Variable | Purpose |
|---|---|
| `DATABASE_URL` | Application PostgreSQL DSN (`postgresql+psycopg://…`) |
| `TEST_DATABASE_URL` | Test PostgreSQL DSN (required at import time; not used at runtime) |
| `SECRET_KEY` | JWT signing key — generate a strong random value; never reuse dev values |

Optional variables and their defaults are listed in ENVIRONMENT.md.

## 1.3 Preflight

```bash
# From backend/
python -c "import app; print('Build OK')"
alembic heads        # must print exactly ONE revision
```

---

# 2. Database Availability

The application requires a reachable PostgreSQL server with a database the
`DATABASE_URL` user can `CREATE` schema objects in (the migration chain
creates all tables).

- The migrations use `alembic upgrade head` and are **the only sanctioned
  way** to build the schema. The application performs no
  `create_all` at startup — schema creation is an explicit operator step.
- Connection string dialect: `postgresql+psycopg://user:password@host:port/dbname`.

Verify reachability:

```bash
python -c "import psycopg; c = psycopg.connect('$DATABASE_URL', connect_timeout=5); print(c.execute('select 1').fetchone()); c.close()"
```

---

# 3. Alembic Migration

```bash
cd backend
alembic upgrade head
alembic current        # must print the single head revision id
```

- The chain currently has a single head; `alembic heads` must list exactly
  one revision (`a98ef970128f` at the time of writing).
- Never point `alembic upgrade` at a database with uncommitted schema drift;
  the chain is additive-only by policy (ADR-021 Core Domain freeze).

# 4. Canonical RBAC Seed

```bash
cd backend
python scripts/seed_identity_roles.py
```

The seed (`scripts/seed_identity_roles.py`) is the **canonical source of
truth** for the baseline Identity RBAC:

- **Convergent** (RELEASE HARDENING PHASE 2): it adds missing canonical
  permissions AND prunes obsolete rows (`students.delete`, `subjects.delete`
  and any other code absent from the canonical matrix for a baseline role).
- **Idempotent**: re-running against canonical state changes nothing.
- **Non-destructive by scope**: only the three baseline roles
  (`super_admin` 27 codes, `School Admin` 55, `Teacher` 8 — 90 rows) are
  reconciled; role attributes and any non-baseline roles are untouched.
- `teachers.delete` is canonical and is preserved.

Expected output on a canonical database — no permission add/prune lines:

```
✓ Role 'super_admin' ready
✓ Role 'School Admin' ready
✓ Role 'Teacher' ready
Done.
```

Verify the canonical state:

```bash
python -c "
import psycopg
c = psycopg.connect('$DATABASE_URL')
print('role_permission rows:', c.execute('select count(*) from identity_role_permissions').fetchone()[0])
c.close()
"
# must print 90
```

---

# 5. Application Startup

```bash
cd backend
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

- The application performs **no startup seed** (by design — seeding is an
  explicit operator step, Section 4).
- No reverse proxy / TLS / process supervision is configured in this
  repository; those are deployment-vehicle decisions outside this runbook
  (no such infrastructure exists today).

# 6. Health Verification

```bash
curl -fsS http://localhost:8000/health
# {"status":"OK","database":"Configured"}
```

`GET /health` (`app/main.py`) is L2-style probe endpoint (process + config
liveness). It returns HTTP 200 with `{"status": "OK", "database":
"Configured"}` — it verifies the process serves requests; it does NOT open a
database connection. Deep DB connectivity is verifiable with the Section 2
psycopg probe or a business endpoint call.

# 7. Rollback / Failure Handling

| Failure | Handling |
|---|---|
| `alembic upgrade head` fails | Fix is stop-and-inspect: correct the environment (DB reachability, credentials, free disk) and re-run. Migrations are transactional per revision (Alembic default) — a failed revision leaves the DB at the previous revision. |
| Seed fails / interrupted | Safe to re-run — the seed is idempotent and convergent; a partial run converges on the next run. |
| Application fails to start (missing env) | `pydantic-settings` reports the missing variable at import time; set it per ENVIRONMENT.md and restart. |
| Runtime regression after upgrade | No automated rollback vehicle exists in this repository. The supported recovery is: stop the app → restore the pre-deploy database backup → `alembic downgrade -1` (only when the DB was restored to the previous revision's schema) → start the previous application version. |
| Stale permissions found post-deploy | Run the canonical seed (Section 4) — it converges the baseline roles to the canonical 90-row matrix. |

**Backups:** take a verified archive before any deployment against a
non-throwaway database: `python scripts/backup_db.py backups --label predeploy`
(creates a SHA-256 sidecar and checks archive integrity; works with only the
postgres container, no host client tools). Restore with
`python scripts/restore_db.py <archive>`; full procedure, scheduling and the
restore drill are in `docs/operations/BACKUP_RESTORE_AND_OUTBOX.md`.
"Throwaway" databases (CI, smoke tests) never need rollback — they are
dropped after use.

---

# Deployment Checklist (single page)

```text
[ ] environment variables set (DATABASE_URL, TEST_DATABASE_URL, SECRET_KEY)
[ ] PostgreSQL reachable
[ ] alembic heads → single head
[ ] alembic upgrade head && alembic current == head
[ ] python scripts/seed_identity_roles.py → role_permission rows == 90
[ ] uvicorn app.main:app started
[ ] GET /health → 200 {"status":"OK","database":"Configured"}
```

*This runbook documents the repository's actual capability. No Docker,
Kubernetes, container registry, or CI deploy pipeline exists — those are
future deployment-vehicle decisions and were intentionally NOT invented
here.*