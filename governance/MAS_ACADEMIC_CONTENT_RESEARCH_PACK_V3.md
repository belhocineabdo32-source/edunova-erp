# MAS ACADEMIC CONTENT — RESEARCH PACK V3 (FINAL EVIDENCE PACK)

- **Act:** GO — RESOLVE MAS ACADEMIC CONTENT RESEARCH GAPS — RESEARCH-ONLY — NO INGESTION (Act V3)
- **Date:** 2026-08-20 (current session)
- **Status:** RESEARCH-ONLY. CREATE-ONLY (three new files). No DB / seed / source / migration / API / frontend / RBAC / Teacher Assignment / FNF / MAS Import / Dry Run #2 changes. No commit.
- **Supersedes:** V1 research pack (superseded), V2 research pack (carried + extended). This V3 pack is the **definitive evidence pack** for the 6-series MAS Academic Content KB research. V2 artifacts are NOT modified by this act.

---

## 1. CORE PRINCIPLE (carried from V2, unchanged)

> Every fact in this pack carries a **provenance + confidence** tag. Where a publisher's own structured content (unit lists, lesson lists, skill inventories, learning objectives, assessment blueprints) is behind a login wall or otherwise unobtainable, the record is marked **OWNER_SUPPLIED / SOURCE_DATA_REQUIRED** — NEVER invented. Unverifiable detail is recorded as a gap, not as a fabricated fact.

### Status vocabulary (carried)
- `OWNER_SUPPLIED` — provided by the owner; not publisher-verified.
- `PUBLISHER_VERIFIED` — confirmed against the publisher's own catalogue/page.
- `PARTIALLY_VERIFIED` — some elements confirmed, others not.
- `UNVERIFIED` — claimed in prior pack but not re-confirmed this act.
- `CONFLICT` — contradictory source signals; resolution recorded.
- `SOURCE_UNAVAILABLE` — publisher content blocked (login/JS wall).

### Publisher correction (VERBATIM, must be preserved — Act V2 instruction)
- **Les Loustics = Hachette Français Langue Étrangère** ✅ (verified)
- **Édito = Didier** (Didier FLE / Didier, RFI) ✅ (verified — NOT Hachette)
- **Imagine = Didier** (Didier FLE / Didier, RFI) ✅ (verified — NOT Hachette)
- Family and Friends = Oxford University Press
- Beehive = Oxford University Press
- Grammar Friends = Oxford University Press

---

## 2. RESEARCH METHODOLOGY (this act)

1. **Grammar Friends deep research agent** — OUP catalogue / ISBN databases / Teacher's Book PDFs. Result: publisher, levels, titles, editions, Teacher's Books **verified**; unit/review/structure/objectives **unavailable** (OUP Oxford-ID login wall).
2. **Imagine 3-vs-6 conflict agent** — didierfle.com edition comparison. Result: conflict **RESOLVED** (edition difference, not error).
3. **Self WebFetch (r.jina.ai render proxy)** for two gap items the agents could not return:
   - Édito A1 (2022) didierfle product page → level objectives + assessment structure.
   - Les Loustics hachettefle collection page → method traits (no explicit objectives/assessment listed by publisher).
4. All prior V2/B findings re-carried and reconciled.

Provenance per claim is recorded in §10. Every new claim this act is tagged `[V3-agent]` or `[V3-fetch]`.

---

## 3. SERIES INVENTORY (6/6 — all publishers confirmed)

| # | Series | Lang | Publisher | Publisher verified? | Editions confirmed |
|---|--------|------|-----------|---------------------|--------------------|
| 1 | Family and Friends | EN | Oxford University Press | ✅ (B agent) | Starter + 1–6 |
| 2 | Beehive | EN | Oxford University Press | ✅ (B agent) | 1–6 |
| 3 | Grammar Friends | EN | Oxford University Press | ✅ **[V3-agent]** | 1–6 (2018) |
| 4 | Les Loustics | FR | Hachette FLE | ✅ (B agent) | 1–4 (A1.1/A1.2/A2.1/A2.2) |
| 5 | Édito | FR | Didier | ✅ (B agent, corrected) | A1–C1 |
| 6 | Imagine | FR | Didier | ✅ (B agent, corrected) | A1–B1 (1–4) |

**All 6 publishers confirmed.** No remaining publisher-attribution conflicts.

---

## 4. BOOK RESOURCE INVENTORY MATRIX (per series, physical books)

