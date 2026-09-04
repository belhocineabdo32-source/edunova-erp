# EDUNOVA — MAS FNF RE-PARENTING UNDER RATIFIED HISTORICAL REFERENCE POLICY — IMPLEMENTATION REPORT

**Date:** 2026-08-20
**Mode:** GO — EXECUTE (FNF re-parenting under ratified historical-reference policy). **Result: IMPLEMENTED.**
**Authority:** `governance/EDUNOVA_MAS_FNF_HISTORICAL_REFERENCE_POLICY_RATIFICATION.md` (RATIFIED 2026-08-20) — the legacy-reference policy that unblocks the re-parenting originally STOPPED in `verification/EDUNOVA_MAS_FNF_CURRICULUM_REPARENTING_IMPLEMENTATION_REPORT.md` (2026-08-19, BLOCKED).

---

## 1. Final status

```
FNF RE-PARENTING:   IMPLEMENTED
MIGRATION:          r1f3a5b7c9d2 (down_revision q1b2c3d4e5f6)
DATABASE WRITES:    1 row (UPDATE curricula WHERE id=72e52f35… AND code='FNF')
SCHEMA CHANGE:      NONE
NEW DOMAIN CONCEPT: NONE
HISTORICAL REWRITE: NONE
STAGED / COMMITTED: NONE (git untouched — not committed)
```

## 2. What changed (and what did not)

The only semantic change is the **FNF canonical ownership** required by the ratified policy:

- `curricula.id = 72e52f35-b6ab-411f-8790-d4c663d9acda` (code `FNF`, name `Family and Friends`)
  `program_id` changed from `eng` (`b5c46d6f-2185-40a2-86a8-fd09b83c0b8c`) → **`Family and Friends` (`0e219b47-f946-4b9d-81a7-0cc6984a121e`)**.
- Exactly **1 row** updated (id-scoped + `code='FNF'` guard, idempotent, no unique-constraint conflict).
- No `INSERT`/`DELETE` anywhere. No schema/column/constraint added. No new migration concept.

**Preserved as LEGACY REFERENCES (ratified policy §Historical integrity):**
- Group `G-ENG1` (`37b910e3-e95f-442b-a565-87421c64ddea`): `program_id` stays `eng`, code `G-ENG1`, `level_id` stays FNF `L1` (`14142fe4-…`).
- Enrollment `1fb5b259-1927-4c71-9690-57a3d5f88979`: `program_id=eng`, `level_id=FNF L1`, `status=PENDING`.
- Enrollment `9e3a8b63-60f3-402b-acd0-c429b0824819`: `program_id=eng`, `level_id=FNF L1`, `status=PENDING`.
- Students, remaining enrollments, groups, admission_requests, identifier_sequences, subjects, programs, curricula, levels, lessons, learning_sessions, attendance_records, assessments, assessment_results — all byte-for-byte unchanged.

## 3. Why this is safe (invariant inspection)

The prior BLOCKED report identified the domain invariant `curriculum.program_id == group.program_id` (ADR-030 §4 inv 3 / ADR-044 Q2, `_ReferenceValidator.validate()`) as the blocker. Inspection of `backend/app/application/group/handlers.py` shows the validator is invoked **only**:

- at **Create** (`CreateGroupHandler.handle`, line 145); and
- at **Update**, and **only when** `subject_id`/`program_id`/`level_id` is in the changes (`UpdateGroupHandler.handle`, lines 259-267).

It is **NOT** invoked on `GetGroupByIdHandler` (line 348) or `ListGroupsHandler` (line 361). Therefore the historical `eng → FNF → L1` records are never re-validated on read and remain fully readable. New FNF groups (`program_id = Family and Friends`, `level_id = FNF L1`) now resolve cleanly through the validator. **No new schema concept is required** — the ratified policy's "invariant applies to NEW records" is satisfied by the validator's existing Create/Update-only scope. No STOP was triggered.

## 4. Twelve verification items

| # | Item | Result |
|---|------|--------|
| 1 | Migration applies ONLY to the existing FNF curriculum (id-scoped + `code='FNF'` guard) | PASS — 1 row |
| 2 | FNF canonical owner now = Family and Friends (`program_id = 0e219b47-…`) | PASS (verified on dev) |
| 3 | `eng` Program remains a distinct, unmerged Program | PASS — eng count 1, F&F count 1 |
| 4 | FNF Curriculum NOT duplicated | PASS — curricula FNF count = 1 |
| 5 | No schema change / no new concept (`legacy_owner`, exception flag, nullable FK, compatibility table NOT introduced) | PASS — migration is data-only `UPDATE` |
| 6 | Group `G-ENG1` unchanged (`program_id=eng`, code `G-ENG1`) | PASS (verified on dev) |
| 7 | 2 historical enrollments unchanged (program=eng, level=FNF L1, PENDING) | PASS (verified on dev) |
| 8 | Students (20) unchanged | PASS — count identical before/after |
| 9 | 3 historical records NOT rewritten/re-anchored/deleted/merged | PASS — preserved as legacy references |
| 10 | Domain invariant scoped to NEW writes only (historical reads safe) | PASS — `handlers.py` inspection (§3) |
| 11 | 15 safety-table counts byte-for-byte identical before/after | PASS — zero count diffs |
| 12 | Single alembic head `r1f3a5b7c9d2`; `downgrade` reverses to `eng` | PASS — focused test up/down/up + single-head |

