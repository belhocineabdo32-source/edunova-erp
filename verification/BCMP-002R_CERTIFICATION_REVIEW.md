# BCMP-002R — Certification Review (Enrollment BC)

| | |
|---|---|
| **Program** | Business Context Modernization |
| **Sprint under review** | BCMP-002 — Enrollment Business Context modernization (ADR-029, B+C strangler) |
| **Review type** | Independent Certification Review — **READ ONLY** |
| **Architecture baseline** | LOCKED |
| **Prerequisites** | ADR-021 · ADR-025 · ADR-026 · ADR-027 · ADR-028 · ADR-029 · BCMP-002 · BCMP-PROGRAM-001 |
| **Method** | Live repository evidence only. No report, summary, or doc trusted — every claim re-verified from code, migration execution, generated OpenAPI, and re-run gates. |
| **Repository** | `C:\Users\abdos\OneDrive\Desktop\EduNova\edunova-erp` @ working tree (uncommitted changeset reviewed as-is) |
| **Date** | 2026-08-02 |

---

## 1. Executive Summary

**DECISION: ✅ PASS WITH FINDINGS**

Thirteen reviews completed against live evidence. BCMP-002 (Enrollment) is a **B+C strangler**: the DDD stack now writes the real production `enrollments` table (additively migrated), the legacy service/schemas were removed after a zero-consumer audit, and the legacy ORM model/repo were retained for frozen-BC consumers (attendance/billing). The review re-executed the full migration chain, the complete test suite, all static gates, and generated the live OpenAPI.

**Verified live:**

- **Runtime chain** — all 14 endpoints execute API adapter → DDD application handler → tenant-scoped repository → UoW (commit only in UoW) → ADR-029 aggregate. Zero legacy imports in the entire enrollment DDD chain (import audit, 8 files).
- **ADR-029 catalog** — 11 states, 19 transitions, 3 ratified initial states, 6 terminal states, stay-active AssignGroup with aggregate-owned history, pause/resume, group-required activate, open-enrollment invariant — all implemented as ratified.
- **Migration** — `d3e8b5f1a902` upgrade/downgrade/re-upgrade re-executed independently on a throwaway database (full chain `ff5db1e83255 → b7e5c2a94d31 → 9c4a7e2f6b10 → d3e8b5f1a902`); single head; dev Postgres at head; additive columns/indexes verified present and cleanly dropped on downgrade.
- **Gates re-executed** — 2,489 passed / ruff clean (app + enrollment suites) / mypy 695 files / compileall OK / configure_mappers OK / OpenAPI 60 paths (57 baseline + 3 additive).
- **ADR compliance** — 0 files under `app/domains/shared/`; 0 files under identity; legacy `Enrollment` model changes strictly additive.

**Findings (2 MEDIUM, 4 LOW):**

- **F-1 (MEDIUM)** — `EnrollmentPaused`/`EnrollmentResumed` omit `tenant_id`, violating ADR-029 §7.3 ("each new/revised event carries `enrollment_id`, `student_id`, `tenant_id` (ADR-027 ambient context)").
- **F-2 (MEDIUM)** — Promote/Transfer/Fail handlers introduce **unratified re-enrollment semantics**: they auto-create a new PENDING enrollment (terminal transition + new row), and the promote re-enroll row carries the **old `level_id` with the new `level_code`** (inconsistent references). ADR-029 §7.2 ratifies these as terminal transitions only; the legacy API never had promote/withdraw/fail (verified against `HEAD`), so no legacy equivalence covers this behavior.
- **F-3 (MEDIUM)** — `remove()` executes an **unscoped DELETE** (tenant filter absent; only `tenant_id=None` is refused). Unreachable via the API today (no DELETE endpoint, `remove()` unused in `app/`), but violates ADR-028 §9's "repos filter every query" letter.
- **F-4 (LOW)** — `list_assignments()` queries `enrollment_group_assignments` without a tenant filter (the table carries `tenant_id` + `ix_ega_tenant_id`); API-safe today (called only from `get_by_id` after a scoped read).
- **F-5 (LOW)** — `app/domains/enrollment/events/__init__.py` exports **11 of 12** events (`GroupChanged` missing), contradicting the "all 12 exported" claims in reports.
- **F-6 (LOW)** — Documentation inaccuracies: Implementation Report test counts understated (domain extension 26 vs actual 32; parity 15 vs actual 17); `enrollment_table.py` docstring claims "legacy-compatible lowercase" storage vocabulary while the mapper (authoritative) uses uppercase name tokens.

