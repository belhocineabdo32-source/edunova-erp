# ADR-032 — Attendance Domain Modernization Strategy

| | |
|---|---|
| **Status** | **APPROVED** |
| **Program** | EduNova ERP — Business Context Modernization |
| **Architecture baseline** | LOCKED |
| **Prerequisites** | ADR-021 · ADR-025 · ADR-026 · ADR-027 · ADR-028 · ADR-029 · ADR-030 · ADR-031 · BCMP Execution Standard · BCMP-005 Discovery (STOP GATE HIT) |
| **Source of truth** | `verification/BCMP-005_DISCOVERY_REPORT.md` (findings R-1…R-8, matrices 1–7, D1–D3, audits). Every decision below references Discovery evidence; nothing is invented. |
| **Scope** | Governance only. No implementation, no schema migration, no code. |
| **Date** | 2026-08-03 |

---

## 1. Context

BCMP-005 Discovery (Phase 0, READ-ONLY) verified `attendance_records`/`learning_sessions` against live PG and discovered a pre-existing DDD **island** (`app/domains/attendance/` — 27 files — plus `app/application/attendance/` and `app/infrastructure/persistence/attendance/` — 36 tracked files total, commit `c5cf391`, ID-008A era) built on a **fully fictional schema**: its three tables (`attendance_sessions`, `attendance_entries`, `attendance_entry_history`) are absent from live PG (Discovery §2.3, verified across all schemas), the aggregate carries **no tenant at any layer** (Discovery §7, R-3), and its lifecycle (`RECORDING/PUBLISHED/CORRECTED`, lock/unlock, correction history, lesson-consumption derivation) has **no production counterpart** — production is a single-status record per (enrollment, learning_session) with three live invariants (Discovery §3, Matrix 2). The STOP GATE was hit (CRITICAL R-1/R-2/R-3). This ADR resolves every Discovery finding and ratifies the production-aligned modernization catalog, unblocking BCMP-005.

**Production truth (Discovery §2, Matrix 1):** `attendance_records` = 7 columns — `id, school_id(FK schools), enrollment_id(FK enrollments), session_id(FK learning_sessions), status(PG enum "attendancestatus": PRESENT/LATE/ABSENT/EXCUSED), notes(500 NULL), recorded_at` + `uq_attendance_per_enrollment_session` + 3 indexes. `learning_sessions` = 11 columns — `id, school_id(FK schools), group_id(FK groups), starts_at, duration_minutes, room(100 NULL), lesson(255 NULL — free-text), homework(500 NULL), notes(1000 NULL), created_at, updated_at` + 3 indexes. **No `tenant_id`, no `version` on either table** (unlike enrollments/groups/programs/levels modernized by BCMP-002/003/004). Both created by initial migration `ff5db1e83255` and never touched since; alembic head `6c3e8f2a91b4`; **0 rows in both tables** (Discovery §2.5 — no backfill/data-migration burden).

**Legacy anchor (Discovery §4/§10/§12):** `AttendanceService` (tenant-guarded; invariants: enrollment exists + same-tenant 404, session exists + same-tenant 404, **enrollment ACTIVE** 409, **enrollment.current_group_id == session.group_id** 422, **unique per (enrollment, session)** 409) + ORM `Attendance`/`LearningSession` matching live PG + 4 permission-gated endpoints (`attendance.view/create/record`) mounted in `main.py` (`GET/POST /sessions`, `POST /attendance`, `GET /enrollments/{enrollment_id}/attendance`). **Zero legacy tests exist** (Discovery §11 D3).

**Island status (Discovery §12.2/12.3/12.5):** 100% unwired — no router, no DI, no event subscribers; only a re-export block in `app/application/__init__.py`; 150 island tests (105 domain + 30 application + 15 infrastructure) pass exclusively against sqlite in-memory with the invented tables (`tests/infrastructure/attendance/conftest.py`). Island table defs have **zero unique constraints** and **no FKs to any production table** (Discovery §2.3).

---

## 2. Discovery Findings — Root Cause / Impact / Decision

