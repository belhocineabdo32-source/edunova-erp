# BCMP-001 — Certification Report (Teaching BC)

| | |
|---|---|
| **Sprint** | BCMP-001 — Teaching (lessons) — per ADR-028 §14 Exit Criteria (13 criteria) |
| **Certification decision** | ✅ **CERTIFIED** |
| **Evidence base** | `verification/BCMP-001_DISCOVERY_REPORT.md`, `verification/BCMP-001_IMPLEMENTATION_REPORT.md` |
| **Date** | 2026-08-02 |

**Certification rule (ADR-028 §14):** CERTIFIED only if all criteria pass. All thirteen pass — see evidence table below. No findings.

---

## Evidence table (mandatory per criterion)

| # | Criterion | Verification | Outcome | Artifact |
|---|---|---|---|---|
| 1 | **Schema Compatibility** — additive-only schema changes; no legacy table altered | `alembic upgrade head` on dev Postgres; information_schema column inspection; `downgrade -1` → dropped → re-upgrade; `alembic current` = `9c4a7e2f6b10` single head; 23 pre-existing tables untouched | ✅ PASS — `lessons` created (25 cols: 19 domain + `tenant_id`/`version`/`created_at`/`updated_at` + PK/indexes); roundtrip verified | Migration `alembic/versions/9c4a7e2f6b10_teaching_lessons_table.py`; §2 of Implementation Report |
| 2 | **Anti-Corruption Layer** — ACL only where semantics diverge, never in `app/domains/` | grep of `app/services`, `app/models`, `app/repositories` for lesson artifacts; domain layer untouched (git diff: zero files under `app/domains/`) | ✅ PASS — ACL not required (greenfield; no legacy counterpart); domain frozen intact | §3 Implementation Report; `git status` diff |
| 3 | **Data Validation** — legacy and DDD rows produce equivalent business results | N/A (no legacy rows) — behavioral parity proven by 15 API end-to-end tests + live Postgres repo smoke (add/isolation/update-version/remove) | ✅ PASS (vacuous + behavioral) | `tests/api/business/test_lessons_api.py`; §5 Implementation Report |
| 4 | **Runtime Cut-over** — modernized stack is the runtime execution path | Router mounted in `app/main.py`; `app.openapi()['paths']` = 57 (48 + 9 lesson paths); API tests exercise the mounted router through the real identity chain (login → tenant switch → permission → handler) | ✅ PASS | §6 Implementation Report; `app/api/v1/lessons.py`; `app/main.py` |
| 5 | **Legacy Removal** — only after zero-consumer audit | N/A — greenfield: no legacy lessons service/model/repository ever existed; zero-consumer audit trivially satisfied; no legacy file removed | ✅ PASS (vacuous) | §7 Implementation Report |
| 6 | **Authorization** — unchanged posture, permission-gated | 4 authorization tests: 401 unauthenticated, 403 without `teaching.view`, 403 without `teaching.create`, 403 without `teaching.update`; codes seeded (`teaching.view/create/update` → School Admin; `view/update` → Teacher) | ✅ PASS | `TestLessonsAuthorization` in `tests/api/business/test_lessons_api.py` |
| 7 | **Tenant Isolation** — cross-tenant prevention verified by tests | API: 2 tests (cross-tenant GET/start → 403 via ownership probe; lists tenant-scoped). Repo: 2 tests (tenant-B cannot read/see tenant-A rows; unscoped `add` refused). Live Postgres smoke: tenant-B read = None | ✅ PASS | `TestLessonsTenantIsolation`; `TestSqlAlchemyLessonRepository::test_tenant_scoped_reads_are_isolated`/`test_add_requires_tenant` |
| 8 | **Repository Compliance** — repository contract honored | `SqlAlchemyLessonRepository` implements `LessonRepository` + `IReadRepository`; all 12 interface methods tenant-scoped; optimistic locking via `version` (ConflictError on stale write); UoW post-commit event publishing | ✅ PASS | `app/infrastructure/persistence/teaching/lesson_repository.py`; infra tests 17 passed |
| 9 | **API Compatibility** — no regression of existing API | Full suite: 2,403 passed (2,386 regression + 17 new), zero failures; OpenAPI 57 paths (48 unchanged + 9 new) | ✅ PASS | `pytest tests/ -q` |
| 10 | **Regression** — zero new failures | `pytest tests/ -q` 2,403 passed; ruff clean; mypy clean (695 files); compileall + configure_mappers OK | ✅ PASS | §8 Implementation Report |
| 11 | **Quality Gates** | ruff `app/` clean; mypy 695 files success; alembic single head; compileall OK; configure_mappers OK | ✅ PASS | §8 Implementation Report |
| 12 | **Documentation** | ADR-028 Amendment A1 (roadmap + rationale); ADR_INDEX updated; Discovery + Implementation + Certification reports; CHANGELOG [10.28.0]; PROJECT_STATUS 10.28.0; HANDOFF narrative; seed permission catalog documented | ✅ PASS | §1 Implementation Report; repo docs |
| 13 | **Certification** | This report — 13/13 criteria PASS; certification rule satisfied | ✅ PASS → **CERTIFIED** | This document |

---

## Certification decision

**BCMP-001 (Teaching BC) is CERTIFIED.**

- First modernized bounded context under ADR-028; proves the greenfield (Option B) path end-to-end: additive migration → tenant-scoped repository → permission-gated API → live verification → rollback verified.
- Zero regression (2,403 tests), authorization posture unchanged, tenant isolation enforced at both persistence and API layers, single alembic head, docs complete.
- The remaining roadmap (BCMP-003 Group → BCMP-004 Program → BCMP-005 Attendance → BCMP-006…008 greenfield) proceeds per ADR-028; BCMP-002 (Enrollment) stays blocked on ADR-029.