None of the findings invalidate the certification of the implemented catalog; F-1 and F-2 must be resolved (or F-2 ratified via an ADR amendment) **before BCMP-003** per the BCMP-PROGRAM-001 gating.

---

## 2. Evidence Matrix (live verification log)

| # | Claim | Verification performed | Outcome |
|---|---|---|---|
| E-1 | 2,489 tests pass | `pytest tests/ -q` (executed) | ✅ **2,489 passed, 0 failed** |
| E-2 | ruff clean (app + enrollment suites) | `ruff check app/` + enrollment test dirs (executed) | ✅ All checks passed |
| E-3 | mypy clean, 695 files | `mypy app/` (executed) | ✅ Success, 695 source files |
| E-4 | compileall OK | `compileall -q app/` | ✅ OK |
| E-5 | configure_mappers OK | `configure_mappers()` | ✅ OK |
| E-6 | Single alembic head; dev at head | throwaway-DB `heads` + dev `alembic current` | ✅ head == current == `d3e8b5f1a902` (both DBs); history linear, zero orphans |
| E-7 | Migration roundtrip | throwaway sqlite: `upgrade head` (4 revisions) → `downgrade -1` → `upgrade head`; PRAGMA inspection before/after | ✅ full chain; downgrade dropped exactly the 4 additive columns + 2 indexes; re-upgrade recreated them |
| E-8 | OpenAPI 60 paths; 13 enrollment; 5 schemas | `app.openapi()` live (executed) | ✅ 60 total; 12 BCMP-002 enrollment paths + 1 pre-existing attendance mount; `EnrollmentCreate/Response`, `GroupAssignmentCreate`, `Promote/WithdrawEnrollmentRequest` |
| E-9 | Zero legacy imports in DDD chain | grep `from app.services|models|repositories|schemas` over 8 enrollment stack files | ✅ only hit: `enrollment_table.py` imports the legacy `EnrollmentStatus` **enum** (storage-type reuse, deliberate — see Obs-2) |
| E-10 | Shared Kernel + Identity untouched | `git diff HEAD --stat` on `app/domains/shared/`, identity domains/infra/api | ✅ zero lines |
| E-11 | Legacy model changes additive | `git diff HEAD -- app/models/enrollment.py` | ✅ +4 enum members, +4 columns, +`Integer` import only |
| E-12 | New-file test counts | `pytest --collect-only` per file | ✅ extension 32 · application-extension 10 · parity 17 · API 26 (= 85) — **report understated 26/15 (F-6)** |
| E-13 | `remove()` unused; no DELETE endpoint | grep `\.remove(` in `app/api/v1/enrollments.py`, `app/application/enrollment/` | ✅ unused — but unscoped (F-3) |
| E-14 | No secrets in new code | grep password/secret/api_key/private key | ✅ clean |
| E-15 | No commits in repository | grep `commit(` in `enrollment_repository.py` | ✅ zero (UoW-only commits) |
| E-16 | Event package completeness | source read `events/__init__.py` | ❌ **11/12 exported — `GroupChanged` missing (F-5)** |
| E-17 | New events carry ratified fields | source read `enrollment_paused.py`/`enrollment_resumed.py` | ❌ **`tenant_id` absent (F-1)** |
| E-18 | Promote/transfer/fail semantics | source read handlers + `git show HEAD:backend/app/api/v1/enrollments.py` (legacy surface) | ❌ **auto re-enrollment not ratified; promote re-enroll stale `level_id` (F-2)** |
| E-19 | `enrollmentstatus` vocabulary | migration + mapper source; live-PG type labels (BCMP-002 smoke) | ✅ uppercase name tokens; defensive lowercase entries; §7.4 equivalences only |
| E-20 | Cancel-on-ACTIVE equivalence | router source `cancel_enrollment` | ✅ dispatches Withdraw on ACTIVE (§7.4 ratified) |

## 3. Runtime Flow Matrix (Review 1)

Every enrollment endpoint traced from source. All 14 endpoints: `require_permission` → `get_current_tenant` → (id-based) `_probe_owned` → handler(repo, uow, publisher) → domain → repo → `SessionUnitOfWork.commit` → post-commit event publish.

