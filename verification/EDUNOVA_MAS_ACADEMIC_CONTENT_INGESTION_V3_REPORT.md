# EDUNOVA — MAS ACADEMIC CONTENT INGESTION V3 — IMPLEMENTATION REPORT

- Date: 2026-08-20
- Act: GO — EXECUTE — MAS ACADEMIC CONTENT INGESTION V3 (REAL IMPLEMENTATION)
- Status: COMPLETE — all acceptance gates verified
- Scope: Academic Content / Books / Assessments reference data ONLY. No student import.

---

## A. Act Identity & Mandate

This act implements the six-series MAS Academic Content Knowledge Base using the
V3 research pack (`governance/MAS_ACADEMIC_CONTENT_RESEARCH_PACK_V3.md`,
`verification/MAS_ACADEMIC_CONTENT_RESEARCH_V3_REPORT.md`,
`research/mas_academic_content_research_v3.json`) as the authoritative baseline.

The act is strictly bounded to Academic Content ingestion. The MAS Student
Import (students, groups, teacher/student assignment, enrollments, Dry Run #2)
is **explicitly out of scope** and was NOT executed.

## B. Pre-State Capture

Captured before any change (workspace is a git repo at `edunova-erp`):

| Item | Value |
| --- | --- |
| Git branch | `feat/frontend-ux-01` |
| Git HEAD | `b506d9d` (feat(frontend): add UX-03 reception workspace) |
| Staged files | NONE (verified `git diff --cached` empty) |
| Dirty (unstaged) files | 196 pre-existing modified files from prior acts (unchanged by this act except the files this act edits) |
| Alembic head (pre) | `s2a1b2c3d4e5` (MAS Academic Content KB foundation) |
| Alembic head (post) | `c3d4e5f6a7b8` (single head) |

Pre-seed database counts (Act B state, post-migration). All ten KB tables and
the book catalog already existed from the foundation + Act B seed:

| Table | Pre-count |
| --- | --- |
| book_source_books | 58 |
| academic_mas_level | 12 |
| academic_age_group | 12 |
| academic_book_level | 88 |
| academic_unit | 150 |
| academic_lesson | 900 |
| academic_skill | 11 |
| academic_learning_objective | 0 |
| academic_assessment_section | 20 |
| academic_assessment_plan | 31 |
| academic_assessment_mapping | 124 |

## C. Schema & Implementation Inspection (Reuse, No Duplicates)

Before creating anything, the following infrastructure was inspected and reused:

- **Books domain**: `book_source_books`, `book_products`, `book_packages`
  (`book_source_books` is the physical-book catalog; products/packages remain
  untouched and unseeded — 0 rows, as before).
- **Program domain**: `Program` / `Curriculum` / `Level` (government/academic
  structure) — NOT used for MAS Levels; `academic_mas_level` is the MAS
  school-specific structure (unchanged behavior).
- **Academic Content KB**: `academic_*` tables plus the Book↔MAS `academic_book_level`
  mapping and the Assessment blueprint tables (`academic_assessment_section`,
  `academic_assessment_plan`, `academic_assessment_mapping`).
- **Assessment BC**: `assessments` / `assessment_results` are reused as-is; no
  second assessment-result table was created.
- **Skills vocabulary**: the 11-row skill catalog (EN 7 + FR 4) is reused.

No duplicate Book or Assessment entities were created in any run.

## D. Series & Publisher Facts

Verified publisher facts (from the V3 research / Act B: Édito & Imagine = Didier,
NOT Hachette; Les Loustics = Hachette; F&F, Beehive, Grammar Friends = OUP) are
preserved exactly:

| Series | Publisher |
| --- | --- |
| Family and Friends | Oxford University Press |
| Beehive | Oxford University Press |
| Grammar Friends | Oxford University Press |
| Édito | Didier (Didier FLE / Didier, RFI) |
| Les Loustics | Hachette Français Langue Étrangère |
| Imagine | Didier (Didier FLE / Didier, RFI) |

`SERIES_GRAMMAR_FRIENDS = "GRAMMAR_FRIENDS"` was added to the series token set
and registered in the seed publishers table.

## E. Physical Source Books & Resource Types

One physical `book_source_books` row per official title, exact titles preserved.
`resource_type` was added as a Book column (values:
`MAIN_COURSE_BOOK` / `WORKBOOK` / `GRAMMAR_BOOK`). **Grammar Friends is a
`GRAMMAR_BOOK` and is kept FULLY DISTINCT from Family and Friends** (never merged).

| Series | Titles (resource type) |
| --- | --- |
| Family and Friends | Starter Class Book, Starter Workbook, 1-6 Class Book (MAIN_COURSE_BOOK), 1-6 Workbook (WORKBOOK) |
| Beehive | Starter Student Book, Starter Workbook, 1-6 Student Book (MAIN_COURSE_BOOK), 1-6 Workbook (WORKBOOK) |
| Grammar Friends | 1-6 Student's Book (GRAMMAR_BOOK) — no companion workbook in the act |
| Édito | A1-C1 Livre de l'élève (MAIN_COURSE_BOOK), A1-C1 Cahier d'activités (WORKBOOK) |
| Les Loustics | 1-6 Livre de l'élève (MAIN_COURSE_BOOK), 1-6 Cahier d'activités (WORKBOOK) |
| Imagine | 1-4 Livre de l'élève (MAIN_COURSE_BOOK), 1-4 Cahier d'activités (WORKBOOK) |

Starter books (book 0) carry no MAS mapping (OPEN) and are classified but not
level-mapped, consistent with the act (`F&F Starter` / `Beehive Starter` are
not bound to a MAS Level).

Post-count: **64** physical books (29 MAIN_COURSE_BOOK, 29 WORKBOOK, 6 GRAMMAR_BOOK).

## F. CEFR Tokens

`cefr` was added as a Book column (granular label only where the source carries
one — never generalized, never inferred):

- Édito Livre/Cahier: A1, A2, B1, B2, C1 (2 rows each).
- Imagine Livre/Cahier: 1→A1.1, 2→A1.2, 3→A2.1, 4→A2.2 (2 rows each).
- All other books: `NULL` (no CEFR equivalence invented).

The `academic_book_level` mapping table is intentionally unchanged — the CEFR
label lives on the physical book, not on the mapping (no CEFR↔numeric
equivalence column; the existing R7 test reasserts this).

## G. MAS Level Mappings

Per-series Book→MAS Level mapping, one physical book reused across MAS Levels
(via `academic_book_level`, odd/even half rows where the act specifies splits):

| Series | Mapping | Unit split (odd/even halves) |
| --- | --- | --- |
| Family and Friends | Book N → MAS (2N−1, 2N) | odd 1-7 / even 8-15 |
| Beehive | Book N → MAS (2N−1, 2N) | odd 1-5 / even 6-10 |
| Grammar Friends | Book N → MAS (2N−1, 2N) | odd 1-7 / even 8-15 |
| Les Loustics | Book N → MAS N (1-6 only) | none (full level) |
| Édito | A1→L1+L2, A2→L3+L4, B1→L5+L6, B2→L7+L8, C1→L9+L10 | none (full levels; L11/L12 OPEN, no C2) |
| Imagine | Book N → MAS N (1-4 only) | none (full level) |

Post-count: **100** book-level mappings (pre 88 → +12 from Grammar Friends).

## H. Units & Lessons Ingestion

Units/lessons are ingested ONLY where the verified source supports them;
anything else stays OPEN (never fabricated).

- Family and Friends: 6 class books × 15 units × 6 lessons = 540 lessons.
- Beehive: 6 student books × 10 units × 6 lessons = 360 lessons.
- Grammar Friends: 6 books × 15 units (structural unit rows only; lesson types
  are NOT in the verified source → **no lessons invented**).
- Édito / Les Loustics / Imagine: unit counts unknown → **no units/lessons**
  (SOURCE_DATA_REQUIRED / OPEN).

Post-counts: `academic_unit` = **240** (pre 150 → +90 from GF), `academic_lesson`
= **900** (unchanged).

## I. Skills Vocabulary

Skills are only the verified / owner-supplied set (reused, no invention):

- EN subject token: VOCABULARY, GRAMMAR, PHONICS, READING, LISTENING, SPEAKING, WRITING (7).
- FR subject token: CO, CE, PE, PO (4).

Post-count: `academic_skill` = **11** (unchanged).

## J. Learning Objectives — Quality Gate

CRITICAL QUALITY GATE respected: **zero objectives seeded**.

The V3 research pack does not contain concrete, verified objective TEXT for the
six series. Per the act, objectives are NOT generated by AI, lesson descriptions
are NOT converted into objectives, and generic curriculum knowledge is NOT used.
The `academic_learning_objective` table remains empty (all openings explicit).

Post-count: `academic_learning_objective` = **0**.

## K. Assessments

Assessment sections / plans / mappings only for the blueprint-carrying series;
no fabricated tests.

- Sections: F&F (V/G/P/RW @5), Beehive (V/G/RW/L @5), Les Loustics (CO/PO/CE/PE @5),
  Édito (CO/CE/PE/PO @10), Imagine (CO/CE/PE/PO @10) → 20 sections.
- Plans: Unit, Progress, Mid-Year, End-of-Year, Skills (5 per series); + Bilan
  and Mock DELF for the French series (Édito 7, Les Loustics 7, Imagine 7) → 31 plans.
- Mappings: full section→plan mapping → 124 mappings.

**Provenance separation (act-critical):** Didier-published Édito/Imagine
assessment blueprints (Bilan / Mock DELF test structure) are stored as
**PUBLISHER_VERIFIED** with `owner_supplied = False`. Owner-supplied blueprints
are stored as **OWNER_SUPPLIED**. An OWNER_SUPPLIED blueprint is never promoted
to PUBLISHER_VERIFIED, and a PUBLISHER_VERIFIED fact is never demoted. Verified
in the DB: Édito & Imagine sections/plans = PUBLISHER_VERIFIED/False; F&F,
Beehive, Les Loustics = OWNER_SUPPLIED/True.

## L. Imagine Conflict Resolution

V3 resolution applied: the **6-unit complete edition is the canonical form**
and the 3-unit abridged edition is treated as a variant. The canonical
4-level / 2-levels-per-unit structure is ingested; the abridged-variant
metadata is preserved in the research artifacts (no DB row fabrication). Edition
and source metadata are recorded in provenance on the authoritative rows.

## M. Age Groups

Age-group placeholders exist per MAS Level (12 rows, `academic_age_group`).
**No target-age was inferred** from MAS Level / Government Year / Program /
CEFR / difficulty — all rows remain `status = OPEN` with
`confidence = SOURCE_DATA_REQUIRED` and `owner_supplied = False`.

Post-count: `academic_age_group` = **12** (unchanged).

## N. Database Design & Migrations

- One additive, reversible migration: `c3d4e5f6a7b8` (down_revision
  `s2a1b2c3d4e5`) adds two nullable columns to `book_source_books`:
  `resource_type` (String 30) and `cefr` (String 10).
- The chain is linear with exactly one head: **`c3d4e5f6a7b8`**. No branch, no
  merge, no duplicate concepts.
- `upgrade → downgrade → re-upgrade` verified on SQLite (migration test) and the
  upgrade was applied to the dev PostgreSQL DB (`alembic upgrade head`), moving
  `s2a1b2c3d4e5 → c3d4e5f6a7b8`.

## O. Provenance / Confidence Vocabulary

Every KB row carries the provenance block (source_type / source_name / publisher
/ edition / reference / url / retrieved_at / confidence / owner_supplied).
Confidence vocabulary used this act as mandated:

- **OWNER_SUPPLIED** — owner-supplied blueprints (F&F / Beehive / Les Loustics assessment plans & sections, book/level structures).
- **PUBLISHER_VERIFIED** — Didier Édito / Imagine assessment blueprint structure (never owner-supplied).
- **SOURCE_DATA_REQUIRED** — unit/lesson/age structures where the verified source is silent.

No invention: no fabricated units, lessons, skills, objectives, scores,
assessments, age ranges, or CEFR mappings.

## P. Idempotency — RUN #1 / RUN #2 / Difference

RUN #1 (initial execution) created the full GF delta. A defect was caught and
fixed during verification: the Book repository's manual `insert().values()` /
`update().values()` / `_row_to_entity` did not yet write/read the two new
columns, so `resource_type`/`cefr` were NULL after the first run. The repository
was corrected (columns added to add/update/read-back) and the seed backfill was
switched from an in-memory `apply_update` to an actual `repo.update` (optimistic
version check). The seed was then re-run (corrected RUN #1) and run again as
RUN #2 to prove idempotency.

| Table | Pre | Post RUN #1 | Post RUN #2 | Difference (RUN1→RUN2) |
| --- | --- | --- | --- | --- |
| book_source_books | 58 | 64 | 64 | 0 |
| academic_mas_level | 12 | 12 | 12 | 0 |
| academic_age_group | 12 | 12 | 12 | 0 |
| academic_book_level | 88 | 100 | 100 | 0 |
| academic_unit | 150 | 240 | 240 | 0 |
| academic_lesson | 900 | 900 | 900 | 0 |
| academic_skill | 11 | 11 | 11 | 0 |
| academic_learning_objective | 0 | 0 | 0 | 0 |
| academic_assessment_section | 20 | 20 | 20 | 0 |
| academic_assessment_plan | 31 | 31 | 31 | 0 |
| academic_assessment_mapping | 124 | 124 | 124 | 0 |

RUN #1 vs RUN #2 are byte-identical in all counts and the classification is
stable on re-run → **idempotency proven**.

## Q. Tests & Quality Gates

| Gate | Result |
| --- | --- |
| Academic Content tests (infrastructure) | 6 passed |
| Books / FNF / admission / subject / teacher-assignment migration + program tests | 64 passed |
| Assessment tests (infrastructure + domain + application) | 75 passed |
| Full backend regression | 3072 passed, 4 skipped, 0 failed |
| ruff (all changed files) | All checks passed |
| mypy (changed app files) | No issues found |
| mypy app/ (CI standard) | 15 pre-existing errors in document_engine files — NOT touched by this act, pre-existing baseline |

The 6 single-head migration assertions were updated to the new head
`c3d4e5f6a7b8` (all previously asserted `s2a1b2c3d4e5`).

## R. Database Safety Check

All act-listed protected tables verified pre/vs-post (unchanged):

| Protected resource | Pre | Post | Status |
| --- | --- | --- | --- |
| students | 20 | 20 | unchanged |
| admission_requests | 1 | 1 | unchanged |
| enrollments | 22 | 22 | unchanged |
| groups | 7 | 7 | unchanged |
| teachers | 7 | 7 | unchanged |
| learning_sessions | 3 | 3 | unchanged |
| lessons | 9 | 9 | unchanged |
| attendance_records | 16 | 16 | unchanged |
| assessments | 2 | 2 | unchanged |
| assessment_results | 4 | 4 | unchanged |
| identifier_sequences | 0 | 0 | unchanged |
| programs | 7 | 7 | unchanged |
| curricula | 8 | 8 | unchanged |
| levels | 12 | 12 | unchanged |
| subjects | 3 | 3 | unchanged |
| schools | 1 | 1 | unchanged |

**SAFETY: PASS.** Only Books / Academic-Content counts changed (expected):
book_source_books 58→64, academic_book_level 88→100, academic_unit 150→240.

## S. Non-Goals & Conformance to DO-NOT-TOUCH

- NO student / group / enrollment import. Dry Run #2 NOT executed.
- NO teacher/student assignment, no attendance, no finance, no government-grade
  or educational-segment changes.
- NO API / frontend / RBAC changes.
- NO FNF re-parenting, no FNF historical-reference policy changes.
- NO existing historical assessment results touched.
- STAGED: NONE. COMMIT: NONE. STOP semantics respected.

## T. Known Failures & Open Items

- `mypy app/` reports 15 pre-existing errors in `app/application/document_engine/`
  files (untouched by this act; unrelated to MAS Academic Content). Noted as
  pre-existing baseline, out of scope.
- The first RUN #1 had the Book-repository column-write defect described in §P;
  it was fixed and re-verified before RUN #2 (no residual defect).
- Learning objectives remain OPEN (0 seeded) pending concrete verified objective
  text — this is the intended quality-gate outcome, not a failure.
- Grammar Friends has no seeded lessons (unit structure only) — lesson types are
  not present in the verified source.
- Édito L11/L12 remain OPEN (no C2 level in the act).
- `academic_age_group` rows stay OPEN (SOURCE_DATA_REQUIRED) for verified ages.

---

## FINAL STATUS

- ACT: GO — EXECUTE — MAS ACADEMIC CONTENT INGESTION V3 — **COMPLETE**
- MIGRATION: `c3d4e5f6a7b8` applied to dev; single alembic head; upgrade/downgrade/re-upgrade verified
- SEED: idempotent — RUN #1 ≡ RUN #2 (all counts identical)
- BOOKS: 64 physical source books; GRAMMAR_BOOK Grammar Friends distinct from Family and Friends; CEFR granular labels on Édito + Imagine only
- MAPPINGS: 100 Book→MAS mappings; F&F/Beehive/GF odd-even splits preserved
- UNITS: 240 (GF +90); LESSONS: 900 (GF none invented); LEARNING OBJECTIVES: 0 (strict no-invention gate)
- ASSESSMENTS: 20 sections / 31 plans / 124 mappings; Didier Édito+Imagine = PUBLISHER_VERIFIED / owner_supplied=False; others OWNER_SUPPLIED
- CONFIDENCE: no OWNER_SUPPLIED→PUBLISHER_VERIFIED promotion; no fabricated data
- TESTS: academic 6 + program/migration 64 + assessment 75 + FULL REGRESSION 3072 passed / 4 skipped / 0 failed; ruff clean; mypy clean on changed app files (15 pre-existing document_engine errors noted, untouched)
- DB SAFETY: PASS — all 16 protected tables unchanged
- NO STUDENT IMPORT: confirmed (students 20, groups 7, enrollments 22, teachers 7 all unchanged)
- STAGED: NONE · COMMIT: NONE · STOP
