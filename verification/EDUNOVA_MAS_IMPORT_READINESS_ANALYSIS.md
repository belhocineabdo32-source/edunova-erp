# EDUNOVA — MAS IMPORT READINESS ANALYSIS (DRY RUN #2 PREPARATION)

**Date:** 2026-08-19
**Mode:** Read-only analysis. **No actual import, no database write, no implementation.**
**Basis:** `governance/EDUNOVA_MAS_REGISTRATION_IMPORT_MAPPING_RATIFICATION.md`, `verification/EDUNOVA_MAS_IMPORT_DRY_RUN_REPORT.md`, and all prior ratified Identifier / Subject Token / Educational Segment / Registration UX-01 decisions.
**Source (read-only):** `Downloads\MAS_Academie_Pro_v3_4.xlsx` (20 rows). Workbook untouched.

## DB / Git safety (pre)

```
Alemaic revision:          o7a5f3d1c9e2
students:                  20      groups:                  7
enrollments:               22      admission_requests:     1
identifier_sequences:      0       identifier_sequences(group): 0
Git:  branch feat/frontend-ux-01 · HEAD b506d9d0ab37460da4a2221a9a9ec3d4d6631019 · staged 0 · dirty 147
```

Only SELECT statements were executed; no writes. Post-analysis counts are re-verified in the final safety check.

---

## PHASE 1 — Why each of the 16 MANUAL_REVIEW rows is MANUAL_REVIEW

For all 16 rows the blockers are **separated** by dimension (A–H). Common positive dimensions are stated once. (E identity, F gender, H historical group are ✓ = fine; G subject marked for the 8 French rows.)

| MAS ID | Student | A Program | B Curriculum | C Level | D Segment | E Identity | F Gender | G Subject | H HistGroup | Required Decision | Proposed Resolution | Status |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| MAS-001 | TANI | ✗ | ✗ | ✗ | ✗ | ✓ NEW | ✓ | ✓ EN | ✓ | Prog/Curr/Level records + Segment | create ratified records; operator Segment | MANUAL_REVIEW |
| MAS-002 | BILAL | ✗ | ✗ | ✗ | ✗ | ✓ NEW | ✓ | ✓ EN | ✓ | Beehive Levels 3/4 + Segment | add Beehive levels; operator Segment | MANUAL_REVIEW |
| MAS-003 | SEHNIE | ✗ | ✗ | ✗ | ✗ | ✓ NEW | ✓ | ✓ EN | ✓ | Prog/Curr/Level + Segment | create records; operator Segment | MANUAL_REVIEW |
| MAS-004 | ZOKHMI | ✗ | ✗ | ✗ | ✗ | ✓ NEW | ✓ | ✗ FR-rec | ✓ | Prog/Curr/Level + FR subject + Segment | create LS records + FR(FR) subject | MANUAL_REVIEW |
| MAS-006 | HADRI | ✗ | ✗ | ✗ | ✗ | ✓ NEW | ✓ | ✓ EN | ✓ | Prog/Curr/Level + Segment | create records; operator Segment | MANUAL_REVIEW |
| MAS-007 | OMRANE | ✗ | ✗ | ✗ | ✗ | ✓ NEW | ✓ | ✓ EN | ✓ | Beehive Levels 3/4 + Segment | add Beehive levels; operator Segment | MANUAL_REVIEW |
| MAS-008 | DAHMANI | ✗ | ✗ | ✗ | ✗ | ✓ NEW | ✓ | ✗ FR-rec | ✓ | Prog/Curr/Level + FR subject + Segment | create LS records + FR(FR) subject | MANUAL_REVIEW |
| MAS-009 | ZERARGUI | ✗ | ✗ | ✗ | ✗ | ✓ NEW | ✓ | ✓ EN | ✓ | Prog/Curr/Level + Segment | create records; operator Segment | MANUAL_REVIEW |
| MAS-010 | BOUAICHAOUI | ✗ | ✗ | ✗ | ✗ | ✓ NEW | ✓ | ✓ EN | ✓ | Beehive Levels 3/4 + Segment | add Beehive levels; operator Segment | MANUAL_REVIEW |
| MAS-011 | BOUGUEFA | ✗ | ✗ | ✗ | ✗ | ✓ NEW | ✓ | ✗ FR-rec | ✓ | Prog/Curr/Level + FR subject + Segment | create IM records + FR(FR) subject | MANUAL_REVIEW |
| MAS-012 | KARMOUS | ✗ | ✗ | ✗ | ✗ | ✓ NEW | ✓ | ✓ EN | ✓ | Prog/Curr/Level + Segment | create records; operator Segment | MANUAL_REVIEW |
| MAS-014 | GUELATTI | ✗ | ✗ | ✗ | ✗ | ✓ NEW | ✓ | ✓ EN | ✓ | Beehive Levels 3/4 + Segment | add Beehive levels; operator Segment | MANUAL_REVIEW |
| MAS-016 | ABODA | ✗ | ✗ | ✗ | ✗ | ✓ NEW | ✓ | ✗ FR-rec | ✓ | Prog/Curr/Level + FR subject + Segment | create LS records + FR(FR) subject | MANUAL_REVIEW |
| MAS-017 | BENSALEM | ✗ | ✗ | ✗ | ✗ | ✓ NEW | ✓ | ✓ EN | ✓ | Prog/Curr/Level + Segment | create records; operator Segment | MANUAL_REVIEW |
| MAS-018 | MEKKI | ✗ | ✗ | ✗ | ✗ | ✓ NEW | ✓ | ✓ EN | ✓ | Beehive Levels 3/4 + Segment | add Beehive levels; operator Segment | MANUAL_REVIEW |
| MAS-020 | BELKADI | ✗ | ✗ | ✗ | ✗ | ✓ NEW | ✓ | ✓ EN | ✓ | Prog/Curr/Level + Segment | create records; operator Segment | MANUAL_REVIEW |

