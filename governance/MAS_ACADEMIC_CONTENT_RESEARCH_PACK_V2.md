# MAS ACADEMIC CONTENT — RESEARCH PACK (V2, INCLUDING GRAMMAR FRIENDS)

**Act:** GO — UPDATE RESEARCH PACK — MAS ACADEMIC CONTENT INCLUDING GRAMMAR FRIENDS
**Date:** 2026-08-20
**Mode:** RESEARCH-ONLY. No database writes, no source-code / migration / seed /
API / frontend / RBAC / Teacher-Assignment / FNF changes, no MAS Import, no
Dry Run #2, no ingestion. Research artifacts only.

> **SAFETY-GATE EXCEPTION (read first):** This RESEARCH PACK act made **zero**
> changes. However, the dev DB, the seed script, and the `app/` source were
> already modified earlier this session by the prior **GO — RESEARCH & INGEST
> (Act B)** act (it applied the Édito/Imagine → Didier publisher correction to
> the seed and wrote it to the dev DB). Consequently, for this act the safety
> assertions `DATABASE: UNCHANGED`, `SEED: UNCHANGED`, and `SOURCE CODE:
> UNCHANGED` **cannot be truthfully claimed** — they reflect the prior Act B
> state. The pack itself contains no new modifications. The owner must decide
> whether to revert Act B before the next GO — EXECUTE — INGESTION act.

---

## 1. Core Principle (architectural)

A MAS Level can have **MULTIPLE** educational book resources. The conceptual
model is:

```
MAS Level
   ├── MAIN_COURSE_BOOK     (e.g. Family and Friends N Class Book)
   ├── WORKBOOK             (e.g. Family and Friends N Workbook)
   ├── GRAMMAR_BOOK         (e.g. Grammar Friends N Student's Book)
   └── SUPPLEMENTARY_BOOK / ASSESSMENT_RESOURCE (other authorized resources)
            │
            ↓ Units → Lessons → Skills → Learning Objectives → Assessments → Results
```

A physical book remains a single physical/source book; it is **not** duplicated
merely because several MAS Levels reuse it (one physical book → many MAS Levels
via the `academic_book_level` mapping, preserving odd/even or CEFR unit ranges).

---

## 2. Status Vocabulary (mandatory, never silently merged)

- **OWNER-SUPPLIED** — supplied by the owner / MAS-specific mapping. Authoritative
  for MAS implementation unless a later explicit governance decision changes it.
  Publisher research MUST NOT replace it.
- **PUBLISHER-VERIFIED** — independently confirmed from an official publisher
  source this session.
- **PARTIALLY-VERIFIED** — some elements confirmed, others not.
- **UNVERIFIED** — not confirmable from available sources; deliberately not invented.
- **CONFLICT** — sources (or owner vs source) disagree; recorded, not silently resolved.
- **SOURCE_UNAVAILABLE** — login-walled / outage / not fetchable this session.

---

## 3. Series Inventory (6)

| # | Series | Publisher (verified) | Resource note |
|---|--------|----------------------|---------------|
| 1 | Family and Friends | Oxford University Press | PUBLISHER-VERIFIED |
| 2 | Grammar Friends | Oxford University Press | PUBLISHER-VERIFIED (this session) |
| 3 | Beehive | Oxford University Press | PUBLISHER-VERIFIED |
| 4 | Les Loustics | Hachette FLE | PUBLISHER-VERIFIED |
| 5 | Édito | Didier FLE / Didier, RFI | PUBLISHER-VERIFIED (corrected from Hachette) |
| 6 | Imagine | Didier FLE / Didier | PUBLISHER-VERIFIED (corrected from Hachette) |

Publisher correction preserved per act instruction: Loustics = Hachette;
Édito = Didier; Imagine = Didier.

---

## 4. Book Inventory Matrix (resource types)

