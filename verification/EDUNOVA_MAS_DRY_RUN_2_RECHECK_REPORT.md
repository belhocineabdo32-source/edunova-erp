# EDUNOVA — MAS DRY RUN #2 RE-CHECK REPORT

**Date:** 2026-08-21
**Mode:** READ-ONLY / ZERO-WRITE dry re-run against the updated reference data (FNF Levels 2–5 added per the Unblock Implementation Report). **No import; no student/enrollment/group write.**
**Basis:** `verification/EDUNOVA_MAS_DRY_RUN_2_REPORT.md` + `verification/EDUNOVA_MAS_DRY_RUN_2_UNBLOCK_IMPLEMENTATION_REPORT.md` + ratified MAS import mapping/governance.

---

## 0. Safety pre/post (reference-data change was applied separately; dry re-run is read-only SELECT)

| Check | Pre (before unblock) | Post (after unblock + recheck) | Delta |
|---|---|---|---|
| students / groups / enrollments | 20 / 7 / 22 | 20 / 7 / 22 | 0 |
| admission_requests / teachers | 1 / 7 | 1 / 7 | 0 |
| assessment_results | 4 | 4 | 0 |
| programs / curricula / subjects | 7 / 8 / 3 | 7 / 8 / 3 | 0 |
| **levels** | 12 | 16 | +4 (FNF L2–L5, authorized) |
| academic_mas_level / book_source_books | 12 / 64 | 12 / 64 | 0 |
| Alembic head | `d4e5f6a7b8c9` | `d4e5f6a7b8c9` | 0 |

Dry re-run wrote **0** rows. The only change vs. the original Dry Run #2 is the authorized FNF Level 2–5 addition (4 reference rows), captured above.

## 1. Per-row re-check table (all 20 rows)

Final legend: **R** READY · **MR** MANUAL_REVIEW · **B** BLOCKED.
Identity: **EX** EXACT · **PO** POSSIBLE (same name, conflicting DOB) · **NM** NO_MATCH.

| MAS ID | Student (Latin) | Program | Curric | Level tok | Lvl rec? | Subject | Hist Group | Segment | Gov Yr | Identity (existing) | Arabic | Final |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| MAS-001 | Abderrahman TANI | Family and Friends | FNF | Level 3 | YES | EN | En-FF-A | absent | absent | PO (EN22-01) | NULL | **MR** |
| MAS-002 | Rihab BILAL | Beehive | BH | Level 2 | YES | EN | En-BH-B | absent | absent | PO (EN22-02) | NULL | **MR** |
| MAS-003 | Oumaima SEHNIE | Family and Friends | FNF | Level 2 | YES | EN | En-FF-A | absent | absent | PO (EN22-03) | NULL | **MR** |
| MAS-004 | Assinet ZOKHMI | Les Loustics | DEFAULT | Level 1 | YES | FR | Fr-LS-A | absent | absent | NM | NULL | **MR** |
| MAS-005 | Wissal LOUANAS | Edito | DEFAULT | A2 | YES | FR | Fr-ED-C | absent | absent | PO (EN22-04) | NULL | **MR** |
| MAS-006 | Nihal HADRI | Family and Friends | FNF | Level 3 | YES | EN | En-FF-A | absent | absent | PO (EN22-05) | NULL | **MR** |
| MAS-007 | Kaouther OMRANE | Beehive | BH | Level 2 | YES | EN | En-BH-B | absent | absent | PO (EN22-06) | NULL | **MR** |
| MAS-008 | Anfal DAHMANI | Les Loustics | DEFAULT | Level 1 | YES | FR | Fr-LS-A | absent | absent | PO (EN22-07) | NULL | **MR** |
| MAS-009 | Assil ZERARGUI | Family and Friends | FNF | Level 4 | YES | EN | En-FF-B | absent | absent | PO (EN22-08) | NULL | **MR** |
| MAS-010 | Wissal BOUAICHAOUI | Beehive | BH | Level 3 | YES | EN | En-BH-B | absent | absent | PO (EN22-09) | NULL | **MR** |
| MAS-011 | Aicha BOUGUEFA | Imagine | DEFAULT | Level 1 | YES | FR | Fr-IM-A | absent | absent | NM | NULL | **MR** |
| MAS-012 | Douaa KARMOUS | Family and Friends | FNF | Level 4 | YES | EN | En-FF-B | absent | absent | PO (EN22-10) | NULL | **MR** |
| MAS-013 | Seif Islam ZEBICH | Edito | DEFAULT | B1 | YES | FR | Fr-ED-C | absent | absent | PO (EN22-11) | NULL | **MR** |
| MAS-014 | Meriem GUELATTI | Beehive | BH | Level 4 | YES | EN | En-BH-B | absent | absent | PO (EN22-12) | NULL | **MR** |
| MAS-015 | Hiba Allah MEDJAOURI | Edito | DEFAULT | B2 | YES | FR | Fr-ED-C | absent | absent | PO (EN22-13) | NULL | **MR** |
| MAS-016 | Douaa ABODA | Les Loustics | DEFAULT | Level 2 | YES | FR | Fr-LS-A | absent | absent | PO (EN22-14) | NULL | **MR** |
| MAS-017 | Yasser BENSALEM | Family and Friends | FNF | Level 5 | YES | EN | En-FF-B | absent | absent | NM | NULL | **MR** |
| MAS-018 | Sara MEKKI | Beehive | BH | Level 2 | YES | EN | En-BH-A | absent | absent | NM | NULL | **MR** |
| MAS-019 | Amine GUERFI | Edito | DEFAULT | A1 | YES | FR | Fr-ED-A | absent | absent | NM | NULL | **MR** |
| MAS-020 | Fatima BELKADI | Family and Friends | FNF | Level 3 | YES | EN | En-FF-A | absent | absent | NM | NULL | **MR** |

