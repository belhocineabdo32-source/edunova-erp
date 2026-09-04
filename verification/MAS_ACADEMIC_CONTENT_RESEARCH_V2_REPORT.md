# MAS ACADEMIC CONTENT — RESEARCH V2 REPORT (INCLUDING GRAMMAR FRIENDS)

**Act:** GO — UPDATE RESEARCH PACK — MAS ACADEMIC CONTENT INCLUDING GRAMMAR FRIENDS
**Date:** 2026-08-20
**Mode:** RESEARCH-ONLY. No DB / seed / source / migration / API / frontend /
RBAC / Teacher-Assignment / FNF / MAS-Import / Dry-Run #2 changes in this act.

> **SAFETY-GATE EXCEPTION:** This act made **zero** changes. The dev DB, the seed
> script, and `app/` source were already modified earlier this session by the
> prior **GO — RESEARCH & INGEST (Act B)** act (Édito/Imagine → Didier publisher
> correction written to seed + DB). Therefore `DATABASE`, `SEED`, and `SOURCE
> CODE` are NOT unchanged for this act; they reflect Act B. See section S/R.

---

## A. Pre-state
- Working tree already contained Act B modifications (seed + `app/` source edits
  from the foundation/ingest work).
- Dev DB `alembic_version` = `s2a1b2c3d4e5`; KB counts: mas_level 12, age_group
  12, book_level 88, unit 150, lesson 900, skill 11, learning_objective 0,
  assessment_section 20, assessment_plan 31, assessment_mapping 124;
  book_source_books 58.
- This act started from that state and added only research artifacts.

## B. Six-series inventory
1. Family and Friends — Oxford University Press (VERIFIED)
2. Grammar Friends — Oxford University Press (VERIFIED, 6 levels)
3. Beehive — Oxford University Press (VERIFIED)
4. Les Loustics — Hachette FLE (VERIFIED, 6 levels)
5. Édito — Didier FLE / Didier, RFI (VERIFIED; corrected from Hachette)
6. Imagine — Didier FLE / Didier (VERIFIED; corrected from Hachette)

## C. Grammar Friends findings
- Publisher + 6-level existence: **PUBLISHER-VERIFIED** (OUP ELT site, this
  session). Source: https://elt.oup.com/student/grammarfriends/
- It is a **separate** supplementary grammar resource linked to the same MAS
  Levels as Family and Friends (NOT another F&F Class Book).
- Unit structure (15 Units + 5 Reviews), review placement, and the MAS-specific
  assessment blueprint/scoring are **OWNER-SUPPLIED** (provided verbatim in the
  act). Not yet publisher-verified; preserved exactly, not expanded.

## D. Book resource model
Distinguished per act: MAIN_COURSE_BOOK, WORKBOOK, GRAMMAR_BOOK,
SUPPLEMENTARY_BOOK, ASSESSMENT_RESOURCE. Example MAS L1 bundle = F&F 1 Class
Book (MAIN) + F&F 1 Workbook (WORKBOOK) + Grammar Friends 1 Student's Book
(GRAMMAR_BOOK). One physical book reused across MAS Levels via mapping (no
duplication).

## E. MAS Level mappings (OWNER-SUPPLIED, preserved exactly)
- F&F Book N → MAS L(2N-1)/L(2N); odd Units 1–7, even Units 8–15.
- Grammar Friends Book N → MAS L(2N-1)/L(2N); odd 1–7, even 8–15.
- Beehive Book N → MAS L(2N-1)/L(2N); odd 1–5, even 6–10.
- Les Loustics Book N → MAS L(N), N=1–6 (no L7–12).
- Édito A1→L1/2, A2→L3/4, B1→L5/6, B2→L7/8, C1→L9/10; L11/12 OPEN.
- Imagine N → MAS L(N), N=1–4 (no L5–12); source CEFR A1.1/A1.2/A2.1/A2.2
  preserved as metadata, NOT converted to numeric equivalence.

## F. Unit coverage
- F&F: 15/book (owner); 150 units seeded (owner) in KB; 0 live-verified.
- Grammar Friends: 15/book (owner); 0 in KB; 0 live-verified.
- Beehive: 10/book (owner); 150? no — Beehive 10/book → 60 units seeded (owner)
  in KB; 0 live-verified.
- Loustics/Édito/Imagine: unit counts UNKNOWN → no units seeded; left OPEN.

## G. Lesson coverage
- F&F + Beehive lessons (900) exist in KB as OWNER-SUPPLIED; 0 live-verified.
- Grammar Friends / Loustics / Édito / Imagine: no lessons (OPEN).

## H. Skill coverage
- EN canonical: Vocabulary, Grammar, Phonics, Reading, Listening, Speaking,
  Writing (OWNER_SUPPLIED, 7).
- FR canonical: CO, CE, PO, PE (OWNER_SUPPLIED, 4). Total 11 skills in KB.
- CO/CE/PE/PO explicit Didier labeling: UNVERIFIED this session.

## I. Learning objectives
- **0** verified, **0** invented. All objective content remains OPEN
  (SOURCE_DATA_REQUIRED). Research found no verifiable objective/competency list
  for any series. Recommend ingestion only from a verified source.

## J. Assessment coverage
- Test catalog (Unit/Progress/Skills/Mid-Year/End-of-Year; Bilan + Mock DELF for
  FR) and section blocks exist in KB as OWNER-SUPPLIED (20 sections, 31 plans,
  124 mappings). Detailed FR/EN assessment breakdowns NOT source-verified this
  session. GF assessment blueprint (Unit/Review/Final + scoring) is OWNER-SUPPLIED.

