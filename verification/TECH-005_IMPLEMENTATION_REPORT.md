# TECH-005 — Legacy Orphan Retirement Sweep
## Phase 2 — Implementation Report

- **Team:** EduNova Implementation Team
- **Date:** 2026-08-08
- **HEAD before:** `b1a51ba` (docs(tech-004)) — unchanged throughout implementation
- **Decision instrument:** `verification/TECH-005_PHASE1_AUDIT.md` (6/6 retirement-ready, 0 blocked, GO)
- **Mode:** deletion-only sprint — no commits (governance deferred to Stage-7 after independent certification)

---

## 1. Scope

Retire exactly six audited dead artifacts per the TECH-005 Phase 1 audit: five legacy services + one legacy repository. No architecture redesign, no BC redesign, no new ownership, no ADR, no migration, no schema change, no API redesign, no Constitution change.

## 2. Phase-1 Evidence Reference

`verification/TECH-005_PHASE1_AUDIT.md` — Importer Gate: **0 A-class / 0 C-class / 0 D-class references** for all six artifacts; dynamic imports ruled out (zero `importlib`/`__import__` in `app/`); frozen-reader role ruled out for all six; no test/fixture/script/CLI dependency; STOP conditions all clear.

## 3. Files Retired (6, −539 LOC)

| Artifact | LOC |
|---|---|
| `app/services/attendance_service.py` | 80 |
| `app/services/base_service.py` | 23 |
| `app/services/group_service.py` | 108 |
| `app/services/level_service.py` | 123 |
| `app/services/program_service.py` | 162 |
| `app/repositories/attendance_repository.py` | 43 |

Deletion performed with `git rm` (staged; **no commit** per governance hold).

## 4. Pre-Deletion Importer Gate (re-run at implementation time)

Whole-repository search (`app`, `scripts`, `tests`, `alembic`, `.github`, `pyproject.toml`; caches excluded):

| Artifact | Raw hits | Nature |
|---|---|---|
| `attendance_service` | 0 | — |
| `base_service` | 4 | intra-candidate only (4 dead sibling services) |
| `group_service` | 0 | — |
| `level_service` | 0 | — |
| `program_service` | 0 | — |
| `attendance_repository` | 1 | intra-candidate only (`attendance_service`) |

**0 production importers verified** — gate passed, no STOP triggered.

## 5. Post-Deletion Importer Gate

| Search | Result |
|---|---|
| Six artifact names (all paths) | **0** |
| `app.services` imports in `backend/` | **0** (1 remaining hit = historical module docstring in `api/v1/enrollments.py:4` referencing `enrollment_service.py`, a file retired in an earlier sprint — documentation only, not an import) |
| `app.repositories.attendance` imports | **0** |
| Class-name references | 0 code refs; docstring lineage notes only (`api/v1/{attendance,groups,levels,programs}.py`, modern handlers parity notes) — documentation, historically accurate |
| Dynamic imports (`importlib`/`__import__`) | 0 |
| `scripts/` references | 0 |

No unexpected reference found. Gate PASSED.

## 6. Test Results

`pytest -q` (full suite, post-deletion): **2,408 passed / 0 failed** (107.56s) — exact baseline match. No test referenced or depended on the retired artifacts; nothing weakened or deleted.

## 7. Ruff

`ruff check app scripts`: **All checks passed!** (clean)

## 8. Mypy

`mypy app`: **Success: no issues found in 603 source files** — 609 − 6 = exactly the retired files, as predicted in Phase-1 risk R-04.

## 9. Compileall

`python -m compileall -q app`: **rc=0** (clean)

## 10. configure_mappers

All model modules loaded + `configure_mappers()`: **OK** (no mapper resolution errors; relationships unaffected by the deletions)

## 11. OpenAPI

Measured from the running app: **85 paths / 114 methods** — exact certified baseline, no API surface change.

## 12. Alembic / Database

- Heads: **single head `a98ef970128f`**
- Dev PG (`edunova` @ 5433): `alembic current` = **`a98ef970128f (head)`** — current == head
- Migration files: **14 — unchanged** (0 new; HEAD last-commit contains 0 alembic files)
- Schema: **UNCHANGED** — no model file touched, no DDL, no migration (registered table surface identical)
- No migration authorized or created.

