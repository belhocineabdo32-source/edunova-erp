# BCMP-002 — Implementation Report (Enrollment BC)

**Version**: 10.30.0 · **Date**: 2026-08-02 · **Bounded context**: Enrollment
**Authority**: ADR-029 (ratified catalog — source of truth), ADR-028 §14 (exit criteria), ADR-021 (bounded exception §13)
**Branch**: `chore/tech-003-repository-hygiene` · **Head revision**: `d3e8b5f1a902` (base `9c4a7e2f6b10`)

---

## 0. Execution summary

BCMP-002 implemented ADR-029 across all phases: additive domain extension
(3 states / 3 commands / 2 events / 19 transitions / 8 business rules),
additive persistence (one migration, additive-only), status-vocabulary ACL
at the mapper (never in `app/domains/`), application layer, DDD-backed
router replacement with the full legacy surface preserved, cut-over,
zero-consumer legacy removal, and rollback. All 13 ADR-028 §14 exit
criteria PASS — **CERTIFIED** (see Certification Report).

Key execution discoveries (documented, not invented around):
1. **Storage vocabulary is the enum NAMES** (verified live: `enum_range(NULL::enrollmentstatus)` = `{DRAFT,WAITING_PLACEMENT,WAITING_PAYMENT,ACTIVE,PAUSED,COMPLETED,CANCELLED,TRANSFERRED,GRADUATED}`). The mapper therefore uses name tokens for all 11 states; the migration adds the 4 new members (`PENDING/PROMOTED/WITHDRAWN/FAILED`) as uppercase names, keeping legacy ORM readers (attendance BC) functional on both PG and sqlite.
2. **PG 12+ `ADD VALUE` transaction restriction**: enum extension runs in `op.get_context().autocommit_block()` (documented PG pattern) — otherwise the partial unique index predicate referencing new values fails with `UnsafeNewEnumValueUsage`.
3. **Legacy `Enrollment` model + `EnrollmentRepository` + `EnrollmentStatus` MUST survive**: `attendance_service.py`/`billing_service.py` (frozen BCs) consume them. Only `enrollment_service.py`, `app/schemas/enrollment.py`, and their service tests were zero-consumer and removed.

## 1. Phase 1 — Domain extension (ADR-029 §6–§7)

| ADR-029 item | Implementation |
|---|---|
| 3 new states | `WAITING_PLACEMENT`, `WAITING_PAYMENT`, `PAUSED` added to `EnrollmentStatus` (11 states total) |
| Transition table §7.2 | `_valid_transitions` dict — 19 transitions, 6 terminal states, `INITIAL_STATES` frozenset |
| Group-optional create (§6.3) | `Enrollment.create(..., group_id=None, initial_status=...)`; initial restricted to ratified set; invalid → `InvalidEnrollmentStateError` |
| Activate guard (BR-ENR-03) | `activate()` requires `group_id` (legacy parity: API 422) |
| 3 commands (§6.2) | `AssignGroupEnrollmentCommand` (stay-active; status unchanged; history appended; `GroupChanged`), `PauseEnrollmentCommand` (ACTIVE→PAUSED, `EnrollmentPaused`), `ResumeEnrollmentCommand` (PAUSED→ACTIVE only — non-PAUSED rejected explicitly, `EnrollmentResumed`) |
| GroupAssignment history (§6.6) | Aggregate-owned `GroupAssignment` records (`GroupAssignment.create`/`close`/`is_active`); reassignment closes previous (contiguous append-only) |
| Refs + tenant invariant (§6.4) | `subject_id`/`program_id`/`level_id`/`tenant_id` required on create; aggregate carries `created_at`/`updated_at` (mapper-populated, read-only) |
| Open-enrollment invariant (§6.5) | `EnrollmentRepository.has_open_for_student_subject(tenant_id, student_id, subject_id)` + partial unique index (double enforcement) |
| Events | `EnrollmentCreated` extended (additive fields with defaults); 6 legacy event dataclasses widened `group_id: str | None` (group-optional create) — annotation-only, additive |
| Equivalences (§7.4) | `graduated`→COMPLETED, `draft`→PENDING (read side, mapper); active-cancel→WITHDRAWN (API dispatch) |

