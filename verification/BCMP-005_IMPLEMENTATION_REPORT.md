# BCMP-005 — Attendance Domain Modernization: Implementation Report

- **Sprint**: BCMP-005 (implementation per ADR-032 — Attendance Domain Modernization)
- **Status**: IMPLEMENTED — awaiting BCMP-005R independent certification review
- **ADR**: [ADR-032-attendance-domain-modernization](../docs/architecture/adr/ADR-032-attendance-domain-modernization.md) (FROZEN)
- **Discovery**: [BCMP-005_DISCOVERY_REPORT.md](BCMP-005_DISCOVERY_REPORT.md) (STOP GATE HIT — CRITICAL R-1/R-2/R-3)
- **Date**: 2026-08-03
- **Head revision**: `7b1e5d9c2a83` (bcmp005_attendance_modernization)

---

## 1. Executive Summary

BCMP-005 retires the fictional DDD attendance island and rebuilds the
AttendanceRecord + LearningSession aggregates anchored to the live production
tables (`attendance_records` 7 cols → 9, `learning_sessions` 11 cols → 13 —
additive only, per ADR-032 §8). The legacy HTTP surface (4 endpoints,
`attendance.view/create/record` permissions, schemas, error contracts) is
preserved verbatim: the router now executes DDD command/query handlers
instead of the legacy `AttendanceService` (retained additively, single-writer
until cut-over).

| Metric | Value |
|---|---|
| Tests (final) | **2,361 passed, 0 failures** |
| Baseline formula (ADR-032) | 2,438 − 150 − 4 − 27 + F(16) + N(88) = **2,361** ✓ |
| New tests (N) | 88 (18 domain + 29 infra + 15 application + 18 API + 8 read-repository contracts) — **N ≥ 60 ✓** |
| Migration | `7b1e5d9c2a83` additive; sqlite roundtrip 9/13→7/11→9/13 ✓ |
| OpenAPI | **61 paths unchanged** (no additive endpoints) |
| Live PG | applied; backfill mismatches 0 (0 rows); DDD roundtrip, zero-translation, version guard + delete guard + cleanup verified live |
| Island | fully retired — zero imports of `app/domains/attendance/` remain |

## 2. Phase 1 — Island Retirement (ADR-032 §9)

### 2.1 Retired packages (zero-consumer audits performed before each removal)

| Retired path | Files | Evidence of zero consumers |
|---|---|---|
| `app/domains/attendance/` | 27 | no imports from `app/` after `app/application/__init__.py` island-export block stripped; suite green at each step |
| `app/application/attendance/` | — | `app/application/__init__.py` island export block + 28 dead tokens stripped (incl. 4 residual island `Record*` command tokens removed in this sprint) |
| `app/infrastructure/persistence/attendance/` | — | no imports; new package replaces it |
| island tests (domain/application/infrastructure) | 150 | deleted in one commit-step; suite re-run |
| `test_read_repository.py` island contract | 4 | removed; re-added after rebuild (+8) |

### 2.2 Test retirement & baseline reconciliation

- BCMP-004 certified state: **2,438**
- Retirement step: 2,438 − 150 (island tests) − 4 (read_repository contract)
  − 27 (framework independence files) = **2,257** — verified by full-suite run
  immediately after Phase 1 (exact ADR-032 arithmetic).

## 3. Phase 2 — Additive Migration (ADR-032 §8)

`alembic/versions/7b1e5d9c2a83_bcmp005_attendance_modernization.py`
(down_revision `6c3e8f2a91b4` — single head):

| Operation | attendance_records | learning_sessions |
|---|---|---|
| add column `version` INTEGER NOT NULL server_default '1' | ✓ | ✓ |
| add column `tenant_id` VARCHAR(36) NOT NULL, backfill `school_id` (server_default `''` retained — BCMP-002/003/004 parity; **0 rows → no-op**, verified on live PG) | ✓ | ✓ |
| index `ix_<table>_tenant_id` | ✓ | ✓ |
| downgrade drops exactly those (index → column) | ✓ | ✓ |

No enums, no new FKs, no new unique constraints, no table rewrites —
`uq_attendance_per_enrollment_session` and the `attendancestatus` PG enum
untouched (ADR-032 §8: no enum changes).

**Verification**
- Applied to dev PostgreSQL: backfill mismatch query (`tenant_id IS DISTINCT
  FROM school_id`) → 0 rows (both tables 0 rows), alembic single head.
- SQLite roundtrip (temp `.db`): upgrade → 9/13 columns with both indexes →
  downgrade → 7/11 → re-upgrade → 9/13 ✓.

