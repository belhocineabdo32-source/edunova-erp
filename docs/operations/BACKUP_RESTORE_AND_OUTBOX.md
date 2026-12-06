# Backup, Restore and Outbox Operations — EduNova ERP

**Status:** OPERATIONAL GUIDE (pilot scope)
**Applies to:** `backend/scripts/*` and the pilot compose stack
**Scope limit:** pilot-grade local operations. There is **no** production
environment, no WAL archiving, no off-host replication and no DR claim
beyond what is written here.

---

## 1. Backup (`backend/scripts/backup_db.py`)

Creates a verified `pg_dump -Fc` archive of the application database.

- **No PostgreSQL client tools required on the host.** When `pg_dump` is
  not on `PATH`, the archive is streamed out of the running postgres
  container (`docker exec` + binary-safe stdout). Never use PowerShell
  `>` to capture a dump — it corrupts the archive.
- Every run writes a `.sha256` sidecar (sha256sum-compatible) and checks
  the archive with `pg_restore --list`.

```bash
cd backend
python scripts/backup_db.py backups                       # manual
python scripts/backup_db.py backups --label daily --retention-days 14
python scripts/backup_db.py backups --container edunova-postgres
```

Output:

```
✅ Backup created: backups/edunova_pilot_daily_20261206T090000Z.dump (405043 bytes)
   SHA-256: <hex>
   Sidecar: backups/edunova_pilot_daily_20261206T090000Z.dump.sha256
   Integrity check: OK (569 TOC entries)
```

Environment: `DATABASE_URL` (falls back to `backend/.env` via the app
settings), `EDUNOVA_PG_CONTAINER` (default `edunova-postgres`).

### Scheduling

**Linux (cron, daily 02:00, 14-day retention):**

```cron
0 2 * * * cd /srv/edunova/backend && .venv/bin/python scripts/backup_db.py backups --label daily --retention-days 14 >> /var/log/edunova-backup.log 2>&1
```

**Windows (Task Scheduler, daily 02:00):**

```powershell
schtasks /Create /TN "EduNova Backup" /SC DAILY /ST 02:00 ^
  /TR "cmd /c cd /d C:\edunova\backend && .venv\Scripts\python.exe scripts\backup_db.py backups --label daily --retention-days 14"
```

Retention prunes only archives matching the same label; copy archives
off-host for durability (`backups/` is git-ignored by design).

---

## 2. Restore / restore drill (`backend/scripts/restore_db.py`)

Verification-first: if a `.sha256` sidecar exists it must match before
anything is written.

```bash
cd backend
# Drill (safe target): restore into a scratch database, compare counts, drop it
python scripts/restore_db.py backups/<file>.dump --target-db edunova_restore_check
```

Target database resolution:

1. `--target-db`, else
2. `RESTORE_DATABASE_URL`, else
3. `DATABASE_URL` (app database — the script prints a warning).

The script uses native `pg_restore` when available, else
`docker exec -i <container> pg_restore`. `--no-clean` keeps existing
objects; default drops them first.

### Restore drill procedure (run monthly or before any migration)

1. Take a fresh backup (§1) and note its SHA-256.
2. Create an empty scratch DB (`createdb edunova_restore_check`).
3. Restore into it with `--target-db edunova_restore_check`.
4. Compare row counts against the source for the business tables:
   `financial_contracts`, `invoices`, `payments`, `refunds`, `students`,
   `groups`, `enrollments`, `users`, `outbox_entries`, plus
   `alembic_version`.
5. Drop the scratch DB.

Expected: identical counts and the same `alembic_version`. A mismatch is
an incident — stop and escalate; do not restore over the app database.

### Actual recovery (runbook §7)

1. Stop the app.
2. Restore the chosen archive into the app database.
3. `alembic downgrade -1` only when the archive predates the current
   revision's schema.
4. Start the previous application version.

---

## 3. Outbox worker (`backend/scripts/outbox_worker.py`)

Producers commit outbox facts atomically with business state (I-001).
The worker is the missing drain: it publishes PENDING facts and marks
them PUBLISHED, so FAILED rows become meaningful and the queue does not
grow silently.

**Deferred event types** — `PaymentRecorded` and `AttendanceRecorded` —
are **skipped and left PENDING on purpose**. They feed the S6 / I-003
Enrollment integration that is closed by owner decision; the payment
resolver is still a stub returning 8 lessons, and no entitlement API/UI
exists. The worker registers **no** cross-BC consumer.

```bash
cd backend
python -m scripts.outbox_worker --once          # single pass (cron/CI)
python -m scripts.outbox_worker --interval 15   # daemon
```

Exit codes: `0` healthy, `1` FAILED rows or a tenant drain errored.

One pass drains up to `--batch-size` (default 100) facts per tenant; run the
daemon (15s interval) or schedule `--once` frequently enough for the
expected payment volume.

Run **one** worker instance per database. There is no row-level claim
(`SKIP LOCKED`); concurrency safety comes from the inbox idempotency for
cross-BC consumers (none are registered today) and from the fact that
deferred types are never routed.

**Pilot compose (opt-in profile — default `up` is unchanged):**

```bash
docker compose --profile worker up -d outbox-worker
```

### Where the worker must not run

- Do **not** call `configure_cross_bc_router()` at startup. It registers
  `PaymentRecordedConsumer` and `AttendanceFactConsumer`, which would
  activate the deferred entitlement path with the stub resolver.
- Do **not** mark deferred rows PUBLISHED manually: a future authorized
  S6 backfill decision needs the backlog intact.

---

## 4. Monitoring (`backend/scripts/outbox_status.py`)

Read-only probe. Kinds of rows are classified:

| Bucket | Meaning | Probe result |
|---|---|---|
| deferred PENDING (`PaymentRecorded`, `AttendanceRecorded`) | expected backlog | exit `0` |
| actionable PENDING (any other type) | worker not draining | exit `1` |
| FAILED | publish failed | exit `1` |

```bash
python -m scripts.outbox_status            # all tenants
python -m scripts.outbox_status tenant-1   # one tenant
```

Suggested alert: run the probe every 5 minutes; page on exit `1`.

---

## 5. Reference numbers (2026-12-06 drill)

| Check | Result |
|---|---|
| Backup (docker mode, dev DB) | 405,043 bytes · SHA-256 `f464af10…78bc` · 569 TOC entries |
| Restore into scratch DB | `exit 0`, integrity precheck OK |
| Count parity (contracts/invoices/payments/refunds/students/groups/enrollments/users) | 5/5/4/1/25/8/27/9 — identical |
| `alembic_version` | `e9f5a3c2b1d7` on both |
| Worker pass on scratch DB (3 seeded facts) | `published=1 deferred_pending=2 errors=0`, exit `0` |
| Status probe with actionable backlog | exit `1`; after drain exit `0` |

Scratch databases were dropped after verification; the development
database was never modified by the drill.