| # | Finding (severity) | Root cause | Impact | **Decision** |
|---|---|---|---|---|
| **R-1** | Island layers built on **fictional schema** (CRITICAL) | Pre-existing island (ID-008A era, `c5cf391`) designed against a hypothetical shape: 3 tables (`attendance_sessions`, `attendance_entries`, `attendance_entry_history`) absent from live PG; no migration ever created them (Discovery §2.3/§2.4) | Any wiring fails live verification; 150 tests assert fiction; island persists nowhere | **RETIRE all three island layers + 150 tests** (Island Retirement Matrix §12) |
| **R-2** | **Semantic incompatibility** — different grain and lifecycle (CRITICAL) | Island models **student × lesson** sessions with invented state machine + consumption derivation; production models **enrollment × learning_session** single-status records with 3 invariants (Discovery §3/§5/§6); `learning_sessions.lesson` is free-text — **no join key** to `lessons.id` (BCMP-001) | Cut-over drops production invariants (ACTIVE, group-match, uq); legacy data unmappable; ADR-028's "ACL lesson bridge" unconstructible (R-7) | **RETIRE; never wire.** Production-anchored rebuild: 1:1 aggregates with live tables; legacy-parity invariants enforced at application layer (§4/§5) |
| **R-3** | Island has **no tenant** at any layer (CRITICAL) | Island modeled before ADR-027 tenant strategy; no tenant column on any table; global queries; no ownership probe (Discovery §7) | ADR-027 violation; cross-tenant exposure if ever wired | **RETIRE; never wire.** Rebuilt aggregates, commands, queries, DTOs, events, tables, and repositories all carry `tenant_id` (§4/§7/§8) |
| **R-4** | **API incompatibility** (HIGH) | Island application surface (11 commands + 6 queries) does not match the 4 live legacy endpoints; no enrollment-attendance or learning-session surface in DDD; DTO/error shapes incompatible (Discovery §4) | Contract drift on cut-over; silent behavior change | **Re-route exactly the 4 legacy endpoints** through DDD handlers; application surface = exactly the legacy operations (§5); OpenAPI stays 61 |
| **R-5** | **Runtime incompatibility** — island unwired (HIGH) | Island never integrated: no router, no DI, no subscribers (Discovery §12.2/12.3) | Island is dead code with zero production evidence | **Cut-over = router re-route only** (BCMP-003/004 mechanics); island never wired (§10) |
| **R-6** | **Fabricated concepts** (CRITICAL supporting) | `lesson_consumption`/`make_up_lesson_id`/`LessonConsumed`/`Student*` events, lock/unlock, correction snapshot flow — no production counterpart, no in-tree consumer (Discovery §3/§8 R-6) | Ratifying fabrication violates ADR-021 freeze + ADR-028 §7/§8 | **Vocabulary freeze §9**: island concepts forbidden forever (§9); no invented events (§7) |
| **R-7** | **ADR-028 plan conflict** (MEDIUM) | ADR-028 §4/§5/§10 ratifies Attendance as "B+C: DDD tables + ACL lesson bridge `lesson_id` ↔ legacy `lesson`" — bridge unconstructible (no join key), island tenant-less (Discovery §8 R-7) | Executing ADR-028's letter produces an unratified, tenant-less schema | **Supersede ADR-028 §4/§5/§10 attendance rows** with this ADR's production-anchored contract (ADR-028 §14 exit criteria remain binding) |
| **R-8** | **Two teaching concepts coexist** (INFO) | Legacy `learning_sessions` (attendance_records FK) and modern `lessons` (BCMP-001, tenant+version) both live, both empty (Discovery §2.5/§8 R-8) | Cross-BC sequencing ambiguity | **Attendance anchors to `learning_sessions`** (production FK today); re-anchor to `lessons` only via a future teaching cut-over ADR (§6) |

---

## 3. Decision Matrix

| Finding | Decision | Rationale | Affected layers | Certification impact |
|---|---|---|---|---|
| R-1 | Retire islands | Fictional schema proven by live PG (Discovery §2.3); zero runtime consumers (Discovery §12.2/12.3) | `app/domains/attendance/`, `app/application/attendance/`, `app/infrastructure/persistence/attendance/`, island tests | Test baseline recompute (R-4); no runtime surface change |
| R-2 | Retire; production-anchored rebuild with legacy-parity invariants | Different concept (Discovery §9 D1); invariants are production truth (Discovery §3) | new domain/application/infrastructure | Invariants preserved at cut-over; parity tests |
| R-3 | Retire; rebuilt layers carry `tenant_id` | ADR-027 mandatory; tenant-scoped repos (Discovery §7) | new domain/application/infrastructure | ADR-027 compliance restored |
| R-4 | API surface = 4 legacy ops, re-routed verbatim | Legacy surface is the only contract (Discovery §4) | router, schemas, error map, tests | OpenAPI unchanged (61 paths) |
| R-5 | Cut-over via router re-route | ADR-028 strangler; BCMP-003/004 mechanics (Discovery §10) | `main.py`, router | Runtime evidence of DDD execution |
| R-6 | Vocabulary freeze; no invented concepts | Fabrication forbidden (ADR-028 §7/§8); D1 verdict (Discovery §9) | value objects, DTOs, schemas, docs | zero-translation mapper; frozen terms list |
| R-7 | Supersede ADR-028 attendance rows | Bridge unconstructible (Discovery §5/§8 R-7); per-BC ADR precedent (ADR-029/030/031) | governance docs | ADR-032 is the BCMP-005 contract |
| R-8 | Anchor to `learning_sessions`; re-anchor deferred to teaching ADR | Production FK is the contract (Discovery §2.1/§13) | cross-BC contract (§6) | none (contract) |

