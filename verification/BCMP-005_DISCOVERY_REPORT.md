# BCMP-005 — Attendance Business Context Discovery (Phase 0)

| | |
|---|---|
| **Program** | Business Context Modernization |
| **Sprint** | BCMP-005 — Attendance Business Context |
| **Status** | **PHASE 0 — DISCOVERY COMPLETE → STOP GATE HIT (CRITICAL R-1/R-2/R-3)** |
| **Method** | READ-ONLY · **trust nothing** — every claim verified from live source, live PostgreSQL (`localhost:5433/edunova`), runtime (OpenAPI), migration chain, tests, and git history. No code, schema, migration, or documentation modified; no commit performed. |
| **Architecture baseline** | LOCKED (ADR-021, ADR-025…ADR-031) |
| **Prerequisites** | ADR-021 ✅ · ADR-025..031 ✅ · BCMP Execution Standard ✅ · BCMP-001..004 certified ✅ |
| **Date** | 2026-08-03 |

**FINAL DECISION: 🛑 STOP — ARCHITECTURE DECISION REQUIRED (ADR-032).** Attendance is **NOT greenfield**: a pre-existing DDD island (36 tracked files + 150 tests, commit `c5cf391`, ID-008A era) models a **different concept** on a **fully fictional schema** (3 tables absent from live PG) with **no tenant at any layer**. The production surface (`attendance_records` + `learning_sessions`, live, 4 legacy endpoints, zero test coverage) is healthy and single-writer. Per the BCMP-004 (Program) precedent — same evidence shape, resolved by ADR-031 — implementation SHALL NOT proceed until an ADR-032 ratifies the attendance modernization contract.

---

## 1. Executive Summary

**Attendance is a full DDD island** — the third discovered by the program (after Group BCMP-003, Program BCMP-004). The island was **never wired**: no router, no DI, no event subscribers; the only runtime touch is a re-export block in `app/application/__init__.py`. Its persistence target (`attendance_sessions`, `attendance_entries`, `attendance_entry_history` — defined in `app/infrastructure/persistence/attendance/attendance_table.py`) **does not exist in live PostgreSQL** (verified: `information_schema` scan, zero matches in any schema). The island's 150 tests pass against **sqlite in-memory with the invented tables** (`tests/infrastructure/attendance/conftest.py`).

**Production truth (live PG):** `attendance_records` = 7 columns — `id, school_id(FK schools), enrollment_id(FK enrollments), session_id(FK learning_sessions), status(PG enum "attendancestatus": PRESENT/LATE/ABSENT/EXCUSED), notes(500), recorded_at` + `uq_attendance_per_enrollment_session` + 3 indexes. `learning_sessions` = 11 columns — `id, school_id(FK schools), group_id(FK groups), starts_at, duration_minutes, room, lesson(free-text 255), homework, notes, created_at, updated_at`. Both created by initial migration `ff5db1e83255`, never touched since (no `tenant_id`, no `version` — unlike enrollments/groups/programs/levels modernized by BCMP-002/003/004). Row counts: **0** in both (plus `lessons` 0). No data-migration burden today.

**The island models a different grain and lifecycle:** production records one status row per **enrollment × learning_session** with three live invariants (enrollment must be ACTIVE; enrollment's `current_group_id` must equal session's `group_id`; unique per enrollment+session); the island models a **student × lesson** session aggregate with an invented state machine (`RECORDING → PUBLISHED → CORRECTED → PUBLISHED`), `lock/unlock`, entry history snapshots, and a fabricated **lesson-consumption derivation** (`CONSUMED/NOT_CONSUMED`, `make_up_lesson_id`) that no production artifact or in-tree consumer represents. `lesson_id` (→ `lessons`, BCMP-001) and legacy `learning_sessions.lesson` (free-text) share **no join key** — ADR-028's planned "ACL lesson bridge" is not constructible from the live schema.

**Tenant:** zero tenant at any island layer — aggregate, commands, queries, DTOs, events, tables, repository filters. Production `school_id` NOT NULL. ADR-027 (school_id ≡ tenant_id) and ADR-028 §9 (every modernized table gains `tenant_id`; every ratified event carries `tenant_id` per BCMP-002/003/004 practice) are violated by every island artifact.

