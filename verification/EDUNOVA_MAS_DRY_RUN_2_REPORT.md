# EDUNOVA — MAS STUDENT IMPORT DRY RUN #2 REPORT

**Date:** 2026-08-20
**Mode:** READ-ONLY / ZERO-WRITE / NO IMPORT SIMULATION ONLY.
**Governance basis:** `governance/EDUNOVA_MAS_REGISTRATION_IMPORT_MAPPING_RATIFICATION.md` and its verification report; prior ratified decisions (STU/ENR/Group identifiers, Subject tokens EN/FR/AR, Segment K/T/S/GA authoritative on Group, historical group preservation, no CEFR↔numeric equivalence, M→MALE/F→FEMALE, no auto-merge); plus the **ACT 1 GO — EXECUTE — Student Arabic Name Fields** (now implemented: nullable `first_name_ar`/`last_name_ar`, independent of Latin names, never translated/transliterated).
**Source (READ-ONLY):** `C:\Users\abdos\Downloads\MAS_Academie_Pro_v3_4.xlsx` — `👨 Students` sheet, 20 rows (MAS-001…MAS-020). The workbook was **not modified**.

---

## 0. Safety pre/post (read-only; SELECT only)

| Check | Pre | Post | Delta |
|---|---|---|---|
| DB target | dev PostgreSQL `edunova` (`localhost:5433`) | same | — |
| Alembic revision (head) | `d4e5f6a7b8c9` | `d4e5f6a7b8c9` | 0 |
| students | 20 | 20 | 0 |
| groups | 7 | 7 | 0 |
| enrollments | 22 | 22 | 0 |
| admission_requests | 1 | 1 | 0 |
| teachers | 7 | 7 | 0 |
| assessment_results | 4 | 4 | 0 |
| programs | 7 | 7 | 0 |
| curricula | 8 | 8 | 0 |
| levels | 12 | 12 | 0 |
| subjects | 3 | 3 | 0 |
| academic_mas_level | 12 | 12 | 0 |
| book_source_books | 64 | 64 | 0 |

**Database write detected: 0.** No INSERT/UPDATE/DELETE/UPSERT; no migration created; no seed/code/API/frontend modified; no student/group/enrollment created or changed.

---

## 1. Master per-row dry-run table (all 20 rows)

Legend — Final status: **R** READY · **MR** MANUAL_REVIEW · **B** BLOCKED.
Identity: **EX** EXACT · **PO** POSSIBLE (same name, conflicting DOB) · **NM** NO_MATCH · **AM** AMBIGUOUS.