## 4. Phase 3 — Domain Layer (`app/domains/attendance/`)

### 4.1 Aggregates (ADR-032 §4.2/§4.3)

- **AttendanceRecord** (1:1 with `attendance_records`): `tenant_id`,
  `enrollment_id`, `session_id` (FK identity, no ORM relations), `status`
  (`AttendanceStatus` VO — PG `attendancestatus` name-tokens
  PRESENT/LATE/ABSENT/EXCUSED), `notes|None` ≤500, `recorded_at`,
  `recorded_by|None`, timestamps, `version` (ConcurrencyToken).
- **LearningSession** (1:1 with `learning_sessions`): `tenant_id`,
  `group_id`, `starts_at`, `duration_minutes`, `room|None`, `lesson`
  (free-text — **no join key to `lessons.id`**, R-8 ratified), `homework|None`,
  `notes|None`, timestamps, `version`.
- **Lifecycle = production reality only** — single-status records, **NO
  states, NO transitions** (island RECORDING/PUBLISHED/CORRECTED,
  lock/correction/history/consumption rejected, R-6). `apply_update` with
  `_MUTABLE_DETAILS` whitelist; version guard via `_base_version`;
  forbidden vocabulary → `Invalid*ConfigurationError`.

### 4.2 Events (2, ADR-032 §6)

`AttendanceRecorded` (attendance_id, tenant_id, enrollment_id, session_id,
status, recorded_at, recorded_by) + `LearningSessionCreated` (session_id,
tenant_id, group_id, starts_at, duration_minutes). All carry `tenant_id`;
no invented events; zero in-tree consumers (outbox-ready).

### 4.3 Exceptions

`InvalidAttendanceConfigurationError` / `InvalidLearningSessionConfigurationError`
(domain) + `ConflictError` (Shared Kernel, raised by persistence guards).

### 4.4 Domain tests (18)

Creation defaults/events/explicit-id, status VO policy (name-token mapping,
invalid rejection), notes ≤500, update surface, no-op no-version, delete
event, vocabulary-freeze assertions (no `attendance_sessions`/
`attendance_entries`/`attendance_entry_history`/`SessionAttendance`/
`lesson_consumption`/`make_up_lesson_id`/RECORDING/PUBLISHED/CORRECTED).

## 5. Phase 4 — Infrastructure (`app/infrastructure/persistence/attendance/`)

- **`attendance_record_table.py` / `learning_session_table.py`** —
  production column shapes (9/13 cols incl. additive `tenant_id` + `version`),
  production constraint `uq_attendance_per_enrollment_session`; status column
  is `postgresql.ENUM(attendancestatus, create_type=False)` — renders the
  real PG enum type on PostgreSQL (live insert verified) and VARCHAR(7) on
  sqlite; no FK columns mirrored (PG-owning FKs, BCMP-002/003/004 precedent).
- **Mappers** — zero-translation (school_id ⇔ tenant_id 1:1, ADR-027);
  **restore BOTH `_version` AND `_base_version`** (BCMP-002 precedent).
- **`SqlAlchemyAttendanceRecordRepository`** — commit-free (UoW-owned),
  tenant-scoped (`_scoped()`), version-guarded (`UPDATE … WHERE version =
  _base_version` → `ConflictError` → 409), leaf delete (no references to
  attendance_records in production), `get_by_enrollment_session` duplicate
  probe; unscoped writes raise `ValueError`.
- **`SqlAlchemyLearningSessionRepository`** — commit-free, tenant-scoped,
  version-guarded, **delete guard** over `attendance_records` (raw COUNT,
  ADR-032 §4.3 R-3) → `ConflictError` → 409.
- **Legacy ORM models** `app/models/attendance.py` +
  `app/models/learning_session.py` **retained additively** — added exactly
  the two ADR-032 columns (`tenant_id`, `version`) so the legacy model
  remains a single-writer read/backfill path (BCMP-002/003/004 precedent).

### Infrastructure tests (29)

Roundtrip + mapper `_version`/`_base_version` restore, tenant-scoped reads,
unscoped-write refusal, list ordering, `get_by_enrollment_session` probe,
stale-version ConflictError (both aggregates), base-version advance,
session delete guard (referenced → ConflictError; unreferenced → removed),
attendance leaf delete, cross-tenant invisibility, duplicate insertion via
DB unique constraint backstop.

## 6. Phase 5 — Application Layer (`app/application/attendance/`)