**API:** the live legacy surface (POST/GET `/sessions`, POST `/attendance`, GET `/enrollments/{enrollment_id}/attendance` — permissions `attendance.view/create/record`) is the only contract; the island's 11 commands + 6 queries are unwired, have no enrollment-attendance equivalent, and their DTO shape (lesson_id/date/entries/status lifecycle) does not match the production contract.

**Tests:** legacy attendance has **zero** tests (no service/repo/API tests anywhere in `tests/`); the island has 105 domain + 30 application + 15 infrastructure = **150 tests, 100% fictional** (island substrate only). Extreme D3 asymmetry — the same shape as Program's D3 (101 fictional tests), resolved by retirement + production-anchored rebuild under ADR-031.

**Verdict:** STOP GATE HIT. R-1 schema (CRITICAL), R-2 semantic (CRITICAL), R-3 tenant (CRITICAL), R-4 API (HIGH), R-5 runtime (HIGH), R-6 fabricated concepts (CRITICAL supporting). **No implementation. Recommend ADR-032** ratifying the attendance modernization contract (recommended path: island retirement + production-anchored rebuild on `attendance_records`/`learning_sessions`, additive `tenant_id`+`version`, 4-endpoint cut-over — the BCMP-002/003/004 pattern; the ADR must also resolve the two-teaching-concepts duality `learning_sessions` vs `lessons`).

---

## 2. Matrix 1 — Schema Matrix (Production PostgreSQL vs Attendance DDD model)

### 2.1 Production `attendance_records` (live PG)

| Column | Type | Nullable | Default | FK / constraint |
|---|---|---|---|---|
| `id` | varchar(36) | NO | — | PK |
| `school_id` | varchar(36) | NO | — | FK → `schools.id`, index `ix_attendance_records_school_id` |
| `enrollment_id` | varchar(36) | NO | — | FK → `enrollments.id`, index `ix_attendance_records_enrollment_id` |
| `session_id` | varchar(36) | NO | — | FK → `learning_sessions.id`, index `ix_attendance_records_session_id` |
| `status` | PG enum `attendancestatus` | NO | — | values `PRESENT/LATE/ABSENT/EXCUSED` |
| `notes` | varchar(500) | YES | — | |
| `recorded_at` | timestamp (naive) | NO | — | |

Unique: `uq_attendance_per_enrollment_session (enrollment_id, session_id)`. **No `tenant_id`, no `version`, no created_at/updated_at, no history table.**

### 2.2 Production `learning_sessions` (live PG)

| Column | Type | Nullable | FK |
|---|---|---|---|
| `id` | varchar(36) | NO | PK |
| `school_id` | varchar(36) | NO | FK → `schools.id` (indexed) |
| `group_id` | varchar(36) | NO | FK → `groups.id` (indexed) |
| `starts_at` | timestamp (naive) | NO | index |
| `duration_minutes` | integer | NO | |
| `room` | varchar(100) | YES | |
| `lesson` | varchar(255) | YES | **free-text** — no identity |
| `homework` / `notes` | varchar(500/1000) | YES | |
| `created_at` / `updated_at` | timestamp | NO | |

**No `tenant_id`, no `version`.**

### 2.3 DDD island (`app/infrastructure/persistence/attendance/attendance_table.py`)

| Table | Columns | Exists in live PG? |
|---|---|---|
| `attendance_sessions` | id, lesson_id, group_id, date, status, published_at, corrected_at, correction_reason, corrected_by, locked, version, created_at, updated_at | **NO** — verified absent (all schemas) |
| `attendance_entries` | id, session_id (FK internal CASCADE), student_id, status, minutes_late, reason, recorded_by, recorded_at, lesson_consumption, make_up_lesson_id, note | **NO** |
| `attendance_entry_history` | id, entry_id (FK internal CASCADE), status, minutes_late, reason, recorded_by, recorded_at, lesson_consumption, make_up_lesson_id, note, created_at | **NO** |

Island table gaps vs production truth: **no `tenant_id`/`school_id` anywhere (R-3); no FKs to any production table** (`lesson_id`/`group_id`/`student_id` are bare strings); **zero unique constraints** (grep: 0 `UniqueConstraint`/`unique=True`); `lesson_id` semantic targets `lessons` (BCMP-001) while production FK targets `learning_sessions` (R-2); `student_id` vs production `enrollment_id` (R-2); invented columns `lesson_consumption`, `make_up_lesson_id`, `locked`, `correction_*`, `published_at` (R-6).

### 2.4 Migration audit (island vs chain)