**All 20 rows now have their required Level record present** (FNF L2–L5 added). The academic-structure blocker is resolved.

## 2. Identity matching (tenant-scoped)

- **EXACT (name + DOB): 0**
- **POSSIBLE (same name, conflicting DOB): 14** — MAS-001, 002, 003, 005, 006, 007, 008, 009, 010, 012, 013, 014, 015, 016.
- **NO_MATCH: 6** — MAS-004, 011, 017, 018, 019, 020 (new-student candidates, identity-wise).
- **AMBIGUOUS: 0**.

No student was created; no merge performed.

### 2a. Collision table (Blocker 2) — 14 POSSIBLE matches

| Source ID | Source First | Source Last | Source DOB | Existing ID | Existing DOB | Other identifiers | Decision | Reason |
|---|---|---|---|---|---|---|---|---|
| MAS-001 | Abderrahman | TANI | 2013-04-12 | EN22-01 | 2017-07-05 | Parent/Guardian fields exist in both; not used as merge key | MANUAL_REVIEW | Same name, DOB conflicts; no authoritative discriminator |
| MAS-002 | Rihab | BILAL | 2012-07-22 | EN22-02 | 2017-06-28 | same | MANUAL_REVIEW | Same name, DOB conflicts; no authoritative discriminator |
| MAS-003 | Oumaima | SEHNIE | 2014-01-05 | EN22-03 | 2017-05-27 | same | MANUAL_REVIEW | Same name, DOB conflicts; no authoritative discriminator |
| MAS-005 | Wissal | LOUANAS | 2011-11-30 | EN22-04 | 2017-01-30 | same | MANUAL_REVIEW | Same name, DOB conflicts; no authoritative discriminator |
| MAS-006 | Nihal | HADRI | 2013-08-14 | EN22-05 | 2018-12-09 | same | MANUAL_REVIEW | Same name, DOB conflicts; no authoritative discriminator |
| MAS-007 | Kaouther | OMRANE | 2012-05-20 | EN22-06 | 2017-06-05 | same | MANUAL_REVIEW | Same name, DOB conflicts; no authoritative discriminator |
| MAS-008 | Anfal | DAHMANI | 2016-02-09 | EN22-07 | 2017-04-08 | same | MANUAL_REVIEW | Same name, DOB conflicts; no authoritative discriminator |
| MAS-009 | Assil | ZERARGUI | 2013-09-27 | EN22-08 | 2017-03-03 | same | MANUAL_REVIEW | Same name, DOB conflicts; no authoritative discriminator |
| MAS-010 | Wissal | BOUAICHAOUI | 2012-06-03 | EN22-09 | 2017-08-05 | same | MANUAL_REVIEW | Same name, DOB conflicts; no authoritative discriminator |
| MAS-012 | Douaa | KARMOUS | 2013-04-08 | EN22-10 | 2017-10-12 | same | MANUAL_REVIEW | Same name, DOB conflicts; no authoritative discriminator |
| MAS-013 | Seif Islam | ZEBICH | 2012-10-22 | EN22-11 | 2016-06-21 | same | MANUAL_REVIEW | Same name, DOB conflicts; no authoritative discriminator |
| MAS-014 | Meriem | GUELATTI | 2011-07-11 | EN22-12 | 2015-11-11 | same | MANUAL_REVIEW | Same name, DOB conflicts; no authoritative discriminator |
| MAS-015 | Hiba Allah | MEDJAOURI | 2010-03-25 | EN22-13 | 2016-09-30 | same | MANUAL_REVIEW | Same name, DOB conflicts; no authoritative discriminator |
| MAS-016 | Douaa | ABODA | 2014-08-07 | EN22-14 | 2016-04-27 | same | MANUAL_REVIEW | Same name, DOB conflicts; no authoritative discriminator |

Decision rule applied: never merge on name alone; never overwrite existing DOB/identity; with no authoritative discriminator beyond the conflicting DOB, all 14 remain MANUAL_REVIEW. The 6 NO_MATCH rows are new-student candidates but, like all rows, still require Segment + Government Year.

