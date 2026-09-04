# EDUNOVA — MAS ACADEMIC REFERENCE DATA — FINAL RATIFICATION

**Status: PARTIALLY RATIFIED — exactly the decisions below; governance only; implementation NOT authorized**
**Date:** 2026-08-19
**Mode:** Ratification act. **NO code, NO migration, NO database writes, NO seed changes, NO Program/Curriculum/Level creation, NO Subject-token update, NO importer, NO Dry Run #2 execution, NO frontend changes, NO staging, NO commit.**

## Act identity

- **Act:** MAS Academic Reference Data — Final Ratification.
- **Rule:** ratify **exactly** the decisions listed below; promote nothing else; do not silently change any prior decision.

## Source documents

- `governance/EDUNOVA_MAS_ACADEMIC_REFERENCE_DATA_DESIGN_PROPOSAL.md`
- `verification/EDUNOVA_MAS_ACADEMIC_REFERENCE_DATA_DESIGN_PROPOSAL_REPORT.md`
- Prior ratifications preserved: MAS Import Mapping · Subject Canonical Token · Identifier System · Educational Segment · Registration UX-01 · D1 admission subject.

---

## The ratified decisions

### 1. Program representation — RATIFIED PRINCIPLE (Implementation = NO)

The five MAS programs are ratified as **five distinct academic Program concepts**: Beehive, Family and Friends, Les Loustics, Edito, Imagine.

- Do NOT merge them.
- Do NOT derive Program identity from Publisher Audience.
- Do NOT invent database IDs.
- Existing **Beehive** Program remains preserved.
- Existing **`eng`** Program must **NOT** be silently merged with Family and Friends.
- Exact database codes/IDs remain an implementation concern.

### 2. Curriculum hierarchy — RATIFIED PRINCIPLE (Implementation = NO)

- Ratify the hierarchy `Program → Curriculum → Level`.
- Reuse existing valid Curriculum records; do not duplicate.
- Existing `BH` Curriculum is preserved.
- Existing `FNF` Curriculum must **NOT** be silently duplicated.
- If `FNF` must be re-parented from `eng` to Family and Friends, that is an implementation/migration task and must preserve historical integrity.

### 3. Level source-token preservation — RATIFIED (Implementation = NO)

MAS source level tokens are preserved exactly: `A1 A2 B1 B2` and `Level 1 … Level 5`.

- **NOT ratified:** `A1 = Level 1`, `A2 = Level 2`, `B1 = Level 3`, `B2 = Level 4` — **no CEFR ↔ numeric equivalence**.
- If the existing Level model cannot represent a source token safely, implementation must **STOP and report**.

### 4. CEFR representation — RATIFIED PRINCIPLE (Implementation = NO)

CEFR tokens **may** be represented as explicit Level tokens **only if** the existing Level model can safely store them **without creating false equivalence**.

- Preferred representation: `A1 A2 B1 B2` as **source-preserved tokens**.
- No mathematical or ordinal equivalence to `Level 1–5`; no automatic conversion.

### 5. French Subject token — RATIFIED (Implementation = NO)

The existing French Subject must resolve to `Subject.token = FR`.

- Reuse the existing French Subject; do **NOT** create a second French Subject.
- Do **NOT** change `subject.code`; `subject.code` remains separate from `subject.token`.
- Do **NOT** create `FRANCAIS`; do **NOT** infer French from arbitrary subject names.
- Canonical token remains non-tenant-configurable.
- The actual database update is **NOT authorized** by this act.

### 6. Educational Segment acquisition — RATIFIED (Implementation = NO)

Canonical values `K T S GA` (previously ratified) are preserved.

- Segment is authoritative **only when explicitly provided/confirmed**.
- **NEVER** derived automatically from DOB, age, Government Grade, Program, Curriculum, Level, Publisher, or textbook.
- Any inferred age-band suggestion remains **SUGGESTED ONLY**.
- For import: if authoritative Segment is missing → **`MANUAL_REVIEW`**; do not invent a Segment.

### 7. Government Grade — OPEN / NOT RATIFIED

Keep separate. No schema. No Government-Grade → Segment inference. No Government-Grade → Level inference.

### 8. Tenant model — RATIFIED PRINCIPLE (Implementation = NO)

Program, Curriculum, Level, Subject are **tenant-owned** in the current implementation (verified). Do **NOT** introduce a new shared/global reference-data architecture; implementation must use the existing tenant-ownership model.

---

## Dry Run #2 gate — RATIFIED GATE (Implementation = NO)

- Dry Run #2 may proceed **only as a READ-ONLY simulation** after the academic-reference prerequisites are resolvable.
- A row may become `READY` only when **all** of: Student identity resolved safely; Program resolved; Curriculum resolved; Level resolved **without invented equivalence**; Subject resolved; Subject token resolved; Historical Group code preserved; Authoritative Segment exists **or** the row is explicitly `MANUAL_REVIEW`; and no fabricated value is introduced.
- Dry Run #2 must **NOT**: create/modify records, reserve identifiers, increment identifier sequences, update `Subject.token`, create Groups/Enrollments/Students, or modify Excel/migrations.
- If prerequisites are unavailable → return `BLOCKED` rather than inventing values.

## Explicitly NOT ratified (remains OPEN / IMPLEMENTATION DEPENDENCY)

Exact Program codes, Program IDs, Curriculum IDs, Level IDs · FNF re-parenting implementation · missing Program/Curriculum/Level creation · CEFR ↔ numeric equivalence · Government Grade schema · Arabic/English-name schema · Segment inference / auto-assignment · Import API · Importer architecture · transaction model · batch size · rollback strategy · dry-run implementation · migration mechanics · permissions/roles · Teacher Assignment · Attendance · Books · Finance.

None of the above is silently promoted.

## Implementation authorization

```
Implementation Authorized:
    NO
```

Every ratified decision above carries Implementation = NO.

## Final status

```
MAS IMPORT MAPPING:        RATIFIED
ACADEMIC REFERENCE DATA:   PARTIALLY RATIFIED — EXACTLY THE DECISIONS ABOVE
PROGRAM IMPLEMENTATION:    NOT AUTHORIZED
CURRICULUM IMPLEMENTATION: NOT AUTHORIZED
LEVEL IMPLEMENTATION:      NOT AUTHORIZED
FRENCH TOKEN UPDATE:       NOT AUTHORIZED
CEFR EQUIVALENCE:          NOT AUTHORIZED
SEGMENT INFERENCE:         NOT AUTHORIZED
GOVERNMENT GRADE:          OPEN
DRY RUN #2:                GATE RATIFIED — EXECUTION NOT AUTHORIZED BY THIS ACT
ACTUAL IMPORT:             NOT AUTHORIZED
TEACHER ASSIGNMENT:        NOT STARTED
BOOKS:                     UNTOUCHED
FINANCE:                   UNCHANGED
ATTENDANCE:                UNCHANGED
```

*End of MAS Academic Reference Data Final Ratification. Governance only — implementation and Dry Run #2 await separate GO — EXECUTE acts.*
