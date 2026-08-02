# BCMP-001 — Implementation Report (Teaching BC)

| | |
|---|---|
| **Sprint** | BCMP-001 — Teaching (lessons) modernization — revised per **ADR-028 Amendment A1** (Option Z: Enrollment descoped after Discovery STOP GATE) |
| **Strategy** | **Option B — greenfield** (new table + new API; no legacy counterpart, no ACL, no parallel window, no legacy removal) |
| **Repository** | `C:\Users\abdos\OneDrive\Desktop\EduNova\edunova-erp` |
| **Branch** | `chore/tech-003-repository-hygiene` |
| **Date** | 2026-08-02 |
| **Certification** | **CERTIFIED** — see `verification/BCMP-001_CERTIFICATION_REPORT.md` |

---

## 1. Amendment A1 (governance)

- ADR-028 §10 amended: **BCMP-001 = Teaching (greenfield)**; Enrollment deferred to BCMP-002, **blocked on ADR-029** (domain-extension ADR required before re-running Discovery).
- Discovery evidence: `verification/BCMP-001_DISCOVERY_REPORT.md` — STOP GATE triggered (R-1 CRITICAL: unfillable `subject_id`/`program_id`; R-2 CRITICAL: 5 unmappable statuses + missing commands; R-3/R-4: API contract + business rules absent in frozen domain; R-5: GroupAssignment never persisted).
- Greenfield check performed before implementation: `lessons` table absent from production schema (alembic head had only legacy + identity), lesson entity has no FK coupling to legacy tables (loose string refs), complete app layer (8 commands / 6 queries / 13 handlers) with repository + optimistic locking already tested at domain/application/infrastructure level.

## 2. Phase 1 — Additive schema change (migration `9c4a7e2f6b10`)

**`lessons` table** — exactly mirrors the DDD `lesson_table` plus ADR-028 §9 requirements:

- `tenant_id` (NOT NULL) — ADR-027 mirror (`school_id = tenant_id`, same values, zero translation) with index `ix_lessons_tenant_id`
- `version` (NOT NULL, DEFAULT 1) — ConcurrencyToken optimistic locking
- `created_at` / `updated_at` — audit timestamps
- All 19 domain columns (`group_id`, `lesson_number`, `unit_number`, `level_code`, `program_code`, `teacher_id`, `teacher_name`, `date`, `start_time`, `end_time`, `topic`, `materials_covered`, `teacher_notes`, `substitute_teacher_id`, `substitute_teacher_name`, `postponement_reason`, `cancellation_reason`, `status`, `unit_last_lesson_number`, `level_last_lesson_number`)
- Indexes on `group_id`, `teacher_id` (list-query paths)
- No FKs (DDD loose-reference policy), no legacy coupling — additive only, zero impact on the 23 pre-existing tables

**DDD metadata kept in sync**: `lesson_table` gained `tenant_id` + indexes; `app/db/base.py` registers teaching metadata (same pattern as identity) so `create_all` deployments and the test schema include `lessons`.

**Verified live on dev Postgres** (localhost:5433):
1. `alembic upgrade head` → table created (25 columns, inspected via information_schema)
2. `alembic downgrade -1` → table dropped (`has_table == False`)
3. `alembic upgrade head` → re-applied; `alembic current` = `9c4a7e2f6b10 (head)` (single head maintained)

## 3. Phase 2 — Anti-Corruption Layer

**NOT REQUIRED** (greenfield — no legacy service/model/repository shares the `lessons` name or lifecycle). The sprint's exit criterion #2 is satisfied by evidence: zero legacy references to `lessons`/`Lesson` outside the DDD BC (grep: `app/services`, `app/models`, `app/repositories` contain no lesson artifacts; no `Lesson` ORM model exists).

## 4. Phase 3 — Parallel runtime (feature flag)

**NOT APPLICABLE** — there is no legacy runtime to run in parallel. The only "cut-over" surface is mounting the router in `app/main.py` (single-line, trivially reversible: removing the `include_router(lessons_router)` line returns the API to the 10.27.0 state; the migration is independently reversible via downgrade).

## 5. Phase 4 — Data validation

**NOT APPLICABLE** — no pre-existing rows (table created empty). Behavioral validation is covered by the API parity tests (`tests/api/business/test_lessons_api.py`): every command surface tested end-to-end against the real identity + business schema (SQLite full-schema, same pattern as ID-008A tests) plus a live Postgres repo smoke test (add → tenant-isolated read → update with version bump → remove).