## 3. Arabic identity audit

0 / 20 source Arabic names (workbook has none) → all candidates **NULL**; never translated/transliterated. Existing students' Arabic columns untouched (NULL).

## 4. Government School Year audit

0 / 20 present. Kept **UNKNOWN / MANUAL_REVIEW**; never inferred from MAS Level/age/book/program/curriculum/group/segment. Separate from MAS Level.

## 5. MAS Level mapping

All source tokens now map to an existing `levels` record:
- FNF L1 (pre-existing) + **L2/L3/L4/L5 (added)** → FNF curriculum.
- Beehive L2/L3/L4 → BH. Les Loustics L1/L2 → DEFAULT. Edito A1/A2/B1/B2 → DEFAULT. Imagine L1 → DEFAULT.
- CEFR tokens preserved verbatim; no CEFR↔numeric equivalence invented.

**Academic-structure validation now PASSES for all 20 rows.** The prior 7 BLOCKED (FNF) rows are unblocked.

## 6. Program / Curriculum / Subject / Level validation

- Programs: all 5 source programs present. Curricula: FNF(BLOCKED→now REUSE), BH, DEFAULT ×3 — all present. Subjects: `Eng`(EN), `01`(FR) present. Levels: all required present (incl. new FNF L2–L5). ✅

## 7. Segment / Group

Historical groups preserved exactly. Segment absent for all 20 → MANUAL_REVIEW (Group-owned; never inferred). No Group modified.

## 8. Enrollment simulation (read-only)

Path Student → Subject → Program → Curriculum → MAS Level → Group → Enrollment simulated:
- Subject/Program/Curriculum/Level resolution: **passes for all 20** (FNF L2–L5 now exist).
- Group (historical): passes for all 20.
- Segment presence: **fails for all 20** (absent) → enrollment construction held.
- Identity/duplicate: 14 POSSIBLE → human decision; no merge.
- Tenant consistency: all in `a3ac8595-…`; no write.

## 9. Classification

| Class | Count | Rows |
|---|---|---|
| READY | 0 | — |
| NEW_STUDENT (final) | 0 | — (4 identity-new rows still need Segment/Gov Year) |
| MANUAL_REVIEW | 20 | **all** (MAS-001…MAS-020) |
| BLOCKED | 0 | — (academic structure complete) |
| REJECTED | 0 | — |

Why no READY: every row lacks an authoritative Segment and Government Year, and 14 have an ambiguous (POSSIBLE) identity. Per the act's gates, none may be READY.

Why no BLOCKED: the only structural blocker (missing FNF Levels) is resolved; remaining gaps are decisions (Segment/Government Year/identity), not blockers.

## 10. FINAL DECISION

**NOT_READY_FOR_ACTUAL_IMPORT**

The dry run passed its structural gate (0 BLOCKED, all Level records present) but the import gates are **not** passed: all 20 rows still require (a) an authoritative Segment, (b) a Government School Year decision, and (c) resolution of 14 identity collisions. A separate **GO — EXECUTE — MAS ACTUAL IMPORT** authorization is required before any student is written.

---

## FINAL STATUS

```
MAS DRY RUN #2 (RE-CHECK):  COMPLETE
MODE:                        READ-ONLY / ZERO-WRITE
FNF LEVELS:                 IMPLEMENTED (L1 preserved, L2–L5 added exactly once)
FNF LEVEL 1:                UNCHANGED
FNF LEVELS 2–5:             EXACTLY ONCE
IDENTITY COLLISIONS:        RESOLVED → MANUAL_REVIEW (14 POSSIBLE; 0 auto-merged)
GOVERNMENT YEAR:            NEVER INFERRED (UNKNOWN / MANUAL_REVIEW)
SEGMENT:                    NEVER INFERRED (MANUAL_REVIEW)
ARABIC NAMES:               NEVER INFERRED (NULL)
DRY RUN:                    COMPLETE
READY:                     0
NEW_STUDENT:                0
MANUAL_REVIEW:             20
BLOCKED:                   0
DATABASE STUDENT WRITES:   0
ENROLLMENT WRITES:         0
GROUP WRITES:              0
ACTUAL MAS IMPORT:         NOT EXECUTED
FINAL DECISION:            NOT_READY_FOR_ACTUAL_IMPORT
STAGED:                    NONE
COMMIT:                    NONE
STOP
```

**Git:** branch `feat/frontend-ux-01` · HEAD `b506d9d0ab37460da4a2221a9a9ec3d4d6631019` · staged NONE · commit NONE. Deliverables created: `verification/EDUNOVA_MAS_DRY_RUN_2_UNBLOCK_IMPLEMENTATION_REPORT.md` and `verification/EDUNOVA_MAS_DRY_RUN_2_RECHECK_REPORT.md`. Only `backend/scripts/seed_mas_academic_reference.py` was changed (FNF Levels 2–5), via the existing idempotent DDD seed; no other file was modified, no migration created, no student/enrollment/group written.