| Endpoint | Permission | API adapter | Application handler | Repository method (scoped) | Aggregate method |
|---|---|---|---|---|---|
| `GET /enrollments` | `enrollments.view` | `_run_query` | List / ByStatus / ByStudent | `list_all` / `list_by_status` / `list_by_student` | — |
| `POST /enrollments` | `enrollments.create` | `_run_command` | CreateEnrollmentHandler (+§6.5 invariant) | `has_open_for_student_subject` + `add` | `Enrollment.create` |
| `GET /{id}` | `enrollments.view` | probe + `_run_query` | GetEnrollmentByIdHandler | `get_by_id` (+`list_assignments`) | — |
| `POST /{id}/assign-group` | `enrollments.update` | probe + `_run_command` | AssignGroupEnrollmentHandler | `get_by_id` + `update` (version-guarded) | `assign_group` |
| `POST /{id}/transfer-group` | `enrollments.update` | probe + `_run_command` | TransferEnrollmentCommandHandler | `update` + `add` (re-enroll) | `transfer` (+`create`) ⚠️ F-2 |
| `POST /{id}/activate` | `enrollments.update` | probe + `_run_command` | ActivateEnrollmentHandler | `get_by_id` + `update` | `activate` |
| `POST /{id}/pause` | `enrollments.update` | probe + `_run_command` | PauseEnrollmentHandler | `get_by_id` + `update` | `pause` |
| `POST /{id}/resume` | `enrollments.update` | probe + `_run_command` | ResumeEnrollmentHandler | `get_by_id` + `update` | `resume` |
| `POST /{id}/promote` | `enrollments.update` | probe + `_run_command` | PromoteEnrollmentHandler | `update` + `add` (re-enroll) | `promote` (+`create`) ⚠️ F-2 |
| `POST /{id}/withdraw` | `enrollments.update` | probe + `_run_command` | WithdrawEnrollmentHandler | `get_by_id` + `update` | `withdraw` |
| `POST /{id}/fail` | `enrollments.update` | probe + `_run_command` | FailEnrollmentHandler | `update` + `add` (re-enroll) | `fail` (+`create`) ⚠️ F-2 |
| `POST /{id}/complete` | `enrollments.update` | probe + `_run_command` | CompleteEnrollmentHandler | `get_by_id` + `update` | `complete` |
| `POST /{id}/cancel` | `enrollments.update` | probe + `_run_command` | Cancel **or** Withdraw handler (ACTIVE dispatch, §7.4) | `get_by_id` + `update` | `cancel` / `withdraw` |
| `GET /{id}/attendance` | (pre-existing) | — | — | — | — (attendance module, baseline) |

**Chain integrity:** commit/rollback exist only in `SessionUnitOfWork` (repository source contains zero commit calls — E-15); events published post-commit; no legacy services/repositories/models/schemas in any chain (E-9).

## 4. Domain Extension Audit (Review 2)

| ADR-029 item | Implementation | Verdict |
|---|---|---|
| 11 states (§7) | `EnrollmentStatus`: 8 certified + WAITING_PLACEMENT/WAITING_PAYMENT/PAUSED | ✅ exact |
| 19 transitions (§7.2) | `_valid_transitions`: 4+3+2+6+4 = 19; terminal = PROMOTED/TRANSFERRED/WITHDRAWN/FAILED/CANCELLED/COMPLETED | ✅ exact |
| 3 initial states (§6.3) | `INITIAL_STATES` frozenset; `create()` rejects others | ✅ exact |
| Group-optional create | `create(..., group_id=None, initial_status=...)`; GroupAssignment record on group given | ✅ exact |
| Group-required activate | `activate()` raises without `group_id` (→ 422 via router substring, legacy parity) | ✅ exact |
| AssignGroup (stay-active) | preconditions PENDING/WAITING_PLACEMENT/WAITING_PAYMENT/ACTIVE; status unchanged; closes previous record; appends history; `GroupChanged`; version++ | ✅ exact (§6.2) |
| Pause/Resume | ACTIVE→PAUSED / PAUSED→ACTIVE only (resume refuses non-PAUSED) | ✅ exact |
| PAUSED→COMPLETED | present in transition table (legacy complete-while-paused restored) | ✅ exact |
| GroupAssignment history (§6.6) | aggregate-owned, `_persisted` flag, contiguous append-only, persisted by repo | ✅ exact |
| Open-enrollment invariant (§6.5) | handler check + partial unique index (dual enforcement) | ✅ exact |
| Refs + tenant (§6.4) | subject/program/level/tenant on create; mapper writes `school_id`=tenant | ✅ exact |
| Events (§7.3) | `EnrollmentPaused`/`EnrollmentResumed` — **missing `tenant_id`** | ❌ **F-1** |
| §7.4 equivalences | DRAFT→PENDING, GRADUATED→COMPLETED (read); cancel-on-ACTIVE→Withdraw (API) | ✅ exact |
| No additional semantics | Promote/Transfer/Fail handlers auto-create a new PENDING enrollment | ❌ **F-2** |