### Before/after safety-table counts (dev PostgreSQL)

| Table | Before | After |
|---|---|---|
| students | 20 | 20 |
| admission_requests | 1 | 1 |
| subjects | 3 | 3 |
| programs | 8 | 8 |
| curricula | 8 | 8 |
| levels | 12 | 12 |
| enrollments | 22 | 22 |
| groups | 7 | 7 |
| teachers | 7 | 7 |
| lessons | 9 | 9 |
| learning_sessions | 3 | 3 |
| attendance_records | 16 | 16 |
| assessments | 2 | 2 |
| assessment_results | 4 | 4 |
| identifier_sequences | 0 | 0 |

Only `curricula.program_id` of the one FNF row differs (eng → F&F). No other cell changed.

## 5. Migration file

`backend/alembic/versions/r1f3a5b7c9d2_fnf_historical_reference_reparenting.py`

- `revision = "r1f3a5b7c9d2"`, `down_revision = "q1b2c3d4e5f6"`.
- `upgrade()` / `downgrade()`: idempotent, keyed `UPDATE curricula SET program_id = :target WHERE id = :cid AND code = 'FNF'` (eng ↔ Family and Friends). Reversible; transactional DDL on PostgreSQL.
- No `op.add_column`, no FK change, no new enum.

## 6. Tests

| Suite | Result |
|---|---|
| `tests/infrastructure/program/test_fnf_reparenting_migration.py` (focused: up/down/up + real `_ReferenceValidator` on NEW vs legacy + tenant isolation + single-head) | **3 passed** |
| 3 single-head migration assertions edited to `r1f3a5b7c9d2` (subject / admission / teacher_assignment) | **3 passed** |
| Relevant regression (`tests/application/group`, `tests/domains`, `tests/infrastructure/program`, `tests/infrastructure/admission`, `tests/infrastructure/teacher_assignment`) | **1547 passed, 1 failed (known-excluded books single-head)** |
| Full backend regression (`pytest tests/`) | **3060 passed, 1 failed, 4 skipped** |

The single failure is `tests/infrastructure/program/test_books_migration.py::test_books_migration_is_the_single_head`, which hardcodes `heads == ['l6a1b2c3d8e9']` (its own revision). It was already failing before this act — the head was `q1b2c3d4e5f6` under the prior Teacher Assignment act — and is explicitly **excluded** from this act's verification (no Books work is in scope). The Books migration is a real ancestor on the chain; `get_heads()` correctly returns exactly `['r1f3a5b7c9d2']`.

## 7. Lint / type

- `ruff check` on the new migration + focused test: **All checks passed!**
- `mypy` on the new migration + focused test: **Success: no issues found in 2 source files.**

## 8. Git safety

- **Branch:** `feat/frontend-ux-01` (unchanged).
- **HEAD:** `b506d9d feat(frontend): add UX-03 reception workspace` (unchanged).
- **Staged:** NONE (`git diff --cached` empty).
- **This act's footprint:** new migration `r1f3a5b7c9d2_…`, new focused test `test_fnf_reparenting_migration.py`, and 3 single-head assertion edits (required for alembic chain integrity — same mechanical update the Teacher Assignment act performed). No permission/role, MAS Import, Content KB, Teacher Assignment, Government Grade, Segment, Attendance/Assessment/Books/Finance/Lesson-Session, or Arabic/English-name files were touched by this act.
- **Not committed** (per act constraint).

## 9. Constraints honored (ratified policy + act)

- Implementation Authorized = YES (by the Historical Reference Policy act this executes).
- Migration = YES (data-only, reversible). DB UPDATE = YES (1 row only). Historical rewrite = NO.
- FNF not duplicated; `eng` not merged with Family and Friends.
- No `legacy_owner` / `historical_program_id` / exception flag / nullable FK / compatibility table invented.
- No Government Grade / Segment inference; no MAS Import / Dry Run #2 / Content KB / Teacher Assignment / Books / Finance / Attendance / Assessment / Lesson changes.
- Permissions/roles not modified.

## 10. Conclusion

The FNF Curriculum is now canonically owned by the **Family and Friends** Program (`0e219b47-…`) per the ratified policy, while the 3 historical `eng → FNF → L1` records (Group `G-ENG1` + 2 enrollments) remain intact as LEGACY REFERENCES and stay readable. The migration is reversible, single-head, and verified. Core FNF re-parenting is **complete and ready**; no new governance decision was required and none was invented.

**STOP.**