---

## 4. Attendance Catalog — production-aligned model (AttendanceRecord + LearningSession)

### 4.1 Aggregate boundary (Discovery Matrix 5 — D1: no translation feasible)
Production keeps `attendance_records` and `learning_sessions` as **two tables with FK** (`attendance_records.session_id → learning_sessions.id`). The island embedded `entries[]` inside a session aggregate against fictional tables — **rejected**. Per ADR-028 (aggregate 1:1 with table) and the ADR-031 precedent, BCMP-005 ratifies **two aggregates**:

- **`AttendanceRecord`** — 1:1 with `attendance_records`; owns one recorded status per (enrollment, session).
- **`LearningSession`** — 1:1 with `learning_sessions`; owns session scheduling data; referenced by `AttendanceRecord` via `session_id` (identity only, no navigation in the domain layer); requires its own repository.

### 4.2 AttendanceRecord aggregate

| Attribute | Type | Source column | Notes |
|---|---|---|---|
| `id` | AttendanceRecordId | `id` | strongly-typed local subclass of shared `Identifier` (ADR-024); production PK varchar(36) uuid |
| `tenant_id` | str | `school_id` | ADR-027: zero translation (`school_id` **is** `tenant_id`); both columns kept; mapper guarantees equality on every write |
| `enrollment_id` | str | `enrollment_id` | FK identity to Enrollment BC; **no navigation/ORM relationship** in the domain |
| `session_id` | str | `session_id` | FK identity to `LearningSession` (this BC); **NOT `lesson_id`** (island concept rejected — §9) |
| `status` | AttendanceStatus | `status` | **PG enum name-tokens `PRESENT/LATE/ABSENT/EXCUSED`** (production `attendancestatus` — Discovery §2.1); single-value record; no transitions (§5) |
| `notes` | str \| None | `notes` | ≤500 chars (production) |
| `recorded_at` | datetime | `recorded_at` | the audit timestamp (production; no invented created_at/updated_at on this table) |
| `version` | ConcurrencyToken | `version` | **additive column** (ADR-028 P4; §8) |

### 4.3 LearningSession aggregate

| Attribute | Type | Source column | Notes |
|---|---|---|---|
| `id` | LearningSessionId | `id` | strongly-typed local subclass of shared `Identifier` (ADR-024) |
| `tenant_id` | str | `school_id` | ADR-027 zero translation |
| `group_id` | str | `group_id` | FK identity to Group BC (ADR-030 R-6 freeze — Discovery §13) |
| `starts_at` | datetime | `starts_at` | NOT `date` (island concept — §9) |
| `duration_minutes` | int | `duration_minutes` | > 0 (legacy schema validation) |
| `room` / `lesson` / `homework` / `notes` | str \| None | same | `lesson` is **free-text** (production) — no `lesson_id` identity semantics (§9) |
| `created_at` / `updated_at` | datetime | same | production audit columns (passthrough) |
| `version` | ConcurrencyToken | `version` | **additive column** (§8) |

### 4.4 Ownership / relationships / uniqueness / invariants
- **Ownership:** the tenant owns both aggregates (`school_id` ≡ `tenant_id`). `LearningSession` owns its scheduling data and is referenced by `AttendanceRecord.session_id` (FK exists in production — no new FK). `AttendanceRecord` references enrollment identity owned by the Enrollment BC and group identity owned by the Group BC (identity-only, read-only).
- **Tenant:** every aggregate, command, query, DTO, and event carries `tenant_id` (ADR-027; Discovery R-3).
- **Uniqueness (dual-enforced):** one `AttendanceRecord` per (enrollment, session) — `uq_attendance_per_enrollment_session` (production index) + application-level duplicate check → `ConflictError` → 409 (legacy `ATTENDANCE_ALREADY_RECORDED` parity). **No new unique indexes invented.**
- **Invariants (enforced at application layer — `_AttendanceReferenceValidator`, read-only, BCMP-004 `_ReferenceValidator` precedent):**
  1. `enrollment_id` references an existing **same-tenant** enrollment (legacy parity → 404).
  2. `session_id` references an existing **same-tenant** LearningSession (legacy parity → 404).
  3. Enrollment status is **ACTIVE** (modernized Enrollment BC state — legacy parity → 409 `ATTENDANCE_INVALID_ENROLLMENT_STATE`).
  4. `enrollment.current_group_id == session.group_id` (legacy parity → 422 `ATTENDANCE_ENROLLMENT_MISMATCH`).
  5. Duplicate (enrollment, session) → 409 (uq).
  6. Tenant isolation on every read/write (repository scoping).
  7. No invariant referencing `lesson_id`, `student_id`, lesson consumption, or session lifecycle states (fabricated — rejected).

