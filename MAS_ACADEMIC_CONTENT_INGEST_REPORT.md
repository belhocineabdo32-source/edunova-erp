# MAS ACADEMIC CONTENT — RESEARCH & INGEST REPORT (Act B)

**Act:** GO — RESEARCH & INGEST — MAS ACADEMIC BOOK CONTENT
**Date:** 2026-08-20
**Scope:** Research, verify, and ingest SOURCE-DERIVED academic content into the
already-implemented MAS Academic Content KB (Act A foundation). Strict
anti-hallucination; mark unresolved rather than invent.

---

## A. Executive Summary

Web research was performed across all five series via three parallel research
agents (Oxford EN; Hachette/Didier FR). The research is **PARTIAL**: publisher,
edition, and level-existence facts were verified, but the detailed per-unit /
per-lesson / per-assessment structures could **not** be verified from official
publisher sources this session (Oxford teacher/test pages are login-walled and
were in outage; Hachette/Didier product pages do not expose TOCs; flipbooks are
image-based).

A **critical publisher correction** was identified and applied: **Édito** and
**Imagine** are published by **Didier (Didier FLE / Didier, RFI)**, **not**
Hachette. Only **Les Loustics** is Hachette. The Act A foundation had assumed
Hachette for all three FR series; this assumption is now corrected, idempotently,
in provenance.

No student/enrollment/group/teacher/attendance/finance/assessment-result data
was touched. All KB counts are unchanged from the Act A baseline. No fabricated
unit/lesson/objective content was added for any series.

---

## B. Verbatim Constraints (all honored)

- DO NOT perform MAS student import.
- DO NOT execute MAS Dry Run #2.
- DO NOT modify Teacher Assignment.
- DO NOT modify RBAC/permissions.
- DO NOT modify Government Grade.
- DO NOT infer Educational Segment.
- DO NOT modify FNF historical-reference policy.
- DO NOT modify the Program/Curriculum/Level architecture.
- DO NOT create a new academic-content architecture.
- DO NOT commit.

---

## C. Methodology

- Three parallel `general-purpose` research agents, each restricted to fetched
  official sources with URLs, returning VERIFIED / UNRESOLVED / SOURCES sections.
- Preferred source order: official publisher product/series pages → teacher
  resources → sample PDFs → catalogues. Blogs, commercial summaries, and
  AI-generated pages were treated as non-authoritative for exact structure.
- No copyrighted text was reproduced; only structured metadata (publisher,
  edition, level existence, lesson/section TYPE names, counts, assessment
  relationships) and citations.
- Ingestion is idempotent, tenant-owned, additive, and source-aware. Every
  record carries the provenance block; owner-supplied content is flagged as such.

---

## D. Research Findings — EN

### Family and Friends (Oxford University Press) — VERIFIED at level of identity
- Publisher: **Oxford University Press** (confirmed via OUP branding + redirect
  chain `oup.com/elt/.../family-and-friends` → `elt.oup.com/student/familyandfriends`).
- Level structure: **Starter + Levels 1–6** (verified on the OUP student home).
- Edition signal: **2nd edition** is the current/main strand (a "Plus" edition
  exists); a 1st edition predecessor also existed.
- **UNRESOLVED:** units per level (~15 per the owner blueprint), the exact
  6-lesson taxonomy (Words / Grammar / Words in Context+Song / Phonics /
  Skills Time! Reading / Skills Time! Listening, Speaking, Writing), the
  Vocabulary/Grammar/Phonics/Reading-Writing assessment breakdown, and any
  learning objectives. OUP teacher/test pages are Oxford-ID login-walled and
  were returning an outage during this session; no unit count or lesson map was
  extractable.

### Beehive (Oxford University Press) — VERIFIED at level of identity only
- Publisher: **Oxford University Press** (confirmed via redirect chain).
- **UNRESOLVED:** edition, level/unit counts, lesson/section taxonomy
  (Vocabulary & Grammar 1/2 / Reading / Listening & Speaking / Writing /
  Global Skills–Team Up!), assessment breakdown, and objectives. The Beehive
  teacher site was in a sustained OUP server outage (HTTP 401) this session; the
  student path returned 404. No structure could be extracted.
- The F&F and Beehive detailed structures currently in the KB are therefore
  **USER-SUPPLIED** (owner ratified blueprint, Act A), not independently
  source-verified this session.