| Series | Book | Resource Type | Publisher | Edition | MAS Levels | Status |
|--------|------|---------------|-----------|---------|------------|--------|
| F&F | F&F Starter Class Book | MAIN_COURSE_BOOK | OUP | 2nd (owner) | (Starter, OPEN) | OWNER_SUPPLIED / PUBLISHER-VERIFIED(pub) |
| F&F | F&F Starter Workbook | WORKBOOK | OUP | 2nd | (Starter, OPEN) | OWNER_SUPPLIED |
| F&F | F&F N Class Book (1–6) | MAIN_COURSE_BOOK | OUP | 2nd | L(2N-1)/L(2N) | OWNER_SUPPLIED / PUBLISHER-VERIFIED(pub) |
| F&F | F&F N Workbook (1–6) | WORKBOOK | OUP | 2nd | L(2N-1)/L(2N) | OWNER_SUPPLIED |
| Grammar Friends | Grammar Friends N Student's Book (1–6) | GRAMMAR_BOOK | OUP | owner/verified | L(2N-1)/L(2N) | OWNER_SUPPLIED / PUBLISHER-VERIFIED(pub+levels) |
| Beehive | Beehive Starter Student Book | MAIN_COURSE_BOOK | OUP | UNVERIFIED | (Starter, OPEN) | OWNER_SUPPLIED |
| Beehive | Beehive N Student Book (1–6) | MAIN_COURSE_BOOK | OUP | UNVERIFIED | L(2N-1)/L(2N) | OWNER_SUPPLIED / PUBLISHER-VERIFIED(pub) |
| Beehive | Beehive N Workbook (1–6) | WORKBOOK | OUP | UNVERIFIED | L(2N-1)/L(2N) | OWNER_SUPPLIED |
| Les Loustics | Les Loustics N Livre de l'élève (1–6) | MAIN_COURSE_BOOK | Hachette FLE | verified (Vol1=A1.1) | L(N) | OWNER_SUPPLIED / PUBLISHER-VERIFIED(pub+levels) |
| Les Loustics | Les Loustics N Cahier d'activités (1–6) | WORKBOOK | Hachette FLE | — | L(N) | OWNER_SUPPLIED |
| Édito | Édito {A1,A2,B1,B2,C1} Livre de l'élève | MAIN_COURSE_BOOK | Didier | 2015–2018 / 2022 | L1–L10 (A1→L1/2 … C1→L9/10) | OWNER_SUPPLIED / PUBLISHER-VERIFIED(pub) |
| Édito | Édito {A1..C1} Cahier d'activités | WORKBOOK | Didier | — | L1–L10 | OWNER_SUPPLIED |
| Imagine | Imagine N Livre de l'élève (1–4) | MAIN_COURSE_BOOK | Didier | A1.1/A1.2/A2.1/A2.2 | L(N) | OWNER_SUPPLIED / PUBLISHER-VERIFIED(pub) |
| Imagine | Imagine N Cahier d'activités (1–4) | WORKBOOK | Didier | — | L(N) | OWNER_SUPPLIED |

Example MAS L1 + Family and Friends resource bundle:
`MAIN_COURSE_BOOK = F&F 1 Class Book`, `WORKBOOK = F&F 1 Workbook`,
`GRAMMAR_BOOK = Grammar Friends 1 Student's Book`. This multi-book bundle is the
required model.

---

## 5. Master Research Matrix (Book → MAS → Unit Range)

Status per row: OWNER_SUPPLIED (mapping) unless noted.