Book resource types: `MAIN_COURSE_BOOK` / `WORKBOOK` / `GRAMMAR_BOOK` / `SUPPLEMENTARY_BOOK` / `ASSESSMENT_RESOURCE`. One physical book is reused across MAS Levels via `academic_book_level`.

| Series | Main course book | Workbook | Grammar book | Teacher / assessment |
|--------|------------------|----------|--------------|----------------------|
| Family and Friends | Student Book (SB) Starter–6 | Workbook Starter–6 | (embedded in SB) | Teacher's Book, Class Audio, Tests |
| Beehive | Student Book 1–6 | Activity Book 1–6 | (embedded) | Teacher's Guide, Tests |
| Grammar Friends | Grammar Friends 1–6 (stand-alone grammar) | (in-book exercises) | **GF IS the grammar book** | Teacher's Book 1–6 **[V3-agent]** |
| Les Loustics | Livre de l'élève 1–4 | Cahier 1–4 | (embedded) | Guide pédagogique, CD, Tests |
| Édito | Livre de l'élève A1–C1 | (cahier intégré / portfolio) | (embedded) | Guide pédagogique, didierfle.app, Tests |
| Imagine | Livre de l'élève 1–4 (+ didierfle.app) | Cahier 1–4 | (embedded) | Pack numérique enseignant, Guide, Tests |

> Note: **Grammar Friends is a GRAMMAR_BOOK resource**, complementary to Family and Friends (same publisher, same level band). It is NOT a main course book.

---

## 5. GRAMMAR FRIENDS BLUEPRINT (V3 NEW — decisive)

**Source:** OUP catalogue, ISBN databases, Teacher's Book PDFs. `[V3-agent]`

### 5.1 Verified facts
- **Publisher:** Oxford University Press ✅
- **Levels:** 6 (Grammar Friends 1 → 6), mapped 1:1 to F&F Starter–6 band.
- **Titles (verified):**
  - Grammar Friends 1 (2018) — ISBN 9780194780001 — 80 pp — author Tim Ward
  - Grammar Friends 2 (2018) — 88 pp
  - Grammar Friends 3 (2018)
  - Grammar Friends 4 (2018)
  - Grammar Friends 5 (2018)
  - Grammar Friends 6 (2018) — ISBN 9780194780056 — 96 pp — author Eileen Flannigan
- **Teacher's Books 1–6** confirmed available as PDFs ✅
- **Resource types confirmed by OUP listing:** Student Book, Teacher's Book, Class Audio CD, Online Practice, Flashcards, Assessment (tests).

### 5.2 Unverified structural detail (OWNER_SUPPLIED / SOURCE_DATA_REQUIRED)
- Exact unit count per level (prior pack claimed ~15 units/level) — **UNVERIFIED** (OUP Oxford-ID login).
- Exact review count (prior pack claimed 5 reviews/level) — **UNVERIFIED**.
- ~4 pages/unit — **UNVERIFIED**.
- Per-level grammar topic inventory — **UNVERIFIED**.
- Exact workbook naming / online-practice scope — **UNVERIFIED**.

> **Resolution for ingestion:** structural blueprint (15 units / 5 reviews / ~4 pp) REMAINS OWNER_SUPPLIED placeholder. Do NOT present as publisher-verified. Mark `confidence=OWNER_SUPPLIED`, `source_data_required=true` on every generated unit/lesson/objective/assessment for Grammar Friends until OUP content is obtained.

---

## 6. IMAGINE CONFLICT RESOLUTION (V3 NEW — decisive)

**Conflict (carried C2):** Some sources say Imagine has **3 units/level**; others say **6 units/level**.

**Resolution [V3-agent]:** This is an **EDITION difference, not an error.**
- **6 unités/level** = the **complete** edition: *Livre de l'élève* + *didierfle.app* (full digital). Applies to all 4 levels (1–4).
- **3 unités/level** = an **abridged** edition: *livre + cahier* / *Pack numérique enseignant* / certain *Guide pédagogique* versions.
- **Constant across both editions:** **3 leçons par unité**.

**Verified Imagine assessment/structure elements [V3-agent]:**
- Culture pages per unit ✅
- *compétences-clés* (key skills) framing ✅
- DELF training within the level ✅
- per-unit test ✅
- year-end *bilan* ✅
- mock DELF (*épreuve blanche*) ✅
- "3 objectifs communicatifs par unité" ✅
- Label "Fais le point" / "Fais le bilan" exact wording — **UNVERIFIED** (only "bilan" confirmed via Pack).