## 5. Repository Audit (Review 3)

Class: `SqlAlchemyEnrollmentRepository` (`app/infrastructure/persistence/enrollment/enrollment_repository.py`).

| Requirement | Evidence | Outcome |
|---|---|---|
| Implements contracts | `EnrollmentRepository` (Repository + IReadRepository, 12 methods incl. new `list_assignments`, `has_open_for_student_subject`) | ✅ |
| Tenant filtering — reads | `_scoped()` applied to `get_by_id`, `list_all`, `list_by_status`, `list_by_student`, `list_by_group`, `exists_by_id`, `exists`, `update` | ✅ |
| Tenant filtering — `list_assignments` | **no tenant filter** (assignment table carries `tenant_id` + index) | ❌ **F-4 (LOW)** |
| Tenant filtering — `remove` | **no tenant filter** (only `tenant_id=None` refused) | ❌ **F-3 (MEDIUM)** |
| Optimistic concurrency | `update()`: `WHERE id AND version == base`; rowcount 0 → `ConflictError` → 409 | ✅ |
| No repository commits | zero `commit`/`rollback` calls | ✅ |
| Core tables only | `enrollment_table` + `assignment_table` (SQLAlchemy Core `Table`) | ✅ |
| No ORM leakage | zero `DeclarativeBase`/`mapped_column`/`relationship` imports; only the shared storage enum import (Obs-2) | ✅ |
| Assignment persistence | insert new (`_persisted` flag), UPDATE `ended_at` on close, ordered by `assigned_at` | ✅ |
| Unscoped writes refused | `add`/`remove` raise `ValueError` without tenant | ⚠️ partial — `update()` not refused (Obs-1) |

## 6. Authorization Matrix (Review 4)

| Requirement | Evidence | Outcome |
|---|---|---|
| Every endpoint `require_permission` | 14/14 endpoints declare `Depends(require_permission("enrollments.view\|create\|update"))` | ✅ |
| Tenant propagation | 14/14 declare `tenant_id: str = Depends(get_current_tenant)` (403 without active tenant) | ✅ |
| ICurrentUser | `require_permission` resolves via `get_current_user_required` → `ICurrentUser`; pre-existing AuthorizationService (super-admin bypass = BR-AUTHZ-07, unchanged) | ✅ |
| Ownership checks | `_probe_owned` on all 11 id-based endpoints: scoped existence → cross-tenant 403 `ForbiddenHTTP`; absent → 404; probe is boolean-only (F4 pattern) | ✅ |
| Permission codes | `enrollments.view/create/update` pattern-validated (`module.action`, no catalog); seed unchanged (ID-008A) | ✅ |
| Error mapping | NOT_FOUND→404 · INVALID_STATE→409 (group-must-be-assigned→422 legacy parity) · CONFLICT→409 · VALIDATION→400 (unreachable — no handler emits it) · ConflictError→409 | ✅ |

## 7. Tenant Isolation (Review 5)

| Layer | Verification | Outcome |
|---|---|---|
| Repository reads | `_scoped` on 8/9 read methods (see F-4 for the 9th) | ⚠️ |
| Repository writes | `add` stamps tenant from constructor; `update` scoped + version-guarded; **`remove` unscoped** (F-3, unreachable) | ⚠️ |
| API | cross-tenant GET/activate → 403 (tests); lists tenant-scoped; unscoped probe returns boolean only | ✅ |
| Tests | `TestEnrollmentsTenantIsolation` (API), `TestTenantScoping` (repo, incl. unscoped-add refusal) | ✅ |
| Live PG (BCMP-002 smoke) | tenant-B read = None | ✅ |

## 8. ACL Audit (Review 6)

