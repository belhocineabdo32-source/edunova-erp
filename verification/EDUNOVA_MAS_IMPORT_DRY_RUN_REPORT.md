# EDUNOVA — MAS IMPORT DRY RUN REPORT

**Date:** 2026-08-19
**Mode:** Read-only dry run. **No database write; no importer; no record created.**
**Governance basis:** `governance/EDUNOVA_MAS_REGISTRATION_IMPORT_MAPPING_RATIFICATION.md` + its verification report; prior ratified decisions (STU/ENR/Group identifiers, Subject tokens EN/FR/AR, Segment K/T/S/GA authoritative on Group, historical group preservation, no CEFR↔numeric equivalence, M→MALE/F→FEMALE, no auto-merge).
**Source (READ-ONLY):** `Downloads\MAS_Academie_Pro_v3_4.xlsx` — `👨 Students` sheet, 20 rows (MAS-001…MAS-020). The workbook was **not modified**.

## 0. Safety pre/post (read-only; SELECT only)

| Check | Pre | Post | Delta |
|---|---|---|---|
| DB target | dev PostgreSQL `edunova` | same | — |
| Alembic revision | `o7a5f3d1c9e2` | `o7a5f3d1c9e2` | 0 |
| students | 20 | 20 | 0 |
| groups | 7 | 7 | 0 |
| enrollments | 22 | 22 | 0 |
| admission_requests | 1 | 1 | 0 |
| identifier_sequences | 0 | 0 | 0 |
| identifier_sequences (group) | 0 | 0 | 0 |

**Database write detected: 0.** No counters reserved/incremented; no records created.

## 1. Per-row dry-run table (all 20 rows)

Status legend: **R** READY · **MR** MANUAL_REVIEW · **U** UNRESOLVED · **RJ** REJECTED. "Segment" = authoritative (all UNRESOLVED); a display-only `segment_suggestion` is shown in §G, **never authoritative**.

| MAS ID | Student | Program | Curriculum (proposed) | Level | Gender | Subject | Historical Group | Segment | Identity Match | Status | Reason |
|---|---|---|---|---|---|---|---|---|---|---|---|
| MAS-001 | Abderrahman TANI | Family and Friends | Default (proposed) | Level 3 | M→MALE | English → EN | En-FF-A | UNRESOLVED | NEW | MR | records+segment decisions |
| MAS-002 | Rihab BILAL | Beehive | Default (proposed) | Level 2 | F→FEMALE | English → EN | En-BH-B | UNRESOLVED | NEW | MR | records+segment decisions |
| MAS-003 | Oumaima SEHNIE | Family and Friends | Default (proposed) | Level 2 | F→FEMALE | English → EN | En-FF-A | UNRESOLVED | NEW | MR | records+segment decisions (Age blank — ignored) |
| MAS-004 | Assinet ZOKHMI | Les Loustics | Default (proposed) | Level 1 | F→FEMALE | French → FR | Fr-LS-A | UNRESOLVED | NEW | MR | records+segment decisions |
| MAS-005 | Wissal LOUANAS | Edito | Default (proposed) | A2 | F→FEMALE | French → FR | Fr-ED-C | UNRESOLVED | NEW | U | CEFR level seeding unratified |
| MAS-006 | Nihal HADRI | Family and Friends | Default (proposed) | Level 3 | F→FEMALE | English → EN | En-FF-A | UNRESOLVED | NEW | MR | records+segment decisions |
| MAS-007 | Kaouther OMRANE | Beehive | Default (proposed) | Level 2 | F→FEMALE | English → EN | En-BH-B | UNRESOLVED | NEW | MR | records+segment decisions |
| MAS-008 | Anfal DAHMANI | Les Loustics | Default (proposed) | Level 1 | F→FEMALE | French → FR | Fr-LS-A | UNRESOLVED | NEW | MR | records+segment decisions |
| MAS-009 | Assil ZERARGUI | Family and Friends | Default (proposed) | Level 4 | F→FEMALE | English → EN | En-FF-B | UNRESOLVED | NEW | MR | records+segment decisions |
| MAS-010 | Wissal BOUAICHAOUI | Beehive | Default (proposed) | Level 3 | F→FEMALE | English → EN | En-BH-B | UNRESOLVED | NEW | MR | records+segment decisions |
| MAS-011 | Aicha BOUGUEFA | Imagine | Default (proposed) | Level 1 | F→FEMALE | French → FR | Fr-IM-A | UNRESOLVED | NEW | MR | records+segment decisions |
| MAS-012 | Douaa KARMOUS | Family and Friends | Default (proposed) | Level 4 | F→FEMALE | English → EN | En-FF-B | UNRESOLVED | NEW | MR | records+segment decisions |
| MAS-013 | Seif Islam ZEBICH | Edito | Default (proposed) | B1 | M→MALE | French → FR | Fr-ED-C | UNRESOLVED | NEW | U | CEFR level seeding unratified |
| MAS-014 | Meriem GUELATTI | Beehive | Default (proposed) | Level 4 | F→FEMALE | English → EN | En-BH-B | UNRESOLVED | NEW | MR | records+segment decisions |
| MAS-015 | Hiba Allah MEDJAOURI | Edito | Default (proposed) | B2 | F→FEMALE | French → FR | Fr-ED-C | UNRESOLVED | NEW | U | CEFR level seeding unratified |
| MAS-016 | Douaa ABODA | Les Loustics | Default (proposed) | Level 2 | F→FEMALE | French → FR | Fr-LS-A | UNRESOLVED | NEW | MR | records+segment decisions |
| MAS-017 | Yasser BENSALEM | Family and Friends | Default (proposed) | Level 5 | M→MALE | English → EN | En-FF-B | UNRESOLVED | NEW | MR | records+segment decisions |
| MAS-018 | Sara MEKKI | Beehive | Default (proposed) | Level 2 | F→FEMALE | English → EN | En-BH-A | UNRESOLVED | NEW | MR | records+segment decisions |
| MAS-019 | Amine GUERFI | Edito | Default (proposed) | A1 | M→MALE | French → FR | Fr-ED-A | UNRESOLVED | NEW | U | CEFR level seeding unratified |
| MAS-020 | Fatima BELKADI | Family and Friends | Default (proposed) | Level 3 | F→FEMALE | English → EN | En-FF-A | UNRESOLVED | NEW | MR | records+segment decisions |

