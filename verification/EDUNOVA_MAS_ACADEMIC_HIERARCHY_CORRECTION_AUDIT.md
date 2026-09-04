# EDUNOVA — MAS ACADEMIC HIERARCHY CORRECTION AUDIT

**Gate:** MAS Academic Hierarchy Correction Audit — READ-ONLY — NO IMPLEMENTATION
**Date:** 21 August 2026 (Africa/Algiers, UTC+01:00)
**Sources:** `seed_mas_academic_reference.py` (576 lines) · `seed_mas_academic_content.py` (601 lines) · `governance/MAS_ACADEMIC_CONTENT_RESEARCH_PACK_V3.md` (238 lines) · `MAS_ACADEMIC_CONTENT_KB_REPORT.md` (142 lines) · `backend/app/domains/academic_content/entities.py` · `backend/tests/infrastructure/academic_content/test_academic_content_kb.py` · `frontend/src/screens/AcademicCatalog.tsx` · `frontend/App.tsx` · `api/client.ts`

**Authoritative user source of truth:** the mapping supplied in the brief (English F&F / Beehive; French Édito / Les Loustics / Imagine; Grammar Friends as a resource). Treated as binding business requirements.

## A. Executive Summary

**The core contradiction is real and material.**

The user's authoritative hierarchy (and the project's **own Research Pack V3**) both define **Grammar Friends as a GRAMMAR_BOOK resource complementary to Family & Friends — NOT an independent Program or Curriculum.** Research Pack V3 states this verbatim:

> "Grammar Friends is a GRAMMAR_BOOK resource, complementary to Family and Friends (same publisher, same level band). It is NOT a main course book." — §4 book matrix
> "Grammar Friends 1–6 are Resource/Book records associated with the corresponding Family & Friends packages." — §14 ingestion plan

**But the current implementation seeds Grammar Friends as an independent Program, Curriculum, Level set, Package series, and KB series token.** This is a three-way contradiction:

| Layer | Grammar Friends current treatment |
|-------|-----------------------------------|
| Reference seed (operational catalog) | **Independent PROGRAM** (`MAS_PROGRAMS` includes "Grammar Friends"), **independent Curriculum** (`("GF", "Grammar Friends", "CREATE")`), **independent Levels L1–L12** (own curriculum), **own package series** `PKG-GFR-xx`, own `PROGRAM_KEY = GFR` |
| Content seed (KB) | **Independent SERIES token** `SERIES_GRAMMAR_FRIENDS`; GRAMMAR_BOOK resource (correct) but tagged as a stand-alone series on book→level mappings |
| Frontend | **Independent program card** in `AcademicCatalog.tsx` and `SourceBooksList.tsx` (`SUBJECT_OF_PROGRAM['Grammar Friends'] = 'EN'`) |