Notes:
- **Program (A):** Family-and-Friends/Edito/Imagine/Les-Loustics Program records are **missing**; Beehive exists but its level set is incomplete (see Phase 2) — both are **IMPLEMENTATION / GOVERNANCE DEPENDENCY**.
- **Curriculum (B):** depends on Program; F&F/Edito/Imagine/Les-Loustics have no ratified curriculum under their own Program.
- **Level (C):** source tokens preserved; Level records under the MAS programs are missing (Beehive has only `L2`).
- **Segment (D):** authoritative Segment requires an **operator decision** (no automatic inference authorized).
- **Subject (G):** English rows resolve to the existing English subject (token `EN`); the **8 French rows resolve to the ratified token `FR`, but no French Subject with token `FR` exists in the dev tenant** (the lone `'01'/'francais'` row has token `NULL`) — a dependency, so `MANUAL_REVIEW`.

## PHASE 2 — Program / Curriculum / Level existence (read-only DB inspection)

Academic tree found (live dev DB):

```
Beehive -> BH ("Beehive English") -> Level L2
PRG-B1  -> CUR-B1 (no levels) ; DEFAULT -> L1
eng     -> DEFAULT (no levels) ; FNF ("Family and Friends") -> L1
01      -> (none)
```

Per MAS program:

| MAS Program | EduNova Program | Curriculum | Level | Status |
|---|---|---|---|---|
| Beehive | **EXISTS** (code `Beehive`) | EXISTS (`BH`) | PARTIAL (`L2` exists; `Level 3`/`Level 4` used by MAS missing) | MANUAL_REVIEW — **IMPLEMENTATION DEPENDENCY** (add missing Levels) |
| Family and Friends | **MISSING** (only a `FNF` curriculum under the `eng` program — **misaligned**; not a distinct Program) | MISSING (under a Program) | MISSING | **UNRESOLVED / MANUAL_REVIEW — IMPLEMENTATION / GOVERNANCE DEPENDENCY** |
| Edito | MISSING | MISSING | MISSING | UNRESOLVED — IMPLEMENTATION DEPENDENCY (+ CEFR, Phase 3) |
| Imagine | MISSING | MISSING | MISSING | UNRESOLVED — IMPLEMENTATION DEPENDENCY |
| Les Loustics | MISSING | MISSING | MISSING | UNRESOLVED — IMPLEMENTATION DEPENDENCY |

No Program/Curriculum/Level record was created or invented by this act.

## PHASE 3 — CEFR (Edito: A1/A2/B1/B2)

- The EduNova data model **can preserve** these source tokens: `programs`/`curricula`/`levels` are string-code based (`level_code` is a `String(20)`), and the group-code contract uses the level token verbatim (e.g. `EN-K-A1-G01` is syntactically valid). No `A1↔Level 1` equivalence is required to **store** the tokens.
- However, no ratified decision **seeds** Edito levels, and no Edito Program/Curriculum/Level records exist.
- Therefore the four Edito rows (MAS-005, 013, 015, 019) **stay UNRESOLVED** — the token can be preserved, but the level-seeding policy is **not ratified**. They are **not** silently resolved (no `A1→Level 1`).

## PHASE 4 — Educational Segment (all 20 rows)