## A. READY

**0 rows.** No row is importable today: every row requires (i) the ratified EduNova Program + Curriculum + Level records to be created (implementation pending — **not authorized**), and (ii) an authoritative Segment decision. No row was classified READY because a reliable automated registration is impossible without those ratified/decided targets.

## B. MANUAL_REVIEW (16 rows)

MAS-001, 002, 003, 004, 006, 007, 008, 009, 010, 011, 012, 014, 016, 017, 018, 020. Exact human decision required per row:

- **Program/Curriculum/Level records:** create the EduNova `Program` (`Family and Friends` / `Beehive` / `Les Loustics` / `Imagine`), its per-Program `Curriculum`, and the `Level` record for the preserved source token (`Level 1`…`Level 5`) — an implementation decision (currently unauthorised) approving those records.
- **Authoritative Segment:** the operator must decide `K/T/S/GA` for the group the student joins; it is **not** inferred (see §G).
- MAS-003 additionally: Age column is blank — **ignored** (not a required field); DOB present so no impact.

## C. UNRESOLVED (4 rows)

MAS-005 (A2), MAS-013 (B1), MAS-015 (B2), MAS-019 (A1) — all Edito (French). Missing resolution:

- **Level-seeding policy for CEFR tokens is NOT ratified.** Source tokens (`A1/A2/B1/B2`) are preserved (no `A1→Level 1` equivalence invented), but there is no ratified decision on which EduNova Level records represent them. Until that policy is ratified, these four rows are **UNRESOLVED** (a mapping with no ratified resolution). Program/Curriculum-record creation + Segment decision also remain as in §B.

## D. REJECTED

**0 rows.** No row has an unusable/conflicting value under the ratified rules (all genders are M/F; all Subjects resolve to EN/FR; all historical groups are preservable; all identities are new candidates).

## E. PROGRAM MAPPING

| MAS Program | Proposed EduNova Program | Evidence | Status |
|---|---|---|---|
| Family and Friends | `Family and Friends` | source rows (7); ratified program principle | MANUAL_REVIEW (record not created) |
| Beehive | `Beehive` | source rows (5) | MANUAL_REVIEW (record not created) |
| Les Loustics | `Les Loustics` | source rows (3) | MANUAL_REVIEW (record not created) |
| Edito | `Edito` | source rows (4) | MANUAL_REVIEW (record not created) |
| Imagine | `Imagine` | source rows (1) | MANUAL_REVIEW (record not created) |

No Program ID/code was invented; publisher audience remains a recommendation, not a placement rule.

## F. LEVEL MAPPING

Every source level token encountered (preserved verbatim; **no CEFR → numeric normalization**):