| MAS ID | Student (Latin) | Program | Curric | Level tok | Lvl rec? | Subject | Hist Group | Segment | Gov Yr | Identity (existing) | Arabic | Final |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| MAS-001 | Abderrahman TANI | Family and Friends | FNF | Level 3 | **NO** | EN | En-FF-A | absent | absent | PO (EN22-01, DOB diff) | NULL | **B** |
| MAS-002 | Rihab BILAL | Beehive | BH | Level 2 | YES | EN | En-BH-B | absent | absent | PO (EN22-02, DOB diff) | NULL | **MR** |
| MAS-003 | Oumaima SEHNIE | Family and Friends | FNF | Level 2 | **NO** | EN | En-FF-A | absent | absent | PO (EN22-03, DOB diff) | NULL | **B** |
| MAS-004 | Assinet ZOKHMI | Les Loustics | DEFAULT | Level 1 | YES | FR | Fr-LS-A | absent | absent | NM | NULL | **MR** |
| MAS-005 | Wissal LOUANAS | Edito | DEFAULT | A2 | YES | FR | Fr-ED-C | absent | absent | PO (EN22-04, DOB diff) | NULL | **MR** |
| MAS-006 | Nihal HADRI | Family and Friends | FNF | Level 3 | **NO** | EN | En-FF-A | absent | absent | PO (EN22-05, DOB diff) | NULL | **B** |
| MAS-007 | Kaouther OMRANE | Beehive | BH | Level 2 | YES | EN | En-BH-B | absent | absent | PO (EN22-06, DOB diff) | NULL | **MR** |
| MAS-008 | Anfal DAHMANI | Les Loustics | DEFAULT | Level 1 | YES | FR | Fr-LS-A | absent | absent | PO (EN22-07, DOB diff) | NULL | **MR** |
| MAS-009 | Assil ZERARGUI | Family and Friends | FNF | Level 4 | **NO** | EN | En-FF-B | absent | absent | PO (EN22-08, DOB diff) | NULL | **B** |
| MAS-010 | Wissal BOUAICHAOUI | Beehive | BH | Level 3 | YES | EN | En-BH-B | absent | absent | PO (EN22-09, DOB diff) | NULL | **MR** |
| MAS-011 | Aicha BOUGUEFA | Imagine | DEFAULT | Level 1 | YES | FR | Fr-IM-A | absent | absent | NM | NULL | **MR** |
| MAS-012 | Douaa KARMOUS | Family and Friends | FNF | Level 4 | **NO** | EN | En-FF-B | absent | absent | PO (EN22-10, DOB diff) | NULL | **B** |
| MAS-013 | Seif Islam ZEBICH | Edito | DEFAULT | B1 | YES | FR | Fr-ED-C | absent | absent | PO (EN22-11, DOB diff) | NULL | **MR** |
| MAS-014 | Meriem GUELATTI | Beehive | BH | Level 4 | YES | EN | En-BH-B | absent | absent | PO (EN22-12, DOB diff) | NULL | **MR** |
| MAS-015 | Hiba Allah MEDJAOURI | Edito | DEFAULT | B2 | YES | FR | Fr-ED-C | absent | absent | PO (EN22-13, DOB diff) | NULL | **MR** |
| MAS-016 | Douaa ABODA | Les Loustics | DEFAULT | Level 2 | YES | FR | Fr-LS-A | absent | absent | PO (EN22-14, DOB diff) | NULL | **MR** |
| MAS-017 | Yasser BENSALEM | Family and Friends | FNF | Level 5 | **NO** | EN | En-FF-B | absent | absent | NM | NULL | **B** |
| MAS-018 | Sara MEKKI | Beehive | BH | Level 2 | YES | EN | En-BH-A | absent | absent | NM | NULL | **MR** |
| MAS-019 | Amine GUERFI | Edito | DEFAULT | A1 | YES | FR | Fr-ED-A | absent | absent | NM | NULL | **MR** |
| MAS-020 | Fatima BELKADI | Family and Friends | FNF | Level 3 | **NO** | EN | En-FF-A | absent | absent | NM | NULL | **B** |

---

## A. Pre-state (captured before analysis)

- Git: repository `edunova-erp`, branch **`feat/frontend-ux-01`**, HEAD **`b506d9d0ab37460da4a2221a9a9ec3d4d6631019`**, **staged: NONE**, commit: NONE.
- Alembic head: **`d4e5f6a7b8c9`** (ACT 1 Student Arabic Name migration, applied to dev DB).
- Dev DB tenant of the 20 existing students: `a3ac8595-76f5-4b98-b32a-c3ca0f0d41bc` (all rows tenant-scoped to this tenant).
- Counts as in §0 pre-column.

## B. Input / source inventory

Workbook `👨 Students`, header row 7, data rows 8–27 (MAS-001…MAS-020). Columns present:
Student ID, First Name, Last Name, Gender, Date of Birth, Age, Program, Level, Group, Teacher, Parent Name, Parent Phone, Reg. Date, Payment, Notes.

- **First/Last Name:** Latin only. **No Arabic columns** → 0/20 Arabic present.
- **No Government School Year column** → 0/20 present.
- **No Academic Year column** → 0/20 present.
- **No Book / Textbook column** → 0/20 present.
- The only level signal is the free-text **`Level` token** (e.g., `Level 3`, `A2`, `Level 5`).
- Gender: `M`→MALE, `F`→FEMALE (all rows valid; no silent normalization needed).
- Subject derived from Program prefix: `En*`→English→`Eng`, `Fr*`→French→`01`. All resolve; none require invention.