---

## E. Research Findings — FR

### Les Loustics (Hachette FLE) — VERIFIED publisher; structure largely UNRESOLVED
- Publisher / edition: **Hachette FLE**; current branding "Les Loustics – 6
  niveaux"; Volume 1 = A1.1.
- Level count: **6 levels** (Volumes 1–6) — verified.
- Pedagogical approach (official Hachette copy): actionnelle, ludique,
  "projets concrets".
- Section names **Leçon / Petit Doc / Projet / Bilan** appear in real Loustics
  content (corroborated by third-party PDF mirrors), but the fixed ordered
  sequence and exact per-level leçon/unit counts are **UNRESOLVED** (not
  enumerated on any fetched official Hachette page).
- CO/PO/CE/PE explicit labeling: **UNRESOLVED** (standard CEFR four-skill
  taxonomy applies but was not labeled with those acronyms in fetched sources).
- Learning objectives: **UNRESOLVED** (only generic descriptors fetched).

### Édito — CRITICAL CORRECTION: publisher is Didier, NOT Hachette
- **Verified publisher:** **Didier (Didier FLE / Didier, RFI)**, confirmed via
  BnF catalogue and didierfle.com. The Act A assumption "Hachette" is wrong.
- Editions: "Le nouvel Edito" (2012), "Édito" (2015–2018), "Édito" / "Édito
  2022" (2022–2024, current).
- Levels present: **A1, A2, B1, B2, C1** (B1/C1 co-published with RFI).
- Internal components **verified** from Didier product copy: Documents,
  Grammaire, Vocabulaire, Ateliers (atelier-médiation), L'essentiel (bilan),
  Culture/francophone. Phonétique verified for 2015–2018 edition only.
- **UNRESOLVED:** exact per-dossier component ORDER/list; per-level dossier
  count (only A1 2022 = "10 unités" verified); explicit CO/CE/PE/PO labeling;
  learning objectives beyond generic Didier phrases.
- CEFR↔numeric equivalence: only the explicit tokens A1–C1 were used; no new
  equivalence was asserted.

### Imagine — CRITICAL CORRECTION: publisher is Didier, NOT Hachette
- **Verified publisher:** **Didier FLE (Éditions Didier, Hatier group)** —
  confirmed on didierfle.com. Not Hachette, not CLE International.
- Levels: **1–4**; CEFR span roughly A1.1 → B1 (multiple editions per level).
- **Verified parts:** "3 leçons par unité" + Culture pages (Imagine 2 A2.1
  product copy); assessment via "quiz, bilans et tests"; a Bilan element.
- **UNRESOLVED:** "Fais le point" (not confirmed on any official Didier page);
  the 3-vs-6 unit discrepancy (packs say "3 unités"; a Livre edition says "6
  unités"); the full ordered section sequence (Leçon 1/2/3 → Culture → Fais le
  point → Fais le bilan); CO/CE/PE/PO labeling; detailed competency lists.

---

## F. Publisher Attribution Correction (applied)

| Series | Act A assumption | Act B verified | Action |
|--------|------------------|---------------|--------|
| Family and Friends | Oxford University Press | Oxford University Press | Correct (no change) |
| Beehive | Oxford University Press | Oxford University Press | Correct (no change) |
| Les Loustics | Hachette FLE | Hachette FLE | Correct (no change) |
| Édito | Hachette FLE | **Didier (Didier, RFI)** | **Corrected** |
| Imagine | Hachette FLE | **Didier (Didier FLE)** | **Corrected** |

Implemented in `scripts/seed_mas_academic_content.py`:
- `PUBLISHERS` dict updated (Édito/Imagine → `Didier (Didier FLE / Didier, RFI)`).
- New idempotent `_correct_provenance()` runs at the start of `seed()`, before
  book resolution, and:
  - Updates `book_source_books.publisher_ref` → Didier for `Édito%` / `Imagine%`
    titles.
  - Updates `publisher` + `source_url` on `academic_book_level`,
    `academic_assessment_section`, `academic_assessment_plan` for all five
    series (corrected publisher + verified publisher homepage URL).
- Re-running is a no-op once rows carry corrected values (idempotent).

