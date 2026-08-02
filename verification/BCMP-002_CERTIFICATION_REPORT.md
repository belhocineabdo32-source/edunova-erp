# BCMP-002 — Certification Report (Enrollment BC)

**Version**: 10.30.0 · **Date**: 2026-08-02 · **BC**: Enrollment
**Authority**: ADR-029 (ratified catalog), ADR-028 §14 (13 exit criteria), ADR-021 §13 (bounded exception)
**Migration**: `d3e8b5f1a902` (base `9c4a7e2f6b10`, single head) · **Tests**: 2,489 passed

---

## Evidence table (mandatory per criterion)

| # | Criterion | Verification | Outcome | Artifact |
|---|---|---|---|---|
| 1 | **Schema Compatibility** — additive-only schema changes; no legacy table altered/dropped | `alembic upgrade head` on dev Postgres + sqlite chain `ff5db1e83255→b7e5c2a94d31→9c4a7e2f6b10→d3e8b5f1a902` + downgrade; information_schema inspection (4 additive cols, 2 tenant indexes, partial unique index); PG enum extended 9→13 members | ✅ PASS — additive-only (columns/indexes/enum members); downgrade verified; PG<16 enum-member retention documented | Migration `d3e8b5f1a902`; Implementation §2 |
| 2 | **Anti-Corruption Layer** — only where semantics diverge, never in `app/domains/` | ACL confined to `enrollment_mapper.py` (status vocabulary name-tokens + §7.4 equivalences `DRAFT`→PENDING/`GRADUATED`→COMPLETED + `current_group_id`↔`group_id`); git diff: **0 files under `app/domains/shared/`**, 0 Shared-Kernel changes; legacy model/repo/enum retained for attendance/billing (frozen) | ✅ PASS | Implementation §3; `git status` diff |
| 3 | **Data Validation** — legacy and DDD rows produce equivalent business results | `TestLegacyReaderParity` (legacy ORM reads DDD rows: PENDING/ACTIVE/WAITING_PAYMENT + tenant + version — the attendance-service path); DDD reads legacy `DRAFT` row → PENDING; 11-step live-PG smoke incl. legacy re-reads after every transition | ✅ PASS | `tests/infrastructure/enrollment/test_enrollment_parity.py`; Implementation §7 |
| 4 | **Runtime Cut-over** — modernized stack is the runtime execution path | Router rewrite in place; 26 API e2e tests exercise the mounted router through the real identity chain (login → tenant switch → permission gate → DDD handler → tenant-scoped repo); OpenAPI 60 paths (57 + 3 additive) | ✅ PASS | `app/api/v1/enrollments.py`; `TestEnrollments*` in `tests/api/business/test_enrollments_api.py` |
| 5 | **Legacy Removal** — only after zero-consumer audit | Grep audit: `enrollment_service`/`schemas.enrollment` consumers = the replaced router only → removed `enrollment_service.py`, `schemas/enrollment.py`, `test_enrollment_service.py`; legacy `Enrollment` model/repo/enum **retained** (attendance/billing consumers) | ✅ PASS | Implementation §8 |
| 6 | **Authorization** — unchanged posture, permission-gated | 4 API tests: 401 unauthenticated; 403 without `enrollments.view`; 403 without `enrollments.create`; 403 without `enrollments.update` (state-change on owned row); codes unchanged from ID-008A (seed untouched) | ✅ PASS | `TestEnrollmentsAuthorization` |
| 7 | **Tenant Isolation** — cross-tenant prevention verified by tests | API: cross-tenant GET/activate → 403 (ownership probe); lists tenant-scoped; open-invariant per-tenant. Repo: cross-tenant `get_by_id` = None; unscoped `add()` refused; live PG: tenant-B read = None | ✅ PASS | `TestEnrollmentsTenantIsolation`; `TestTenantScoping`; PG smoke #9 |
| 8 | **Repository Compliance** — repository contract honored | `SqlAlchemyEnrollmentRepository` implements `EnrollmentRepository` + `IReadRepository` (12 methods, incl. new `list_assignments`/`has_open_for_student_subject`); every query `_scoped`; optimistic locking → `ConflictError`; GroupAssignment history persisted in `update()`; UoW post-commit events | ✅ PASS | `app/infrastructure/persistence/enrollment/enrollment_repository.py`; infra suites (32 tests) |
| 9 | **API Compatibility** — no regression of existing API | Full suite 2,489 passed, 0 failures; OpenAPI 60 paths (57 unchanged + 3 additive: promote/withdraw/fail); legacy alias fields `school_id`/`current_group_id` retained in responses; legacy status-code parity (activate-without-group 422, conflicts 409, not-found 404); cancel-on-ACTIVE dispatches Withdraw (documented §7.4 equivalence) | ✅ PASS | `pytest tests/ -q`; Implementation §5 |
| 10 | **Regression** — zero new failures | `pytest tests/ -q`: 2,489 passed (2,403 baseline − 8 removed + 94 new), 0 failures; ruff (app + enrollment tests) clean; mypy 695 files clean; compileall; configure_mappers | ✅ PASS | Implementation §10 |
| 11 | **Quality Gates** | ruff `app/` + enrollment suites clean (pre-existing F-06 test-lint findings in other files unchanged); mypy 695 files; alembic single head `d3e8b5f1a902`; compileall OK; configure_mappers OK | ✅ PASS | Implementation §10 |
| 12 | **Documentation** | ADR-029 (already approved/frozen); this Implementation + Certification reports; PROJECT_STATUS 10.30.0 (enrollment BC modernized); CHANGELOG [10.30.0]; HANDOFF updated (next: BCMP-003 Group) | ✅ PASS | repo docs |
| 13 | **Certification** | This report — 13/13 criteria PASS; certification rule satisfied | ✅ PASS → **CERTIFIED** | This document |

---

## Certification decision

**BCMP-002 (Enrollment BC modernization) is CERTIFIED — 13/13 ADR-028 §14 exit criteria PASS.**

- The ADR-029 catalog was implemented as ratified: 11 states, 19 transitions, BR-ENR-01…08, 12 events, additive-only schema, stay-active AssignGroup with aggregate-owned history, pause/resume, open-enrollment invariant (application + partial unique index), §7.4 equivalences as documented ACL.
- No new ADR required; no feature invented beyond the frozen catalog; no Shared-Kernel/Identity/other-BC changes.
- Live Postgres verification completed end-to-end, including the two execution discoveries (name-token storage vocabulary; PG `ADD VALUE` autocommit pattern) that were resolved **within** the ratified catalog — no catalog deviation.
- Residual risks (tracked, not blocking): enum members retained on downgrade (PG<16 limitation, inert); sqlite test envs cannot exercise the native enum (covered by the live-PG smoke instead); DDD-writer-only `enrollments` (legacy writers were removed with the service — attendance/billing are read-only consumers).

---
*Next: BCMP-003 (Group B+C) per ADR-028 roadmap, or as directed.*