## C. Identity matching (tenant-scoped, existing 20 students)

Method: tenant-scoped compare of (first_name, last_name) and DOB against the 20 live students.

- **EXACT_MATCH (name + DOB): 0**
- **POSSIBLE_MATCH (same name, conflicting DOB): 14**
  MAS-001, 002, 003, 005, 006, 007, 008, 009, 010, 012, 013, 014, 015, 016 — each shares full name with an existing student but with a **different DOB** (source DOBs 2010–2016 vs existing demo DOBs 2015–2018). No auto-merge on name is performed; each is escalated to MANUAL_REVIEW for a human identity decision (same person with a data-entry DOB discrepancy, vs. a different person who happens to share the name).
- **NO_MATCH: 6** — MAS-004, 011, 017, 018, 019, 020 (no name collision in the live set).
- **AMBIGUOUS (multiple same-name matches): 0** — each colliding name maps to exactly one existing student.
- **No student was created during the dry run.**

Note: the live `students` table already mirrors the MAS source names (a pre-existing demo/seed dataset). Dry Run #1 (2026-08-19) concluded "20 new candidates" using a name+DOB match; this run's stricter name-axis check surfaces **14 POSSIBLE collisions** that must be resolved by a human before any import.

## D. Arabic identity audit (ACT 1 fields)

- Source provides **0 / 20** Arabic names.
- All 20 rows therefore land as **NULL** for `first_name_ar` / `last_name_ar`.
- Per ACT 1 rules, Arabic is NEVER derived by translating/transliterating the Latin name; existing Latin fields are untouched. The new nullable columns were added to the live table via migration `d4e5f6a7b8c9` and remain NULL for all 20 live students — preserved, not rewritten.
- Import contract consequence: preserve Arabic if the source ever carries it; otherwise keep NULL and flag MANUAL_REVIEW where an Arabic name is operationally required. Here Arabic is uniformly absent → NULL, never invented.

## E. Government School Year / Academic Year audit

- Source provides **0 / 20** Government School Year and **0 / 20** Academic Year.
- Government School Year is **kept strictly separate from MAS Level**; no auto-mapping of Government Year → MAS Level is performed.
- ABSENCE of Government School Year is a data-completion gap (contributes to MANUAL_REVIEW), never an inferred value.
- Academic Year (enrollment context) is likewise absent and not invented.

## F. MAS academic Level mapping

Every source level token preserved verbatim; **no CEFR → numeric normalization**.

| Token | Rows | EduNova Level record present? |
|---|---|---|
| Level 1 | MAS-004, 008, 011 | YES (Les Loustics L1 / Imagine L1) |
| Level 2 | MAS-002, 003, 007, 016, 018 | YES for Beehive/Les Loustics; **NO for Family and Friends (MAS-003)** |
| Level 3 | MAS-001, 006, 010, 020 | YES for Beehive; **NO for Family and Friends (MAS-001, 006, 020)** |
| Level 4 | MAS-009, 012, 014 | YES for Beehive; **NO for Family and Friends (MAS-009, 012)** |
| Level 5 | MAS-017 | **NO for Family and Friends (MAS-017)** |
| A1 / A2 / B1 / B2 | MAS-019 / 005 / 013 / 015 | YES (Edito curriculum A1–A2–B1–B2) |

**Gap:** the `Family and Friends` (FNF) curriculum is seeded with **only Level 1**. Source FNF students require Levels 2, 3, 4, 5 — none of which exist as `levels` records. This is the single academic-structure blocker.

## G. Program / Curriculum / Subject / Level validation

- Programs: all 5 source programs exist — `Family and Friends`, `Beehive`, `Edito`, `Imagine`, `Les Loustics` (plus `eng`, `PRG-B1` already present). ✅
- Curricula: each source program maps to a curriculum — FNF (`Family and Friends`), BH (`Beehive`), DEFAULT (`Edito`/`Imagine`/`Les Loustics`). ✅
- Subjects: `En*`→`Eng` (ENGLISH), `Fr*`→`01` (francais). Both exist (`Eng`, `01`, `MATH`). ✅
- Levels: **all present EXCEPT the FNF Levels 2–5** (only FNF L1 seeded). ✅ elsewhere; ❌ for the 7 FNF rows.
- `academic_mas_level` MAS-1…MAS-12 present (12) — available for the ratified Édito CEFR→MAS mapping; not required to resolve here.