## 13. Runtime Smoke

Live uvicorn on the DEV PG:

| Probe | Result |
|---|---|
| `/openapi.json` | **200** (85 paths) |
| `/docs` | **200** |
| anon `GET /students` | **401** (authentication gate) |
| `GET /api/v1/auth/login` | **405** (method gate) |
| `POST /api/v1/auth/login` (admin) | **200**, token issued |
| `GET /students` (token) | **200** |
| `GET /teachers/` (token) | **200** (TECH-004 surface) |
| `GET /classes` (token) | **200** |
| `GET /sessions` (token) | **200** (0 rows) |
| `GET /enrollments` (token) | **200** |
| `GET /lessons` (token) | **200** |

No endpoint depends on the retired modules. Server terminated; port freed. (403/authorization semantics covered exhaustively in the certified fixture suites — see §14.)

## 14. Certified Regression

Targeted certified verticals (business + identity + attendance stack), post-deletion:

`pytest tests/api/business tests/api/identity tests/infrastructure/identity tests/infrastructure/attendance tests/application/attendance tests/domains/attendance` → **576 passed / 0 failed** (108.50s)

Coverage per mandated vertical: Students (`test_students_api`) · Academic Years (`test_academic_years_api`) · Classes (`test_classes_api`) · Subjects (`test_subjects_api`) · Attendance (API + infra + application + domain) · Enrollments (`test_enrollments_api`) · Identity/TECH-003 (identity API + infra suite, authn/authz/permissions/sessions) · Teachers/TECH-004 (`test_teacher_anchor` — anchor invariants, cross-tenant 403) · F3 authorization fixtures (`test_business_authorization`) · plus Groups/Levels/Programs/Admission/Assessment/Finance/Lessons business suites. **No certified BC depends on the retired artifacts.**

## 15. Files Intentionally Retained

- Frozen compatibility readers: `app/repositories/{base,enrollment,group,level,program,student,subject}_repository.py` (6 B-class + base) — NOT in TECH-005 scope; verified independent of the 6 retired files (import `base_repository` only).
- `app/models/*`, `app/schemas/*`, `app/exceptions/*` — owned by modern layers.
- Deferred skeletons `app/domains/scheduling/`, `app/domains/workflow/` — ADR-028 deferral; not candidates in this sprint (documented in roadmap discovery §4/§12).
- All certified BC application/infrastructure layers, routers, migrations, seed scripts.

## 16. Non-Goals

No architecture redesign · no BC redesign · no ownership changes · no ADR · no migration · no schema change · no API change · no test changes · no governance changes · no commits · no docstring edits (lineage notes in routers/handlers intentionally left untouched — documentation only).

## 17. INFO Items

- INFO-01: mypy file count 609 → **603** (exactly the 6 retired files; clean).
- INFO-02: router/handler docstrings still narrate "legacy ``GroupService`` retained … parity" lineage (e.g., `api/v1/groups.py:3`, `application/attendance/handlers.py:91,106`) — historically accurate documentation; no code impact. Optional prose touch-up deferred (out of deletion-only scope).
- INFO-03: `enrollments.py` module docstring references `app/services/enrollment_service.py` (retired in an earlier sprint) — historical note, consistent with repository state.
- INFO-04: ruff `tests/` baseline of 21 pre-existing violations unchanged (frozen-file-only; no TECH-005 files among them).
- INFO-05: full-suite runtime 107.56s — within usual band; no new slow paths.
- INFO-06: `graphify-out/` remains untracked (environment lock on OneDrive `.gitignore` — unrelated to this sprint).

## 18. Final Verdict

**✓ TECH-005 IMPLEMENTATION COMPLETE** — 6/6 retired, 0 blocked, 0 findings; all gates green at exact certified baselines; zero commits (governance records deferred to Stage-7 following independent certification).

---

*Report ends. No governance registers modified. HEAD: `b1a51ba` (unchanged). Working tree: 6 staged deletions + untracked verification reports + `graphify-out/`.*