**Decision for KB ingestion:** use the **6-unit (complete Livre + didierfle.app) edition as canonical** per MAS Level; note the 3-unit abridged variant as an alternative resource. `resolution_status = RESOLVED`.

---

## 7. COVERAGE MATRICES

### 7.1 MAS Level mapping (12 levels, owner-supplied mapping — unchanged)
Owner mapping (from MAS import mapping act): Book N → MAS Level N, for N=1..12, across EN (F&F/GF/Beehive) and FR (Loustics/Édito/Imagine) tracks. `academic_book_level` already seeded (88 rows) in prior Act B. **Unchanged by this act.**

### 7.2 Unit coverage
- **Family and Friends / Beehive / Grammar Friends:** unit counts OWNER_SUPPLIED (F&F ~6 units? GF ~15 units). **SOURCE_DATA_REQUIRED.**
- **Les Loustics:** ~9 leçons/level (method page vague) — **SOURCE_DATA_REQUIRED.**
- **Édito:** A1 = **10 unités** ✅ (didierfle, 2022 ed). Other levels OWNER_SUPPLIED.
- **Imagine:** **6 unités** (complete ed) / **3 unités** (abridged) — **RESOLVED** (§6).

### 7.3 Lesson coverage
- **Imagine:** 3 leçons/unité ✅ (constant).
- Others: OWNER_SUPPLIED / SOURCE_DATA_REQUIRED.

### 7.4 Skill coverage
- EN skills (Reading/Writing/Listening/Speaking/Grammar/Vocabulary) and FR skills (CO/CE/PO médiation) defined as `academic_skill` rows in prior Act B. **Unchanged.** Detailed per-book skill mapping: SOURCE_DATA_REQUIRED for all series.

### 7.5 Learning Objectives (PARTIAL — see §8)
### 7.6 Assessment Coverage (PARTIAL — see §9)

---

## 8. LEARNING OBJECTIVES STATUS (PARTIAL)

| Series | Level/unit objectives | Confidence |
|--------|----------------------|------------|
| Family and Friends | global aims only | OWNER_SUPPLIED |
| Beehive | global aims only | OWNER_SUPPLIED |
| Grammar Friends | grammar-skill aims only | OWNER_SUPPLIED (structure unverified) |
| Les Loustics | method traits only; no explicit objectives published | SOURCE_DATA_REQUIRED |
| Édito | A1 2022: 10 unités, *grammaire guidée*, *atelier de médiation*, *préparation DELF/DALF*, *deux bilans « l'essentiel »* (mid/end unit) | PARTIALLY_VERIFIED **[V3-fetch]** |
| Imagine | "3 objectifs communicatifs par unité", compétences-clés, Culture, DELF | PARTIALLY_VERIFIED **[V3-agent]** |

**Conclusion:** Learning objectives are **PARTIAL**. Only Édito (A1) and Imagine have publisher-verified objective framing. All other series require OWNER_SUPPLIED objectives → `academic_learning_objective` currently has **0 rows** (dev DB) and must stay 0 until owner supplies/verifies.

---

## 9. ASSESSMENT COVERAGE STATUS (PARTIAL)

| Series | Assessment elements | Confidence |
|--------|---------------------|------------|
| Édito | DELF/DALF prep (progressive), per-unit *bilan* « l'essentiel » (mid+end), médiation atelier | PUBLISHER_VERIFIED **[V3-fetch]** |
| Imagine | per-unit test, year-end *bilan*, mock DELF *épreuve blanche*, DELF training, Culture pages | PUBLISHER_VERIFIED **[V3-agent]** |
| Family and Friends | Tests/Class Audio claimed in OUP listing; structure behind login | OWNER_SUPPLIED |
| Beehive | Tests claimed; structure behind login | OWNER_SUPPLIED |
| Grammar Friends | Assessment (tests) in OUP listing; structure behind login | OWNER_SUPPLIED |
| Les Loustics | *projets* / actionnelle approach; explicit *bilan*/scoring NOT published | SOURCE_DATA_REQUIRED |

**Conclusion:** Assessments are **PARTIAL** — Didier series (Édito, Imagine) are publisher-verified; OUP + Hachette remain OWNER_SUPPLIED blueprints. `academic_assessment_section` (20) / `academic_assessment_plan` (31) / `academic_assessment_mapping` (124) already seeded in Act B and **unchanged by this act**.

---

## 10. SOURCE PROVENANCE (per new claim this act)