- **Commands (2, ADR-032 §4.4)**: CreateLearningSessionCommand,
  RecordAttendanceCommand — exactly the legacy surface (no invented
  commands; frozen dataclasses, subclasses of `Command`).
- **Queries (2)**: ListLearningSessions, ListEnrollmentAttendance
  (subclasses of `Query`).
- **Handlers (4)**: result-type handlers with error codes NOT_FOUND /
  CONFLICT / INVALID_STATE / VALIDATION / UNKNOWN.
- **Validators**:
  - `_LearningSessionReferenceValidator` — group must exist in the **same
    tenant** (missing/foreign → 404, legacy `AttendanceService.create_session`
    parity).
  - `_AttendanceRecordValidator` — legacy-parity invariant matrix: enrollment
    exists same-tenant (404), session exists same-tenant (404), enrollment
    ACTIVE (else 409), enrollment↔session group match (else 422),
    (enrollment, session) duplicate (409 — application + DB unique
    dual-enforced).
- Events published post-commit via `InMemoryEventPublisher`.

### Application tests (15)

Create-session happy path + missing/foreign group 404, list scoping,
record happy path + full invariant matrix (missing enrollment/session 404,
non-ACTIVE 409, group mismatch 422, duplicate 409), tenant isolation.

## 7. Phase 6 — API Cut-Over (`app/api/v1/attendance.py`)

### 7.1 Authorization matrix (every endpoint permission-gated + tenant-scoped)

| Endpoint | Permission | Tenant scope | Cross-tenant | NotFound |
|---|---|---|---|---|
| GET /sessions | `attendance.view` | list by tenant | n/a | n/a |
| POST /sessions | `attendance.create` | command tenant + same-tenant group | 404 (group probe) | 404 |
| POST /attendance | `attendance.record` | command tenant + same-tenant enrollment/session | 404 (probe) | 404 |
| GET /enrollments/{id}/attendance | `attendance.view` | repo tenant + **403 ownership probe** (ID-008A F4) | 403 | 404 |

### 7.2 Error mapping

| Failure / exception | HTTP |
|---|---|
| NOT_FOUND (enrollment, session, group) | 404 |
| CONFLICT (non-ACTIVE enrollment, duplicate record) | 409 |
| INVALID_STATE (enrollment↔session group mismatch) | 422 |
| VALIDATION (bad status token, invalid payload) | 400 |
| ConflictError (repository version/delete guard) | 409 |
| Cross-tenant enrollment ownership probe | 403 (ForbiddenHTTP) |
| Unauthenticated | 401 |

### 7.3 Legacy surface parity (verbatim per ADR-032 §5/§10)

- URLs and HTTP verbs unchanged (no additive endpoints — OpenAPI stays 61).
- Request/response schemas unchanged (`app/schemas/attendance.py`) — **no
  version field exposed**, `school_id` mirrors `tenant_id` (zero
  translation); API serializes the legacy **lowercase status tokens**
  (`present/late/absent/excused`) while storage keeps the PG name-tokens
  (schema-boundary mapping in the router).
- Permission model unchanged (`attendance.view/create/record` — ID-008A
  covered in `test_business_authorization.py`).
- Legacy `AttendanceService` retained additively — now unreachable from the
  API (zero importers; single-writer discipline until cut-over; ADR-010 §10).

### API tests (18)

Auth gates (401 ×4 endpoints, 403 for missing view/create/record), create +
list sessions parity, unknown/foreign group 404, record + list parity,
status payload matrix (all 4 tokens), duplicate 409, non-ACTIVE 409,
group mismatch 422, missing enrollment/session 404, tenant-scoped lists,
cross-tenant enrollment probe 403, missing-enrollment probe 404,
cross-tenant session invisibility.

## 8. Quality Gates (G1–G8)

Gate-completeness statements G3/G6/G7 added at BCMP-005A per BCMP-005R F-2
(see [BCMP-005A_CORRECTIVE_REPORT.md](BCMP-005A_CORRECTIVE_REPORT.md)).