### 4.5 Delete rules
- `AttendanceRecord` — leaf table (nothing references `attendance_records`; Discovery §10 D2) — `remove()` guarded per the repository pattern (reference inventory empty; no cascade in DDD).
- `LearningSession` — **guarded**: referenced by `attendance_records.session_id` → `ConflictError` → **409** (BCMP-003/004 `_assert_not_referenced` pattern; raw COUNT over `attendance_records`).
- Production FKs remain the database-level backstop; no cascade deletes in the DDD layer.
- **No DELETE endpoints exist in the legacy surface — none are invented** (OpenAPI stays 61).

---

## 5. Lifecycle — production reality only (Discovery §3, Matrix 2)

**There is no attendance lifecycle.** Production records a single status per (enrollment, session) at `recorded_at`; `learning_sessions` is a scheduling row with no state machine. **No states, transitions, or lifecycle commands are introduced** (R-6): ADR-028 forbids fabrication, and the island's state machine has no production counterpart (D1: translation infeasible).

**Rejected operations (explicit — never implemented):**
- `RECORDING` / `PUBLISHED` / `CORRECTED` session statuses; `lock()` / `unlock()`; `correct()` / `re_publish()`; `add_note()`.
- `AttendanceSessionOpened/Recorded/Published/Corrected/Locked`, `StudentPresent/Absent/Excused/Late`, `LessonConsumed/NotConsumed` events.
- `lesson_consumption` derivation and `make_up_lesson_id` (teaching concept fabricated in the island; no production column, no consumer).
- Entry history snapshots (`attendance_entry_history`), `absence_reason`, `late_minutes` value objects (no production columns — production has `notes` only).
- Any status transition, any `lesson_id`/`student_id` attendance semantics, any cross-tenant read/write.

**Commands (exactly the legacy surface — nothing more):**

| Command | Guard / behavior |
|---|---|
| `CreateLearningSession` | group exists + same-tenant (404 legacy parity); fields per §4.3; tenant-scoped write |
| `RecordAttendance` | `_AttendanceReferenceValidator` §4.4 (404/409/422 parity); duplicate → 409; tenant-scoped write |

**Queries:** `ListLearningSessions` (tenant-scoped, `starts_at` desc — legacy parity), `ListEnrollmentAttendance` (tenant ownership probe on enrollment → 404; tenant-scoped list) — exactly the 4 legacy endpoint operations. Read contracts `get_by_id`/`exists_by_id` per IReadRepository (ADR-025). Repositories implement the full guarded contract (add/update/remove with version guard) as capability — **no endpoints beyond the 4 legacy ones** (no PUT/DELETE invented).

**Business rules:** per-(enrollment, session) uniqueness; enrollment ACTIVE; enrollment↔session group match; same-tenant ownership on every read/write; single status value per record; free-text `lesson`; `duration_minutes > 0`.

---

## 6. Cross-BC Contract (Discovery §13 — verified, not assumed)

