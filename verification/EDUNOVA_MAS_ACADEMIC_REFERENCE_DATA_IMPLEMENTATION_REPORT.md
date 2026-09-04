# EDUNOVA — MAS ACADEMIC REFERENCE DATA — IMPLEMENTATION REPORT

**Date:** 2026-08-19
**Mode:** GO — EXECUTE (Academic Reference Data). Implementation of **only** the ratified academic-reference prerequisites. **Not** the MAS student import, **not** Dry Run #2.
**Authority:** `governance/EDUNOVA_MAS_ACADEMIC_REFERENCE_DATA_RATIFICATION.md` (+ its report) and all prior ratifications (Identifier, Subject Token, Educational Segment, MAS Import Mapping, Registration UX-01, D1).

## 1. What was implemented

An **additive, idempotent, tenant-owned reference-data seed** (`backend/scripts/seed_mas_academic_reference.py`) that ensures the ratified academic reference data exists for the resolved tenant (demo school `EDU001`). It creates only Programs/Curricula/Levels (reference data) and sets the **French Subject token**; it touches **no** Student, Enrollment, Group, Admission, identifier sequence, permission, role, schema, or other domain data.

## 2. Exact files changed

- **Created:** `backend/scripts/seed_mas_academic_reference.py` (the only source file).
- **Created:** `verification/EDUNOVA_MAS_ACADEMIC_REFERENCE_DATA_IMPLEMENTATION_REPORT.md` (this report).
- No other file modified (git pre-existing dirty files untouched).

## 3. Migrations

**None.** No Alembic migration was added; reference data is seed-created (tenant-local, consistent with the existing `seed_demo_data.py` architecture). Migration up/down verification: not applicable (no migration). The Alembic revision is unchanged (`o7a5f3d1c9e2`).

## 4. Seed changes

New seed script `seed_mas_academic_reference.py` (runs as `python -m scripts.seed_mas_academic_reference`), mirroring the repo's DDD application-handler pattern (`CreateProgramHandler`/`CreateCurriculumHandler`/`CreateLevelHandler` + their validators), with per-record existence guards (idempotent) and a governed Subject-token update via the DDD Subject entity. Deterministic; re-run safe (verified: run #2 created nothing and left the token `FR`).

## 5. Program results

| Program | Before | Action | Result |
|---|---|---|---|
| Beehive | EXISTING (reused) | reuse | preserved |
| Family and Friends | missing | created (new record) | created |
| Les Loustics | missing | created | created |
| Edito | missing | created | created |
| Imagine | missing | created | created |

- Existing `eng` Program **not** merged with Family and Friends (remains intact).
- No IDs invented (codes follow the `Beehive`-style `code=name` convention already present).
- Programs count: **4 → 8**.

## 6. Curriculum results

| Program | Before | Action | Result |
|---|---|---|---|
| Beehive | `BH` (exists under Beehive) | reused (no duplicate) | preserved |
| Edito | missing | `DEFAULT` created | created |
| Imagine | missing | `DEFAULT` created | created |
| Les Loustics | missing | `DEFAULT` created | created |
| Family and Friends | **BLOCKED** | none | **reported — see §12** (existing `FNF` sits under `eng`; duplication/re-parenting not authorized) |

- `FNF` (under `eng`) and `eng` untouched; `BH` preserved; no duplicate Curriculum.
- Curricula count: **5 → 8**.

## 7. Level results

Levels created only for source-observed tokens, preserved verbatim; **no CEFR↔numeric equivalence**:

| Program → Curriculum | Levels | Notes |
|---|---|---|
| Beehive → BH | `L3`, `L4` (added; `L2` already existed) | source Level 2/3/4; `L1`/`L5` not created (not observed) |
| Edito → DEFAULT | `A1`, `A2`, `B1`, `B2` (added) | CEFR as source-preserved Level codes; no numeric equivalence |
| Imagine → DEFAULT | `L1` (added) | source Level 1 |
| Les Loustics → DEFAULT | `L1`, `L2` (added) | source Level 1/2 |
| {PRG-B1, eng} existing levels | untouched | preserved |

- Level representation uses the existing repository convention (`L<N>` code + `Level <N>` name, matching the pre-existing Beehive `L2`/`Level 2` record); CEFR codes `A1/B1/B2` stored verbatim.
- Levels count: **3 → 12**.

## 8. French token result

- The existing French Subject (`code='01'`, `name='francais'`) — the **exact** previously-verified French row — now has `Subject.token = FR` (was NULL).
- No second French Subject created; `subject.code` unchanged (`01`); no `FRANCAIS` token; token remains canonical/non-tenant-configurable; `subject.code ≠ subject.token` preserved.
- Guarded: requires exactly one matching Subject (code `01` AND name `francais`); otherwise BLOCKED (no guessing).
- Subjects count: **3 → 3** (only the token value changed).