- Alembic chain (single head `6c3e8f2a91b4`, linear): `ff5db1e83255` (initial — creates `attendance_records` + `learning_sessions`, untouched since) → `b7e5c2a94d31` (identity) → `9c4a7e2f6b10` (BCMP-001 `lessons`) → `d3e8b5f1a902` (BCMP-002 enrollments) → `1f2e9a40c5d1` (BCMP-003 groups) → `6c3e8f2a91b4` (BCMP-004 programs/levels).
- **No migration ever created the island tables** — `git log` on attendance island: single commit `c5cf391` (ID-008A era); the island persists nowhere.

**Schema verdict: CRITICAL incompatibility.** The entire DDD catalog is fictional (3/3 tables absent from live PG — Program R-1 analog), carries no tenant (Program R-2 analog), and its identity vocabulary (`lesson_id`/`student_id`) is not joinable to production (`learning_sessions.lesson` free-text; `enrollment_id` ≠ `student_id`).

---

## 3. Matrix 2 — Lifecycle Matrix (Legacy runtime vs Attendance aggregate)

| Dimension | Legacy runtime (live `AttendanceService`) | DDD island (`SessionAttendance` aggregate) | Match? |
|---|---|---|---|
| State model | Single-state record; 4-value enum `present/late/absent/excused` stored in PG enum | Session state machine `RECORDING → PUBLISHED → CORRECTED → PUBLISHED` (re-publish); entries PRESENT/ABSENT/EXCUSED/LATE | ✗ different concept |
| Commands | `create_session`, `record_attendance` (single write), `list_sessions`, `list_enrollment_attendance` | 11 commands (create session, record 4 states, publish, correct, re-publish, lock, unlock, note) + 6 queries | ✗ island is a superset of a *different* model |
| Guards (production invariants) | ① enrollment exists + `school_id == tenant` → 404; ② session exists + tenant → 404; ③ **enrollment.status == ACTIVE** → 409 `ATTENDANCE_INVALID_ENROLLMENT_STATE`; ④ **enrollment.current_group_id == session.group_id** → 422 `ATTENDANCE_ENROLLMENT_MISMATCH`; ⑤ **uq per (enrollment, session)** → 409 `ATTENDANCE_ALREADY_RECORDED` | Only: student must exist in session's entry dict (`AttendanceValidationError`); `_assert_can_modify` (status RECORDING/CORRECTED); minutes_late ≥ 1; excused requires reason. **No ACTIVE check, no group-match check, no cross-session uniqueness check** | ✗ 3 production invariants unrepresentable |
| Duplicate semantics | DB unique (enrollment_id, session_id) — hard guarantee | No constraint; duplicate sessions for same (lesson, student) possible (different session ids) | ✗ |
| Correction/history | none | snapshot history per entry, `correct()` requires PUBLISHED, `re_publish()` | ✗ fabricated (R-6) |
| Lock | none | `lock()`/`unlock()` (flag + version bump + event) | ✗ fabricated (R-6) |
| Lesson consumption | none (teaching concept) | derived `CONSUMED/NOT_CONSUMED` + `make_up_lesson_id` + `LessonConsumed/NotConsumed` events | ✗ fabricated (R-6) |
| Events | none (no event emission) | 11 event classes (5 session + 4 student + 2 consumption), **none carries `tenant_id`** | ✗ pattern violation |

**Lifecycle verdict: CRITICAL semantic incompatibility.** The island invents a state machine, guards, and domain concepts the production context does not have, while the production invariants (ACTIVE enrollment, group match, per-enrollment+session uniqueness, tenant) are unrepresentable in the island. Wiring the island as-is would **drop live production invariants and ratify unratified behavior** (F-2 lesson from BCMP-002A; Program Discovery §3 verdict applies verbatim).

---

## 4. Matrix 3 — API Matrix (Legacy endpoints vs DDD application layer)