| BC | Relationship | Ownership | Runtime responsibility | FKs | Events |
|---|---|---|---|---|---|
| **Teaching** | Two surfaces exist: legacy `learning_sessions` (FK from `attendance_records`) and modern `lessons` (BCMP-001). **Attendance anchors to `learning_sessions`** — the production FK is the contract; `lessons` is NOT referenced by attendance (R-8). Re-anchor requires a future teaching cut-over ADR | Attendance owns `learning_sessions`/`attendance_records`; Teaching owns `lessons` | Attendance reads/writes its own tables; zero reads of `lessons` | `attendance_records.session_id → learning_sessions.id` (existing) | none shared today |
| **Enrollment** | `attendance_records.enrollment_id` FK → modernized `enrollments` (tenant_id/version/student_id/current_group_id — BCMP-002) | Enrollment BC owns enrollments; Attendance is a **frozen reader** of enrollment identity + status | `_AttendanceReferenceValidator` reads enrollment (same-tenant probe, ACTIVE check, `current_group_id` compare) — **read-only, at record time**; never mutates enrollments | `attendance_records.enrollment_id → enrollments.id` (existing) | none (AttendanceRecorded carries enrollment_id — §7, outbox-ready) |
| **Group** | `learning_sessions.group_id` FK → `groups`; ADR-030 R-6 freezes group identity for attendance ("attendance runtime compare") | Group BC owns groups; Attendance references identity only | group exists + same-tenant probe at `CreateLearningSession` (legacy parity) | `learning_sessions.group_id → groups.id` (existing) | none |
| **Program** | **No dependency** (Discovery §13 — verified: no program reference in either attendance model or production FKs) | — | none | none | none |
| **Identity** | 4 live endpoints enforce `require_permission("attendance.view/create/record")` + `get_current_tenant` (ID-008A stack); `ICurrentUser.tenant_id` supplies the tenant | Identity owns users/roles/permissions; Attendance consumes via ICurrentUser only | tenant propagation from `get_current_tenant` → repositories; ambient identity → event publisher field | none | events carry `tenant_id` from ambient context (ADR-027) |

**No ambiguous ownership:** each table has exactly one owning BC; attendance-owned tables are written only by the attendance BC (single writer, §10); cross-BC reads are read-only, same-tenant, and legacy-parity.

---

## 7. Event Catalog (public, v1)

Two events — one per ratified operation. **Every event carries `tenant_id`** (ADR-027 ambient context; ADR-029 §7.3 analog; BCMP-002/003/004 ratified pattern), the aggregate id, the production identity vocabulary (enrollment_id/session_id — **no lesson_id/student_id**), event version v1, publisher (handler, post-commit), and consumers (none in-tree today — outbox-ready, BCMP-003 precedent). Contract frozen for future BCs.

| Event | Publisher | Payload | Version |
|---|---|---|---|
| `AttendanceRecorded` | `RecordAttendance` flow (post-commit) | attendance_id, **tenant_id**, **enrollment_id**, **session_id**, status, recorded_at, recorded_by (ambient `ICurrentUser` identity — no production actor column; empty-safe) | v1 |
| `LearningSessionCreated` | `CreateLearningSession` flow (post-commit) | session_id, **tenant_id**, group_id, starts_at, duration_minutes | v1 |

No invented events: `AttendanceSessionOpened/Recorded/Published/Corrected/Locked`, `StudentPresent/Absent/Excused/Late`, `LessonConsumed/NotConsumed` are **rejected** (R-6). Published post-commit by handlers (BCMP-003 pattern — no phantom events on failed operations).

---

## 8. Persistence (additive only — ADR-028 §9)

Single migration `bcmp005_attendance_modernization` (down_revision `6c3e8f2a91b4`):

| Change | Type | Notes |
|---|---|---|
| `attendance_records.version` INTEGER NOT NULL server_default '1' | ADD | ConcurrencyToken (P4); no backfill needed (default) |
| `attendance_records.tenant_id` STRING(36) NOT NULL server_default '' | ADD | backfilled `UPDATE attendance_records SET tenant_id = school_id WHERE tenant_id = ''` — **0 rows exist (Discovery §2.5) → no-op, executed for pattern consistency**; BCMP-002/003/004 precedent |
| `ix_attendance_records_tenant_id` | ADD INDEX | P3 scoping |
| `learning_sessions.version` INTEGER NOT NULL server_default '1' | ADD | ConcurrencyToken |
| `learning_sessions.tenant_id` STRING(36) NOT NULL server_default '' | ADD | backfilled from `school_id` (0 rows) |
| `ix_learning_sessions_tenant_id` | ADD INDEX | P3 scoping |
| nothing else | — | no drops, no renames, no enums, no new FKs, **no new unique indexes** (`uq_attendance_per_enrollment_session` untouched), **no new tables** (island tables are NOT created — R-1) |

`school_id` retained for legacy consumers (relationships, legacy repos); mapper enforces `school_id == tenant_id` on every write (single writer — no drift). Downgrade: drop indexes + 4 columns. **No breaking changes.**

**Delete guards (repository layer, §4.5):** `LearningSession.remove` asserts zero `attendance_records.session_id` references (raw COUNT — conservative non-tenant-scoped per BCMP-003 O-3 precedent) → `ConflictError` → 409; `AttendanceRecord` is a leaf (empty reference inventory). Version guard on `update()`: `WHERE id AND version = _base_version` → rowcount 0 → `ConflictError` → 409; mappers restore `_version` + `_base_version` (BCMP-002/003/004 pattern).