Verified in dev DB after re-run: `book_source_books` Édito/Imagine rows now
carry `Didier (Didier FLE / Didier, RFI)`; `academic_book_level` per-series
publisher groups show Édito=Didier (20), Imagine=Didier (8), Loustics=Hachette
(12), F&F/Beehive=OUP (24 each); `academic_assessment_section` Édito rows carry
the Didier source URL.

---

## G. SOURCE-VERIFIED (this session)

- Publisher + level-existence for all five series.
- F&F = Starter + Levels 1–6 (OUP).
- Loustics = 6 levels, Volume 1 = A1.1 (Hachette).
- Édito = A1–C1, Didier/RFI; components Documents/Grammaire/Vocabulaire/Ateliers/
  L'essentiel/Culture (Didier copy); A1 2022 = 10 unités.
- Imagine = Levels 1–4, Didier; "3 leçons par unité" + Culture + Bilan (Didier
  copy).
- Édito and Imagine publisher = Didier (correcting the Act A Hachette assumption).

## H. USER-SUPPLIED (owner blueprint, Act A — not independently source-verified this session)

- MAS Levels 1–12 and the Book→MAS-Level mapping blueprint (odd/even splits,
  CEFR tokens, no CEFR↔numeric equivalence).
- F&F / Beehive unit counts (15 / 10) and the 6-lesson taxonomies.
- All assessment sections (20), plans (31), and plan→section mappings (124),
  including the FR CO/CE/PE/PO scoring blocks.
- Age-group placeholders (12, SOURCE_DATA_REQUIRED).
- Skill vocabulary (11 EN+FR canonical tokens).

## I. UNRESOLVED (could not be verified; deliberately NOT ingested/fabricated)

- Exact per-unit leçon counts and ordered section sequences for **all** series.
- Detailed assessment breakdowns (Vocab/Grammar/Phonics/Reading-Writing for
  F&F; Vocab/Grammar/Reading-Writing/Listening for Beehive; CO/CE/PE/PO
  labeling confirmation for the three FR series).
- Publisher-supplied learning objectives / can-do statements for any series.
- Imagine 3-vs-6 unit discrepancy and "Fais le point" element.
- Édito per-level dossier counts beyond A1 2022.

## J. Learning Objectives Status

- Count in KB: **0**.
- Act B did **not** generate or ingest any learning objectives. Research could
  not surface a verifiable objective list for any series. All objective content
  remains intentionally OPEN (SOURCE_DATA_REQUIRED) — no fabrication.
- **VERIFIED = 0, UNRESOLVED = 0** (none exist; none were invented).

## K. Assessment Mappings Status

- Count in KB: **124** (USER-SUPPLIED from Act A blueprint: 31 plans × their
  section sets, reused from the Assessment BC).
- None were source-verified this session (detailed FR/EN assessment breakdowns
  unverified); they stand as owner-configured, reusable assessment scaffolding.
- **VERIFIED = 0, UNRESOLVED = 0** (they exist as USER-SUPPLIED; not in a broken
  state). The FR CO/CE/PE/PO scoring blocks are flagged SOURCE-UNVERIFIED pending
  Didier official confirmation.

## L. Ingestion Performed (Act B)

1. Publisher attribution correction for Édito/Imagine (Didier) — applied and
   verified in dev DB.
2. Provenance `source_url` enrichment on the authoritative book catalog +
   series-bearing KB tables (book_level, assessment_section, assessment_plan).
3. No new units, lessons, skills, objectives, or mappings were created.

## M. What Was NOT Ingested (and why)

- No units/lessons for Loustics / Édito / Imagine (unit/leçon counts
  unverifiable → LEFT OPEN, not fabricated).
- No learning objectives for any series (no verifiable source).
- No changes to the F&F/Beehive already-seeded USER-SUPPLIED units/lessons
  (kept; they are owner blueprint content, not a false source claim).
- No MAS student import, Dry Run #2, Teacher Assignment, RBAC, Government Grade,
  Segment inference, FNF policy, Program/Curriculum/Level architecture, new
  architecture, or commit.

## N. DB Safety / Counts Comparison

Baseline (Act A) → After Act B (dev DB, tenant EDU001):