| Legacy endpoint (live, mounted) | Method | Permission | DDD equivalent? | Verdict |
|---|---|---|---|---|
| `/sessions` (list learning sessions) | GET | `attendance.view` | `ListAttendanceSessionsQuery` — different object (attendance sessions, not learning sessions) | ✗ no match |
| `/sessions` (create learning session: group_id, starts_at, duration_minutes, room, lesson, homework, notes) | POST | `attendance.create` | `CreateAttendanceSessionCommand(lesson_id, group_id, date, student_ids)` — different fields/semantics; no duration/room/homework; requires student list up-front | ✗ no match |
| `/attendance` (record one enrollment status) | POST | `attendance.record` | `RecordPresent/Absent/Excused/LateCommand(session_id, student_id, …)` — enrollment≠student; no notes field; lifecycle-dependent | ✗ no match |
| `/enrollments/{enrollment_id}/attendance` (list by enrollment) | GET | `attendance.view` | `ListStudentAttendanceHistoryQuery(student_id)` — different key; filters in memory | ✗ no match |

- DTO shapes: `AttendanceResponse {id, school_id, enrollment_id, session_id, status(lowercase enum), notes, recorded_at}` vs island `AttendanceDTO {id, lesson_id, group_id, date, status(RECORDING/PUBLISHED/CORRECTED), published_at, corrected_at, correction_reason, corrected_by, is_locked, version, entries[]}` — **no field-level overlap beyond `id`**.
- Error mapping: legacy 404 `SESSION_NOT_FOUND`/`ENROLLMENT_NOT_FOUND`, 409 `ATTENDANCE_ALREADY_RECORDED`/`ATTENDANCE_INVALID_ENROLLMENT_STATE`, 422 `ATTENDANCE_ENROLLMENT_MISMATCH`; island `Failure` codes `NOT_FOUND/INVALID_STATE/VALIDATION_ERROR/UNKNOWN` — no 409/422 equivalents.
- OpenAPI (live, 61 paths): only the 4 legacy ops are exposed (`/attendance`, `/enrollments/{enrollment_id}/attendance`, `/sessions` ×2). Zero island paths. Permissions `attendance.view/create/record` seeded in `scripts/seed_identity_roles.py` (student/teacher/registrar roles).

**API verdict: HIGH incompatibility.** The legacy surface is the only contract and is healthy; the DDD application layer is unwired and its DTO shape does not match the production contract (Program Discovery §4 verdict analog).

---

## 5. Matrix 4 — Repository Matrix (Legacy vs Attendance DDD)

| Dimension | Legacy (live) | DDD island | Verdict |
|---|---|---|---|
| Repository | `AttendanceRepository`/`LearningSessionRepository` (ORM, `app/repositories/attendance_repository.py`) | `SqlAlchemyAttendanceRepository` (Core tables, `app/infrastructure/persistence/attendance/`) | island never wired |
| Tenant filters | `list_by_school(school_id)` on sessions; attendance writes carry `school_id`; service-level tenant probes on enrollment/session | **None** — `list_all`, `get_by_id`, `list_by_group/status/lesson` all global; no tenant column exists | ✗ R-3 |
| Optimistic locking | none (no version) | `update()` guarded `WHERE id AND version = _base_token.version`; rowcount 0 → `ConflictError`; mapper sets `_concurrency_token`/`_base_token` | ✅ pattern OK (island-internal) |
| Delete guard | n/a (no delete surface) | `remove()` — **no reference guard** (deletes entries+session unconditionally) | ✗ weaker than BCMP-003/004 pattern |
| Unit of Work | `BaseService.uow` commits | handlers call `_uow.commit()` post-change; repo never commits | ✅ pattern OK |
| Write strategy | single-row insert | `update()` = **delete all entries + history, re-insert** (non-atomic semantics, history re-inserted on every update) | ⚠️ fragile |
| IReadRepository | n/a | implements `get_by_id`, `exists_by_id`; registered in `tests/domains/shared/test_read_repository.py` line 278 | ✅ (island-internal) |

**Repository verdict: CRITICAL.** Repository-first pattern (Core tables, version guard, UoW) is present, but the tenant dimension is entirely absent (R-3) and the persistence substrate is fictional (R-1). Nothing can be wired without redesign (Program Discovery §5 verdict analog).

---

## 6. Matrix 5 — Data Mapping Matrix (Legacy → DDD)