| Series | Book | Resource Type | MAS | Unit Start | Unit End | Half | Source Type | Status |
|--------|------|---------------|-----|-----------|---------|------|-------------|--------|
| F&F | F&F 1 | MAIN_COURSE_BOOK | 1 | 1 | 7 | FIRST_HALF | OWNER_SUPPLIED | OWNER_SUPPLIED |
| F&F | F&F 1 | MAIN_COURSE_BOOK | 2 | 8 | 15 | SECOND_HALF | OWNER_SUPPLIED | OWNER_SUPPLIED |
| F&F | F&F 2 | MAIN_COURSE_BOOK | 3 | 1 | 7 | FIRST_HALF | OWNER_SUPPLIED | OWNER_SUPPLIED |
| F&F | F&F 2 | MAIN_COURSE_BOOK | 4 | 8 | 15 | SECOND_HALF | OWNER_SUPPLIED | OWNER_SUPPLIED |
| … | … (Books 3–6 analogous) | | 5/6 … 11/12 | 1–7 / 8–15 | | | OWNER_SUPPLIED | OWNER_SUPPLIED |
| Grammar Friends | GF 1 | GRAMMAR_BOOK | 1 | 1 | 7 | FIRST_HALF | OWNER_SUPPLIED | OWNER_SUPPLIED |
| Grammar Friends | GF 1 | GRAMMAR_BOOK | 2 | 8 | 15 | SECOND_HALF | OWNER_SUPPLIED | OWNER_SUPPLIED |
| Grammar Friends | GF 2 | GRAMMAR_BOOK | 3 | 1 | 7 | FIRST_HALF | OWNER_SUPPLIED | OWNER_SUPPLIED |
| Grammar Friends | GF 2 | GRAMMAR_BOOK | 4 | 8 | 15 | SECOND_HALF | OWNER_SUPPLIED | OWNER_SUPPLIED |
| … | … (GF 3–6 analogous to L5/6 … L11/12) | | | 1–7 / 8–15 | | | OWNER_SUPPLIED | OWNER_SUPPLIED |
| Beehive | Beehive 1 | MAIN_COURSE_BOOK | 1 | 1 | 5 | FIRST_HALF | OWNER_SUPPLIED | OWNER_SUPPLIED |
| Beehive | Beehive 1 | MAIN_COURSE_BOOK | 2 | 6 | 10 | SECOND_HALF | OWNER_SUPPLIED | OWNER_SUPPLIED |
| … | … (Beehive 2–6; odd 1–5 / even 6–10) | | 3/4 … 11/12 | | | OWNER_SUPPLIED | OWNER_SUPPLIED |
| Les Loustics | LL N | MAIN_COURSE_BOOK | N (1–6) | (OPEN) | (OPEN) | FULL | OWNER_SUPPLIED | OWNER_SUPPLIED |
| Édito | Édito A1 | MAIN_COURSE_BOOK | 1/2 | (OPEN) | (OPEN) | FULL | OWNER_SUPPLIED | OWNER_SUPPLIED |
| Édito | Édito A2 | MAIN_COURSE_BOOK | 3/4 | (OPEN) | (OPEN) | FULL | OWNER_SUPPLIED | OWNER_SUPPLIED |
| Édito | Édito B1 | MAIN_COURSE_BOOK | 5/6 | (OPEN) | (OPEN) | FULL | OWNER_SUPPLIED | OWNER_SUPPLIED |
| Édito | Édito B2 | MAIN_COURSE_BOOK | 7/8 | (OPEN) | (OPEN) | FULL | OWNER_SUPPLIED | OWNER_SUPPLIED |
| Édito | Édito C1 | MAIN_COURSE_BOOK | 9/10 | (OPEN) | (OPEN) | FULL | OWNER_SUPPLIED | OWNER_SUPPLIED |
| Imagine | Imagine N | MAIN_COURSE_BOOK | N (1–4) | (OPEN) | (OPEN) | FULL | OWNę | OWNER_SUPPLIED |

> Detailed per-unit / per-lesson rows (unit titles, lesson types, skills,
> objectives) are **not** live-verified this session. The existing KB (Act A
> seed) holds OWNER-SUPPLIED F&F/Beehive units (150) and lessons (900);
> Loustics/Édito/Imagine have **no** units/lessons (intentionally OPEN). These
> are not re-asserted here as PUBLISHER-VERIFIED.

---

## 6. Grammar Friends Unit / Assessment Blueprint (OWNER-SUPPLIED)

Per the act (preserve exactly; do NOT expand into invented lesson content):

- Each GF book: **15 Units + 5 Reviews**. Reviews after Units 1–3, 4–6, 7–9,
  10–12, 13–15. Each unit ~4 pages (grammar presentation, structured exercises,
  contextual practice).
- **Assessment (OWNER-SUPPLIED, MAS-specific — do not replace with generic OUP):**
  - ODD MAS (L1,3,5,7,9,11): scope Units 1–7; Continuous = Reviews 1&2; 7 Unit
    Tests; 2 Review Tests; 1 Custom Mid-Level Final.
  - EVEN MAS (L2,4,6,8,10,12): scope Units 8–15; Continuous = Reviews 3,4,5; 8
    Unit Tests; 3 Review Tests; 1 Official End-of-Book Exam.
  - Scoring: Unit Test max 15 (Grammar 10 / Vocab-in-Context 3 / Writing Mech 2);
    Review Test max 25 (15/5/5); Final max 50 (30/10/10).
- This GF blueprint is **OWNER-SUPPLIED** (not yet publisher-verified); the
  publisher (OUP) and 6-level existence ARE publisher-verified this session.

---

## 7. Coverage Matrix

| Series | Books Expected | Books Verified | Units Expected | Units Verified | Lessons Verified | Objectives Verified | Assessments Verified |
|--------|---------------:|---------------:|---------------:|---------------:|-----------------:|--------------------:|---------------------:|
| F&F | 14 (Starter+6 ×CB/WB) | pub+levels | 15/book (owner) | 0 live / 150 owner-seeded | 0 live / 900 owner-seeded | 0 | blueprint owner |
| Grammar Friends | 6 (SB) | pub+levels | 15/book (owner) | 0 live | 0 live | 0 | blueprint owner |
| Beehive | 14 | pub+levels | 10/book (owner) | 0 live | 0 live | 0 | blueprint owner |
| Les Loustics | 12 | pub+levels(6) | unknown | 0 | 0 | 0 | CO/CE/PE/PO owner |
| Édito | 10 | pub(5 levels) | A1=10 verified; others unknown | 0 live | 0 live | 0 | CO/CE/PE/PO owner |
| Imagine | 8 | pub(4) | 3-vs-6 conflict | 0 live | 0 live | 0 | CO/CE/PE/PO owner |