---

## 9. Legacy Vocabulary Freeze

**Approved terms (production vocabulary — the only legal vocabulary):** `attendance_record`, `learning_session`, `attendance_id`, `session_id`, `enrollment_id`, `group_id`, `school_id`, `tenant_id`, `status`, `PRESENT`, `LATE`, `ABSENT`, `EXCUSED`, `attendancestatus`, `notes`, `recorded_at`, `starts_at`, `duration_minutes`, `room`, `lesson`, `homework`, `version`, `created_at`, `updated_at`, `uq_attendance_per_enrollment_session`, `AttendanceRecord`, `LearningSession`, `AttendanceRecordId`, `LearningSessionId`, `ConcurrencyToken`.

**Forbidden terms (fabricated — may never reappear in any layer, docs, or future ADR without a new ADR):**

| Term | Discovery evidence |
|---|---|
| `attendance_sessions`, `attendance_entries`, `attendance_entry_history` | absent from live PG (Matrix 1/§2.3) |
| `SessionAttendance`, `AttendanceEntry` | island entities; no production counterpart (Matrix 2) |
| `RECORDING`, `PUBLISHED`, `CORRECTED` (as attendance statuses), `AttendanceStatus`/`AttendanceEntryStatus` (as island-defined) | production status enum = `attendancestatus` PRESENT/LATE/ABSENT/EXCUSED only (Matrix 1/2) |
| `lock`, `unlock`, `locked`, `published_at`, `corrected_at`, `correction_reason`, `corrected_by` | no production column/concept (Matrix 1/2) |
| `lesson_consumption`, `make_up_lesson_id`, `LessonConsumptionDecision`, `LessonConsumed`, `LessonNotConsumed` | fabricated teaching concept; no column, no consumer (Matrix 2, R-6) |
| `lesson_id` (as attendance reference), `student_id` (as attendance key) | production identity = `session_id`/`enrollment_id` (Matrix 1/5) |
| `date` (as attendance session date) | production column is `starts_at` (Matrix 1) |
| `absence_reason`, `late_minutes` | no production columns — production has `notes` only (Matrix 1/2) |
| `AttendanceSessionOpened/Recorded/Published/Corrected/Locked`, `StudentPresent/Absent/Excused/Late` | island-only events; rejected (R-6, §7) |
| `add_note`, `correct`, `re_publish`, `publish` (as attendance commands) | no legacy commands (Matrix 2) |

**Enforcement:** the BCMP-005 implementation and every future ADR must use only approved terms. Violation = deviation requiring ADR amendment (A1 precedent).

---

## 10. ACL

**Decision: NO ACL required.** Rationale (Discovery §9, D1): the island and production model **different concepts** — a per-student lesson-session state machine with consumption derivation cannot translate to per-enrollment single-status records; `lesson_id`/`student_id` identity cannot map to `session_id`/`enrollment_id` (no join key — `learning_sessions.lesson` is free-text, Discovery §5); the three production invariants are unrepresentable in the island. ACL requires the same concept in different vocabulary — here there is no vocabulary overlap to protect, and ADR-028's contemplated "lesson bridge" is **unconstructible from the live schema** (R-7). The rebuilt catalog is *identical* to production (same fields, same columns, `school_id`≡`tenant_id` alias = identity mapping; status name-tokens match the PG enum), so the mapper is a **zero-translation identity mapper** (BCMP-002 §7.4 / BCMP-003 §8 / ADR-031 §8 precedent; mapping lives in `infrastructure/persistence/attendance/`, never in `app/domains/`). The only value-level mapping is enum-name↔API-serialization at the schema boundary — the legacy `app/schemas/attendance.py` contract is preserved **verbatim** (ADR-031 precedent: schemas untouched, legacy model retained additively).

- **Scope:** none — no ACL ever introduced.
- **Lifetime:** N/A (never created).
- **Removal conditions:** N/A. If a future BC introduces divergent attendance semantics, a new ADR introduces the ACL then.

---

## 11. Runtime (single writer)

- **Legacy `AttendanceService` remains the sole writer** of `attendance_records`/`learning_sessions` until cut-over inside BCMP-005 (ADR-028 single-writer rule). **Parallel writes prohibited.**
- Cut-over = atomically route the 4 existing endpoints through the new DDD handlers (same URLs, schemas, `attendance.view/create/record` permissions, error surface 404/409/422 — same mechanics as BCMP-003/004 Phase 6); legacy service becomes unreachable via API but is **retained** (zero-consumer audit decides removal; BCMP-002/003/004 precedent retains legacy models additively).
- `app/models/attendance.py` + `app/models/learning_session.py` retained additively (schemas reference the legacy enum — §10).
- **No new tables are mounted**; DDD repositories persist to the **existing** `attendance_records`/`learning_sessions` tables (additive columns only, §8).