| Production field | Island mapping | Translation? | Verdict |
|---|---|---|---|
| `attendance_records.enrollment_id` | `attendance_entries.student_id` | enrollment→student requires lookup via `enrollments.student_id` (available, modernized table) | ⚠️ indirect, no identity preservation |
| `attendance_records.session_id` → `learning_sessions.id` | `attendance_sessions.lesson_id` → `lessons.id` | **no join key** — `learning_sessions.lesson` is free-text (varchar 255), `lessons` has no session link (verified columns) | ✗ **unmappable** |
| `status` enum (lowercase) | `AttendanceEntryStatus` (uppercase) | value-name match PRESENT/LATE/ABSENT/EXCUSED | ✅ trivial |
| `notes` (varchar 500) | `entry.note` (Text) | ✅ | ✅ |
| `recorded_at` | `entry.recorded_at` | ✅ | ✅ |
| `school_id` | — (absent) | n/a | ✗ R-3 |
| `published_at`, `corrected_at`, `correction_reason`, `corrected_by`, `locked`, `version`, `lesson_consumption`, `make_up_lesson_id`, entry history | — (no production counterpart) | fabricated | ✗ R-6 |
| legacy invariants (ACTIVE, group-match, uq) | — (absent) | unrepresentable | ✗ |

**Data mapping verdict: CRITICAL.** The only clean translations are status names, notes, recorded_at. The session/lesson identity is unmappable (free-text vs UUID), and the island requires **fabrication of semantics** (consumption, lock, correction, history) that ADR-028 §7/§8 and the BCMP Execution Standard forbid (Program Discovery §6 verdict analog).

---

## 7. Matrix 6 — Tenant Matrix

| Layer | Legacy (live) | DDD island | Verdict |
|---|---|---|---|
| Table | `school_id` NOT NULL FK on both production tables | no tenant column on any of the 3 tables | ✗ |
| Aggregate | n/a (ORM) | `SessionAttendance` — no `tenant_id` field | ✗ |
| Commands/Queries | service takes `school_id` from `get_current_tenant` | **zero commands/queries carry tenant** | ✗ |
| DTOs | `school_id` in both response models | no tenant in DTOs | ✗ |
| Events | none | 11 events, **none carry tenant_id** | ✗ (violates BCMP-002/003/004 ratified-event pattern + ADR-028 §9/ADR-029 §7.3 analog) |
| Repository | tenant probes in service (enrollment/session ownership → 404) | global queries, unscoped writes | ✗ |
| ICurrentUser | `Depends(get_current_tenant)` + `require_permission` on all 4 endpoints | island has no authorization surface | ✗ |

**Tenant verdict: CRITICAL (R-3).** ADR-027 (`school_id` IS `tenant_id`) and ADR-028 §9 are violated at every island layer. Wiring the island as-is would create **cross-tenant data exposure** (global `list_all`, unscoped `get_by_id`, no ownership probe — no `_probe_owned` analog anywhere in the island repo or handlers).

---

## 8. Matrix 7 — Risk Register