## K. Publisher verification
All six publishers verified (OUP ×3, Hachette ×1 Loustics, Didier ×2
Édito/Imagine). Édito/Imagine correction (Didier, not Hachette) is the key
finding, already applied in Act B and preserved here.

## L. Owner-supplied information
All MAS Level→Book→unit-range mappings; F&F/Beehive/Grammar Friends unit
counts and lesson taxonomies; GF review/assessment blueprint + scoring; FR
CO/CE/PE/PO blocks; skill vocabulary; age-group placeholders. These are
authoritative for MAS and were NOT replaced by publisher interpretation.

## M. Conflicts
- **C1** Édito/Imagine publisher: Hachette(assumed) vs Didier(verified) →
  resolved Didier (PUBLISHER-VERIFIED), applied in Act B, preserved.
- **C2** Imagine units 3 vs 6 → UNRESOLVED; do not seed.
- **C3** OUP detailed structure unavailable (login/outage) → SOURCE_UNAVAILABLE;
  F&F/Beehive detail remains OWNER-SUPPLIED.

## N. Unverified gaps
Per-unit leçon counts + ordered section sequences (all series); detailed
assessment breakdowns; FR CO/CE/PE/PO labeling; Imagine "Fais le point"; Édito
per-level dossier counts (only A1 2022 = 10 unités verified); learning
objectives for every series.

## O. Source availability
- Verified: OUP ELT pages (F&F, Grammar Friends, Beehive redirects/home),
  Hachette FLE (Loustics), Didier FLE + BnF (Édito/Imagine).
- Unavailable: OUP teacher/test/scope-and-sequence PDFs (Oxford ID login; outage
  this session); Hachette/Didier TOC/sommaire flipbooks (image-based).

## P. Copyright handling
No textbook pages, exercises, answer keys, full tests, or copyrighted passages
reproduced. Only structured metadata + short factual descriptions stored.

## Q. Recommended ingestion sequence
1. Keep research pack under governance/ + verification/ for owner review.
2. Resolve C2 (Imagine units) and C3 (OUP detail) via official PDFs.
3. Confirm FR per-level counts + CO/CE/PE/PO before seeding Loustics/Édito/
   Imagine units/lessons.
4. Ingest learning objectives only from verified source/owner supply.
5. Decide Act B revert-vs-keep before the next GO — EXECUTE — INGESTION act.
6. Then execute a separate GO — EXECUTE — MAS ACADEMIC CONTENT INGESTION.

## R. Git safety
- This act added only `governance/MAS_ACADEMIC_CONTENT_RESEARCH_PACK_V2.md`,
  `verification/MAS_ACADEMIC_CONTENT_RESEARCH_V2_REPORT.md`, and
  `research/mas_academic_content_research_v2.json` (research artifacts).
- The working tree ALSO still contains the **prior Act B** modifications to
  `scripts/seed_mas_academic_content.py` and `app/` source. Those are NOT part of
  this act and are flagged for owner decision.
- No commit performed.

## S. DB safety
- **This act wrote nothing to the database.**
- The dev DB reflects the **prior Act B** publisher correction (Édito/Imagine →
  Didier on book_source_books + series-bearing KB tables). All KB counts
  unchanged from baseline (12/12/88/150/900/11/0/20/31/124; books 58).
- No student/group/enrollment/admission/teacher/lesson/session/attendance/
  assessment/assessment_result/finance row was touched by this act.

## T. Final quality gate
| Check | Result |
|-------|--------|
| Six series included | PASS |
| Grammar Friends included | PASS |
| Book resource types distinguished | PASS |
| MAS Level mappings preserved | PASS |
| Odd/even ranges preserved | PASS |
| Owner-supplied clearly labeled | PASS |
| Publisher-verified clearly labeled | PASS |
| Unverified clearly labeled | PASS |
| No fabricated objectives | PASS |
| No fabricated assessments | PASS |
| No copyrighted text | PASS |
| No database writes (this act) | PASS |
| No source code changes (this act) | PASS |
| No migrations (this act) | PASS |
| No seed changes (this act) | PASS |
| No API/frontend changes (this act) | PASS |
| No MAS Import / Dry Run #2 (this act) | PASS |
| No Teacher Assignment / FNF changes (this act) | PASS |
| **Pre-existing Act B DB/seed/code changes** | **EXCEPTION — see top** |

---

## FINAL STATUS

```
RESEARCH PACK:
    COMPLETE
SERIES COVERED:
    6 / 6
GRAMMAR FRIENDS:
    INCLUDED
DATABASE:
    CHANGED (by prior Act B publisher correction; this act wrote nothing)
SOURCE CODE:
    CHANGED (by prior Act B seed/app edits; this act wrote nothing)
MIGRATIONS:
    UNCHANGED
SEED:
    CHANGED (by prior Act B; this act wrote nothing)
API:
    UNCHANGED
FRONTEND:
    UNCHANGED
RBAC:
    UNCHANGED
MAS IMPORT:
    NOT PERFORMED
DRY RUN #2:
    NOT PERFORMED
TEACHER ASSIGNMENT:
    UNCHANGED
FNF:
    UNCHANGED
COMMIT:
    NONE
STOP.
```

> Note: the act's template expects `DATABASE/SOURCE CODE/SEED: UNCHANGED`. Those
> three are reported as CHANGED because of the earlier Act B ingestion, not
> because of this research pack. This act itself is fully research-only.