`segment_suggestion` is **SUGGESTED ONLY / display-only** (DOB band); `authoritative_segment = UNRESOLVED` for every row; no inference is authorized and none is written.

| MAS ID | Suggested Segment (display only) | Evidence (DOB) | Authoritative Segment | Status |
|---|---|---|---|---|
| MAS-001 | T | 2013-04-12 | UNRESOLVED | MANUAL_REVIEW |
| MAS-002 | T | 2012-07-22 | UNRESOLVED | MANUAL_REVIEW |
| MAS-003 | K/T | 2014-01-05 | UNRESOLVED | MANUAL_REVIEW |
| MAS-004 | K | 2015-03-18 | UNRESOLVED | MANUAL_REVIEW |
| MAS-005 | T/S | 2011-11-30 | UNRESOLVED | MANUAL_REVIEW |
| MAS-006 | K/T | 2013-08-14 | UNRESOLVED | MANUAL_REVIEW |
| MAS-007 | T | 2012-05-20 | UNRESOLVED | MANUAL_REVIEW |
| MAS-008 | K | 2016-02-09 | UNRESOLVED | MANUAL_REVIEW |
| MAS-009 | K/T | 2013-09-27 | UNRESOLVED | MANUAL_REVIEW |
| MAS-010 | T | 2012-06-03 | UNRESOLVED | MANUAL_REVIEW |
| MAS-011 | K | 2014-12-16 | UNRESOLVED | MANUAL_REVIEW |
| MAS-012 | T | 2013-04-08 | UNRESOLVED | MANUAL_REVIEW |
| MAS-013 | T | 2012-10-22 | UNRESOLVED | MANUAL_REVIEW |
| MAS-014 | S | 2011-07-11 | UNRESOLVED | MANUAL_REVIEW |
| MAS-015 | S | 2010-03-25 | UNRESOLVED | MANUAL_REVIEW |
| MAS-016 | K | 2014-08-07 | UNRESOLVED | MANUAL_REVIEW |
| MAS-017 | T | 2012-12-14 | UNRESOLVED | MANUAL_REVIEW |
| MAS-018 | T | 2013-05-30 | UNRESOLVED | MANUAL_REVIEW |
| MAS-019 | T/S | 2011-09-19 | UNRESOLVED | MANUAL_REVIEW |
| MAS-020 | T | 2013-01-28 | UNRESOLVED | MANUAL_REVIEW |

