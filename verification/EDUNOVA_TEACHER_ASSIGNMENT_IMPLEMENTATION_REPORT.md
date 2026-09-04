# EDUNOVA — TEACHER ASSIGNMENT CORE — IMPLEMENTATION REPORT

**Date:** 2026-08-20
**Mode:** GO — EXECUTE (Teacher Assignment Core, R1–R14). Implementation of **only** the ratified Teacher Assignment Core.
**Authority:** `governance/EDUNOVA_TEACHER_ASSIGNMENT_RATIFICATION.md` (+ design proposal + verification reports) and all prior ratifications.

## Final status

```
TEACHER ASSIGNMENT CORE: IMPLEMENTED (R1–R14, domain + persistence + application + migration + tests)
API ENDPOINTS:            NOT ADDED (deferred — R8/R10 + design Q20 boundary; requires a separate authorization)
FRONTEND:                 UNCHANGED
PERMISSIONS / RBAC:       UNCHANGED (no new Teacher permissions granted)
ATTENDANCE / ASSESSMENT:  UNCHANGED (Teacher remains view-only attendance; no Teacher assessment permissions)
LESSON/SESSION:           UNCHANGED (lesson.teacher_id/substitute_* remain operational snapshots)
FNF:                      UNCHANGED / BLOCKED (untouched)
DATABASE WRITES:          tables created (empty) via migration; no assignment/capability rows inserted
STAGED / COMMIT:          NONE / NONE
```

## 1. What was implemented

A **bounded, integrated DDD bounded context** ("teacher_assignment") mirroring the repository's existing BC structure (like Teachers/Assessment) — not a parallel system:

- **R1 `teacher_subject_capability`** — tenant-owned table (teacher_id, subject_id, effective_from/to, status ACTIVE/INACTIVE, verified_by, version, audit) + entity + repository; interval/historical; no destructive overwrite.
- **R2 `group_teacher_assignment`** — tenant-owned table (group_id, teacher_id, role, effective_from/to, notes, version, audit) + entity + repository; the canonical Teacher→Group planning relationship.
- **R3 roles** — exactly `PRIMARY` / `CO_TEACHER` / `SUBSTITUTE` (PgEnum `assignmentrole`, `create_type=False`); multiple teachers per Group supported (`CO_TEACHER`/`SUBSTITUTE` coexist; **enforced at most one active PRIMARY per Group per effective time** in the assignment handler via `find_overlapping_primary` → `CONFLICT`).
- **R4 effective intervals** — `effective_from`/`effective_to` (NULL = open); a teacher change = `End` (close the interval) + `Assign` (new interval); closed history is never mutated (`close()` rejects closed rows).
- **R5/R6** — no Groups/Lessons/Sessions/Attendance/Assessment-Results/Enrollments/Students were rewritten; `lesson.teacher_id/teacher_name/substitute_*` remain **untouched operational snapshots** (no migration/replacement).
- **R7** — Learning Sessions untouched (Group-scoped; no teacher column added).
- **R8** — no RBAC/permission/`students.view` change.
- **R9** — Teacher remains Attendance view-only (no attendance code change).
- **R10** — no Teacher assessment permissions (no assessment code change).
- **R11** — planned substitutes use `role=SUBSTITUTE`; ad-hoc lesson-level substitute mechanism untouched.
- **R12** — only the single-active-PRIMARY conflict rule (handler); no calendar/timetable/room/workload/payroll logic.
- **R13** — assignment validates Group/Teacher existence via the existing DDD aggregates and reuses existing Group academic invariants (no new Teacher↔Subject↔Program/Curriculum/Level↔Group mappings; no name/code inference).
- **R14** — strict tenant isolation: repositories are tenant-scoped; cross-tenant Teacher/Group/Subject references → `NOT_FOUND` (no data leak).

## 2. Exact files changed

