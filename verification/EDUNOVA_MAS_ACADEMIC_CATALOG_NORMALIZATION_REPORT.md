# EDUNOVA — MAS Academic Catalog Normalization Report

**Act:** ACT 4 — GO / EXECUTE — MAS Academic Catalog Normalization + UX-02
**Date:** 2026-08-20
**Scope:** Reorganize the MAS academic reference structure and frontend UX around two
canonical MAS subjects (ENGLISH, FRANÇAIS) and the hierarchy
Subject → Program → Curriculum → Level → Scope → Book Package → Books → Units → Lessons → Assessments.
**STOP semantics applied:** STAGED NONE · COMMIT NONE.

---

## 1. Canonical Model Implemented

- **Subjects (exactly two canonical):** `ENGLISH` (token `EN`) and `FRANÇAIS` (token `FR`).
  No duplicate English/French subjects were created.
- **Programs (6 canonical):**
  - English = { Family and Friends, Beehive, Grammar Friends }
  - Français = { Les Loustics, Imagine, Édito }
- **Levels (per program, MAS-only — NOT equated to government school years):**
  - Family and Friends: Starter + L1–L12
  - Beehive: Starter + L1–L12
  - Grammar Friends: L1–L12
  - Les Loustics: L1–L6
  - Imagine: L1–L4
  - Édito: A1, A2, B1, B2, C1 (C2 intentionally NOT invented)
- **Book Packages (35):** one per (program, MAS level slot), each linking to a single
  primary MAS level and composing the physical book products for that slot.
- **Books (64 source books → 64 reused products):** no duplicate physical books created.
- **Units / Lessons / Assessments:** existing Academic Content KB (`academic_*` tables)
  reused as-is; nothing duplicated or re-derived.

## 2. Verification Evidence (live dev DB, tenant a3ac8595…d41bc)

### Subjects (3 total: 2 active + 1 inactive)
| name | code | token | status |
|---|---|---|---|
| ENGLISH | Eng | EN | active |
| francais | 01 | FR | active |
| Mathematics | MATH | — | inactive (deactivated, referenced — safe) |

- `subject.code != subject.token` preserved (Eng≠EN, 01≠FR, MATH≠Mathematics).
- Exactly two canonical subjects present; no duplicate English/French subjects.

### Programs (8 total: 6 active canonical + 2 inactive legacy)
- **Active canonical (6):** Beehive, Family and Friends, Grammar Friends, Les Loustics, Imagine, Edito
- **Inactive legacy (2, deactivated NOT deleted):** `ENGLISH` (code `eng`), `Beginner Track` (code `PRG-B1`)
  — referenced curricula/groups preserved; deactivation is a flag, not deletion.

### Curricula (9 total)
- 6 canonical (one per canonical program) + 3 legacy under `eng`/`PRG-B1`.
- FNF curriculum remains under the FNF program — **no FNF re-parenting** outside the ratified state.

### Levels (54 total: 53 canonical + 1 legacy)
| Program | Levels |
|---|---|
| Beehive | 13 |
| Family and Friends | 13 |
| Grammar Friends | 12 |
| Les Loustics | 6 |
| Imagine | 4 |
| Edito | 5 (A1–C1) |
| Beginner Track (legacy) | 1 (preserved) |

### Books / Packages (integrity verified)
- `book_source_books`: **64** (reused, no duplicates)
- `book_products`: **64** — 0 duplicate codes, 0 null level, all 64 derived from the 64 distinct source books
- `book_packages`: **35** — 0 duplicate codes, 0 null level
- `book_package_items`: **64** — **0** composition level-mismatch (every product in a package
  resolves to the package's level), **0** empty active packages

### Historical / operational data untouched
- groups: 7 · enrollments: 22 · students: 20 — all intact.
- No destructive deletion of any Subject, Program, Curriculum, Level, Group, Enrollment,
  Admission, Student, or Assessment. Legacy records deactivated only.

## 3. Idempotency

`scripts/seed_mas_academic_reference.py` is additive and idempotent (check-existence before
create). Re-running produced **0 new** rows on every subsequent run:

```
book products created this run: 0
book packages created this run: 0
✅ MAS Academic Catalog normalization complete (additive, idempotent).
```

DB row counts are stable across runs; 0 duplicate codes in `book_products` / `book_packages`.

## 4. Frontend UX-02

- New screen `edunova-erp/frontend/src/screens/AcademicCatalog.tsx` (subject-first catalog):
  - Landing → English / Français cards.
  - English → { Family & Friends, Beehive, Grammar Friends }; Français → { Les Loustics, Imagine, Édito }.
  - Program card → Curricula / Levels / Book Packages with publisher, counts, and active/inactive badge.
  - Package → books + MAS level mapping + scope description.
- Nav link added to `AppShell.tsx` 'Academics' section → `/academics/catalog`.
- Route + import added to `App.tsx` (`/academics/catalog`).
- Book UI primary view is Book Packages (not a flat book list).
- Frontend type-check clean; **256 frontend tests pass** (32 files).

## 5. Tests & Static Analysis

- Backend tests: **122 passed** (program/subject domains + application) and **130 passed**
  (books/curricula/levels API + domain + repository + migration). No failures.
- Frontend: type-check clean; **256 passed**.
- `ruff` on `scripts/seed_mas_academic_reference.py`: **all checks passed**.
- `mypy` on `scripts/seed_mas_academic_reference.py`: **clean**.
  - 3 pre-existing errors remain in `app/application/program/handlers.py` (lines 770/800/830,
    `tenant_scope_required` attr-defined). That file was **not** modified by this act; the
    errors are unrelated and were not fixed (no unrelated code changes made merely to green the suite).

## 6. Safety Constraints Honored

- No historical Subjects/Programs/Curricula/Levels/Groups/Enrollments/Admissions/Students/Assessments
  were physically deleted when referenced. Referenced legacy records were deactivated/archived/hidden
  from operational UX instead of deleted.
- Historical student/group/enrollment references were never rewritten.
- `subject.code != subject.token` preserved.
- No FNF re-parenting outside the ratified state.
- No destructive operation invalidated an existing FK or DDD invariant.
- Student import **not** executed. Government school year **not** inferred/equated to MAS levels.
  Segment **not** inferred.

---

## FINAL STATUS

- MAS ACADEMIC CATALOG IMPLEMENTED
- SUBJECTS ENGLISH/FRANÇAIS
- PROGRAMS 6 CANONICAL
- CURRICULA NORMALIZED
- LEVELS NORMALIZED
- BOOK PACKAGES NORMALIZED
- BOOKS REUSED/NO DUPLICATES
- UNITS REUSED
- ASSESSMENTS REUSED
- HISTORICAL DATA UNCHANGED
- STUDENT IMPORT NOT EXECUTED
- GOVERNMENT YEAR UNCHANGED/NOT INFERRED
- SEGMENT UNCHANGED/NOT INFERRED
- STAGED NONE
- COMMIT NONE
- STOP
