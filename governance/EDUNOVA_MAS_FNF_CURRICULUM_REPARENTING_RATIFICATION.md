# EDUNOVA — MAS FNF CURRICULUM REPARENTING — RATIFICATION

**Status: RATIFIED (domain decision) — governance only; implementation NOT authorized**
**Date:** 2026-08-19
**Mode:** Governance-only decision act. **No implementation; no database write; no migration; no Dry Run #2; no MAS import.**

## Act identity

- **Act:** FAMILY AND FRIENDS CURRICULUM (FNF) RESOLUTION — ratification of the re-parenting **domain decision**.
- **Rule:** ratify only the decision below; nothing else is promoted.

## Authoritative context (verified read-only)

- The Academic Reference Data implementation established the `Family and Friends` **Program** (`0e219b47-f946-4b9d-81a7-0cc6984a121e`).
- The existing **`FNF`** Curriculum (id `72e52f35-b6ab-411f-8790-d4c663d9acda`, code `FNF`, name `Family and Friends`) currently belongs to the existing **`eng`** Program (`b5c46d6f-2185-40a2-86a8-fd09b83c0b8c`).
- The `eng` Program must **not** be silently merged with Family and Friends.
- Duplicating `FNF` is forbidden unless explicitly authorized.
- Re-parenting `FNF` was the only identified blocker for the Family and Friends academic references; the previous implementation correctly **STOPPED** rather than inventing a solution.

## Decision to ratify

```
EXISTING CURRICULUM:  FNF   (id 72e52f35-b6ab-411f-8790-d4c663d9acda)
CURRENT OWNER:        eng Program  (id b5c46d6f-2185-40a2-86a8-fd09b83c0b8c)
TARGET OWNER:         Family and Friends Program  (id 0e219b47-f946-4b9d-81a7-0cc6984a121e)
```

**RATIFIED:** the existing `FNF` Curriculum shall be associated with the ratified **Family and Friends** Program.

- Do **NOT** create a second `FNF` Curriculum.
- Do **NOT** create a second Family-and-Friends Curriculum.
- Do **NOT** merge the `eng` Program with Family and Friends.
- The existing Family and Friends Program remains a distinct Program.

## Historical integrity

The future implementation **must preserve**:

- existing Curriculum identity and ID (`72e52f35-…`)
- existing Level identity (the `L1` level under `FNF`)
- existing historical Enrollment references
- existing historical Group references
- existing Student records
- existing audit/history semantics

No historical record may be rewritten merely to make the academic hierarchy look cleaner.

If changing the Curriculum's Program relationship would violate an existing FK, historical reference, audit rule, or domain invariant → **STOP and report**. Do **NOT** invent a migration strategy.

## Implementation boundary

This act authorizes **only the domain decision**:

```
FNF → Family and Friends Program
```

```
Implementation Authorized:
    NO
```

The future implementation agent must determine whether the existing schema can safely support this relationship change. If implementation requires migration design, historical remapping, duplicate Curriculum, new schema/relationship model, API changes, or data transformation → **STOP and report** unless that specific mechanism is separately authorized.

## What remains OPEN

Keep all of the following OPEN (nothing else is ratified):

exact migration mechanics · FK strategy · historical Enrollment handling · historical Group handling · audit/history handling · Program code changes · Curriculum code changes · Level creation beyond already-ratified source tokens · Government Grade · Segment inference · Arabic/English names · Teacher Assignment · Attendance · Books · Finance · Import architecture · Dry Run #2 execution · Actual MAS import.

## Final status

```
FNF CURRICULUM:              RATIFICATION = YES
FNF CURRENT OWNER:           eng
FNF TARGET OWNER:            Family and Friends
DUPLICATE FNF:               NOT AUTHORIZED
ENG + FAMILY AND FRIENDS MERGE: NOT AUTHORIZED
IMPLEMENTATION:              NOT AUTHORIZED
MIGRATION:                   NOT AUTHORIZED
DRY RUN #2:                  NOT EXECUTED
ACTUAL IMPORT:               NOT AUTHORIZED
```

*End of FNF Curriculum Re-parenting Ratification. Governance only — the re-parenting implementation, its mechanics, and Dry Run #2 each await separate authorization.*
