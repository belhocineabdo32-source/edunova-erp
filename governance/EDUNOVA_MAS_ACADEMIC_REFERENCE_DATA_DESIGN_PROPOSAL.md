# EDUNOVA — MAS ACADEMIC REFERENCE DATA — DESIGN + RATIFICATION PROPOSAL

**Status: PROPOSAL ONLY — design/governance; implementation NOT authorized**
**Date:** 2026-08-19
**Mode:** Governance / technical design only. No database write, no migration, no seed, no Program/Curriculum/Level/Subject/Group creation, no import, no frontend.

**Status vocabulary:** RATIFIED (binding) · PROPOSED (this document suggests; needs explicit approval) · OPEN (undecided) · IMPLEMENTATION DEPENDENCY (ratified principle; implementing needs a GO — EXECUTE) · OUT OF SCOPE.

Writing this document ratifies **nothing**.

---

## 1. Act identity

- **Act:** MAS Academic Reference Data — Design + Ratification Proposal.
- **Purpose:** resolve the academic-reference blockers from `verification/EDUNOVA_MAS_IMPORT_READINESS_ANALYSIS.md` before Dry Run #2. Design only.

## 2. Source evidence

- `governance/EDUNOVA_MAS_REGISTRATION_IMPORT_MAPPING_RATIFICATION.md` (8 ratified decisions).
- `verification/EDUNOVA_MAS_IMPORT_DRY_RUN_REPORT.md` (20 rows: READY 0 · MANUAL_REVIEW 16 · UNRESOLVED 4).
- `verification/EDUNOVA_MAS_IMPORT_READINESS_ANALYSIS.md` (15 verified blockers).
- Live dev PostgreSQL, read-only (evidence reproduced in the companion verification report).

## 3. Current academic-tree state (verified, read-only)

```
Programs:   Beehive (code 'Beehive') · PRG-B1 ('Beginner Track') · eng ('ENGLISH') · 01 ('family and friend')
Curricula:  BH ('Beehive English') → Beehive
            CUR-B1, DEFAULT → PRG-B1
            DEFAULT, FNF ('Family and Friends') → eng
Levels:     L1 → DEFAULT(PRG-B1) · L1 → FNF(eng) · L2 → BH(Beehive)
Subjects:   Eng('ENGGLISH') token=EN · 01('francais') token=NULL · MATH token=NULL
Groups:     7 manual groups; all segment NULL; legacy_source_code NULL (historical codes are group.code)
```

## 4. Program design (Question A)