| Gate | Result |
|---|---|
| Full suite | **2,361 passed / 0 failed** (66 warnings = 65 pre-existing + 1 StarletteDeprecationWarning from the attendance 422 mapping — same pre-existing pattern as `groups.py`, BCMP-003) |
| ruff (app/ + new tests) | clean |
| mypy (app/) | clean (645 files) |
| compileall | clean |
| alembic (G7) | `alembic heads` → single head `7b1e5d9c2a83`; `alembic current` → `7b1e5d9c2a83 (head)` (dev PG at head); sqlite roundtrip ✓ |
| G3 untracked inventory | **24 untracked entries** at BCMP-005A verification: 17 BCMP-005 artifacts (migration `7b1e5d9c2a83`, 14 new app files (8 domain + 6 infra), `test_attendance_api.py`, ADR-032), `graphify-out/` (generated — never tracked), 6 verification docs (incl. the BCMP-004A/AR residue and this report's review artifacts). Review-time count was 23 — the review's own artifacts were in-flight. No unexpected runtime files; all untracked files are BCMP-005 artifacts or documented residue. |
| G6 full-tree `ruff tests/` baseline (F-06-style) | `ruff check tests/` (repo `ruff.toml`, ruff 0.15.22) → **11 pre-existing findings** (E741×7, E402×2, E711×1, F811×1 — identity/shared-kernel/programs/levels-era files; 1 E402 at `test_attendance_api.py:77` mirrors the pre-existing `test_groups_api` import pattern). Preview-inclusive (`--preview`, F-06-family rules B017/C408/RUF*) → **53 findings** (reproduces the BCMP-005R count exactly). **None in BCMP-005 runtime code**; test files are out-of-lint-gate per the F-06/T-flagged program practice — tracked, not fixed. |
| OpenAPI inventory | 61 paths, unchanged vs BCMP-004 cert state |
| configure_mappers | OK |
| Live-PG smoke | additive columns present; backfill mismatches 0; DDD roundtrip (session + attendance, enum name-token `PRESENT` stored via real PG enum type); zero-translation (`school_id = tenant_id`); duplicate probe; delete guard → ConflictError; version guard → ConflictError; cross-tenant invisibility; cleanup verified (zero residue) |
| G5 arithmetic | 2,257 + 16 + 88 = **2,361** ✓ |
| Island | no `app/domains/attendance/` imports remain anywhere |

## 9. Compliance Traceability (ADR-032 §13)

| ADR-032 clause | Implementation |
|---|---|
| §4.2/§4.3 aggregates 1:1 | AttendanceRecord/LearningSession entities mirror live tables exactly |
| §4.3 invariants | same-tenant 404, ACTIVE-only 409, group match 422, duplicate 409, delete guard 409 |
| §4.4 commands = legacy surface | CreateLearningSession + RecordAttendance + 2 queries; no invented commands |
| §5 lifecycle | single-status records; no states/transitions anywhere |
| §6 events (2, tenant_id) | AttendanceRecorded + LearningSessionCreated |
| §7 cross-BC contract | anchors to `learning_sessions` (not `lessons`); frozen reader of enrollments/groups; ICurrentUser only |
| §8 additive migration | `7b1e5d9c2a83` — version + tenant_id + ix only; no enum changes |
| §9 ACL | **No** — zero-translation mapper (ADR-027); lesson bridge unconstructible (D1) |
| §10 legacy retention | models/service/repository retained additively; router cut over |
| §11 vocabulary freeze | no forbidden term reintroduced (tests assert absence) |
| OpenAPI parity | 61 paths; no additive endpoints |
| supersedes ADR-028 §4/§5/§10 | attendance rows no longer bind to `lessons` |

## 10. Certification Evidence (for BCMP-005R independent review)

The reviewer should re-execute, from live source at HEAD:

```
pytest tests/domains/attendance tests/infrastructure/attendance \
       tests/application/attendance tests/api/business/test_attendance_api.py \
       tests/domains/shared
ruff check app/ && mypy app/ && python -m compileall -q app/ tests/
alembic heads   # expect single head 7b1e5d9c2a83
grep -rn "attendance_sessions\|attendance_entries\|SessionAttendance" app/   # expect nothing
```

Baseline reconciliation (G5): 2,438 (BCMP-004 cert) − 150 − 4 − 27 = 2,257
(retirement, verified) + 16 (new domain framework files) + 88 (new tests:
80 attendance-area + 8 read-repository contracts) = **2,361** — exact.

**Known residuals for BCMP-005R scrutiny**
- One new StarletteDeprecationWarning (`HTTP_422_UNPROCESSABLE_ENTITY`,
  attendance.py:156) — same pre-existing pattern as `groups.py` (BCMP-003);
  warning count 65 → 66.
- Legacy `AttendanceService`, `app/repositories/attendance_repository.py`
  and legacy ORM models remain (zero API consumers post cut-over) —
  intentional per ADR-032 §10; retirement is a future cut-over task.
- `learning_sessions.lesson` free-text remains unjoined to `lessons.id`
  (R-8 ratified; re-anchor only via a future teaching ADR).