---

## 12. Island Retirement Matrix

| Layer | Decision | Evidence |
|---|---|---|
| `app/domains/attendance/` (27 files: entities session_attendance/attendance_entry, 11 events, 2 exceptions, repository ABC, 5 value objects) | **RETIRE** | fictional vocab (R-1/R-6), no tenant (R-3), no migration (R-1) |
| `app/application/attendance/` (5 files: 11 commands, 6 queries, handlers, DTOs) | **RETIRE** | unwired (Discovery §12.2/12.3); surface incompatible (R-4) |
| `app/infrastructure/persistence/attendance/` (4 files: table/mapper/repo) | **RETIRE** | targets 3 tables absent from live PG; sqlite-only tests (D3 violation) |
| island exports in `app/application/__init__.py` (attendance import block) | **CLEAN** | remove island import lines (BCMP-003/004 precedent) |
| `tests/domains/attendance/` (105) + `tests/application/attendance/` (30) + `tests/infrastructure/attendance/` (15) | **RETIRE** | 150 tests assert fiction (R-1/R-4) |
| `tests/domains/shared/test_read_repository.py` `("attendance", AttendanceRepository, SessionAttendance, str)` contract entry | **REWRITE fixture** | remove island entry at retirement (−r); **re-add** production-anchored `AttendanceRecordRepository`/`LearningSessionRepository` entries after rebuild (BCMP-003/004 precedent) |
| Legacy `attendance_service.py`, `attendance_repository.py`, `models/attendance.py`, `models/learning_session.py`, `schemas/attendance.py`, `exceptions/attendance.py`, `api/v1/attendance.py`, seed permissions, authorization tests | **KEEP** | production-anchored; single-writer until cut-over (§11); legacy exceptions/error codes are the contract (Discovery §4) |
| New `app/domains/attendance/` (AttendanceRecord + LearningSession aggregates, 2 events, exceptions, repositories, VOs) | **REWRITE (new)** | production-anchored per §4–§7 (package name retained — it is correct) |
| New `app/application/attendance/` (2 commands + 2 queries + handlers + DTOs) | **REWRITE (new)** | per §5 |
| New `app/infrastructure/persistence/attendance/` (attendance_records_table, learning_sessions_table, zero-translation mappers, repos) | **REWRITE (new)** | per §8/§10 |
| Merge | **NONE** | zero Shared Kernel changes (ADR-021/025); zero merges into other BCs |

---

## 13. Test Baseline Reconciliation