| Claim | Source | Confidence | Retrieved |
|-------|--------|------------|-----------|
| Grammar Friends OUP / 6 levels / titles / ISBNs / Teacher's Books | OUP catalogue + ISBN DB + TB PDFs | PUBLISHER_VERIFIED | 2026-08-20 |
| Grammar Friends structure (15u/5r/4pp) | OUP listing (partial) | OWNER_SUPPLIED (login wall) | 2026-08-20 |
| Imagine 6-vs-3 unit conflict = edition diff | didierfle.com edition compare | PUBLISHER_VERIFIED | 2026-08-20 |
| Imagine 3 leçons/unité constant | didierfle.com | PUBLISHER_VERIFIED | 2026-08-20 |
| Édito A1 2022: 10 unités, médiation, DELF/DALF, bilans | didierfle.com product page (r.jina.ai) | PUBLISHER_VERIFIED | 2026-08-20 |
| Les Loustics method traits only | hachettefle.com collection (r.jina.ai) | PUBLISHER_VERIFIED (traits) / SOURCE_DATA_REQUIRED (objectives) | 2026-08-20 |

---

## 11. CONFLICTS LOG

- **C1 — Publisher attribution (carried, RESOLVED in Act B, preserved):** Édito & Imagine = Didier (not Hachette); Loustics = Hachette. Database/seed corrected in Act B; unchanged by this act.
- **C2 — Imagine 3-vs-6 units (RESOLVED this act, §6):** edition difference. Canonical = 6-unit complete edition.
- **C3 — OUP content unavailable (carried, OPEN):** F&F / Beehive / Grammar Friends structural detail behind Oxford-ID login. Marked OWNER_SUPPLIED.

---

## 12. UNVERIFIED GAPS (explicit, SOURCE_DATA_REQUIRED)

1. F&F / Beehive exact unit & lesson lists per level.
2. Grammar Friends exact unit/review counts & per-level grammar topics.
3. Les Loustics explicit objectives / competencies / bilan scoring.
4. Per-book skill→lesson mapping for all 6 series.
5. OUP assessment blueprints (F&F, Beehive, GF).
6. Exact "Fais le point / Fais le bilan" wording for Imagine.

---

## 13. COPYRIGHT

All six series are **copyrighted third-party works**. KB stores only: (a) bibliographic metadata (title, publisher, ISBN, edition), (b) owner-supplied structural blueprints clearly tagged `OWNER_SUPPLIED`, (c) provenance pointers to publisher pages. No copyrighted text (unit/lesson content, exercises, audio) is ingested. SOURCE_DATA_REQUIRED rows must not be populated with inferred copyrighted material.

---

## 14. RECOMMENDED INGESTION PLAN (research output only — NOT executed)

1. **Grammar Friends:** ingest as `GRAMMAR_BOOK` resource; units/lessons/objectives = OWNER_SUPPLIED placeholders, flagged `source_data_required`. Obtain OUP content (Oxford-ID) before populating real structure.
2. **Imagine:** use 6-unit complete edition as canonical per MAS Level; 3-unit abridged as alternate.
3. **Édito / Imagine objectives & assessments:** safe to ingest as PUBLISHER_VERIFIED (Didier).
4. **F&F / Beehive / Loustics:** ingest OWNER_SUPPLIED blueprints only; populate real detail after source acquisition.
5. **Learning objectives:** seed only for Édito A1 + Imagine now; others await owner input.

> Ingestion is **out of scope for this act**. These are recommendations only.

---

## 15. SAFETY & VERIFICATION (read-only proof)

- **Git branch:** `feat/frontend-ux-01` @ `b506d9d` (dirty count 192 = pre-existing Act B + other WIP; **no new app/seed/DB changes made by this act**).
- **Alembic head:** `s2a1b2c3d4e5_mas_academic_content_kb.py` present, single head, unchanged.
- **Dev DB KB counts (pre == post this act):** mas_level 12 / book_level 88 / unit 150 / lesson 900 / learning_objective 0 / assessment_section 20 / assessment_plan 31 / assessment_mapping 124 / book_source_books 58. **Identical ⇒ no mutation.**
- **Files created by this act:** only the three V3 research artifacts. V2 artifacts untouched. No application/seed/migration files modified.

**FINAL STATUS:** RESEARCH COMPLETE; DATABASE/SOURCE CODE/SEED/MIGRATION UNCHANGED BY THIS ACT; STOP.