| # | Severity | Risk | Evidence (live) | Impact |
|---|---|---|---|---|
| **R-1** | **CRITICAL** | **Fictional schema** — 3/3 island tables absent from live PG; 36 island source files persist nowhere | `information_schema` scan (all schemas): `attendance_sessions/attendance_entries/attendance_entry_history` → 0 matches; `attendance_table.py` targets; sqlite-only tests | Any wiring fails live verification; 150 tests assert fiction |
| **R-2** | **CRITICAL** | **Semantic incompatibility** — different grain (enrollment×session vs student×lesson), invented lifecycle (RECORDING/PUBLISHED/CORRECTED + lock + correction + history + lesson-consumption), 3 production invariants (ACTIVE, group-match, uq) unrepresentable; `learning_sessions.lesson` free-text has **no join key** to `lessons.id` | legacy `AttendanceService` guards vs aggregate methods (Matrix 2/5); PG column audit of both teaching tables | Cut-over drops production invariants; legacy data unmappable; two teaching concepts diverge further |
| **R-3** | **CRITICAL** | **No tenant at any layer** — aggregate, commands, queries, DTOs, events, tables, repo filters; global uniqueness absent (no uq at all); no ownership probe | AST/grep audit of island layers; `attendance_table.py` columns; events payloads | ADR-027 violation; cross-tenant exposure if ever wired |
| **R-4** | HIGH | **API incompatibility** — 4 live legacy endpoints (attendance.view/create/record) vs unwired 11 cmd + 6 queries; no enrollment-attendance or learning-session surface in DDD; DTO/error surfaces incompatible | OpenAPI 61 paths vs `app/application/attendance/` surface | Contract drift on cut-over; silent behavior change |
| **R-5** | HIGH | **Runtime incompatibility** — island unwired (no router/DI/subscribers); only `app/application/__init__.py` re-export + tests | import audit; `main.py` routers; DI grep; handlers dir (only exception_handler) | Island is dead code; zero production evidence of its semantics |
| **R-6** | CRITICAL (supporting) | **Fabricated concepts** — `lesson_consumption`/`make_up_lesson_id`/`LessonConsumed`/`Student*` events, lock/unlock, correction snapshot flow — no production counterpart, no in-tree consumer (finance's `LessonConsumed` is a separate finance-side class, not a subscriber) | aggregate/events source; `grep` consumers in `app/` (0); finance `events/consumed/` | Ratifying fabrication without an ADR violates ADR-021 freeze + ADR-028 §7/§8 |
| R-7 | MEDIUM | **ADR-028 plan conflict** — ADR-028 §4/§5/§10 ratifies Attendance as "B+C: DDD tables + ACL lesson bridge" — but the bridge is unconstructible (no join key) and the island lacks tenant | ADR-028 §5 row, §10 BCMP-004 row vs PG column audit + island source | Executing ADR-028's letter produces an unratified, tenant-less schema |
| R-8 | INFO | **Two teaching concepts coexist** — legacy `learning_sessions` (attendance_records FK) and modern `lessons` (BCMP-001, tenant+version); both live, both empty; teaching cut-over (per roadmap) decides the survivor | live PG (both tables exist, 0 rows); ADR-030 R-6 freeze includes `learning_sessions.group_id` + `lessons.group_id` | Cross-BC sequencing decision belongs in ADR-032, not the sprint |

---

## 9. D1 — ACL Matrix

**Required? NO — an ACL is not feasible** (Program Discovery §9 verdict, verbatim applicable).

- ADR-028 §8 defines the ACL for "same concept, different vocabulary". The island and production model **different concepts**: per-student lesson sessions with a publish/correct/lock lifecycle and consumption derivation vs per-enrollment single-status records with ACTIVE/group-match/uniqueness invariants.
- The only vocabulary overlap (status names PRESENT/LATE/ABSENT/EXCUSED; notes; recorded_at) is a trivial value mapping, not an identity bridge.
- The identity bridge ADR-028 contemplated (`lesson_id` ↔ legacy `lesson`) **cannot be constructed**: `learning_sessions.lesson` is free-text; `lessons` has no reference to `learning_sessions` (verified columns of both tables in live PG). A bridge would require inventing linkage data — fabrication, forbidden by ADR-028 §7/§8.
- `enrollment_id` → `student_id` is resolvable via `enrollments.student_id` but changes the aggregate grain and drops the per-enrollment uniqueness invariant.
- **Lifetime/removal criteria: n/a** — no ACL to build. The ADR-030/031 path applies: **retirement + production-anchored rebuild with an identity mapper** (school_id ≡ tenant_id, zero translation), not an ACL.

---

## 10. D2 — Writer / Consumer Matrix

| Role | Artifact | Status |
|---|---|---|
| **Single writer (live)** | Legacy `AttendanceService` via 4 mounted endpoints (`app/api/v1/attendance.py` → `app/services/attendance_service.py` → ORM repos → `attendance_records`/`learning_sessions`) | ✅ sole writer; tenant-guarded; invariant-guarded |
| Legacy consumers | `attendance_records` is a leaf table (nothing FKs into it); `learning_sessions` referenced by `attendance_records.session_id` (FK); `groups.id` referenced (ADR-030 R-6 freeze) | ✅ frozen readers stable; no other consumers in-tree |
| DDD consumers | **Zero** — no router, no DI, no subscribers; only `app/application/__init__.py` re-export (import resolves, unused) + 150 island tests | island is dead code |
| Parallel writers | None today (island writes invented tables that don't exist in PG) | no conflict; single-writer trivially preserved |
| Cross-BC references | enrollment (FK), groups (FK + ADR-030 freeze), teaching (FK to learning_sessions; island would target lessons), identity (permissions/tenant supply) | Program BC: no dependency |

---

## 11. D3 — Test Parity Matrix

| Layer | Legacy tests | DDD island tests | Parity |
|---|---|---|---|
| Domain | **0** | 105 (`tests/domains/attendance/test_attendance_domain.py`) — lifecycle, guards, events, consumption derivation | island asserts fiction |
| Application | **0** | 30 (`tests/application/attendance/test_attendance_application.py`) — InMemory repo; no production schema | island asserts fiction |
| Infrastructure | **0** | 15 (`tests/infrastructure/attendance/test_attendance_repository.py`) — **sqlite `:memory:` with `attendance_table.metadata`** (`conftest.py`); never PG | island asserts fiction |
| Shared contracts | — | `tests/domains/shared/test_read_repository.py` registers `("attendance", AttendanceRepository, SessionAttendance, str)` (line 278) | island-only contract |
| API | **0** (no attendance file in `tests/api/business/`; only permission-token fixtures in authorization tests) | 0 (island has no router) | ✗ live surface untested |
| Authorization | 4 endpoints covered indirectly via `test_business_authorization.py` permission fixtures | n/a | — |

**D3 verdict: extreme asymmetry** — production behavior has **zero** test coverage; island coverage (150) is 100% fictional. Runtime parity tests (legacy vs DDD) do not exist and cannot exist for a fictional substrate. Baseline arithmetic for implementation (per ADR-032): **2,438 − 150 (island tests) − read_repository contract row(s) + new production-anchored tests** (Program precedent: 2,423 − 101 − 4 − 29 + F + N).

---

## 12. Additional Audits

| Audit | Method | Result |
|---|---|---|
| **Repository structure** | file inventory | Island = 36 tracked files (domains 27, application 5, infrastructure 4) + 5 test files, all from commit `c5cf391` (ID-008A era); legacy = 6 files (model×2, repo, service, schemas, exceptions), from release `7727b63` (Core v1.0) |
| **Import audit** | grep across app/tests/scripts | Island imported only by `app/application/__init__.py` (re-export block) + own tests; **zero production importers** of island infrastructure/domain |
| **Runtime audit** | `main.py` routers, DI grep, handlers dir | No island router; DI container has no attendance wiring; `app/handlers/` = exception_handler only; **island fully unwired** |
| **Migration audit** | alembic heads/history + PG scan | Single head `6c3e8f2a91b4`, linear chain; island tables never migrated (absent from all 6 revisions); production attendance tables untouched since initial migration |
| **Authorization audit** | `require_permission` on live endpoints + seed | Live 4 endpoints enforce `attendance.view/create/record` via identity stack (seeded roles: student, teacher, registrar); island has no auth surface |
| **Tenant audit** | `ICurrentUser.tenant_id` / `get_current_tenant` propagation | Live API propagates tenant → `AttendanceService(tenant_id)` → tenant probes (404 on foreign ownership). Island: no tenant concept anywhere |
| **OpenAPI audit** | `app.openapi()['paths']` | 61 paths; attendance = 4 legacy ops only; no island paths; contract stable |
| **Shared kernel audit** | island vs `app/domains/shared/` | Uses AggregateRoot/Entity/ValueObject/ConcurrencyToken/Result/Repository/IReadRepository/UoW correctly; **events violate the tenant_id pattern** ratified by BCMP-002/003/004 (ADR-031 §6 analog); repo lacks delete guard + tenant scope |

---

## 13. Special Attention — Cross-BC Runtime Dependencies (verified, not assumed)

| BC | Actual dependency (live) | Evidence |
|---|---|---|
| **Teaching** | TWO surfaces: legacy `learning_sessions` (FK from `attendance_records`) and modern `lessons` (BCMP-001, tenant_id+version). Island targets `lessons` semantically (bare `lesson_id`) but shares **no join key** with `learning_sessions` | PG columns of both tables; island table def; BCMP-001 report |
| **Enrollment** | `attendance_records.enrollment_id` FK → modernized `enrollments` (tenant_id, version, student_id, current_group_id); legacy service validates `EnrollmentStatus.ACTIVE` + `current_group_id == session.group_id` | PG `enrollments` columns; `attendance_service.py` |
| **Group** | `learning_sessions.group_id` FK → `groups`; ADR-030 R-6 freezes group identity for attendance ("attendance runtime compare"); island also uses bare `group_id` | ADR-030 §R-6; PG FKs |
| **Program** | **No dependency** — no program reference in either attendance model or production FKs | PG FK audit; island source |
| **Identity** | 4 live endpoints: `require_permission("attendance.view/create/record")` + `get_current_tenant`; `ICurrentUser` tenant supply healthy | `attendance.py` router; identity deps; seed roles |

---

## 14. STOP GATE Determination

| Trigger | Finding | Severity |
|---|---|---|
| Schema incompatibility | R-1: 3/3 island tables absent from live PG; entire DDD catalog fictional; no tenant column on any | **CRITICAL** |
| Semantic incompatibility | R-2: grain (enrollment×session vs student×lesson), invented lifecycle, 3 production invariants unrepresentable, no join key between teaching surfaces | **CRITICAL** |
| Tenant incompatibility | R-3: no tenant at any layer; global queries; no ownership probe | **CRITICAL** |
| API incompatibility | R-4: 4 live legacy endpoints vs unwired 11 cmd/6 qry with incompatible DTO/error surfaces | HIGH |
| Runtime incompatibility | R-5: island unwired (no router/DI/subscribers); zero production evidence | HIGH |
| Fabricated concepts | R-6: consumption derivation, lock/correction/history — no counterpart, no consumer | CRITICAL (supporting) |

**GATE HIT — CRITICAL findings present. STOP: no implementation, no schema changes, no migrations, no wiring.** Findings only, per the BCMP Execution Standard. (Program precedent: BCMP-004 Discovery STOP GATE → ADR-031 ratification → BCMP-004 implementation → certification.)

---

## 15. Decision Matrix & Recommendation

| Option | Description | Verdict |
|---|---|---|
| A — Wire the island as-is | Mount island routers; create island tables via migration | **REJECTED** — R-1/R-2/R-3/R-6: fictional schema, tenant-less, invariants dropped, fabricated semantics |
| B — ADR-028 letter ("B+C: DDD tables + ACL lesson bridge") | Create the 3 island tables (additive tenant_id/version per §9) + bridge `lesson_id` ↔ legacy `lesson` | **REJECTED** — bridge unconstructible (no join key); island would still drop ACTIVE/group-match/uq invariants; tenant retrofit of aggregate/commands/events = domain surgery under ADR-021 freeze |
| C — **Retire + production-anchored rebuild (recommended)** | ADR-032 ratifies: retire island (36 files + 150 tests + read_repository row); additive migration on `attendance_records`/`learning_sessions` (`tenant_id` + `version`, BCMP-002/003/004 mirror); 1:1 aggregates carrying tenant_id; legacy-parity guards (ACTIVE, group-match, uq, ownership probe); 4 endpoints re-routed with preserved URL/schema/permission/error surface; remove `attendance_service.py` after zero-consumer proof; certification per ADR-028 §14 | **RECOMMENDED** — the ADR-030/031 pattern, proven twice |
| D — Greenfield teaching-anchored attendance | Rebuild attendance on `lessons` (BCMP-001) after teaching cut-over | **DEFER** — cross-BC sequencing; requires teaching cut-over first; belongs in ADR-032 as a horizon decision |

**Recommendation (ADR-032 scope):**
1. Ratify **Option C** for BCMP-005 (production-anchored rebuild on `attendance_records` + `learning_sessions`).
2. Resolve the **teaching duality** explicitly: attendance stays anchored to `learning_sessions` until teaching cut-over decides the survivor (R-8); the ADR fixes the re-anchor condition.
3. Ratify island retirement matrix (36 files + 150 tests + read_repository registration) and the baseline arithmetic **2,438 − 150 − r + N**.
4. Ratify the additive migration contract (`tenant_id` STRING(36) + `version` INT DEFAULT 1 + indexes, BCMP-002/003/004 precedent; live rows: 0 in both tables — no backfill burden).
5. Fix the event contract: ratified events carry `tenant_id` (+ `session_id` on entry-level events), per BCMP-002/003/004 practice.
6. Close R-7: supersede ADR-028's attendance rows ("B+C: DDD tables; ACL lesson bridge") with the ratified production-anchored contract.

**FINAL DECISION: 🛑 STOP — Architecture Decision Required (ADR-032).** No implementation of BCMP-005 until the ADR is APPROVED and FROZEN. On ADR-032 approval, BCMP-005 implementation may proceed (Option C), followed by BCMP-005R certification review.

---

*BCMP-005 Discovery · READ-ONLY · STOP GATE HIT · R-1/R-2/R-3 CRITICAL · trust nothing — every claim verified from live source, live PG (`localhost:5433/edunova`, attendance tables 0 rows), runtime OpenAPI (61 paths), alembic chain (single head `6c3e8f2a91b4`), and re-executed test suites (150 island tests green against sqlite island substrate; full regression 2,438 at BCMP-004AR). No code, schema, migration, or documentation modified; no commit performed.*