- The five MAS programs are represented as **distinct EduNova Program records** — **RATIFIED** (mapping ratification #1).
- **Identity/naming/code policy:** no IDs or codes are invented here. PROPOSED naming uses the MAS names (`Beehive`, `Family and Friends`, `Les Loustics`, `Edito`, `Imagine`); code policy is **OPEN** (may follow the existing `code=name` convention observed on `Beehive`, or an approved scheme; requires ratification).
- **Publisher metadata:** publisher/target-audience is **metadata/recommendation** — **RATIFIED**; never a placement authority and never an authoritative Segment input.
- **Subject relationship:** Programs are not Subject-bound in the schema; Subject is resolved separately (tokens `EN`/`FR`/`AR`, **RATIFIED**).
- **Tenant vs canonical:** current repository evidence shows Programs are **tenant-owned** (`school_id`+`tenant_id` on `programs`); PROPOSED: create these as tenant-owned records under the MAS tenant; a canonical/shared model would be a design change → **OPEN** (§17).
- **Existing Beehive must be preserved** — **RATIFIED** (historical data preservation); the existing `Beehive` record is the target (do not duplicate it).
- **`eng` ↔ Family and Friends:** the existing `eng` Program (with `FNF` curriculum) is **not** merged into Family and Friends — **RATIFIED** (no silent merge). How `eng` and a new `Family and Friends` Program co-exist (their relationship) is **OPEN / REQUIRES DECISION** — the current model cannot express "F&F is both the MAS program and, in pilot terms, an English curriculum"; do not conflate them §8.

## 5. Curriculum design (Question B)

- Per-Program Curricula under `Program → Curriculum → Level` — **RATIFIED** (mapping ratification #2); no new hierarchy concept.
- **Existing `BH` (under Beehive) can be reused** — **PROPOSED** (it is the Beehive curriculum; no duplicate).
- **Existing `FNF` (under `eng`)** belongs to the wrong parent for MAS purposes → re-parenting to a `Family and Friends` Program is an **IMPLEMENTATION / MIGRATION DEPENDENCY** (§8); do not change it now.
- Missing Curricula for F&F/Edito/Imagine/Les-Loustics (under their own Program) → **IMPLEMENTATION DEPENDENCY**.

## 6. Level design (Question C)

- EduNova Levels are string-`code` rows under a Curriculum (level_code/level_name); the group-code contract embeds the level token verbatim.
- **Source-token preservation is RATIFIED** (mapping ratification #3): `Level 1…Level 5` and `A1/A2/B1/B2` are preserved; **no CEFR↔numeric equivalence**.
- The existing model **can** store `level_code = A1/A2/B1/B2` (string code). Mark: **PROPOSED — REQUIRES RATIFICATION** (Option A, §16) to seed CEFR-named Level rows per program without inventing equivalence.
- Numeric-level rows (MAS `Level N`) → PROPOSED as Level rows whose token is the preserved source token (or an approved relabel), pending ratification.

## 7. Beehive analysis (Question D)

Known/observed level usage in MAS (Beehive rows): `Level 2`, `Level 3`, `Level 4`.

| Level token | State | Note |
|---|---|---|
| L1 / Level 1 | MISSING (under Beehive) | an `L1` exists only under `eng-FNF` and `PRG-B1-DEFAULT` — wrong parents |
| L2 / Level 2 | EXISTING (under `BH`) | code `L2`, name `Level 2`; token-alignment with MAS `Level 2` is a decision |
| Level 3 | MISSING | PROPOSED |
| Level 4 | MISSING | PROPOSED |
| Level 5 | OPEN (not observed for Beehive) | include only if ratified |

Canonical Beehive level set (L1–L5) is **PROPOSED**; creating missing levels is an **IMPLEMENTATION DEPENDENCY**; token-alignment (`L2` vs `Level 2`) is a **PROPOSED** decision (no equivalence invented — a single-scheme policy per Program).

## 8. Family and Friends analysis (Question E)

- Desired shape: `Program: Family and Friends → Curriculum FNF → Levels` — **PROPOSED**, reusing the existing `FNF` curriculum **without duplicating it**.
- The current `FNF` is parented to `eng`. Moving it under a new `Family and Friends` Program is a **re-parenting migration** → **IMPLEMENTATION / MIGRATION DEPENDENCY** (not done here; no silent re-parent).
- The relationship/identity of the existing `eng` Program after F&F is created is **OPEN / REQUIRES DECISION** (§4). `eng` is not merged or deleted — **RATIFIED**.

## 9. Edito analysis

- Edito Program: **MISSING** → **IMPLEMENTATION DEPENDENCY**.
- Observed MAS levels: `A1`, `A2`, `B1`, `B2` (CEFR tokens, 4 rows) → **PROPOSED** CEFR-named Level rows (Option A, §16), no equivalence; seeding policy **OPEN** until ratified → rows currently **UNRESOLVED**.

## 10. Imagine analysis

- Imagine Program: **MISSING** → **IMPLEMENTATION DEPENDENCY**.
- Observed MAS level: `Level 1` (1 row). The canonical level set is **not established** by the source → mark **OPEN** (only the observed level is known).

## 11. Les Loustics analysis

- Les Loustics Program: **MISSING** → **IMPLEMENTATION DEPENDENCY**.
- Observed MAS levels: `Level 1`, `Level 2`. The canonical set beyond observations → **OPEN**.

## 12. French Subject token dependency (Question G)

Verified state: French Subject exists as `code='01'`, `name='francais'`, `token=NULL`. Ratified: `French → FR`.

- **PROPOSED:** set `subjects.token = 'FR'` on the existing French Subject row (the one representing French), as a governed data update — **do NOT** create a second French Subject, **do NOT** invent `FRANCAIS`, **do NOT** change `subject.code`, and preserve `subject.code ≠ subject.token`.
- This is **NOT authorized** here → the update is an **IMPLEMENTATION DEPENDENCY** (and the row attribution — which row is "French" — is a **PROPOSED** decision: the `'01'/'francais'` row).
- Until then, French rows resolve to the ratified token `FR` only once a French Subject with token `FR` exists.

## 13. Educational Segment (Question H)

- Canonical `K/T/S/GA` authoritative on Group — **RATIFIED**.
- Authoritative Segment is **never derived** from age/DOB/grade/Program/Curriculum/Level/publisher/textbook — **RATIFIED**.
- **Design for acquisition (PROPOSED, not selected):**
  - Option 1 — **operator selection** at Group creation (Registration UX-01 Group step): `MANUAL INPUT / PROPOSED` (recommended).
  - Option 2 — a future ratified rule mapping an authoritative source attribute to a Segment (not available today).
- Clearly separated: **SUGGESTED SEGMENT** (display-only, e.g., DOB band) vs **AUTHORITATIVE SEGMENT** (operator/Group decision; `UNRESOLVED` now). Suggestions never become authoritative — **RATIFIED**.
- Acquisition mechanism is **OPEN / PROPOSED** (not silently selected).

## 14. Publisher audience separation (Question I)

**RATIFIED:** publisher target audience is metadata/recommendation; `Beehive → Kids`, `Family and Friends → Teen`, etc. are **not** forced into Group Segment. A school may use programs differently; **Publisher audience ≠ Group Segment**.

## 15. Government Grade separation (Question J)

No Government Grade schema; Grade stays separate — **RATIFIED / OUT OF SCOPE**. Source academic context may be recorded as **source metadata only** (§9 of the mapping ratification); Government Grade remains **OPEN**.

## 16. CEFR handling (Question K)

Compare three PROPOSED options for Edito `A1/A2/B1/B2` (no equivalence invented; none silently ratified):

| Option | Advantages | Risks | Migration implications | Import implications |
|---|---|---|---|---|
| **A — Preserve CEFR as a Level token** (`level_code=A1` under an Edito Curriculum) | Faithful to source; no equivalence; group code `EN-K-A1-G01` valid | New Level rows; token policy per Program must be ratified | Add Edito Program + Curriculum + 4 Level rows (additive) | Direct: rows map token→Level token |
| **B — Separate CEFR metadata from numeric Level** | Keeps two orthogonal facts | Requires a new field (schema + governance) not ratified; over-engineered for now | Schema addition | Needs a new field |
| **C — Formal mapping table** (CEFR→numeric) | Explicit if an equivalence is ever desired | **Requires equivalences that are NOT ratified**; contradicts the "no equivalence" rule | New table | Falls back to forbidden normalization |

**PROPOSED:** Option A (recommended), gated on ratification; B and C remain OPEN/not recommended. No CEFR→numeric equivalence is ratified.

## 17. Tenant model (Question M)

Verified repository evidence: `programs`, `curricula`, `levels` all carry `school_id` **and** `tenant_id` (tenant-owned/tenant-by-construction). PROPOSED: the MAS reference data is created as **tenant-owned** records under the MAS tenant (consistent with the repository). A **canonical/shared** model is not the current architecture → if desired, **OPEN** (a separate design). No tenancy model is invented.

## 18. Historical preservation (Question N)

- Historical Group codes (`En-FF-A`, `En-BH-B`, `Fr-ED-C`, …) are preserved exactly and never rewritten — **RATIFIED**.
- Future reference-data changes (adding Programs/Curricula/Levels) are **additive only** and never rewrite existing registrations: identifiers/codes on existing Students/Enrollments/Groups are immutable, and any new operational Group code is generated only at Group creation. RATIFIED principles reused: immutability, atomic sequences, historical preservation.

## 19. Import dependency graph (Question O)

```
Program ── RATIFIED principle / IMPLEMENTATION DEPENDENCY (records not created)
  ↓
Curriculum ── RATIFIED principle / IMPLEMENTATION DEPENDENCY (records; FNF re-parent = MIGRATION DEPENDENCY)
  ↓
Level ── RATIFIED (source-token preservation) / IMPLEMENTATION DEPENDENCY (records); CEFR seeding OPEN
  ↓
Subject ── RATIFIED tokens (EN/FR/AR); French Subject-with-FR = IMPLEMENTATION DEPENDENCY
  ↓
Segment ── RATIFIED vocabulary on Group; acquisition mechanism OPEN/PROPOSED (operator input)
  ↓
Group ── RATIFIED (operational-code contract, immutability, legacy preservation)
  ↓
Enrollment ── RATIFIED (ENR-…, D1: admission.subject_id == enrollment.subject_id)
  ↓
Student ── RATIFIED (STU-…); import mechanics OPEN/IMPLEMENTATION DEPENDENCY
```

## 20. Dry Run #2 gate (Question P)

Dry Run #2 may be re-run when, **per row**, the following hold (each: RATIFIED rule unless noted):

1. **Program resolvable** — an existing (or to-be-created, once authorized) Program record is identified without inventing an ID.
2. **Curriculum resolvable** — a Curriculum under that Program is identified (no duplicate).
3. **Level resolvable** — a Level record matching the preserved source token exists (or its creation is an authorized dependency); CEFR seeding ratified.
4. **Subject token resolvable** — an existing Subject with token `EN`/`FR`/`AR` (or an authorized French-token update).
5. **Segment** — authoritative Segment provided by the operator, or the row is explicitly `MANUAL_REVIEW`.
6. **Historical Group preserved** — source code kept verbatim.
7. **Student identity resolved** — NEW (or confident match); ambiguous → `MANUAL_REVIEW`.
8. **No invented mappings**.

**What makes a row READY** (not a governance assumption of READY=20): a row is **READY** when every dependent record (Program/Curriculum/Level/Subject) is resolvable, the operator has supplied the **authoritative Segment**, identity is NEW/confident, gender transforms, and no value is invented. Today **no row** meets this (no authoritative Segment; records missing) — that is expected and acceptable; Dry Run #2 may still run to reflect the decisions. **GATE result: BLOCKED until the §21/§22 decisions are resolved.**

## 21. Decision matrix

| # | Decision | Proposal | Status |
|---|---|---|---|
| 1 | Five MAS Programs as distinct records | as MAS names | RATIFIED (principle) / IMPLEMENTATION DEPENDENCY |
| 2 | Program code policy | following `Beehive`-style `code=name` (or approved scheme) | PROPOSED |
| 3 | Per-Program Curricula | reuse `BH`; create for F&F/Edito/Imagine/LS | RATIFIED (principle) / IMPLEMENTATION DEPENDENCY |
| 4 | FNF re-parent under a F&F Program | reuse FNF, re-parent (migration) | IMPLEMENTATION / MIGRATION DEPENDENCY |
| 5 | `eng` ↔ F&F relationship | not merged; co-existence rule | OPEN / REQUIRES DECISION |
| 6 | Level source-token preservation | preserve `Level N` and `A1..B2` | RATIFIED |
| 7 | CEFR seeding (Option A) | CEFR-named Level rows | PROPOSED — REQUIRES RATIFICATION |
| 8 | Beehive level set L1–L5 | L2 EXISTING; L3/L4 PROPOSED; L5 OPEN | PROPOSED / IMPLEMENTATION DEPENDENCY |
| 9 | French Subject token | set existing row's token to `FR` | PROPOSED / IMPLEMENTATION DEPENDENCY |
| 10 | Authoritative Segment acquisition | operator input (recommended) | OPEN / PROPOSED |
| 11 | Publisher audience ≠ Segment | preserved | RATIFIED |
| 12 | Government Grade | source metadata only | OUT OF SCOPE / OPEN |
| 13 | Tenant model | tenant-owned records | PROPOSED (evidence-based); canonical model OPEN |
| 14 | Historical Group preservation | exact, no rewrite | RATIFIED |

## 22. Open decisions

Authoritative-Segment acquisition mechanism · `eng` ↔ Family-and-Friends relationship · CEFR seeding ratification (Option A vs B vs C) · Beehive level token-alignment scheme (`L2` vs `Level 2`) · French Subject row attribution · canonical-vs-tenant-owned reference model · Arabic/English-name fields (schema requirement) · Government Grade mapping.

## 23. Non-goals (OUT OF SCOPE)

Teacher Assignment · Attendance · Books · Finance · Actual importer/import API · Frontend · Government Grade schema · Arabic/English-name schema · any new permission/role · any canonical token beyond `EN/FR/AR` · CEFR equivalence.

## 24. Implementation boundary

This act authorizes **no** implementation. A future **GO — EXECUTE** act (referencing this proposal + the ratified mapping) may authorize: creating the Program/Curriculum/Level records, the FNF re-parent migration, the French Subject token update, and (separately) import mechanics. Any item below requires such authorization: §21 rows flagged IMPLEMENTATION DEPENDENCY / MIGRATION DEPENDENCY / PROPOSED.

## 25. Final status

```
MAS IMPORT MAPPING:        RATIFIED
ACADEMIC REFERENCE DESIGN: PROPOSAL ONLY
PROGRAM IMPLEMENTATION:    NOT AUTHORIZED
CURRICULUM IMPLEMENTATION: NOT AUTHORIZED
LEVEL IMPLEMENTATION:      NOT AUTHORIZED
FRENCH TOKEN UPDATE:       NOT AUTHORIZED
CEFR MAPPING:              NOT RATIFIED
SEGMENT ACQUISITION:       NOT RATIFIED
DRY RUN #2:                BLOCKED UNTIL REQUIRED DECISIONS ARE RESOLVED
ACTUAL IMPORT:             NOT AUTHORIZED
```

*End of MAS Academic Reference Data Design Proposal. Design/ratification only — nothing was implemented, created, migrated, or written.*