## H. Book / Level validation

- The source workbook has **no Book/Textbook column** → Book→MAS Level mapping is **not exercised** by this run.
- The six-series model (Family and Friends, Beehive, Grammar Friends, Les Loustics, Édito, Imagine) and Book→MAS Level mappings (e.g., FNF Book 1→MAS1/2 … Book 6→MAS11/12; Édito A1→MAS1/2 … B2→MAS7/8; **no Édito MAS11/12**) remain the ratified reference and are **not invented or modified** here.
- `book_source_books` count unchanged (64). No Book inference performed.

## I. Group / Segment validation

- Historical groups preserved exactly as found; no rewriting to `SUBJECT-SEGMENT-LEVEL-SEQUENCE` is proposed, and no existing Group is modified.
  `En-FF-A` (001,003,006,020) · `En-BH-B` (002,007,010,014) · `En-FF-B` (009,012,017) · `En-BH-A` (018) · `Fr-ED-C` (005,013,015) · `Fr-LS-A` (004,008,016) · `Fr-ED-A` (019) · `Fr-IM-A` (011).
- **Segment is Group-owned** and **absent from the source for all 20 rows** → cannot be inferred from age/DOB/government year/MAS level/book/program/gender. Per ratified rules, absent Segment → **MANUAL_REVIEW** (operator/Group decision required). No Segment value is computed or written.

## J. Enrollment simulation (read-only, no writes)

For each candidate the path Student → Subject → Program → Curriculum → MAS Level → Group → Enrollment was simulated against the live structure:

- **Subject resolution** (EN/FR): passes for all 20.
- **Program/Curriculum resolution:** passes for all 20.
- **Level resolution:** passes for the 13 non-FNF rows; **fails for the 7 FNF rows** (no Level 2–5 record) → simulation stops; no enrollment can be constructed.
- **Group resolution (historical):** passes for all 20 (groups exist, preserved).
- **Segment presence:** fails for all 20 (absent) → blocks enrollment construction for the 13 non-FNF rows.
- **Identity/duplicate check:** 14 POSSIBLE collisions escalate to human decision; no merge attempted.
- **Tenant consistency:** all live students and all simulated candidates are in the same tenant — consistent.
- **Historical-record constraint:** no live enrollment/student was altered.

No enrollment, group, or student record was created or modified.

## K. READY candidates

**0 rows.** No row is importable today: the 7 FNF rows lack required Level records (no-invention gate), and the 13 non-FNF rows lack an authoritative Segment (and 14 of the 20 rows also need an identity decision). A reliable automated registration is impossible without those decisions.

## L. NEW_STUDENT candidates

- Identity-axis new-student candidates (NO_MATCH): **6** (MAS-004, 011, 017, 018, 019, 020).
- Final new-student classification: **0** — MAS-017/020 are BLOCKED (missing FNF Level records); MAS-004/011/018/019 are MANUAL_REVIEW (Segment absent). None is a clean new import.
- No student was created during the dry run.

## M. MANUAL_REVIEW candidates (13)

MAS-002, 004, 005, 007, 008, 010, 011, 013, 014, 015, 016, 018, 019.

Required human decisions per row:
- **Authoritative Segment** (K/T/S/GA) — absent in source, Group-owned, must be decided (never inferred).
- **Government School Year & Academic Year** — absent; must be supplied/decided.
- For the 9 POSSIBLE-match rows among these (MAS-002, 005, 007, 008, 010, 013, 014, 015, 016): **identity decision** — confirm whether the same-name existing student (with a conflicting DOB) is the same person (update path) or a distinct person (new-student path).
- The 4 Edito CEFR rows (MAS-005 A2, 013 B1, 015 B2, 019 A1) are no longer UNRESOLVED: the ratified Édito CEFR→MAS mapping applies and the CEFR Level records (A1–B2) exist; they remain MANUAL_REVIEW solely on Segment/identity/government-year grounds.