| Requirement | Evidence | Outcome |
|---|---|---|
| ACL only where ADR-029 permits | translation confined to `enrollment_mapper.py` (§7.4 read equivalences DRAFT→PENDING, GRADUATED→COMPLETED + name-token vocabulary); zero translation in `app/domains/` | ✅ |
| Translation only, no fabrication | every mapped value originates in the aggregate or tenant context; no invented subject/program/level values (the R-1 prohibition honored) | ✅ |
| Defensive entries | lowercase legacy tokens resolve defensively on read | ✅ (documented) |
| Reference mapping | `current_group_id` ↔ `group_id` (naming only, no semantic change) | ✅ |
| ACL lifetime | retained because legacy consumers (attendance/billing) still read the table — consistent with program guidance | ✅ |

## 9. Schema / Migration Audit (Review 7)

Re-executed independently on a throwaway sqlite database (temp alembic.ini; dev Postgres untouched):

| Step | Result |
|---|---|
| `upgrade head` from empty | ✅ `→ ff5db1e83255` → `→ b7e5c2a94d31` → `→ 9c4a7e2f6b10` → `→ d3e8b5f1a902` |
| Post-upgrade schema | ✅ `enrollments` = 16 cols (11 legacy + `tenant_id`, `version`, `level_code`, `level_name`); `ix_enrollments_tenant_id` + partial `uq_enrollments_open_student_subject` present; `enrollment_group_assignments` = 6 cols incl. `tenant_id` + `ix_ega_tenant_id` |
| `downgrade -1` | ✅ `d3e8b5f1a902 → 9c4a7e2f6b10`; PRAGMA confirms exactly the 4 additive columns + 2 indexes dropped; legacy surface intact |
| `upgrade head` (re-upgrade) | ✅ recreated |
| Heads / orphans | ✅ `['d3e8b5f1a902']`; history linear `ff5db1e83255 → b7e5c2a94d31 → 9c4a7e2f6b10 → d3e8b5f1a902`; zero branches |
| Dev Postgres | `alembic current` = `d3e8b5f1a902 (head)` |
| Enum | PG-only `ADD VALUE` in `autocommit_block` + `IF NOT EXISTS`; sqlite skip-guard; downgrade retains members (PG<16, documented) | ✅ |

## 10. Rollback Audit (Review 10)

| Layer | Procedure | Verification |
|---|---|---|
| Migration rollback | `alembic downgrade d3e8b5f1a902` | ✅ executed this review (throwaway DB) — additive columns/indexes dropped; legacy columns untouched |
| Router rollback | remove `app.include_router(enrollments_router)` (main.py:64) + import (main.py:8) — single registration point | ✅ source-verified |
| Feature rollback | same line (cut-over complete; no parallel window remains) | ✅ |
| Database rollback | downgrade + additive-only (no data loss/rewrite); `version` DEFAULT 1 keeps legacy rows valid | ✅ |
| Data | enum members retained on PG<16 (inert) — documented limitation | ✅ |
| Code rollback | the deleted legacy artifacts (`enrollment_service.py`, `schemas/enrollment.py`, service tests) restore from `HEAD` on revert | ✅ (verified their pre-image in git) |

## 11. Documentation Audit (Review 11)

| Document | Claims | Cross-check | Outcome |
|---|---|---|---|
| PROJECT_STATUS.yaml | 10.31.0; BCMP-002 COMPLETED; BCMP-PROGRAM-001 COMPLETED | E-1…E-8, file content | ✅ consistent |
| CHANGELOG.md [10.30.0] | 2,489 passing; 94 new; 60 paths (57+3); single head `d3e8b5f1a902` | E-1, E-8, E-6 | ✅ consistent |
| HANDOFF.md | v10.31.0 narrative; next = BCMP-002R → BCMP-003 | file content | ✅ consistent |
| BCMP-002 Implementation Report | **per-file test counts (extension 26, parity 15)**; "events/__init__.py exports all 12"; "13 paths" | E-12, E-16, E-8 | ❌ **F-6** (actual 32 / 17; exports 11) |
| BCMP-002 Certification Report | 13/13 table; 2,489; 60 paths; 94 new; live-PG smoke | E-1, E-8, report | ✅ consistent (no per-file counts) |
| BCMP-PROGRAM-001 Review | R-1 = BCMP-002R prerequisite for BCMP-003 | this review | ✅ satisfied by this document |

## 12. ADR Compliance (Review 12)