| Item | Count | Disposition |
|---|---|---|
| Current baseline (as certified by BCMP-004AR) | 2,438 | — |
| Island tests removed (105 domain + 30 app + 15 infra) | −150 | R-1/R-4 |
| `read_repository` island contract entry | −r | R-4 (re-added after rebuild) |
| Framework parametrization re-added (new domain sources) | +F | R-4 (derived empirically in implementation) |
| New BCMP-005 tests (domain: AttendanceRecord/LearningSession invariants + version; application: 2 commands + 2 queries, tenant probes, 404/409/422 parity; infra: scoping/version-guard/delete-guard both dialects; API: 4 legacy endpoints re-routed + duplicate/ACTIVE/mismatch/tenant matrix) | +N (N ≥ 60 — surface-derived parity floor: 4 endpoints vs BCMP-004's 10, 2 commands vs 6, no lifecycle transitions, 1 delete guard vs 2) | G5 |
| **New baseline** | **2,438 − 150 − r + F + N** | exact arithmetic re-derived empirically in the BCMP-005 implementation report (G5 gate) |

---

## 14. Roadmap

| Sprint | Scope | Exit |
|---|---|---|
| **BCMP-005** | Implementation per this ADR: island retirement (R-1/R-3/R-4) → additive migration `bcmp005_attendance_modernization` (§8) → production-anchored AttendanceRecord + LearningSession domains (§4–§7) → tenant-scoped repos + zero-translation mappers + delete guards → application (2 commands + 2 queries) → router cut-over (4 legacy endpoints, same contract, permission-gated; 404/409/422 parity) → parity → certification gates G1–G8 | `BCMP-005_IMPLEMENTATION_REPORT.md` + `BCMP-005_CERTIFICATION_REPORT.md`; all gates green |
| **BCMP-005R** | Independent review (READ-ONLY, mandatory B+C — BCMP-PROGRAM-001 R-2); trust nothing — live evidence only | `BCMP-005R_CERTIFICATION_REVIEW.md` |
| **BCMP-005A** | Corrective sprint (if findings; findings-only, STOP-before-implement) | `BCMP-005A_IMPLEMENTATION_REPORT.md` |
| **BCMP-005AR** | Focused review (OGR-001; certification restored only on PASS) | `BCMP-005AR_CERTIFICATION_REVIEW.md` |
| Commit | commit-per-sprint (standard stage 7) | clean tree |

**Exit criteria (BCMP-005 — ADR-028 §14, 13 criteria):** Schema Compatibility (additive migration roundtrip + live-PG smoke: columns/indexes/backfill 0/constraints untouched, single head) · Anti-Corruption Layer (none — zero-translation mapper, §10) · Data Validation (legacy↔DDD parity on the 4 operations; 404/409/422 equivalence) · Runtime Cut-over (4 endpoints execute DDD handlers) · Legacy Removal (zero-consumer audit for `attendance_service.py` post-cut-over; legacy models retained additively) · Authorization (`require_permission` attendance.view/create/record + `get_current_tenant` unchanged) · Tenant Isolation (cross-tenant 404/403 verified by tests) · Repository Compliance (tenant-scoped, version-guarded, delete-guarded, UoW, commit-free) · API Compatibility (OpenAPI 61 paths; schemas/errors verbatim) · Regression (2,438 − 150 − r + F + N ≥ 60 passing, zero failures) · Quality Gates (ruff/mypy/compileall/configure_mappers/alembic) · Documentation (PROJECT_STATUS/HANDOFF/CHANGELOG/implementation report) · Certification (verification report with evidence + decision).

---

## 15. Quality — compliance verification

| Requirement | Compliance |
|---|---|
| ADR-021 | Bounded exception — rebuilt code lives **only** in new attendance packages; zero files under `app/domains/shared/`; other BC domains untouched (G1) |
| ADR-024 | Strongly-typed identifiers `AttendanceRecordId`/`LearningSessionId` (local subclasses of shared `Identifier`) |
| ADR-025 | Shared Kernel primitives reused only (aggregate/entity/value object/ConcurrencyToken/Result/IReadRepository/UoW); zero SK API changes |
| ADR-026 | Attendance consumes Identity via `ICurrentUser`/`require_permission`/`get_current_tenant` only; no direct identity coupling |
| ADR-027 | `school_id` = `tenant_id` zero translation; every command/query/DTO/event carries `tenant_id`; repos tenant-scoped |
| ADR-028 | Additive-only schema (§8); strangler cut-over (§11); single-writer; no ACL (§10 — D1 verdict respected); vocabulary frozen (§9); **§4/§5/§10 attendance rows superseded by §6/§10 of this ADR (R-7)**; §14 exit criteria binding |
| ADR-029 | Catalog/event precedent (tenant_id on events, §7.3 analog); no unratified semantics (F-2 lesson — this ADR **is** the ratification) |
| ADR-030 | Retirement mechanics, additive column pattern, delete-guard pattern, mapper `_version`/`_base_version` restore, error mapping 404/409/422 precedent reused verbatim |
| ADR-031 | Two-aggregate catalog format, event contract, vocabulary freeze, baseline reconciliation, roadmap shape (005/005R/005A/005AR) reused verbatim |
| Execution Standard | Discovery → STOP → ADR stage followed; P1–P11 patterns; G1–G8 gates; artifact naming; commit-per-sprint |

---

## 16. Success Criteria

- [x] Every Discovery finding (R-1…R-8) resolved (Decision Matrix §3)
- [x] Production-aligned Attendance catalog approved — AttendanceRecord + LearningSession (§4)
- [x] Lifecycle = production reality only: no states, no transitions, no invented lifecycle (§5)
- [x] Cross-BC contract ratified — Teaching/Enrollment/Group/Identity ownership unambiguous (§6)
- [x] Event catalog with tenant_id + enrollment_id + session_id approved (§7)
- [x] Vocabulary freeze approved (§9)
- [x] Island retirement approved (§12)
- [x] Test reconciliation approved (2,438 − 150 − r + F + N, N ≥ 60) (§13)
- [x] Legacy single-writer ratified until cut-over (§11)
- [x] **BCMP-005 UNBLOCKED**

---

**ADR-032 — APPROVED — Attendance Domain Modernization — FROZEN.** The catalog in §4–§7, the vocabulary freeze in §9, and the retirement in §12 are the BCMP-005 contract. Any deviation requires an ADR amendment (A1 precedent).