**Operator decision required for every row** (establish the Group's authoritative Segment); no automatic choice.

## PHASE 5 — Identity (re-run, tenant-scoped)

- **CONFIDENT MATCH: 0** · **AMBIGUOUS: 0** · **NEW STUDENT CANDIDATE: 20**
- Never merged/overwritten/duplicated; nothing written.

## PHASE 6 — Historical Group

All 8 source codes preserved exactly, none transformed to the operational format, none renamed:

`En-FF-A` (MAS-001,003,006,020) · `En-BH-B` (002,007,010,014) · `En-FF-B` (009,012,017) · `En-BH-A` (018) · `Fr-ED-C` (005,013,015) · `Fr-LS-A` (004,008,016) · `Fr-ED-A` (019) · `Fr-IM-A` (011)

**No source Group code is unsafe to preserve.**

## PHASE 7 — Subject token

- English rows (`En-*`, 12) → **English → `EN`** — the existing dev Subject `Eng/ENGLISH` has token `EN` → **READY**.
- French rows (`Fr-*`, 8) → **French → `FR`** (ratified token) — **but no French Subject with token `FR` exists** (the `'01'/'francais'` row has token `NULL`) → **MANUAL_REVIEW — IMPLEMENTATION / GOVERNANCE DEPENDENCY** (a French Subject record with token `FR`, or a ratified decision to set the existing row's token).
- No token was derived from `subject.code`/name/publisher/textbook; none unresolved with an invented token.

## PHASE 8 — Gender

All 20 source values are `M` or `F` → `MALE`/`FEMALE` transform applies deterministically. **0 unknown values** → no MANUAL_REVIEW from gender.

## PHASE 9 — Dependencies that are NOT implemented (GOVERNANCE / IMPLEMENTATION DEPENDENCY)

All of the following are reported, **not** implemented:

1. Family-and-Friends / Edito / Imagine / Les-Loustics **Program** records (missing).
2. Per-Program **Curriculum** records for F&F/Edito/Imagine/Les-Loustics (missing; existing `FNF` is under the wrong program).
3. **Level** records under the MAS programs (Beehive has only `L2`; Level 3–5 and the CEFR levels missing).
4. CEFR **level-seeding policy** (unratified).
5. **Authoritative Segment** acquisition rule (operator decision now; or a future ratified rule).
6. A **French Subject with token `FR`** (or a ratified decision to resolve the existing `'francais'` row's token).

## PHASE 10 — Proposed next decisions (blocker table)

| Blocker | Rows Affected | Existing Solution? | Required Decision | Recommended Next Act | Status |
|---|---|---|---|---|---|
| Authoritative Educational Segment | 20 | No automatic rule (inference forbidden) | Operator per-group decision, or a ratified acquisition rule | Ratify a Segment acquisition mechanism (e.g., operator prompt in Registration UX-01) | OPEN → PROPOSED |
| Program/Curriculum/Level records (F&F/Edito/Imagine/LS) | 14 (MISSING programs) | No records | Create them (implementation) | **GO — EXECUTE** for the ratified Program/Curriculum/Level seeding | **IMPLEMENTATION DEPENDENCY** |
| Beehive Level 3/4 (and token alignment `L2` vs `Level 2`) | 4 (Beehive rows) | Partial (`L2` exists) | Add missing Levels; confirm token policy | Same GO — EXECUTE (seeding) | **IMPLEMENTATION DEPENDENCY** |
| CEFR level seeding (Edito) | 4 | Tokens preservable in model | Ratify seeding policy (Option A source-token preservation recommended) | Governance proposal → ratification | **RATIFIED principle (preserve tokens); seeding OPEN** |
| French Subject with token `FR` | 8 | Existing `'01'/'francais'` is token NULL | Create/resolve a French Subject with token `FR` | Governance/data decision (not a new token — `FR` is ratified) | **IMPLEMENTATION DEPENDENCY** |
| Historical Group storage policy | 20 | `legacy_source_code` (identifier system) recommended | Ratify storage (OPEN) | Governance decision | OPEN |
| Teacher reference | 20 | Not modeled (assignment OOS) | — | Excluded from import scope | OUT OF SCOPE |
| Government Grade | 8+ | No schema | Source metadata only | Keep OPEN | OPEN |

Statuses used: **RATIFIED** (token preservation principle) · **OPEN** (deliberately undecided) · **PROPOSED** (suggested) · **IMPLEMENTATION DEPENDENCY** (ratified principle; implementation requires a GO — EXECUTE). **Nothing was promoted to RATIFIED by this act.**

## PHASE 11 — Dry Run #2 readiness

- A Dry Run #2 is **technically safe to execute** (read-only; zero writes; identical discipline to Dry Run #1).
- It is **not yet meaningful**: none of the Phase-10 blockers is resolved, so a re-run with the same rules would reproduce essentially the same classification (Program/Curriculum/Level records missing, authoritative Segment unresolved, French Subject with token `FR` missing, CEFR seeding unratified).

**Result: `BLOCKED — GOVERNANCE / IMPLEMENTATION DECISION REQUIRED`** — not DRY-RUN-safe blockers, but the decisions in Phase 10 (Program/Curriculum/Level seeding authorization, authoritative Segment acquisition, French Subject-with-`FR`, and CEFR seeding) must be made before a Dry Run #2 can produce a changed, reviewable outcome. Dry Run #2 should follow those acts; the next cycle would re-run the read-only simulation against the new records/decisions.

---

## Final safety check (post)

```
ALEMBIC:                 o7a5f3d1c9e2 (unchanged)
students 20 · groups 7 · enrollments 22 · admission_requests 1 · identifier_sequences 0
DATABASE WRITES:         0
EXCEL:                   UNCHANGED
Git:  branch feat/frontend-ux-01 · HEAD b506d9d0ab37460da4a2221a9a9ec3d4d6631019
      staged NONE · dirty 147 → 148 (exactly +1: this report)
```

## Final status

```
MAS MAPPING:            RATIFIED
DRY RUN #1:             COMPLETE
DRY RUN #2:             NOT YET EXECUTED (BLOCKED — GOVERNANCE / IMPLEMENTATION DECISION REQUIRED)
ACTUAL IMPORT:          NOT AUTHORIZED
DATABASE WRITES:        0
EXCEL:                  UNCHANGED
STUDENT / GROUP / ENROLLMENT DATA: UNCHANGED
TEACHER ASSIGNMENT:     NOT STARTED
BOOKS:                  UNTOUCHED
FINANCE:                UNCHANGED
ATTENDANCE:             UNCHANGED
```

**STOP.** No actual import, no importer, no migration, no database write, and no invented mapping occurred. The readiness analysis and its PHASE-10 decision list are the required deliverables; Dry Run #2 and any actual import await the referenced governance/implementation decisions.