## 9. Segment handling

- **No Segment assigned** to any Group or row. No Segment inferred from age/DOB/Program/Curriculum/Level/Grade/Publisher/textbook.
- Missing authoritative Segment remains `MANUAL_REVIEW` (unchanged behavior — no action taken, per the ratification).

## 10. Tenant isolation

- All reference data was created **within the resolved tenant** (`a3ac8595…`/school `EDU001`), following the existing tenant-owned architecture (`school_id`+`tenant_id` on `programs`/`curricula`/`levels`/`subjects`).
- No global/shared tables; no cross-tenant copies.

## 11. Historical preservation

- Historical Group codes (`En-en2/2`, `G-A1`, `G-A2`, `G-A4`, `G-ENG1`, `G-LC-0817`, `G-LC-8239`) unchanged; verified **0 groups** have `segment` or `legacy_source_code` set (all null as before).
- Existing Programs (`Beehive`, `eng`, `01`, `PRG-B1`), Curricula (`BH`, `FNF`, `DEFAULT`, `CUR-B1`) and Levels were not renamed, rewritten, or re-identified.

## 12. Unresolved blockers / STOP portions (reported, not invented)

1. **Family and Friends Curriculum** — BLOCKED this act: the existing `FNF` Curriculum is parented to the `eng` Program; re-parenting it to the new `Family and Friends` Program (or duplicating it) requires an **authorized migration decision** (STOP condition 2). The `Family and Friends` **Program** was created; its Curriculum and Levels are unresolved and will block F&F rows until that migration decision is made.
2. **Level identity policy** — numeric levels use the pre-existing `L<N>`/`Level <N>` convention (already present as Beehive `L2`); if literal `Level 1…5` codes are required instead, that is a separate ratified relabel decision (OPEN). CEFR levels use verbatim tokens (ratified).
3. **Authoritative Segment** for future rows remains unratified/operator-input (OPEN) — no rows were given a Segment.

## 13. Tests

- **Focused verification (ad-hoc, idempotency):** ran the seed twice — run #2 created no new record and left the French token `FR` (idempotent). Verified resulting records and unchanged Student/Group/Enrollment/Admission/identifier counts (below).
- **Backend regression:** full suite using the canonical backend environment (`backend/.venv`) — result below.
- **Frontend:** not applicable (no frontend change) — not run.
- Excluded Books test (`test_books_migration_is_the_single_head`) not modified; reported separately if still failing.

## 14. Database before/after counts

| Table | Before | After |
|---|---|---|
| students | 20 | **20** (unchanged) |
| groups | 7 | **7** (unchanged) |
| enrollments | 22 | **22** (unchanged) |
| admission_requests | 1 | **1** (unchanged) |
| identifier_sequences | 0 | **0** (unchanged — no MAS identifiers reserved) |
| subjects | 3 | **3** (French token NULL → `FR`) |
| programs | 4 | **8** |
| curricula | 5 | **8** |
| levels | 3 | **12** |
| Alembic revision | `o7a5f3d1c9e2` | `o7a5f3d1c9e2` |

Confirmed: no MAS Student/Enrollment/Group records created; no identifier sequences consumed; historical Groups unchanged.

## 15. Git state

```
branch   feat/frontend-ux-01
HEAD     b506d9d0ab37460da4a2221a9a9ec3d4d6631019
staged   NONE
commit   NONE
dirty    152 → 154   (exactly +2: the new seed script + this report; all other dirty paths are pre-existing)
```

No staging, no commit; pre-existing dirty files untouched.

## 16. Final status

```
ACADEMIC REFERENCE DATA:   IMPLEMENTED (ratified prerequisites; F&F curriculum BLOCKED)
MAS IMPORT:                NOT PERFORMED
DRY RUN #2:                NOT EXECUTED
ACTUAL IMPORT:             NOT AUTHORIZED
DATABASE WRITES:           reference-data only (Programs/Curricula/Levels + French token = FR)
STUDENT / GROUP / ENROLLMENT DATA: UNCHANGED
HISTORICAL GROUPS:         UNCHANGED
SEGMENT INFERENCE:         NONE
CEFR EQUIVALENCE:          NONE
TEACHER ASSIGNMENT:        NOT STARTED
BOOKS / FINANCE / ATTENDANCE: UNTOUCHED / UNCHANGED / UNCHANGED
STAGED / COMMIT:           NONE / NONE
```

**Next act per governance:** a separate **GO — EXECUTE — MAS DRY RUN #2** must review this report first (and the F&F Curriculum migration decision), before any Dry Run #2 or actual import. STOP.
