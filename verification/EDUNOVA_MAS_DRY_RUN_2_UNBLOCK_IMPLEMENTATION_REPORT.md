# EDUNOVA — MAS DRY RUN #2 UNBLOCK IMPLEMENTATION REPORT

**Date:** 2026-08-21
**Act:** GO — EXECUTE — UNBLOCK MAS DRY RUN #2 AND RE-RUN (bounded reference-data change; **NO actual import**).
**Mode:** Additive, idempotent reference-data change (FNF Levels 2–5) via the existing DDD seed mechanism. **Zero student/enrollment/group writes.**

---

## Objective
Resolve only the blockers identified by `verification/EDUNOVA_MAS_DRY_RUN_2_REPORT.md`, then re-run the dry run against updated reference data. **Not** to import students.

## Scope

Allowed:
- Add the missing Family and Friends MAS Levels required by the current MAS source dataset (L2–L5).
- Minimum reference-data change only.
- Re-run the Dry Run.

Forbidden (all respected):
- actual MAS student import; INSERT/UPDATE/DELETE on students; on enrollments; on groups; automatic identity merge; automatic Segment inference; Government Year inference; Arabic-name inference; CEFR inference; new Program/Curriculum; FNF re-parenting; Teacher Assignment; Assessment; Books; Academic Content redesign; API/frontend; RBAC; unrelated migrations.

---

## Pre-flight (captured before the change)

| Check | Value |
|---|---|
| Git repo | `edunova-erp` |
| Branch | `feat/frontend-ux-01` |
| HEAD | `b506d9d0ab37460da4a2221a9a9ec3d4d6631019` |
| Staged | NONE |
| Alembic head | `d4e5f6a7b8c9` |
| students / groups / enrollments | 20 / 7 / 22 |
| admission_requests / teachers | 1 / 7 |
| assessment_results | 4 |
| programs / curricula / levels / subjects | 7 / 8 / 12 / 3 |
| academic_mas_level / book_source_books | 12 / 64 |

Working tree already carried pre-existing modifications from earlier acts (untouched here; nothing staged/committed).

---

## Blocker 1 — FNF Levels (RESOLVED)

**Before:** the `Family and Friends` curriculum (`FNF`, id `72e52f35-b6ab-411f-8790-d4c663d9acda`, under program `0e219b47-…`) contained **only Level 1**. Source requires L1–L5.

**Change (authorized, additive, idempotent):**
- Reused the **existing** FNF curriculum — **no re-parenting, owner unchanged** (the seed's `MAS_CURRICULA["Family and Friends"]` flipped from `BLOCKED` to `REUSE`).
- Added **only** Levels 2–5 via the existing DDD `CreateLevelCommand`/`CreateLevelHandler` path in `scripts/seed_mas_academic_reference.py` (`MAS_LEVELS["Family and Friends"] = [L2, L3, L4, L5]`).
- Level 1 preserved (not re-created).
- No Level 6 created (not required by source). No CEFR equivalence invented. Book→Unit split mapping left in Books config (out of scope).

**Idempotency (ran twice):**
- Run #1: created FNF L2–L5 (4 new Level rows).
- Run #2: created **0** additional rows (verified).

**Verification (live DB):**
- FNF curriculum levels: `L1, L2, L3, L4, L5` — each present **exactly once**.
- No `(curriculum_id, code)` duplicates anywhere in `levels`.
- `levels` total: 12 → **16** (+4, the only change).
- FNF L1 count: 1 (preserved).
- `academic_mas_level` MAS-1…MAS-12 unchanged; `levels` still link via `curriculum_id` (no `mas_level` column invented).

## Blocker 2 — Identity collisions (NOT auto-resolved)

14 of 20 source rows share full name with an existing student but with a **conflicting DOB**. Per the act, **no automatic merge** is performed; each is escalated to MANUAL_REVIEW (decision table in the recheck report). No existing student row was read or written.

## Blocker 3 — Government School Year (NOT inferred)

Source has no Government School Year column. Kept **UNKNOWN / MANUAL_REVIEW**; never inferred from MAS Level/age/book/program/curriculum/group/segment. No Student record modified.

## Blocker 4 — Segment (NOT inferred)

Segment is Group-owned and absent from source. Kept **MANUAL_REVIEW**; never inferred from age/Government Year/MAS Level/Program/Curriculum/Book/gender.

## Arabic name rule

Source has no Arabic columns → `first_name_ar` / `last_name_ar` remain **NULL** for all candidates; never translated/transliterated/generated.

---

## Database safety (before → after)

| Table | Before | After | Delta |
|---|---|---|---|
| students | 20 | 20 | 0 |
| groups | 7 | 7 | 0 |
| enrollments | 22 | 22 | 0 |
| admission_requests | 1 | 1 | 0 |
| teachers | 7 | 7 | 0 |
| assessment_results | 4 | 4 | 0 |
| programs | 7 | 7 | 0 |
| curricula | 8 | 8 | 0 |
| **levels** | **12** | **16** | **+4 (FNF L2–L5)** |
| subjects | 3 | 3 | 0 |
| academic_mas_level | 12 | 12 | 0 |
| book_source_books | 64 | 64 | 0 |

Alembic head unchanged: `d4e5f6a7b8c9` (no migration created).

## Quality gates

- `ruff check scripts/seed_mas_academic_reference.py` → **All checks passed!**
- Targeted regression: `pytest` program/level/reference suites → **88 passed** (no regression).
- Pre-existing unrelated Books test failures (date-boundary flake, out of scope, DO-NOT-MODIFY) reported separately and **not** touched.

## Files changed

- `backend/scripts/seed_mas_academic_reference.py` (untracked previously) — added FNF Level 2–5 under the reused FNF curriculum. This is the **only** file changed for this act.

---

## FINAL STATUS

```
FNF LEVELS:            IMPLEMENTED (reused existing FNF curriculum)
FNF LEVEL 1:           UNCHANGED (preserved)
FNF LEVELS 2–5:        EXACTLY ONCE (added via idempotent seed)
IDENTITY COLLISIONS:   MANUAL_REVIEW (no auto-merge; 14 POSSIBLE)
GOVERNMENT YEAR:       NEVER INFERRED (UNKNOWN / MANUAL_REVIEW)
SEGMENT:               NEVER INFERRED (MANUAL_REVIEW)
ARABIC NAMES:          NEVER INFERRED (NULL)
ALEMBIC HEAD:          UNCHANGED (d4e5f6a7b8c9)
DATABASE STUDENT/ENROLLMENT/GROUP WRITES: 0
ACTUAL MAS IMPORT:     NOT EXECUTED
STAGED:                NONE
COMMIT:                NONE
STOP
```