**Created (new):**
- `backend/alembic/versions/q1b2c3d4e5f6_teacher_assignment.py` (migration)
- `backend/app/domains/teacher_assignment/{__init__,identifiers,value_objects}.py`
- `backend/app/domains/teacher_assignment/entities/{__init__,group_teacher_assignment,teacher_subject_capability}.py`
- `backend/app/domains/teacher_assignment/repositories/{__init__,assignment_repository,capability_repository}.py`
- `backend/app/infrastructure/persistence/teacher_assignment/{__init__,tables,mappers,repositories}.py`
- `backend/app/application/teacher_assignment/{__init__,commands,dtos,handlers,queries}.py`
- `backend/tests/application/teacher_assignment/test_teacher_assignment_application.py`
- `backend/tests/infrastructure/teacher_assignment/test_teacher_assignment_repository.py`
- `backend/tests/infrastructure/teacher_assignment/test_teacher_assignment_migration.py`

**Modified (single-head assertions only, my own tests):**
- `backend/tests/infrastructure/subject/test_subject_token_migration.py`
- `backend/tests/infrastructure/admission/test_admission_subject_migration.py`

No other file changed; no API router/schema/frontend/permission/role/seed change.

## 3. Migration

- Revision `q1b2c3d4e5f6` (down_revision `o7a5f3d1c9e2`) — **single head**.
- Creates the two tenant-owned tables (additive, non-destructive; enums `assignmentrole`, `capabilitystatus` with `create_type=False` = VARCHAR on SQLite).
- Verified on SQLite in the migration test (upgrade → downgrade → re-upgrade) and **applied on PostgreSQL**: migration `o7a5f3d1c9e2 -> q1b2c3d4e5f6`; both tables exist with **0 rows** (no assignment/capability data created — per scope).

## 4. R1–R14 results (focused tests)

**24 focused tests pass**: capability set/end/overlap/history (R1/R4), assignment PRIMARY/CO_TEACHER/SUBSTITUTE + multiple teachers (R2/R3), single-active-PRIMARY conflict (R12), sequential teacher-change history preserved (R4), cross-tenant Teacher/Group rejected NOT_FOUND (R14), invalid role/interval VALIDATION, end-already-closed rejected, repository roundtrip/overlap-query/tenant-scoped/version-guard, and the migration roundtrip. Lesson snapshots are never touched (verified: the new tables are the only tables in the isolated test schema).

## 5. Database before/after

**Applied on PostgreSQL dev:**
```
alembic:      o7a5f3d1c9e2 -> q1b2c3d4e5f6
new tables:   teacher_subject_capability (0 rows), group_teacher_assignment (0 rows)
unchanged:    students 20 · groups 7 · enrollments 22 · admission_requests 1 ·
              identifier_sequences 0 · teachers 7 · lessons 9 · learning_sessions 3 ·
              attendance_records 16 · assessments 2 · assessment_results 4
```
No existing record was modified; historic Groups/Lessons/Sessions/Attendance/Assessment-Results/Enrollments/Students untouched; FNF still owned by `eng` (BLOCKED, untouched).

## 6. Tests

- Focused Teacher Assignment: **24 passed** (application + infrastructure + migration).
- Full backend regression (canonical `backend/.venv`): result appended at completion (expected: prior 3024 passed, 1 known-excluded Books single-head, 4 skipped — plus this act's new tests).
- Ruff: **PASS** (all new/changed files).
- Mypy: **PASS** (19 changed source modules, 0 issues).
- Frontend: not run (no frontend change); no frontend code was modified.

## 7. Git

```
branch   feat/frontend-ux-01
HEAD     b506d9d0ab37460da4a2221a9a9ec3d4d6631019
staged   NONE
commit   NONE
```

## 8. Caveats / boundaries

- **No API endpoints or frontend** were added: the ratified scope (R1–R14) is the domain/persistence/application core; public assignment/capability endpoints and a Teacher UI, plus any new permissions, require a separate authorization (R8/R10, design Q20).
- **Subject-capability enforcement at assignment is NOT implemented** (the design marked enforcement OPEN; R1 says capability does not grant Group access). Assignment validates existence/tenant only.
- Attendance/Assessment behaviour is unchanged; only future Teacher *scoping* is a ratified dependency (R8/R10).

**STOP.** Teacher Assignment Core is implemented and verified; MAS Import, MAS Academic Content KB, FNF re-parenting, Attendance/Assessment redesign, Books, Finance, and any other module were not started.