| ADR | Requirement | Evidence | Outcome |
|---|---|---|---|
| ADR-021 (Core Domain Freeze) | frozen BCs untouched; bounded exception additive-only | 0 files under `app/domains/shared/`; enrollment domain changes are exactly the ADR-029 catalog (minus F-2) | ✅ (F-2 is the only un-ADR'd semantic) |
| ADR-025 (Shared Kernel) | SK API unchanged | 0 files under `app/domains/shared/`; SK consumed read-only (`ConcurrencyToken`, `IReadRepository`, `Result/Failure`) | ✅ |
| ADR-026 (Identity frozen) | identity boundaries untouched | 0 files under identity (domains/infra/api/application); identity DI consumed | ✅ |
| ADR-027 (Tenant) | `school_id = tenant_id` 1:1, zero translation | mapper writes both from tenant context; backfill `tenant_id = school_id` | ✅ |
| ADR-028 §9 (Tenant & Concurrency) | tenant_id NOT NULL indexed; repos filter every query; version DEFAULT 1; routers keep tenant+permission | columns/indexes verified; **`remove()`/`list_assignments()` unfiltered (F-3/F-4)** | ⚠️ |
| ADR-028 §14 (13 criteria) | certification with evidence table | BCMP-002 Certification Report 13/13 | ✅ |
| ADR-029 (catalog) | 11/19/3/6; commands; events with §7.3 fields; §7.4 ACL; additive migration | §4 matrix — exact except **F-1** (event fields) and **F-2** (extra semantics) | ⚠️ |

## 13. Security Audit (Review 13)

| Control | Verification | Outcome |
|---|---|---|
| Permission enforcement | 14/14 endpoints gated; 401/403 tests; no bypass paths in router source | ✅ |
| Tenant isolation | scoped reads; unscoped probe boolean-only; cross-tenant 403; **F-3/F-4 scoping gaps (unreachable via API)** | ⚠️ |
| Concurrency | version-guarded `update` → `ConflictError` → 409; partial unique index guards the open-enrollment invariant at DB level | ✅ |
| AuditInfo | `created_at`/`updated_at` NOT NULL (server-side defaults); `created_by`/`updated_by` present but **not populated by DDD writes** (platform-wide actor-fold policy, same as BCMP-001R Obs-4) | ⚠️ INFO |
| Secret handling | grep clean (E-14) | ✅ |
| Privilege escalation | no role/permission changes in the changeset; seed untouched; super-admin bypass pre-existing (BR-AUTHZ-07) | ✅ |
| Error leakage | failure details are domain messages; no stack/entity dump | ✅ |

## 14. Findings

| ID | Severity | Finding | Evidence | Affected file(s) | Reason | Recommendation |
|---|---|---|---|---|---|---|
| **F-1** | MEDIUM | `EnrollmentPaused`/`EnrollmentResumed` omit `tenant_id` — ADR-029 §7.3 mandates `enrollment_id, student_id, tenant_id` (+ mutated refs) for every new/revised event | `EnrollmentPaused(enrollment_id, student_id, group_id, level_code)` — no `tenant_id` | `events/enrollment_paused.py`, `events/enrollment_resumed.py`, `entities/enrollment.py` (pause/resume) | Ratified contract violated; cross-BC consumers cannot correlate tenant without ambient lookup | Add `tenant_id: str` to both events, populate from `self.tenant_id` in `pause()`/`resume()`; extend event tests |
| **F-2** | MEDIUM | Promote/Transfer/Fail handlers auto-create a new PENDING enrollment (terminal transition + new row). ADR-029 §7.2 ratifies terminal-only; legacy API (HEAD: 10 endpoints) never had promote/withdraw/fail. Promote re-enroll also writes **old `level_id` with new `level_code`** — inconsistent references | handler source (`Enrollment.create(...)` after `promote/transfer/fail`); `git show HEAD:...enrollments.py`; ADR-029 §7.2 | `app/application/enrollment/handlers.py` (Promote/Transfer/Fail) | Unratified additional semantics (Review-2 violation); data inconsistency on promoted rows; open-invariant not re-checked for the new row (DB index only) | (a) Ratify re-enrollment via an ADR-029 amendment (define level_id/level_code handling + invariant check), or (b) remove auto-re-enroll and return the terminal DTO. Resolve before BCMP-003 |
| **F-3** | MEDIUM | `remove()` deletes by `id` with **no tenant filter** (only refuses when `tenant_id is None`) — violates ADR-028 §9 "repos filter every query" | `remove()` source | `app/infrastructure/persistence/enrollment/enrollment_repository.py` | Unreachable via API (no DELETE endpoint; `remove()` unused in `app/`), but contract-level cross-tenant deletion risk for future wiring | Apply `_scoped` to the DELETE + refuse unscoped `update` too; add a cross-tenant remove test |
| **F-4** | LOW | `list_assignments()` queries `enrollment_group_assignments` without tenant filter (table has `tenant_id` + `ix_ega_tenant_id`) | `list_assignments()` source | same file | API-safe today (only called from scoped `get_by_id`); violates the same §9 letter | Scope by `assignment_table.c.tenant_id == self._tenant_id` |
| **F-5** | LOW | `events/__init__.py` exports 11 of 12 events — `GroupChanged` missing from imports and `__all__` | `__init__.py` source; tests import from module path (works) | `app/domains/enrollment/events/__init__.py` | Contradicts "all 12 exported" claims (impl report §11, program notes); package-level import of `GroupChanged` would fail | Add `GroupChanged` to imports + `__all__` |
| **F-6** | LOW | Documentation inaccuracies: impl report test counts understated (extension 26→32; parity 15→17); `enrollment_table.py` docstring says storage vocabulary is "legacy-compatible lowercase" while the mapper (authoritative) uses uppercase name tokens | E-12; table docstring vs mapper source | `verification/BCMP-002_IMPLEMENTATION_REPORT.md`; `enrollment_table.py` | Accuracy of governance artifacts | Correct counts (32/17, 85 new-file tests); fix docstring to name-token vocabulary |

## 15. Risk Matrix (observations — INFO)

| ID | Severity | Observation | Evidence | Recommendation |
|---|---|---|---|---|
| Obs-1 | INFO | `update()` does not refuse an unscoped repo (version-guarded only); `_probe_owned` uses an unscoped boolean-only existence probe (F4 pattern, returns no rows) | repository/router source | Keep; fold update-refusal into F-3 fix |
| Obs-2 | INFO | `enrollment_table.py` imports legacy `EnrollmentStatus` for the `status` column type — deliberate storage-type reuse (same enum the legacy ORM readers resolve) | table source | Keep; document as the shared vocabulary contract |
| Obs-3 | INFO | `created_by`/`updated_by` never populated by DDD writes (actor-fold policy pending per ADR-028 §9) | mapper rows (no actor fields) | Track with BCMP-001R Obs-4; future additive sprint |
| Obs-4 | INFO | OpenAPI `securitySchemes` empty; operations declare `security: None` — platform-wide (DI-enforced auth, BCMP-001R Obs-2) | live OpenAPI | Optional platform improvement, out of scope |
| Obs-5 | INFO | `VALIDATION` failure code mapped to 400 but no handler emits it (pydantic handles validation as 422) | `_fail` source | Cosmetic; align or document |
| Obs-6 | INFO | Re-enroll rows created by F-2 handlers bypass the handler-level open-invariant check (DB partial unique index still guards) | handler source | Resolved by F-2 disposition |

## 16. Certification Decision

**PASS WITH FINDINGS** ✅ — BCMP-002 (Enrollment BC) remains certified under this independent review.

- All thirteen reviews completed against live evidence; every claim re-verified (gates re-run, migration chain re-executed, OpenAPI regenerated, legacy surface diffed from `HEAD`).
- **Zero HIGH findings. Two MEDIUM (F-1, F-2 — ADR-029 catalog fidelity) and four LOW (F-3…F-6).**
- The implemented catalog is faithful to ADR-029 on states/transitions/commands/history/invariant/ACL; the deviations are (a) two event payloads missing a ratified field (F-1), and (b) unratified auto-re-enrollment semantics with a reference inconsistency (F-2), plus two ADR-028 §9 scoping letter-violations unreachable via the API (F-3/F-4).
- **Gating per BCMP-PROGRAM-001 R-1/R-2:** resolve F-1 and F-2 (ratify or remove) before BCMP-003 implementation; F-3/F-4 are quick repository-hardening items that should accompany the fix commit.

**Final status: BCMP-002R — CERTIFIED REVIEW COMPLETE.**

---

*Review performed 2026-08-02. Read-only — the only file created is this report; no code, schema, migration, documentation, or commit was modified.*