Tests: `tests/domains/enrollment/test_enrollment_extension.py` (32) — initial states, group guards, assign/pause/resume, 19-transition table, forbidden transitions.

## 2. Phase 2 — Additive persistence (ADR-029 §9)

Migration `alembic/versions/d3e8b5f1a902_enrollment_modernization.py` (single revision, base `9c4a7e2f6b10`):

| Change | Detail |
|---|---|
| `enrollments.tenant_id` | `String(36) NOT NULL DEFAULT ''`; backfill `UPDATE enrollments SET tenant_id = school_id` (ADR-027 1:1, zero translation) |
| `enrollments.version` | `Integer NOT NULL DEFAULT 1` (ConcurrencyToken) |
| `enrollments.level_code` / `level_name` | denormalized display copies (`NOT NULL DEFAULT ''`) |
| `ix_enrollments_tenant_id` | tenant lookup index |
| `uq_enrollments_open_student_subject` | partial unique `(tenant_id, student_id, subject_id) WHERE status NOT IN ('COMPLETED','CANCELLED','TRANSFERRED','GRADUATED','PROMOTED','WITHDRAWN','FAILED')` — dialect kwargs for PG + sqlite |
| `enrollmentstatus` (PG native) | `ADD VALUE IF NOT EXISTS 'PENDING'/'PROMOTED'/'WITHDRAWN'/'FAILED'` inside `autocommit_block()` (PG 12+ restriction); sqlite audited via skip-guard |
| `enrollment_group_assignments.tenant_id` | `NOT NULL DEFAULT ''`; correlated-subquery backfill from enrollments (sqlite-safe); `ix_ega_tenant_id` |

**Downgrade** verified: drops the 4 columns, 2 indexes, and `ega.tenant_id`; enum members retained (PG < 16 cannot `DROP VALUE`; additive members are inert) — documented limitation. Roundtrip verified by `test_identity_migration_upgrade_downgrade_and_idempotency` (full chain `ff5db1e83255 → b7e5c2a94d31 → 9c4a7e2f6b10 → d3e8b5f1a902`).

DDD table def (`enrollment_table.py`) mirrors production shape (25 columns, `current_group_id`, `status` as `Enum(EnrollmentStatus, name="enrollmentstatus")` — required for native PG typing; `school_id` mirror retained until zero-consumer). Mapper (`enrollment_mapper.py`) is the only status/name translation point: `status_to_storage`/`status_from_storage` (name tokens + §7.4 equivalences), `TERMINAL_STORAGE_STATUSES`, `enrollment_to_row`/`row_to_enrollment` (group_id↔current_group_id, version tokens, assignments), `assignment_to_row`/`row_to_assignment`.

`SqlAlchemyEnrollmentRepository(session, tenant_id)` — tenant-scoped on **every** query (`_scoped`), unscoped `add()`/`remove()` refused, `ConflictError` on version clash in `update()`, GroupAssignment inserts/closure persisted in `update()` (`_persisted` flag), `list_by_status` translates DDD→storage, `has_open_for_student_subject` uses terminal storage set.

## 3. Phase 3 — Anti-Corruption Layer

ACL exists **only** in the persistence mapper (infrastructure adapter): status vocabulary translation (name tokens; `DRAFT`→PENDING, `GRADUATED`→COMPLETED per §7.4 — the documented read equivalences) and `group_id`↔`current_group_id` reference mapping. **Zero ACL in `app/domains/`** — `git diff` confirms 0 files under `app/domains/shared/` and zero Shared-Kernel changes. No other BC modified (`attendance_service.py`, `billing_service.py` untouched; legacy model/repo/enum retained for them).

## 4. Phase 4 — Application layer