| Token | Rows | Handling |
|---|---|---|
| Level 1 | MAS-004, 008, 011 | preserved; Level record seeding pending |
| Level 2 | MAS-002, 003, 007, 016, 018 | preserved; Level record seeding pending |
| Level 3 | MAS-001, 006, 010, 020 | preserved; Level record seeding pending |
| Level 4 | MAS-009, 012, 014 | preserved; Level record seeding pending |
| Level 5 | MAS-017 | preserved; Level record seeding pending |
| A1 | MAS-019 | preserved; **CEFR seeding policy unratified** |
| A2 | MAS-005 | preserved; **CEFR seeding policy unratified** |
| B1 | MAS-013 | preserved; **CEFR seeding policy unratified** |
| B2 | MAS-015 | preserved; **CEFR seeding policy unratified** |

`A1 ↔ Level 1` etc. are **not** equivalents; no normalization is proposed.

## G. SEGMENT

- **authoritative_segment = UNRESOLVED for all 20 rows** (no explicit authoritative source; Segment is authoritative only on the Group via a real decision).
- `segment_suggestion` below is **SUGGESTED ONLY / display-only** (DOB band → coarse Kids/Teen/Senior hint), shown for operator awareness and **never** written to the database and **never** authoritative:
  - `K` suggestion: MAS-004, 008, 011, 016 (DOB ≈ 2014–2016)
  - `T` suggestion: MAS-001, 002, 003(DOB≈2014), 005, 006, 007, 009, 010, 012, 013, 017, 018, 019, 020 (DOB ≈ 2012–2013)
  - `S` suggestion: MAS-014, 015 (DOB 2010–2011)
- Required to establish an **authoritative** Segment: an operator/Group decision (recommended) or a separately-ratified authoritative rule. **Segment inference from age/DOB/grade/program/publisher/textbook is NOT authorized.**

## H. HISTORICAL GROUP

All historical codes exactly as found; **no rewriting** to `SUBJECT-SEGMENT-LEVEL-SEQUENCE` is proposed, and no existing Group is modified.

`En-FF-A` (MAS-001, 003, 006, 020) · `En-BH-B` (002, 007, 010, 014) · `En-FF-B` (009, 012, 017) · `En-BH-A` (018) · `Fr-ED-C` (005, 013, 015) · `Fr-LS-A` (004, 008, 016) · `Fr-ED-A` (019) · `Fr-IM-A` (011)

`historical_preservation = TRUE` for every row.

## I. DUPLICATES

Tenant-scoped matching against the dev tenant's existing students (first/last + DOB + phone):

- **Confident matches:** 0
- **Ambiguous matches:** 0
- **New-student candidates:** **20** (all MAS rows have no existing-name+DOB match in the dev tenant)

No merging occurred; no duplicate was created; nothing was overwritten. (The source itself contains 0 exact duplicates.)

## J. IMPORT READINESS SUMMARY

```
READY:          0
MANUAL_REVIEW:  16
UNRESOLVED:     4
REJECTED:       0
TOTAL:          20   (matches the 20 verified MAS rows)
```

---

## Notes on identifiers (PREVIEW ONLY — not reserved, not persisted)

Hypothetical examples for a future import (labeled **PREVIEW ONLY**; server-side generation remains authoritative and no counter was touched):
- Student: `STU-2026-NNNNNN` (server-generated on create; MAS `MAS-001` preserved as source identity).
- Enrollment: `ENR-2026-NNNNNN` (server-generated; admission/subject consistency per D1: `admission.subject_id == enrollment.subject_id`).
- Operational Group: only possible once Subject token + Segment + Level exist; e.g. English + K + L2 → `EN-K-L2-G01`. **No operational code is previewed for any row because the authoritative Segment is unresolved.**

## Final status

```
MAS IMPORT MAPPING:   RATIFIED
MAS IMPORT:           DRY RUN ONLY
DATABASE WRITE:       0
PRODUCTION DATA:      UNCHANGED
EXCEL:                UNCHANGED
IMPORTER:             NOT IMPLEMENTED
ACTUAL IMPORT:        NOT AUTHORIZED
TEACHER ASSIGNMENT:   NOT STARTED
BOOKS:                UNTOUCHED
FINANCE:              UNCHANGED
ATTENDANCE:           UNCHANGED
```

**Git:** branch `feat/frontend-ux-01` · HEAD `b506d9d0ab37460da4a2221a9a9ec3d4d6631019` · staged NONE · commit NONE. This dry run created exactly one file (`verification/EDUNOVA_MAS_IMPORT_DRY_RUN_REPORT.md`); a temporary read-only simulation script was created and deleted, and no other file was changed.