**What is CORRECT (must be preserved):**
- GF book tier→level mapping: GF Book N → MAS (2N−1, 2N) — **matches the user exactly** (GF 1 → MAS 1–2, GF 2 → MAS 3–4, … GF 6 → MAS 11–12).
- GF odd/even unit split: odd 1–7, even 8–15 — **matches the user exactly.**
- GF `resource_type = GRAMMAR_BOOK` — **matches the user exactly** ("Grammar Book" in the package).
- 6 GF physical books (Grammar Friends 1–6 Student's Book) — **matches the user exactly.**

**What is WRONG (must be corrected):** the **framing** — GF as an independent Program/Curriculum/Levels/Package-series, and as a stand-alone catalog series token. Per the user, GF books are **resources inside Family & Friends packages**, not a fourth English program.

**Impact on 5 September launch:** the current UX would show "Grammar Friends" as a program in the Academic Catalog and Books landing, and would sell a separate `Grammar Friends` package instead of a unified `Family & Friends` package (Class Book + Workbook + Grammar Book). This is a **data-modeling + UX conflict** — it does not block operation but it produces the wrong product to the customer and mislabels the academic hierarchy. Severity: **P1** (must fix before launch; not a hard operational blocker but a commercial-correctness blocker).

## B. Current Academic Hierarchy (as implemented)

**Operational catalog (reference seed — `seed_mas_academic_reference.py`):**

```
SUBJECT
  ENGLISH (code 'Eng', token 'EN')
    Program: Family and Friends        -> Curriculum FNF -> Levels STARTER, L1..L12
    Program: Beehive                   -> Curriculum BH  -> Levels STARTER, L1..L12
    Program: Grammar Friends           -> Curriculum GF  -> Levels L1..L12   ← DISPUTED
  FRANÇAIS (code '01', token 'FR')
    Program: Les Loustics              -> Curriculum DEFAULT -> Levels L1..L6
    Program: Imagine                   -> Curriculum DEFAULT -> Levels L1..L4
    Program: Édito                     -> Curriculum DEFAULT -> Levels A1, A2, B1, B2, C1
```
Each (program, level) gets a Book Package (`PKG-<KEY>-<token>`) composed of Book Products built from the physical `book_source_books`.

**KB (content seed — `seed_mas_academic_content.py` + migration `s2a1b2c3d4e5`):**

```
academic_mas_level 1..12  (independent of program curriculum levels)
academic_book_level       88 rows  (one source book, many MAS levels)
academic_unit            240 rows  (F&F 6×15 + Beehive 6×10 + GF 6×15)  [test-asserted]
academic_lesson          900 rows  (F&F 540 + Beehive 360; GF 0 lessons)
academic_skill           11 rows
academic_age_group       12 rows
academic_assessment_section 20 / plan 31 / mapping 124
```
Note: the KB report (foundation) records `academic_unit = 150` (F&F + Beehive only); the current test asserts **240** (adds GF 90). The GF units were added in the **content seed**, so the live count depends on whether the content seed was re-run after the foundation migration. Reported as a **discrepancy to confirm against the dev DB** (SOURCE_DATA_REQUIRED).

## C. Target Academic Hierarchy (authoritative)

```
SUBJECT
  ↓
CURRICULUM / METHOD
  ↓
MAS LEVEL
  ↓
PACKAGE (the operational bundle)
  ↓
BOOK / RESOURCE  (Class Book | Workbook | Grammar Book)
  ↓
UNIT
  ↓
LESSON
  ↓
ASSESSMENT
```

Canonical example (user-supplied):
```
English
└── Family & Friends
    └── MAS Level 3
        └── Family & Friends Package 03
            ├── Class Book    Family and Friends 2 — Units 1–7
            ├── Workbook      Family and Friends 2 — Units 1–7
            └── Grammar Book  Grammar Friends 2 — Units 1–7
```
In this hierarchy **Grammar Friends never appears as a Program or Curriculum** — only as a Grammar Book resource inside a Family & Friends package. Français = {Les Loustics, Imagine, Édito} are genuine programs/curricula.

## D. Grammar Friends Audit

| Question | Evidence | Answer |
|----------|----------|--------|
| **Q1** Independent Program/Curriculum? | `MAS_PROGRAMS` includes "Grammar Friends" (ref seed L96); `MAS_CURRICULA['Grammar Friends'] = ("GF","Grammar Friends","CREATE")` (L107) | **YES — independent Program + Curriculum** |
| **Q2** Affected records | Program row "Grammar Friends"; Curriculum "GF"; Levels GF L1–L12 (L118); Book Products `GFR-L01-SB`…`GFR-L11-SB`; Packages `PKG-GFR-L01`…`PKG-GFR-L11` (≈6 packages at L1/L3/L5/L7/L9/L11); 6 source books (GRAMMAR_BOOK); 12 `academic_book_level` (series=`GRAMMAR_FRIENDS`); 90 `academic_unit` | One independent program + curriculum + 12 levels + 6 packages + 6 books + 12 mappings + 90 units |
| **Q3** Number of GF books | `_grammar_friends_books()` → 6 (Grammar Friends 1–6 Student's Book), L444 | **6** |
| **Q4** Number of GF units | GF book `unit_count = 15`, `seed_units=True` → 6 × 15 | **90** (no lessons — 0) |
| **Q5** MAS Levels mapped | GF Book N → MAS (2N−1,2N): 1→{1,2}, 2→{3,4}, 3→{5,6}, 4→{7,8}, 5→{9,10}, 6→{11,12} | **MAS 1–12** (all covered) |
| **Q6** Intended as F&F resources? | Research Pack V3 §4/§14 + user mapping | **YES — authoritative** |
| **Q7** Does F&F contain the GF resource today? | F&F slots only contain "Family and Friends N Class Book/Workbook" (titles start "Family and Friends"); GF titles start "Grammar Friends" → classified to GF, never composed into F&F packages | **NO** — F&F packages contain CB+WB only |
| **Q8** Package model supports CB+WB+Grammar in one package? | `BookPackageVersion.items: PackageItemRef[]` (arbitrary product list) | **Yes structurally** — but seed never composes GF into F&F; creates separate GF packages |

**Verdict (D):** The GF **book data** (6 books, tier→level mapping, unit split, GRAMMAR_BOOK type) is **correct and matches the user**. Only the **Program/Curriculum/Levels/Package framing** is wrong. Correct = reclassify GF as resources within F&F packages.

## E. Family & Friends Audit

| Aspect | Current | Expected | Status |
|--------|---------|----------|--------|
| Program | "Family and Friends" (FNF) | Same | ✅ MATCH |
| Curriculum | FNF (REUSE) | Same | ✅ |
| Levels | STARTER, L1–L12 | STARTER, L1–L12 | ✅ |
| Books | Starter CB/WB + F&F 1–6 CB + F&F 1–6 WB | Same | ✅ MATCH (user lists exactly these) |
| Tier→level | F&F Book N → MAS (2N−1,2N) | Same | ✅ MATCH |
| Unit split | odd 1–7, even 8–15 | Same | ✅ MATCH |
| **Package contents** | **CB + WB only (no Grammar Book)** | **CB + WB + Grammar Book** | ❌ **CONFLICT** |

F&F Standalone match is **except the missing Grammar resource inside each package** — the user expects Grammar Friends N Student's Book bundled in the F&F Package at its corresponding level. The F&F level mapping of Grammar Friends (GF Book N → same band as F&F Book N) means **Grammar Friends 1 corresponds to F&F Level 1–2, not to F&F package 01** — i.e., each F&F package should include the Grammar Friends book for that half.

> Note the subtlety: the user maps GF Book 1 to **MAS Level 1 and 2** (same band as F&F Book 1), so each F&F Package at a level includes: `F&F Class Book (that half) + F&F Workbook (that half) + Grammar Friends N Student's Book (that half)`. The GF resource is keyed to the **F&F book tier N**, not an independent level ladder.

## F. Beehive Audit

| Aspect | Current | Expected | Status |
|--------|---------|----------|--------|
| Program | "Beehive" (BH) | Same | ✅ |
| Levels | STARTER, L1–L12 | STARTER, L1–L12 | ✅ |
| Books | Starter SB/WB + Beehive 1–6 SB/WB | Same | ✅ |
| Tier→level | Beehive N → MAS (2N−1,2N) | Same | ✅ MATCH (Beehive 1 → L1–L2 … Beehive 6 → L11–L12) |
| Unit split | odd 1–5, even 6–10 | odd 1–5, even 6–10 | ✅ MATCH |
| Starter mapping | Starter book → **OPEN/no MAS mapping** (tier None → skip) | Starter → MAS Starter (Units 1–8) | ❌ **PARTIAL/CONFLICT** |

**Verdict (F):** Beehive **matches** the user's Level 1–12 mapping exactly (6 books × 2 levels, unit split). The **only discrepancy** is the **Starter book**: user maps Beehive Starter to a Starter level covering Units 1–8, but the current seed leaves the Starter book un-mapped (tier None → `continue`, "Starter books: no MAS mapping (OPEN)"). Marked **PARTIAL** — the L1–L12 core is correct; Starter needs a mapping decision.

## G. Édito Audit

| Aspect | Current | Expected | Status |
|--------|---------|----------|--------|
| Program | "Édito" (EDI) | Same | ✅ |
| Levels | A1, A2, B1, B2, C1 (NO C2) | A1, A2, B1, B2, C1 | ✅ MATCH (no C2 invented) |
| Books | Édito {A1,A2,B1,B2,C1} Livre + Cahier | Same | ✅ |
| CEFR→MAS | A1→{1,2}, A2→{3,4}, B1→{5,6}, B2→{7,8}, C1→{9,10} | Same | ✅ **EXACT MATCH** |

**Verdict (G):** Édito **fully matches** — 5 levels A1–C1, CEFR→MAS span, book titles (`Livre de l'élève` / `Cahier d'activités`). No conflict. (Publisher = Didier, verified.)

## H. Les Loustics Audit

| Aspect | Current | Expected | Status |
|--------|---------|----------|--------|
| Program | "Les Loustics" (LOU) | Same | ✅ |
| Levels | L1–L6 | L1–L6 | ✅ |
| Books | Les Loustics 1–6 Livre + Cahier | Same | ✅ |
| Tier→level | Book N → MAS (N) | Same | ✅ |
| **Edition count** | Research Pack V3 line 52: "Editions confirmed **1–4** (A1.1/A1.2/A2.1/A2.2)"; seed creates **L1–L6** | User: **1–6** | ❌ **CONFLICT** |

**Verdict (H):** The seed (L1–L6, books 1–6) matches the **user's** mapping (1–6). But the project's **Research Pack V3** records Les Loustics as **editions 1–4** (CEFR A1.1–A2.2). This is a **source conflict** — the user is authoritative and says 1–6, so the correction should keep **L1–L6**. Flag the research-pack edition count as stale/conflicting.

## I. Imagine Audit

| Aspect | Current | Expected | Status |
|--------|---------|----------|--------|
| Program | "Imagine" (IMG) | Same | ✅ |
| Levels | L1–L4 | L1–L4 | ✅ MATCH |
| Books | Imagine 1–4 Livre + Cahier | Same | ✅ |
| CEFR | A1.1 / A1.2 / A2.1 / A2.2 | A1.1 / A1.2 / A2.1 / A2.2 | ✅ **EXACT MATCH** |
| Tier→level | Book N → MAS (N) | Same | ✅ |

**Verdict (I):** Imagine **fully matches** — L1–L4, CEFR A1.1→A2.2 exactly as the user specifies. No conflict.

## J. Books Audit

- **6 GF books** exist as `GRAMMAR_BOOK` resource type (correct). 
- F&F 12 books (Starter CB/WB + 1–6 CB/WB) as `MAIN_COURSE_BOOK`/`WORKBOOK`.
- Beehive 12 books; Édito 10; Loustics 12; Imagine 8.
- Book titles carry the correct physical designation (Class Book / Workbook / Student Book / Livre de l'élève / Cahier d'activités / Student's Book). **No book-title conflict** against the user mapping.
- **Conflict:** Reference seed maps GF books to product codes `GFR-*` and builds `PKG-GFR-*` packages — treating them as a stand-alone catalog. Per user they must be resources inside F&F packages.

## K. Package Audit

| Package | Current contents | Expected contents | Status |
|---------|------------------|-------------------|--------|
| `PKG-FNF-*` | Class Book + Workbook | Class Book + Workbook + **Grammar Book** | ❌ **CONFLICT** (missing Grammar) |
| `PKG-GFR-*` | Grammar Friends Book (stand-alone) | — (should not exist as own product line) | ❌ **CONFLICT** (should be folded into F&F) |
| `PKG-BEE-*` | Student Book + Workbook | Same | ✅ |
| `PKG-EDI-*` / `PKG-LOU-*` / `PKG-IMG-*` | Livre + Cahier | Same | ✅ |

**Verdict (K):** The Package **model already supports** CB+WB+Grammar in one package (`items: PackageItemRef[]`). The **seed simply never composes** GF into F&F — it creates a parallel GF package line. The correction is a **data re-composition**: add each GF Book Product into the corresponding F&F package, retire the `PKG-GFR-*` line.

## L. Unit Mapping Audit

| Series | Units per book | Current unit split | User | Status |
|--------|---------------|--------------------|------|--------|
| F&F | 15 | odd 1–7 / even 8–15 | (as listed) | ✅ MATCH |
| Beehive | 10 | odd 1–5 / even 6–10 | Units 1–5 / 6–10 | ✅ MATCH |
| Grammar Friends | 15 | odd 1–7 / even 8–15 | (as listed) | ✅ MATCH (but GF still framed as own series) |
| Édito / Loustics / Imagine | 0 (OPEN) | none | unspecified | ✅ (kept OPEN, no invention) |

**Verdict (L):** Unit ranges **match** the user for F&F, Beehive, GF (odd/even). The only issue: GF units are tagged with series `SERIES_GRAMMAR_FRIENDS` rather than being scoped under F&F. Lessons: F&F 540 + Beehive 360 = 900; GF 0 (no lessons invented — correct, research says GF structure is OWNER_SUPPLIED/unknown).

## M. Database Conflicts

1. **Grammar Friends independent** Program / Curriculum / Levels L1–L12 / Packages `PKG-GFR-*` / products `GFR-*` — **should be reclassified** as resources under F&F.
2. **Beehive Starter** book has **no MAS-level mapping** (OPEN) — user maps Starter → a Starter level.
3. **KB `academic_unit` count** — KB report says 150, current test asserts 240 (GF added). Confirm live DB.

## N. Seed Conflicts

1. `MAS_PROGRAMS` (L96) lists "Grammar Friends" → should be removed (GF is a resource, not a program).
2. `MAS_CURRICULA['Grammar Friends'] = ("GF","Grammar Friends","CREATE")` (L107) → GF curriculum should not be created; GF books re-parented under F&F.
3. `MAS_LEVELS['Grammar Friends']` (L118) → GF L1–L12 should not be created (duplicate of F&F band).
4. `PROGRAM_KEY['Grammar Friends'] = 'GFR'` (L128) → GF package code line should be retired.
5. `_classify_source_book` (ref seed L301) classifies titles starting "Grammar Friends" → GF program; per user it should classify GF books as **resources under F&F** (GRAMMAR_BOOK type).
6. `_seed_book_catalog` (L475) builds a separate `PKG-GFR-*` package per GF slot → should compose GF books into F&F packages.
7. `seed_mas_academic_content.py` `_grammar_friends_books()` + `SERIES_GRAMMAR_FRIENDS` (L51 entities) → KB series token should be scoped under F&F (resource_type=GRAMMAR_BOOK kept).

## O. Research / Blueprint Conflicts

1. **Research Pack V3 §4 + §14** explicitly states GF is a GRAMMAR_BOOK resource complementary to F&F, NOT a standalone course — **supports the correction** and contradicts the reference seed's program framing. The V3 pack is not the source of the bug; the seed's Program-level framing is.
2. **Research Pack V3 §3 line 52** records Les Loustics editions **1–4** (CEFR A1.1–A2.2) — the user's mapping says **1–6**. Source conflict; user is authoritative → keep L1–L6.
3. Research Pack V3 §5.2: GF unit/review structure is **OWNER_SUPPLIED / SOURCE_DATA_REQUIRED** (~15 units placeholder) — consistent with the seed's 15-unit structural blueprint (not publisher-verified). Preserve the `OWNER_SUPPLIED` confidence tag.

## P. Frontend UX Conflicts

1. **`AcademicCatalog.tsx`** — `SUBJECT_OF_PROGRAM['Grammar Friends'] = 'EN'` (L22); English subject lists `['Family and Friends','Beehive','Grammar Friends']` (L194). **Shows GF as a standalone program** — must become a Grammar resource inside F&F.
2. **`SourceBooksList.tsx`** (GATE 3 package-first landing) — `SUBJECT_OF_PROGRAM` includes `'Grammar Friends': 'EN'` (L10) → would render a GF program filter. Must be reworked so GF is a resource bundle under F&F.
3. **`EDUNOVA_UX_PRODUCT_BLUEPRINT_V2.md` / Gate 3 report** — listed GF as an English program; the V2 blueprint's "Grammar Friends" program card and the GATE 3 "Package-first" landing both need to reflect GF-as-resource.
4. Frontend routes `/programs`, `/programs/:id`, `/curricula`, `/levels` operate on the raw program/curriculum/level tables — they will expose the GF program row until it's deactivated.

## Q. API Impact

- **`GET /programs`** — ListProgramsQuery returns active programs; a deactivated GF program drops out of the list. **No API contract change** required to hide it.
- **`GET /curricula`, `GET /levels`** — same; deactivation hides GF rows from the operational API.
- **Book packages / products** — `GET /book-packages`, `/book-products`, `/book-source-books` unchanged; the correction is a **data re-composition** (adding GF products to F&F packages), not a signature change.
- **`GET /admission-requests`, `/enrollments`, `/groups`** — unchanged; reference F&F/Beehive/French programs.
- **No new endpoint, no payload shape change, no permission change is required.** The correction is **data + seed + frontend**, not API.

## R. Migration Impact

- The **program/curriculum/level/package** master data is created by the **reference seed** (idempotent, additive) — **not** by a migration. Correction can be performed by a **reviewed additive-correction seed** (soft-deactivate GF program/curriculum, re-compose GF products into F&F packages) or a **data migration**. Given master-data semantics and potential historical references, a **migration is the safer vehicle** (explicit, reviewed, versioned) — **but the schema does not need to change** (all tables already support the target shape).
- The **KB data** (`academic_*` tables) is created by migration `s2a1b2c3d4e5` + content seed. Re-tagging GF `series` from `GRAMMAR_FRIENDS` to F&F would need a small migration or a corrective update — **if** the series token is to be normalized (this is optional; resource_type=GRAMMAR_BOOK already distinguishes the role).

**Verdict (R):** No *schema* migration is strictly required. A **data correction** (via reviewed seed or data migration) is required for the GF program reclassification. Whether to normalize the KB `series` token is a design decision — the authoritative requirement is satisfied by resource_type + package composition alone.

## S. Historical Data Impact

- **Preserve:** all 6 GF source books; the 12 GF `academic_book_level` mappings; the 90 GF units; all F&F/Beehive/Édito/Loustics/Imagine books + mappings; all MAS levels; all historical enrollments/groups/admissions referencing F&F/Beehive/French programs.
- **Soft-deactivate (never delete):** the GF **Program**, **Curriculum**, and **L1–L12 Levels** rows (identical pattern to the existing legacy `eng` / `PRG-B1` programs — "referenced, preserved").
- **Re-compose (additive):** GF Book Products into the corresponding F&F Packages (`items` append); retire `PKG-GFR-*` packages via status/retire (versions table supports retire).
- **No destructive deletion, no loss of historical references** — deactivation preserves referential integrity.
- **Noinvention:** no new units/lessons/objectives/CEFR/books are created by this correction.

## T. Recommended Correction Plan (NOT executed — this gate is read-only)

1. **Reference seed change** — remove "Grammar Friends" from `MAS_PROGRAMS` (L96), `MAS_CURRICULA` (L107), `MAS_LEVELS` (L118), `PROGRAM_KEY` (L128). Re-classify GF source books as **resources under F&F** in `_classify_source_book` (L301) — but only in the *framing*; keep resource_type=GRAMMAR_BOOK.
2. **Package composition** — in `_seed_book_catalog`, compose GF Book Products into the matching **F&F package** at each level instead of creating `PKG-GFR-*`.
3. **KB series token** — keep GF books as GRAMMAR_BOOK resource; optionally re-tag mappings from `SERIES_GRAMMAR_FRIENDS` to a F&F-scoped token (migration), or leave `resource_type` to carry the role.
4. **Frontend** — `AcademicCatalog.tsx` + `SourceBooksList.tsx`: remove GF as a standalone program card; render GF as the Grammar Book inside the F&F package (Package → Class Book · Workbook · Grammar Book).
5. **Seed a corrective operation** — soft-deactivate the existing GF program/curriculum/levels rows (data, not schema) so they drop out of `/programs` and the catalog.
6. **Re-run + verify** — confirm no historical references break; confirm F&F packages carry CB+WB+Grammar; confirm `/programs` no longer lists GF.

## U. Risk Assessment

| Risk | Severity | Mitigation |
|------|----------|------------|
| Historical enrollments/groups reference GF program | Low | Soft-deactivate (preserve FK); don't delete |
| Duplicate levels (GF L1–L12 ⊂ F&F band) messes up lookups | Med | Deactivate GF levels; all lookups resolve to F&F band |
| Frontend still shows GF as program | Med | Update AcademicCatalog + SourceBooksList before launch |
| KB series-token normalization scope creep | Low | Optional; resource_type already distinguishes role |
| Les Loustics edition 1–4 vs 1–6 | Low | User authoritative → keep 1–6; document research pack as stale |
| Beehive Starter un-mapped | Low | Add Starter mapping per user (Units 1–8) |

## V. Final Source-of-Truth Matrix

| Curriculum | Current | Expected | Status | Conflict | Action |
|------------|---------|----------|--------|----------|--------|
| Family & Friends | CB+WB only | CB+WB+Grammar Book | ❌ | Missing Grammar resource | Compose GF book into F&F package |
| Grammar Friends | Independent Program+Curriculum+Levels+Pkg | Grammar resource within F&F | ❌ | Program-level framing | Deactivate GF program/curriculum/levels; fold into F&F package + KB resource |
| Beehive | Starter unmapped; L1–L12 correct | Starter + L1–L12 | ⚠️ | Starter book un-mapped | Add Starter→MAS mapping (Units 1–8) |
| Édito | A1–C1; CEFR→MAS spans | A1–C1; same spans | ✅ | — | No change |
| Les Loustics | L1–L6 | L1–L6 | ⚠️ | Research pack says 1–4 | Keep 1–6 (user authoritative); note research pack stale |
| Imagine | L1–L4; CEFR A1.1–A2.2 | same | ✅ | — | No change |

---

## FINAL STATUS

```
ACADEMIC HIERARCHY AUDIT = COMPLETE
GRAMMAR FRIENDS RECLASSIFICATION = AUDITED ONLY
DATABASE = UNCHANGED
SEED = UNCHANGED
SOURCE CODE = UNCHANGED
FRONTEND = UNCHANGED
API = UNCHANGED
MIGRATION = UNCHANGED
IMPLEMENTATION = NOT AUTHORIZED
STAGED = NONE
COMMIT = NONE
STOP
```

*Prepared 21 August 2026. READ-ONLY. Only artifact created: `verification/EDUNOVA_MAS_ACADEMIC_HIERARCHY_CORRECTION_AUDIT.md`. No files, no database, no seed, no migration modified.*