`commands.py`: `CreateEnrollmentCommand` extended (refs/tenant/`initial_status`/group-optional); new `AssignGroupEnrollmentCommand`, `PauseEnrollmentCommand`, `ResumeEnrollmentCommand`; terminal commands unchanged. `handlers.py`: create enforces the open-enrollment invariant (CONFLICT); promote/transfer/fail are **terminal-only** (no automatic re-enrollment — per ADR-029 §7.2, corrected in BCMP-002A after BCMP-002R); `TransferEnrollmentHandler = TransferEnrollmentCommandHandler` alias keeps package exports stable. `dtos.py`: `EnrollmentDTO` extended (refs, tenant, version, timestamps).

## 5. Phase 5 — Router replacement (`app/api/v1/enrollments.py`)

Legacy surface preserved (10 paths) + 3 ADR-029 additive paths (promote/withdraw/fail):

```
GET    /enrollments[?status=&student_id=]     enrollments.view
POST   /enrollments                           enrollments.create  (201)
GET    /enrollments/{id}                      enrollments.view
POST   /enrollments/{id}/assign-group         enrollments.update  (stay-active, history)
POST   /enrollments/{id}/transfer-group       enrollments.update  (terminal only — ACTIVE → TRANSFERRED; stay-active transfers use assign-group per ADR-029 §6.2)
POST   /enrollments/{id}/activate             enrollments.update
POST   /enrollments/{id}/pause                enrollments.update
POST   /enrollments/{id}/resume               enrollments.update
POST   /enrollments/{id}/promote              enrollments.update  (ADD)
POST   /enrollments/{id}/withdraw             enrollments.update  (ADD)
POST   /enrollments/{id}/fail                 enrollments.update  (ADD)
POST   /enrollments/{id}/complete             enrollments.update
POST   /enrollments/{id}/cancel               enrollments.update  (ACTIVE → Withdraw per §7.4)
```

Patterns (ratified BCMP-001): `require_permission` gates; `_probe_owned` F4 (403 vs 404, unscoped probe only); tenant-scoped `SqlAlchemyEnrollmentRepository`; `SessionUnitOfWork` + `InMemoryEventPublisher`; error mapping NOT_FOUND→404 / INVALID_STATE→409 / CONFLICT→409 / VALIDATION→400; **legacy parity**: activate-without-group → 422 (GroupRequired was 422), invalid `initial_status` → 422 (pydantic pattern), invalid status filter → 422. Response carries legacy alias fields (`school_id`, `current_group_id`) + canonical DDD fields (`tenant_id`, `group_id`, DDD status, `version`, timestamps).

## 6. Phase 6 — Cut-over

The mounted router (`app/main.py` include unchanged) now executes the DDD stack end-to-end. Cut-over verification: 26 API e2e tests exercise the real identity chain (login → tenant switch → permission → handler → repo → PG-shaped sqlite schema) — authorization, tenant isolation, lifecycle, invariant, parity mappings, error mapping all verified through HTTP. `app.openapi()['paths']` = **60** (57 pre-existing + 3 additive).

## 7. Phase 7 — Data validation parity

| Check | Evidence |
|---|---|
| DDD→legacy read parity | `TestLegacyReaderParity` (3 tests): legacy ORM reads DDD-written rows as `EnrollmentStatus.PENDING/ACTIVE/WAITING_PAYMENT`, tenant mirror, version — the exact path `attendance_service.py` uses |
| Legacy→DDD read parity | DDD reads legacy `DRAFT` row → PENDING (test + live PG) |
| Status vocabulary | `TestStatusVocabularyParity` (5 tests): all 11 states roundtrip; `DRAFT`/`GRADUATED` equivalences; terminal set covers both |
| Lifecycle parity | 26 API tests + `TestFullLifecycle`-style repo tests; cancel-on-ACTIVE → WITHDRAWN (documented equivalence §7.4) |
| Live Postgres | 11-step smoke (below) |