"Verified" = independently confirmed from an official source this session.
"owner-seeded" = present in KB from the Act A OWNER-SUPPLIED seed, not
re-verified here. No expected counts were invented where unknown.

---

## 8. Conflicts

### C1 — Publisher attribution (Édito / Imagine)
- **Source A (Act A foundation assumption):** Hachette Français Langue Étrangère.
- **Source B (this research, BnF + didierfle.com):** Didier (Didier FLE / Didier,
  RFI).
- **Difference:** Publisher identity.
- **Confidence:** High (BnF catalogue + official Didier product pages).
- **Resolution:** Didier. Already applied to seed + dev DB in prior Act B;
  **preserved** per this act's instruction. Recorded as PUBLISHER-VERIFIED.

### C2 — Imagine unit count (3 vs 6)
- **Source A (Didier packs):** "3 unités".
- **Source B (Didier Livre edition description):** "6 unités", "3 leçons par
  unité".
- **Difference:** Unit count per level.
- **Confidence:** Low (no reconcilable official TOC).
- **Resolution:** UNRESOLVED — do NOT seed Imagine units/lessons until verified.

### C3 — OUP detailed structure unavailable
- F&F and Beehive detailed unit/lesson/assessment structures could not be fetched
  (Oxford ID login walls; OUP teacher site outage this session).
- **Resolution:** SOURCE_UNAVAILABLE. Existing F&F/Beehive KB content remains
  OWNER-SUPPLIED, not re-asserted as PUBLISHER-VERIFIED.

---

## 9. Provenance Records (per verified claim)

| Claim | source_name | publisher | edition | source_url | retrieved_at | source_type | confidence |
|-------|-------------|-----------|---------|------------|--------------|-------------|------------|
| F&F publisher OUP | OUP ELT | Oxford University Press | 2nd | https://elt.oup.com/student/familyandfriends/ | 2026-08-20 | PUBLISHER | VERIFIED |
| GF publisher OUP + 6 levels | OUP ELT | Oxford University Press | — | https://elt.oup.com/student/grammarfriends/ | 2026-08-20 | PUBLISHER | VERIFIED |
| Beehive publisher OUP | OUP ELT | Oxford University Press | — | https://elt.oup.com/student/beehive | 2026-08-20 | PUBLISHER | VERIFIED |
| Loustics publisher Hachette + 6 levels | Hachette FLE | Hachette FLE | 6 niveaux | https://www.hachettefle.com/livres-collections-les-loustics/ | 2026-08-20 | PUBLISHER | VERIFIED |
| Édito publisher Didier + A1–C1 | Didier FLE / BnF | Didier (Didier, RFI) | 2015–2018 / 2022 | https://didierfle.com/categorie-produit/collections/edito/ | 2026-08-20 | PUBLISHER | VERIFIED |
| Imagine publisher Didier + 1–4 | Didier FLE | Didier FLE | A1.1/A1.2/A2.1/A2.2 | https://didierfle.com/categorie-produit/collections/imagine/ | 2026-08-20 | PUBLISHER | VERIFIED |
| F&F/Beehive/Grammar Friends unit/lesson/assessment detail | — | — | — | — | — | OWNER | OWNER_SUPPLIED (UNVERIFIED from source) |
| Loustics/Édito/Imagine units/lessons/objectives | — | — | — | — | — | — | UNVERIFIED / SOURCE_UNAVAILABLE |

---

## 10. Copyright

No textbook pages, exercises, answer keys, full tests, or copyrighted passages
were reproduced. Only structured metadata (publisher, edition, level existence,
section TYPE names, counts, assessment category labels) and short factual
descriptions were recorded.

---

## 11. Recommendation for Next Ingestion Act

1. Re-verify F&F/Beehive detailed structures once OUP teacher / scope-and-sequence
   / test PDFs are reachable (Oxford ID).
2. Resolve Imagine 3-vs-6 unit conflict via an official Didier sommaire PDF.
3. Confirm FR per-level leçon/unit counts (Loustics 1–6, Édito A1–C1, Imagine
   1–4) before seeding any units/lessons for those series.
4. Confirm CO/CE/PE/PO as the canonical FR assessment taxonomy against Didier
   official copy.
5. Ingest learning objectives ONLY from a verified source or explicit owner
   supply — never generated.
6. Decide whether to keep or revert the Act B publisher-correction writes before
   ingestion (see safety-gate exception at top).