## 6. Phase 5 — Cut-over

**`app/api/v1/lessons.py`** — 10 operations on 9 paths:

| Method | Path | Permission | Handler(s) |
|---|---|---|---|
| GET | `/lessons` | `teaching.view` | ListLessons / ByStatus / ByGroup / ByTeacher (filter params) |
| POST | `/lessons` | `teaching.create` | CreateLessonHandler |
| GET | `/lessons/{id}` | `teaching.view` | GetLessonByIdHandler |
| POST | `/lessons/{id}/start` | `teaching.update` | StartLessonHandler |
| POST | `/lessons/{id}/complete` | `teaching.update` | CompleteLessonHandler |
| POST | `/lessons/{id}/cancel` | `teaching.update` | CancelLessonHandler |
| POST | `/lessons/{id}/postpone` | `teaching.update` | PostponeLessonHandler |
| POST | `/lessons/{id}/reschedule` | `teaching.update` | RescheduleLessonHandler |
| PUT | `/lessons/{id}/teacher` | `teaching.update` | ReplaceTeacherHandler |
| POST | `/lessons/{id}/note` | `teaching.update` | AddLessonNoteHandler |

**Application-adapter rules (ADR-028: adapters live in application/API layers, never in `app/domains/`):**
- **Tenant scoping**: `SqlAlchemyLessonRepository(session, tenant_id=tenant_id)` constructed per request from `get_current_tenant`; every query (`get_by_id`, `exists_by_id`, `update`, `remove`, `list_*`, `count_completed_in_level`) is filtered by `tenant_id`; `add`/`remove` **refuse** unscoped writes (`ValueError`).
- **403 vs 404 (ID-008A F4 pattern)**: `_probe_owned` — scoped lookup, then a probe-only unscoped existence check disambiguates cross-tenant (403 `ForbiddenHTTP`) from absent (404). Probe returns no data.
- **Error mapping**: `NOT_FOUND → 404`, `INVALID_STATE → 409`, `VALIDATION → 400`, `UNKNOWN → 500`; `ConflictError` (ConcurrencyToken version clash) → 409.
- **DI**: `SessionUnitOfWork` + `InMemoryEventPublisher` per request (post-commit event publish, PSR-001 pattern).

**Authorization**: permission codes `teaching.view/create/update` added to the idempotent seed baseline (`scripts/seed_identity_roles.py`) — School Admin gets all three, Teacher gets `view` + `update`. `require_permission` guarantees 401 (unauthenticated) / 403 (missing code) unchanged from the ID-008A posture.

**Registration**: `app/main.py` — `app.include_router(lessons_router)`. OpenAPI: **57 paths** (48 + 9).

## 7. Phase 6 — Legacy removal

**NOT APPLICABLE** — nothing to remove (greenfield; no legacy lessons service/model/repository ever existed). Zero-consumer audit trivially satisfied; no legacy file touched.

## 8. Quality gates (all executed)

| Gate | Command | Outcome |
|---|---|---|
| Regression | `pytest tests/ -q` | **2,403 passed** (2,386 + 17 new), 0 failures |
| Lint | `ruff check app/` | clean |
| Types | `mypy app/` | Success (695 files) |
| Bytecode | `compileall app tests` | OK |
| Mappers | `configure_mappers()` | OK |
| Migrations | `alembic heads` / `current` | single head `9c4a7e2f6b10` |
| Migration roundtrip | `upgrade head` → inspect → `downgrade -1` → inspect → `upgrade head` | table created / dropped / re-created |
| Live smoke | repo add/get/update/remove on dev Postgres | tenant isolation + version bump verified |
| API inventory | `app.openapi()['paths']` | 57 paths, lessons router present |

## 9. Rollback plan (verified)

1. **API**: remove `app.include_router(lessons_router)` from `main.py` (or revert commit) — API returns to 10.27.0 shape (48 paths).
2. **Schema**: `alembic downgrade 9c4a7e2f6b10` drops `lessons` — verified live.
3. **Data**: table is greenfield; no data to reconcile.
4. **Seed**: `teaching.*` permission codes are additive and harmless if roles retain them; re-running seed is idempotent.

---

*BCMP-001 implementation completed 2026-08-02. Evidence: `verification/BCMP-001_CERTIFICATION_REPORT.md` (13-criterion table).*