Live Postgres smoke (dev DB, native enum): DDD insert (PENDING + WAITING_PLACEMENT group-less) → legacy ORM read (PENDING/tenant/version) → DDD read of `DRAFT` row → assign-group history (2 records, closed/active) → activate → pause/resume → invariant per-tenant/subject → **partial unique index rejected open duplicate (UniqueViolation); terminal duplicate allowed** → cross-tenant None → stale-write ConflictError → withdraw → legacy reads WITHDRAWN. All passed; smoke rows cleaned.

## 8. Phase 8 — Legacy removal (zero-consumer audit)

Audit: `grep -rn "enrollment_service|schemas.enrollment" app tests scripts alembic` → consumers were exactly the router being replaced. Removed:
- `app/services/enrollment_service.py`
- `app/schemas/enrollment.py`
- `tests/services/test_enrollment_service.py`

**Retained** (frozen-BC consumers): legacy `Enrollment` model, legacy `EnrollmentRepository` (models-based), `EnrollmentStatus` enum (extended additively with 4 members), `EnrollmentGroupAssignment` model (additive `tenant_id`).

## 9. Phase 9 — Rollback plan (verified)

1. **API**: revert the router rewrite (or commit revert) — legacy surface shape is unchanged; only internals differ.
2. **Schema**: `alembic downgrade d3e8b5f1a902` drops the additive columns/indexes (verified in the migration roundtrip test); enum members remain (PG limitation, inert).
3. **Data**: no drops/renames — nothing to reconcile; `version` DEFAULT 1 means legacy writers (none remain for enrollments) would not break.
4. **Seed**: `enrollments.*` permission codes unchanged (ID-008A); no seed changes needed.

## 10. Quality gates (all executed)

| Gate | Command | Outcome |
|---|---|---|
| Regression | `pytest tests/ -q` | **2,489 passed** (2,403 baseline − 8 removed legacy service tests + 94 new), 0 failures |
| Lint | `ruff check app/` + enrollment tests | clean (pre-existing F-06 findings in other test files unchanged) |
| Types | `mypy app/` | Success (695 files) |
| Bytecode | `compileall app/` | OK |
| Mappers | `configure_mappers()` | OK |
| Migrations | `alembic heads` | single head `d3e8b5f1a902` |
| Migration roundtrip | sqlite chain test (upgrade→downgrade→re-upgrade) | PASS (`test_identity_migration...`) |
| API inventory | `app.openapi()['paths']` | 60 paths (57 + 3 additive enrollment) |
| Live PG | migration applied + 11-step repo smoke + partial-index verification | all PASS; rows cleaned |

## 11. Files changed (this BC)

**Domain**: `enrollment_status.py` (11 states), `enrollment.py` (create/assign_group/pause/resume/guards), `group_assignment.py` (history), `repositories/enrollment_repository.py` (+`list_assignments`, +`has_open_for_student_subject`), events `enrollment_paused.py`/`enrollment_resumed.py` (new), `enrollment_created.py` (+fields), 6 events widened (`group_id: str | None`).
**Infrastructure**: `enrollment_table.py` (production-shape), `enrollment_mapper.py` (vocabulary ACL), `enrollment_repository.py` (tenant-scoped), migration `d3e8b5f1a902`.
**Legacy models (additive)**: `app/models/enrollment.py` (+`tenant_id`/`version`/`level_code`/`level_name`, +4 enum members), `app/models/enrollment_group_assignment.py` (+`tenant_id`).
**Application**: `commands.py`, `handlers.py`, `dtos.py`.
**API**: `app/api/v1/enrollments.py` (rewrite).
**Removed**: `app/services/enrollment_service.py`, `app/schemas/enrollment.py`, `tests/services/test_enrollment_service.py`.
**Tests (+94)**: `test_enrollment_extension.py` (32), `test_enrollment_application_extension.py` (10), `test_enrollment_parity.py` (17), `test_enrollments_api.py` (26), 3 existing suites updated (75 create() call sites + conftest scoping + enum expectations).
**Docs**: this report + Certification Report; PROJECT_STATUS/CHANGELOG/HANDOFF → 10.30.0.
