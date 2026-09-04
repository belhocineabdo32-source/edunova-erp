# EDUNOVA — MAS FNF CURRICULUM REPARENTING — IMPLEMENTATION REPORT

**Date:** 2026-08-19
**Mode:** GO — EXECUTE (FNF re-parenting). Result: **BLOCKED** (no implementation performed).

## Final status

```
FNF RE-PARENTING:   BLOCKED
IMPLEMENTED:        NO
FILES CHANGED:      1 (this verification report only)
MIGRATION:          NONE (not created)
DATABASE WRITES:    0
```

## Blocking problem

Re-parenting the existing `FNF` Curriculum from the `eng` Program to the `Family and Friends` Program cannot be done safely under this act's hard constraints, because **live historical records are anchored to the exact `eng → FNF → L1` hierarchy being re-parented**.

After `curricula.program_id` (FNF) changes from `eng` to `Family and Friends`, the FNF level used by those records resolves to `Family and Friends` (Level↔Program via Curriculum, ADR-044 Q2), while the records still store `program_id = eng`. The repository's reference validator would reject them as `INVALID_STATE` (level does not belong to program) on any validated read/write — an unresolvable inconsistency without either rewriting those historical references (forbidden: constraints #6/#7) or an OPEN governance decision about legacy references (not authorized: constraint #14).

## Evidence (verified read-only, PostgreSQL)

| Record | id | stored program | stored level | after re-parent resolves |
|---|---|---|---|---|
| Enrollment (English, PENDING) | `1fb5b259-1927-4c71-9690-57a3d5f88979` | `eng` (`b5c46d6f-…`) | FNF level `L1` (`14142fe4-…`) | level → `Family and Friends` ≠ `eng` |
| Enrollment (English, PENDING) | `9e3a8b63-60f3-402b-acd0-c429b0824819` | `eng` (`b5c46d6f-…`) | FNF level `L1` (`14142fe4-…`) | level → `Family and Friends` ≠ `eng` |
| Group `G-ENG1` (English) | `37b910e3-e95f-442b-a565-87421c64ddea` | `eng` (`b5c46d6f-…`) | FNF level `L1` (`14142fe4-…`) | level → `Family and Friends` ≠ `eng` |

Supporting facts:
- `FNF` curriculum id `72e52f35-b6ab-411f-8790-d4c663d9acda`; current owner `eng` (`b5c46d6f-2185-40a2-86a8-fd09b83c0b8c`); target `Family and Friends` (`0e219b47-f946-4b9d-81a7-0cc6984a121e`).
- FNF has one level: `L1` (`14142fe4-a45e-4488-a04e-5b57038814a0`) — currently resolves `L1 → FNF → eng`.
- The FK layer does **not** block the UPDATE (levels keep `curriculum_id`; enrollments/groups keep `program_id`/`level_id`; `curricula_program_id_fkey` targets any existing program). The blocker is the **domain invariant**, not the database FK.

## Affected scope

- Exactly the 2 enrollments + 1 group above (the only records referencing both the `eng` program and the FNF level). No other record references `eng` or the FNF level.
- Students (20), remaining enrollments (22 total), groups (7 total), admission_requests (1), identifier_sequences (0), subjects (3), programs (8), curricula (8), levels (12) are otherwise unaffected — but no change was made.

## Required governance decision (to unblock)

How to handle the **historical references keyed to the `eng → FNF → L1` hierarchy** before re-parenting, choosing one of:
1. **Re-anchor** the 3 historical records (`program_id` → `Family and Friends`) as an explicitly-authorized historical-reference correction (a data point, with an explicit authorized update), or
2. Keep `eng` as the **legacy owner** for those records (e.g., a ratified legacy-reference policy that permits their level to resolve to a program other than their stored program without validation failure), or
3. Ratify a **legacy-reference exception** stating the invariant applies to new writes only.

Any of these is a **governance decision**; none is authorized by this act (constraints #6, #7, #13, #14).

## Files / tests / git

- **Files changed by this act:** `verification/EDUNOVA_MAS_FNF_CURRICULUM_REPARENTING_IMPLEMENTATION_REPORT.md` (this report) only. No migration, no source code, no test, no seed change.
- **Tests run:** none executed (no implementation to test); the pre-flight was read-only verification.
- **Migration:** none created. Alembic head/current unchanged: `o7a5f3d1c9e2`.
- **Git (before → after):** branch `feat/frontend-ux-01`, HEAD `b506d9d0ab37460da4a2221a9a9ec3d4d6631019`; staged NONE; dirty 156 → **157** (exactly the one report file). Nothing staged or committed.
- **Database writes:** 0. `FNF` still owned by `eng`; no record changed.
- **Books / Finance / Attendance / Teacher / UX:** unchanged / not started (no change of any kind).

## Recommended next act

A **governance decision on the historical `eng → FNF` references** (see above), then a re-issued **GO — EXECUTE — FNF RE-PARENTING** that includes the chosen historical-reference handling. Do not proceed to MAS Dry Run #2 or Actual Import in the meantime.

**STOP.** No migration, no database change, no code change, no import, no Dry Run #2 was performed.