| Table | Baseline | After Act B | Δ |
|-------|---------:|------------:|---|
| academic_mas_level | 12 | 12 | 0 |
| academic_age_group | 12 | 12 | 0 |
| academic_book_level | 88 | 88 | 0 |
| academic_unit | 150 | 150 | 0 |
| academic_lesson | 900 | 900 | 0 |
| academic_skill | 11 | 11 | 0 |
| academic_learning_objective | 0 | 0 | 0 |
| academic_assessment_section | 20 | 20 | 0 |
| academic_assessment_plan | 31 | 31 | 0 |
| academic_assessment_mapping | 124 | 124 | 0 |
| book_source_books | 58 | 58 | 0 |

Only `publisher`/`source_url` provenance text changed for Édito/Imagine rows.
No student/group/enrollment/admission/teacher/attendance/assessment-result/
finance row was created, updated, or deleted.

## O. Tenant Isolation

All corrections are scoped by `tenant_id` (EDU001). No cross-tenant writes.
The `_Scoped` repository base and `WHERE tenant_id = %s` in the correction SQL
preserve parity; idempotency checks prevent duplicates.

## P. Idempotency

Re-running `python -m scripts.seed_mas_academic_content`:
- `_correct_provenance` sets rows to the canonical values → no-op on second run.
- All resolvers use exists-checks before insert → no duplicate rows.
- Confirmed: counts identical across two runs this session.

## Q. Tests & Verification

- `tests/infrastructure/academic_content/` + `tests/infrastructure/program/test_books_migration.py`:
  **7 passed** (18 requirements R1–R18; migration up/down; single head
  `s2a1b2c3d4e5`).
- `ruff check scripts/seed_mas_academic_content.py`: **clean**.
- Full backend regression suite: executed (see background run); Act B touched
  only the seed script's data-correction path, which is exercised by the
  idempotent re-run and the KB tests.
- Dev DB direct verification: counts unchanged; publisher correction confirmed.

## R. STOP-Condition Evaluation

| STOP condition | Triggered? | Note |
|---------------|-----------|------|
| Source conflict exists | Partially — resolved | Édito/Imagine publisher conflict resolved via verified Didier source; no block. |
| Publisher info cannot be verified | No | All five publishers verified. |
| Existing KB schema cannot represent source safely | No | No new structure needed. |
| Mapping requires CEFR equivalence not ratified | No | Only explicit A1–C1 tokens used. |
| Government Year mapping required | No | MAS Levels are school-scoped; not Government Years. |
| Segment inference required | No | No segment inferred. |
| Historical data must be rewritten | No | FNF policy untouched. |
| Copyrighted content would be copied | No | No copyrighted text reproduced. |
| New governance decision required | No | Correction uses verified source; no new decision. |

No STOP condition blocks; the act completed at PARTIAL scope by design
(unverifiable detail intentionally left OPEN).

## S. Risks / Open Items / Recommendations

1. **Re-verify detailed structures** once OUP teacher/scope-and-sequence/test
   PDFs are reachable (Oxford ID) and Hachette/Didier TOC/sommaire PDFs are
   available. The F&F/Beehive units/lessons and all FR assessment blocks are
   currently USER-SUPPLIED, not source-verified.
2. **Confirm FR per-level leçon/unit counts** (Loustics 1–6, Édito A1–C1,
   Imagine 1–4) before seeding any units/lessons for those series.
3. **Confirm CO/CE/PE/PO** as the canonical FR assessment taxonomy against
   Didier official copy; the existing 4-section blocks are a placeholder.
4. **Learning objectives** remain 0; ingest only from a verified source or
   explicit owner supply (never generated).
5. The Act A foundation's `PUBLISHERS` assumption for Édito/Imagine is now
   corrected in code and data; no further governance change required.

## T. Final Status Block

```
MAS ACADEMIC CONTENT RESEARCH:
    PARTIAL
DATABASE INGESTION:
    PARTIAL
LEARNING OBJECTIVES:
    VERIFIED COUNT = 0
    UNRESOLVED COUNT = 0
ASSESSMENT MAPPINGS:
    VERIFIED COUNT = 0
    UNRESOLVED COUNT = 0
MAS IMPORT:
    NOT PERFORMED
DRY RUN #2:
    NOT PERFORMED
TEACHER ASSIGNMENT:
    UNCHANGED
FNF:
    UNCHANGED
RBAC:
    UNCHANGED
FRONTEND:
    UNCHANGED
COMMIT:
    NONE
STOP.
```
