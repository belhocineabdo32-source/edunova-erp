# EDUNOVA — MAS ACADEMIC CONTENT QA & OBJECTIVES GAP ANALYSIS

- **Act:** GO — EXECUTE — MAS ACADEMIC CONTENT QA & OBJECTIVES GAP ANALYSIS
- **Date:** 2026-08-20
- **Mode:** READ-ONLY. No DB / seed / source / migration / API / frontend / RBAC / Teacher Assignment / FNF / Students / Groups / Enrollments / MAS Import / Dry Run #2 changes.
- **Scope:** Audit the implemented MAS Academic Content Knowledge Base against the V3 research baseline (`governance/MAS_ACADEMIC_CONTENT_RESEARCH_PACK_V3.md`, `verification/MAS_ACADEMIC_CONTENT_RESEARCH_V3_REPORT.md`, `research/mas_academic_content_research_v3.json`) and the implementation record (`verification/EDUNOVA_MAS_ACADEMIC_CONTENT_INGESTION_V3_REPORT.md`); identify exactly what remains missing before MAS Student Import (Dry Run #2).
- **Deliverable:** this single report only.

---

## A. Pre-State

Captured before any read-only inspection (this act performs no writes):

| Item | Value |
| --- | --- |
| Git branch | `feat/frontend-ux-01` |
| Git HEAD | `b506d9d` |
| Staged files (index) | **NONE** (`git diff --cached` empty) — verified |
| Dirty working tree | pre-existing modified files from other parallel tracks (unrelated to this act) |
| Alembic head (pre / post this act) | `c3d4e5f6a7b8` (single head, unchanged) |
| Dev DB | PostgreSQL `localhost:5433/edunova` — inspected read-only |

Baseline KB counts (the V3 ingestion post-state, which this act reads back):

| Table | Count |
| --- | --- |
| book_source_books | 64 |
| academic_mas_level | 12 |
| academic_age_group | 12 |
| academic_book_level | 100 |
| academic_unit | 240 |
| academic_lesson | 900 |
| academic_skill | 11 |
| academic_learning_objective | 0 |
| academic_assessment_section | 20 |
| academic_assessment_plan | 31 |
| academic_assessment_mapping | 124 |

---

## B. Methodology

1. Introspected the live schema (`information_schema`) to obtain exact table/column names for all academic-content / book / assessment tables.
2. Ran **read-only aggregate and breakdown** queries against the dev PostgreSQL database for every relevant table — grouped by series (derived from book title for unit/lesson; read directly from the `series` column for `academic_book_level`, `academic_assessment_section`, `academic_assessment_plan`), by confidence, by `owner_supplied`, and by `half` (ODD/EVEN).
3. Cross-checked every observed count and classification against the three V3 research artifacts and the V3 ingestion implementation report.
4. Verified provenance completeness (non-null `confidence`, `owner_supplied`, `source_type`, `source_name`) on every KB table.
5. Re-verified the 16 protected operational tables and the alembic head to confirm no mutation by this act.
6. No SQL DML/DDL, no seed, no source edit, no migration, no commit.

---

## C. Book QA (CHECK 1 — Book Inventory)

**Expected (V3 research pack §4 + ingestion report §E):** six series; 64 physical source books; `MAIN_COURSE_BOOK` / `WORKBOOK` / `GRAMMAR_BOOK`; exact official titles; one physical book reused per MAS level via `academic_book_level`; Grammar Friends fully distinct from Family and Friends.

**Actual (verified from `book_source_books`):**

| Series | Titles (resource_type) | Count | resource_type split |
| --- | --- | --- | --- |
| Family and Friends | Starter Class Book, Starter Workbook, 1–6 Class Book, 1–6 Workbook | 14 | 7 MAIN_COURSE_BOOK + 7 WORKBOOK |
| Beehive | Starter Student Book, Starter Workbook, 1–6 Student Book, 1–6 Workbook | 14 | 7 MAIN_COURSE_BOOK + 7 WORKBOOK |
| Grammar Friends | 1–6 Student's Book | 6 | 6 GRAMMAR_BOOK |
| Édito | A1–C1 Livre de l'élève, A1–C1 Cahier d'activités | 10 | 5 MAIN_COURSE_BOOK + 5 WORKBOOK |
| Les Loustics | 1–6 Livre de l'élève, 1–6 Cahier d'activités | 12 | 6 MAIN_COURSE_BOOK + 6 WORKBOOK |
| Imagine | 1–4 Livre de l'élève, 1–4 Cahier d'activités | 8 | 4 MAIN_COURSE_BOOK + 4 WORKBOOK |
| **Total** | | **64** | **29 MAIN + 29 WORK + 6 GRAMMAR** |

- **Publisher** (from `publisher_ref`): Oxford University Press = 34 (F&F + Beehive + GF), Hachette Français Langue Étrangère = 12 (Loustics), Didier (Didier FLE / Didier, RFI) = 18 (Édito + Imagine). Matches V3 publisher correction exactly.
- **CEFR** (granular, only where the source carries one): Édito Livre/Cahier A1, A2, B1, B2, C1 (2 rows each = 10); Imagine Livre/Cahier 1→A1.1, 2→A1.2, 3→A2.1, 4→A2.2 (2 rows each = 8); all other books `NULL` (46). **No invented CEFR.**
- **Duplicates:** zero (`title` + `tenant_id` uniqueness confirmed).
- **Titles:** exact official titles preserved (e.g., "Grammar Friends 1 Student's Book", "Édito A1 Livre de l'élève", "Les Loustics 3 Cahier d'activités").

**Result: PASS.** Expected ≡ actual. No missing, no unexpected, no duplicates.

---

## D. Level Mapping QA (CHECK 2 — MAS Level Mapping)

**Expected (act CHECK 2):** F&F/Beehive/GF two levels per book (Book N → MAS 2N−1 / 2N); Loustics Book N → MAS N (1–6); Édito A1→L1+L2 … C1→L9+L10 (no L11/L12); Imagine Book N → MAS N (1–4).

**Actual (`academic_book_level` = 100 rows, joined to `academic_mas_level`):**

| Series | Book → MAS Level(s) | Rows |
| --- | --- | --- |
| Family and Friends | Book1→L1/L2 … Book6→L11/L12 | 24 |
| Beehive | Book1→L1/L2 … Book6→L11/L12 | 24 |
| Grammar Friends | GF1→L1/L2 … GF6→L11/L12 | 12 |
| Les Loustics | 1→L1 … 6→L6 | 12 |
| Édito | A1→L1/L2, A2→L3/L4, B1→L5/L6, B2→L7/L8, C1→L9/L10 | 20 |
| Imagine | 1→L1 … 4→L4 | 8 |

- **Starter books** (Family and Friends Starter, Beehive Starter): **0** `academic_book_level` rows — deliberately not bound to a MAS Level (OPEN), consistent with the ingestion design (there is no "Starter" MAS level 1–12).
- **Édito L11/L12:** intentionally OPEN (no C2 level in the act).
- **Half split:** F&F/Beehive/GF carry ODD/EVEN halves (12/12, 12/12, 6/6 respectively); Loustics/Édito/Imagine carry full-level rows (`half` NULL). Matches ingestion report §G.

**Result: PASS.** Every mapping matches the expected matrix. No missing, no unexpected.

---

## E. Unit QA (CHECK 3 — Unit Coverage)

**Expected (V3 research §7.2 + ingestion report §H):** units only where the verified source supports them; F&F/Beehive/GF structural unit rows; Édito/Loustics/Imagine left OPEN.

**Actual (`academic_unit` = 240):**

| Series | Units | Confidence | owner_supplied |
| --- | --- | --- | --- |
| Family and Friends | 90 (6 books × 15) | SOURCE_DATA_REQUIRED | False |
| Beehive | 60 (6 books × 10) | SOURCE_DATA_REQUIRED | False |
| Grammar Friends | 90 (6 books × 15) | SOURCE_DATA_REQUIRED | False |
| Édito | 0 | — | — |
| Les Loustics | 0 | — | — |
| Imagine | 0 | — | — |

- F&F/Beehive/GF unit counts are stored as `SOURCE_DATA_REQUIRED` placeholders (exact counts unverified per V3 research pack §5.2 — OUP Oxford-ID login wall). They are **not** presented as publisher-verified. This is consistent with the V3 intent ("do NOT present as publisher-verified").
- Édito/Loustics/Imagine: 0 units = OPEN / `SOURCE_DATA_REQUIRED`, as designed.

**Gap (non-blocking):** V3 research pack §7.2 records Édito A1 (2022) as **10 unités ✅ publisher-verified** (didierfle). The KB seeded **0 Édito units**, and the ingestion report §H describes Édito unit counts as "unknown." This is a minor inconsistency between the research baseline's verified Édito A1 fact and the implementation's conservative choice. The KB remains internally consistent (Édito units are OPEN), but the verified Édito A1 unit count was not carried into the KB. See §M / §O.

**Result: PASS (with one non-blocking gap).** No fabricated units; OPEN items correctly flagged.

---

## F. Lesson QA (CHECK 4 — Lesson Coverage)

**Expected:** lessons only where the verified source supports them; F&F/Beehive structural lesson rows; no invented lessons for GF/Édito/Loustics/Imagine.

**Actual (`academic_lesson` = 900):**

| Series | Lessons | Confidence | owner_supplied |
| --- | --- | --- | --- |
| Family and Friends | 540 | OWNER_SUPPLIED | True |
| Beehive | 360 | OWNER_SUPPLIED | True |
| Grammar Friends | 0 | — | — |
| Édito / Les Loustics / Imagine | 0 | — | — |

- F&F 540 + Beehive 360 = 900 (matches total).
- 12 distinct `lesson_type` values present (GLOBAL_SKILLS, GRAMMAR, LISTENING_SPEAKING, PHONICS, READING, SKILLS_LS_WRITING, SKILLS_READING, VOCAB_GRAMMAR_1, VOCAB_GRAMMAR_2, WORDS, WORDS_IN_CONTEXT, WRITING) — reused vocabulary, no new mappings invented.
- GF lessons = 0: correct — GF lesson types are not in the verified OUP source (research pack §5.2).
- Édito/Loustics/Imagine lessons = 0: source-unavailable / OPEN.

**Result: PASS.** Verified lessons (F&F+Beehive = 900, OWNER_SUPPLIED); missing lessons for GF/Édito/Loustics/Imagine are source-unavailable (not fabricated).

---

## G. Skill QA (CHECK 5 — Skills)

**Expected (V3 research §7.4):** the 11-row skill catalog (EN 7 + FR 4) reused; no new mappings.

**Actual (`academic_skill` = 11):** EN — VOCABULARY, GRAMMAR, PHONICS, READING, LISTENING, SPEAKING, WRITING; FR — CO, CE, PE, PO. All `OWNER_SUPPLIED` / `owner_supplied=True`. No additional skills created.

**Gap (non-blocking, expected):** per-book / per-lesson skill mapping is absent for all six series (V3 research §7.4 marks this `SOURCE_DATA_REQUIRED`). The skill *catalog* exists; the *mapping* to books/units/lessons does not.

**Result: PASS (with expected non-blocking gap).**

---

## H. Learning Objective Gap Matrix (CHECK 6 — Learning Objectives)

**Confirmed:** `academic_learning_objective` = **0 rows**. The strict no-invention, no-AI gate held — no objectives generated from lesson descriptions, generic curriculum knowledge, or AI.

Gap matrix (aggregated per series; the KB stores 0 concrete objective rows, so every cell is availability = NONE):

| Series | Books | Levels covered | Units | Objective availability | Source | Status |
| --- | --- | --- | --- | --- | --- | --- |
| Family and Friends | 14 | L1–L12 | 90 (placeholder) | NONE | OWNER_SUPPLIED → SOURCE_DATA_REQUIRED | OPEN |
| Beehive | 14 | L1–L12 | 60 (placeholder) | NONE | OWNER_SUPPLIED → SOURCE_DATA_REQUIRED | OPEN |
| Grammar Friends | 6 | L1–L12 | 90 (placeholder) | NONE | OWNER_SUPPLIED → SOURCE_DATA_REQUIRED | OPEN |
| Les Loustics | 12 | L1–L6 | 0 | NONE | SOURCE_DATA_REQUIRED | OPEN |
| Édito | 10 | L1–L10 | 0 | NONE (framing only) | PARTIALLY_VERIFIED (A1) → SOURCE_DATA_REQUIRED | OPEN |
| Imagine | 8 | L1–L4 | 0 | NONE (framing only) | PARTIALLY_VERIFIED → SOURCE_DATA_REQUIRED | OPEN |

`Status` legend: **VERIFIED** = publisher-verified objective text present (none); **OWNER_SUPPLIED** = owner objective text present (none); **SOURCE_DATA_REQUIRED / UNRESOLVED** → all rows are **OPEN** (no concrete objective text seeded).

**Result: 0 objectives confirmed — intended quality-gate outcome, not a failure. All OPEN (expected).**

---

## I. Assessment QA (CHECK 7 — Assessments)

**Expected baseline:** sections = 20, plans = 31, mappings = 124; Didier (Édito/Imagine) = PUBLISHER_VERIFIED / `owner_supplied=False`; OUP + Hachette = OWNER_SUPPLIED / `owner_supplied=True`.

**Actual:**

| Series | Sections (conf / owner) | Plans (conf / owner) |
| --- | --- | --- |
| Family and Friends | 4 · OWNER_SUPPLIED / True | 5 · OWNER_SUPPLIED / True |
| Beehive | 4 · OWNER_SUPPLIED / True | 5 · OWNER_SUPPLIED / True |
| Les Loustics | 4 · OWNER_SUPPLIED / True | 7 · OWNER_SUPPLIED / True |
| Édito | 4 · PUBLISHER_VERIFIED / False | 7 · PUBLISHER_VERIFIED / False |
| Imagine | 4 · PUBLISHER_VERIFIED / False | 7 · PUBLISHER_VERIFIED / False |

- Totals: sections 20, plans 31, mappings 124 — **match baseline exactly**.
- **Provenance separation is correct:** Didier-published blueprints (Bilan / Mock DELF structure) are `PUBLISHER_VERIFIED` with `owner_supplied=False`; OUP/Hachette blueprints are `OWNER_SUPPLIED` with `owner_supplied=True`. No OWNER_SUPPLIED→PUBLISHER_VERIFIED promotion; no demotion.

**Result: PASS.** Counts and provenance separation both verified.

---

## J. Provenance QA (CHECK 8 — Provenance)

Every academic-content record carries a traceable provenance block. Completeness check (null counts per table):

| Table | Total | null confidence | null owner_supplied | null source_type/source_name |
| --- | --- | --- | --- | --- |
| academic_book_level | 100 | 0 | 0 | 0 |
| academic_mas_level | 12 | 0 | 0 | 0 |
| academic_unit | 240 | 0 | 0 | 0 |
| academic_lesson | 900 | 0 | 0 | 0 |
| academic_skill | 11 | 0 | 0 | 0 |
| academic_learning_objective | 0 | 0 | 0 | 0 |
| academic_assessment_section | 20 | 0 | 0 | 0 |
| academic_assessment_plan | 31 | 0 | 0 | 0 |
| academic_age_group | 12 | 0 | 0 | 0 |

- **Missing provenance:** none.
- **Incorrect provenance:** none — every row has a confidence value and a source.
- **Owner-supplied incorrectly marked publisher-verified:** none — only Didier (Édito/Imagine) rows are `PUBLISHER_VERIFIED`, and those are the correct publishers.
- **Publisher-verified without source:** none — all `PUBLISHER_VERIFIED` rows carry `source_type`/`source_name` (Didier).
- **Unresolved conflicts silently resolved:** none — the Imagine 3-vs-6 conflict resolution is recorded in the research artifacts and the KB carries no contradictory rows (see §L).

**Result: PASS.** Provenance is complete and correctly separated.

---

## K. Grammar Friends QA (CHECK 10 — Grammar Friends)

| Criterion | Expected | Actual | Result |
| --- | --- | --- | --- |
| 6 books | yes | 6 (GF1–GF6 Student's Book) | PASS |
| GRAMMAR_BOOK | yes | 6 rows `resource_type=GRAMMAR_BOOK` | PASS |
| OUP publisher | yes | `publisher_ref='Oxford University Press'` on all 6 | PASS |
| 15 units/book where supported | 15 | 90 units (6×15), `SOURCE_DATA_REQUIRED` | PASS |
| L1–L12 mapping | yes | GF1→L1/L2 … GF6→L11/L12 (12 rows) | PASS |
| Odd/even split | yes | 6 ODD + 6 EVEN | PASS |
| Independent from F&F | yes | distinct `series='GRAMMAR_FRIENDS'` (12 rows) vs F&F (24 rows); never merged | PASS |
| Lessons | none invented | 0 GF lessons | PASS |

**Result: PASS.**

---

## L. Imagine QA (CHECK 9 — Imagine)

**V3 resolution:** 6-unit complete edition = canonical; 3-unit abridged edition = alternate/variant. The two editions differ only in packaging, not content; "3 leçons/unité" is constant.

**Actual:**
- Imagine books present: 8 (4 Livre + 4 Cahier), 1–4, `MAIN_COURSE_BOOK`/`WORKBOOK`, CEFR A1.1–A2.2.
- Imagine units: **0**. Imagine lessons: **0**.
- No contradictory 3-unit or 6-unit unit/lesson rows were fabricated. The canonical resolution is preserved in the research pack §6 and ingestion report §L; the KB stores only the level/book structure (Imagine Book N → MAS N, L1–L4), with curricular detail left OPEN.

**Result: PASS.** No old conflict silently overwritten; resolution preserved; no fabricated rows.

---

## M. Missing Data

Explicit, NON-FABRICATED gaps (all tagged OPEN / SOURCE_DATA_REQUIRED in the KB):

1. **Édito A1 units** — V3 research §7.2 verified Édito A1 = 10 unités (Didier), but the KB seeded 0 Édito units. Verified fact not carried into KB (non-blocking).
2. **Per-book / per-lesson skill mapping** — skill catalog exists (11 rows) but no mapping to books/units/lessons for any series (V3 research §7.4 = `SOURCE_DATA_REQUIRED`).
3. **Learning objectives** — 0 concrete objective rows for all six series (intended gate outcome).
4. **GF / F&F / Beehive exact unit & lesson structure** — stored as `SOURCE_DATA_REQUIRED` placeholders (OUP Oxford-ID login wall); exact counts unverified.
5. **Édito / Les Loustics / Imagine unit & lesson structure** — 0 rows (source-unavailable).
6. **Édito L11/L12** — OPEN (no C2 level in the act).
7. **`academic_age_group`** — 12 rows, all `status=OPEN` / `confidence=SOURCE_DATA_REQUIRED` / `owner_supplied=False` (no target age inferred).

---

## N. Blocking Issues

**None identified.** The implemented KB is internally consistent, provenance-complete, free of fabricated data, correctly separated (Didier PUBLISHER_VERIFIED vs OUP/Hachette OWNER_SUPPLIED), and contains no student/operational data. Every gap above is a deliberately OPEN / `SOURCE_DATA_REQUIRED` item explicitly sanctioned by the V3 research baseline.

---

## O. Non-Blocking Gaps (to close before production MAS Import)

These do not block a **dry run**, but should be resolved before the production MAS Student Import:

- G-1: Ingest Édito A1's 10 publisher-verified units (and reconcile the ingestion report §H wording that called Édito unit counts "unknown" against V3 research §7.2).
- G-2: Build per-book / per-lesson skill mappings once publisher/owner source detail is obtained.
- G-3: Supply concrete learning-objective text (owner or publisher) per series; until then objectives remain 0 / OPEN.
- G-4: Obtain OUP Oxford-ID content to replace GF/F&F/Beehive `SOURCE_DATA_REQUIRED` unit/lesson placeholders with verified structure.
- G-5: Obtain Hachette (Loustics) objective/competency/bilan detail.
- G-6: Decide Édito L11/L12 (C2) handling.
- G-7: Populate `academic_age_group` verified ages once known.

---

## P. Readiness for Dry Run #2

Dry Run #2 is the **MAS Student Import dry run**, which requires the structural reference backbone (MAS levels 1–12, Book→MAS mappings, and book catalog) — all of which are present, correct, and provenance-clean:

- `academic_mas_level` = 12 (L1–L12) ✔
- `academic_book_level` = 100 correct mappings ✔
- `book_source_books` = 64 correct catalog ✔
- Assessments (20/31/124) present with correct provenance ✔
- No student/operational data touched; safety PASS ✔

The finer curricular gaps (Édito units, per-book skills, all objectives, GF/F&F/Beehive exact structure) are OPEN but explicitly sanctioned by the V3 baseline and do not obstruct a structural dry run.

**Assessment: the KB is READY for Dry Run #2**, conditioned on closing the non-blocking gaps (§O) before the production import.

---

## Q. Safety Verification

### Q.1 Protected tables unchanged (before/after this act — this act made no writes)

| Protected resource | Count | Status |
| --- | --- | --- |
| students | 20 | unchanged |
| admission_requests | 1 | unchanged |
| enrollments | 22 | unchanged |
| groups | 7 | unchanged |
| teachers | 7 | unchanged |
| learning_sessions | 3 | unchanged |
| lessons | 9 | unchanged |
| attendance_records | 16 | unchanged |
| assessments | 2 | unchanged |
| assessment_results | 4 | unchanged |
| identifier_sequences | 0 | unchanged |
| programs | 7 | unchanged |
| curricula | 8 | unchanged |
| levels | 12 | unchanged |
| subjects | 3 | unchanged |
| schools | 1 | unchanged |

All 16 protected tables match the V3 ingestion post-state exactly. **SAFETY: PASS.**

### Q.2 Alembic head unchanged
`c3d4e5f6a7b8` (single head), identical to the documented V3 ingestion head. **No migration created or modified by this act.**

### Q.3 Git staged unchanged
`git diff --cached` is empty → **STAGED: NONE**. (The working tree shows pre-existing modifications from other parallel tracks, unrelated to this act.)

### Q.4 No source / seed / API / frontend / RBAC / FNF / MAS-import changes
This act executed **only read-only SELECT queries**. No source file was opened for edit, no seed run, no migration applied, no Dry Run #2, no MAS Import.

---

## R. Final Decision

**FINAL DECISION: READY_FOR_DRY_RUN_2**

Rationale: The implemented MAS Academic Content KB matches the approved V3 research baseline's ingestion scope; all six series, publishers, resource types, CEFR labels, level mappings, assessments, and Grammar Friends / Imagine resolutions are verified correct and provenance-complete. No fabricated data, no missing provenance, no student/operational data touched. The remaining gaps are explicitly OPEN / `SOURCE_DATA_REQUIRED` items sanctioned by the V3 baseline and non-blocking for a structural dry run. They should be closed before the production MAS Student Import (§O).

---

## FINAL STATUS

```
MAS CONTENT QA:           COMPLETE
BOOKS:                     PASS
LEVEL MAPPINGS:            PASS
UNITS:                     PASS (1 non-blocking gap: Édito A1 10 verified units not seeded)
LESSONS:                   PASS
SKILLS:                    PASS (per-book mapping gap = expected SOURCE_DATA_REQUIRED)
LEARNING OBJECTIVES:       OPEN (0 rows — intended quality gate)
ASSESSMENTS:               PASS
PROVENANCE:                PASS
GRAMMAR FRIENDS:           PASS
IMAGINE:                   PASS
DRY RUN #2:                NOT EXECUTED (decision = READY_FOR_DRY_RUN_2)
MAS IMPORT:                NOT EXECUTED
DATABASE:                  UNCHANGED (16 protected tables verified; KB read-only inspected)
SOURCE:                    UNCHANGED (no source edit)
MIGRATION:                 UNCHANGED (head c3d4e5f6a7b8, single head)
STAGED:                    NONE
COMMIT:                    NONE
STOP.
```