## N. BLOCKED candidates (7)

MAS-001, 003, 006, 009, 012, 017, 020 — **all Family and Friends**, requiring Levels 2, 3, 4, 5.

Reason: the **required `levels` records for FNF Levels 2–5 do not exist** (only FNF Level 1 is seeded). Per the NO-INVENTION gate, missing required reference data cannot be invented during a read-only dry run and is treated as a governance/structure blocker. These rows cannot be safely mapped to an MAS Level until the FNF Level 2–5 records are created under a ratified decision (outside this dry run). Identity (for MAS-001/003/006/009/012, POSSIBLE matches) is a secondary open question but does not change the BLOCKED outcome.

## O. Duplicate / ambiguity analysis

- Exact duplicates within the source: **0**.
- Confident existing matches: **0** (no EXACT name+DOB match).
- POSSIBLE same-name collisions (existing): **14** — all escalated to MANUAL_REVIEW; **no merge** performed on name/Arabic/course/group.
- Ambiguous (multiple existing matches for one source row): **0**.
- No duplicate student or enrollment was created; nothing was overwritten.

## P. Safety verification

- Every pre-state count (§0) equals the post-state count → **0 rows changed** in students/groups/enrollments/admission_requests/teachers/assessment_results/academic-content/books.
- Alembic head unchanged: `d4e5f6a7b8c9` (no migration created).
- The only files touched by tooling: this report. No source file, migration, seed, API, or frontend file was modified. Staged: NONE. Commit: NONE.

## Q. Final decision / recommendation

1. **BLOCKED (7 FNF rows):** create the FNF `levels` records for Levels 2–5 (with their MAS-Level mappings) under a ratified governance decision, then re-run. Do not invent them ad hoc.
2. **MANUAL_REVIEW (13 rows):** obtain an authoritative Segment per Group, supply Government School Year / Academic Year, and resolve the 14 POSSIBLE same-name identity collisions (same person vs. namesake) before any import.
3. **Arabic names:** remain NULL for all 20 (source has none) — never translate/transliterate; preserve if a future source carries them.
4. **Actual MAS import is NOT executed** by this dry run. When authorized, it must be a separate, explicit, write-enabled operation with the above gaps closed.

---

## R. Final status

```
MAS DRY RUN #2:        COMPLETE
MODE:                  READ-ONLY / ZERO-WRITE / NO IMPORT
DATABASE WRITES:       0
STUDENTS:              UNCHANGED (20 → 20)
GROUPS:                UNCHANGED (7 → 7)
ENROLLMENTS:           UNCHANGED (22 → 22)
ALEMBIC HEAD:          UNCHANGED (d4e5f6a7b8c9)
ARABIC NAMES:          SOURCE-PRESERVED / NULL / NEVER TRANSLATED  (0/20 present → NULL)
GOVERNMENT YEAR:       SEPARATE FROM MAS LEVEL (0/20 present; never auto-mapped)
SEGMENT:               NEVER INFERRED (absent for all 20 → MANUAL_REVIEW)
IDENTITY:              14 POSSIBLE (same name, conflicting DOB) → MANUAL_REVIEW; 0 merged
ACTUAL MAS IMPORT:     NOT EXECUTED
STAGED:                NONE
COMMIT:                NONE
STOP
```

**Result tally:** READY 0 · MANUAL_REVIEW 13 · BLOCKED 7 · NEW_STUDENT (final) 0 · REJECTED 0 · TOTAL 20.

**Git:** branch `feat/frontend-ux-01` · HEAD `b506d9d0ab37460da4a2221a9a9ec3d4d6631019` · staged NONE · commit NONE. This dry run created exactly one file (`verification/EDUNOVA_MAS_DRY_RUN_2_REPORT.md`); all queries were read-only (SELECT), and no other file was changed.
