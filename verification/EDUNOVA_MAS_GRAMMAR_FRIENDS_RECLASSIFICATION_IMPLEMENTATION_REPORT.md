# EDUNOVA — GRAMMAR FRIENDS → FAMILY & FRIENDS RESOURCE RECLASSIFICATION — IMPLEMENTATION REPORT

**Act:** GO — MAS ACADEMIC HIERARCHY CORRECTION — DATA/SEED/FRONTEND
**Date:** 21 August 2026 (Africa/Algiers, UTC+01:00)
**Branch:** `feat/frontend-ux-01` @ `b506d9d`
**Sources of truth:** user MAS mapping · `EDUNOVA_MAS_ACADEMIC_HIERARCHY_CORRECTION_AUDIT.md` · `MAS_ACADEMIC_CONTENT_RESEARCH_PACK_V3.md` · existing DB state
**Alembic head (pre & post):** `d4e5f6a7b8c9` (UNCHANGED — no migration)

---

## A. Pre-state (captured before any write)

**Git:** branch `feat/frontend-ux-01`, HEAD `b506d9d` (58 ahead of main), **staged = NONE**, 133 pre-existing dirty files (branch WIP). No commit made by this act.

**DB snapshot (dev `EDU001`):**
- GF modeled as a standalone **active Program** (`a064ff31`), **active Curriculum** `GF` (`911d4e69`), **12 active Levels** (L1–L12 under GF curriculum).
- 6 GF standalone `book_products` (`GFR-L1-SB … GFR-L11-SB`) at GF levels, composed into 6 standalone **active** `PKG-GFR-*` packages.
- 6 GF source books (`Grammar Friends 1–6 Student's Book`, `resource_type=GRAMMAR_BOOK`) — **all active**.
- KB: 90 GF `academic_unit`, 12 GF `academic_book_level` mappings (GF1→MAS1/2 … GF6→MAS11/12).
- 6 F&F packages (`PKG-FNF-L1/L3/L5/L7/L9/L11`) each containing **Class Book + Workbook only** (`PKG-FNF-ST` = 2 books, no grammar).
- Historical references to GF program/levels: **0** in `enrollments/groups/admission_requests/classes`.

## B. Changes made

**New idempotent correction seed** — `backend/scripts/seed_mas_grammar_friends_reclassification.py`:
1. **Deactivates** the independent GF Program/Curriculum/Levels (soft, `is_active=FALSE`, mirroring the legacy `eng`/`PRG-B1` pattern — no deletion).
2. **Retires** the standalone `PKG-GFR-*` book packages (`status=RETIRED`, versioned/reversible).
3. **Re-homes** each GF grammar product (`GFR-L*`) to the **corresponding Family & Friends Level** (same book-tier band, so GF1→F&F L1, GF3→F&F L3, … GF11→F&F L11).
4. **Composes** the appropriate Grammar book into the matching F&F package (Class Book . Workbook . Grammar Book).

**Source-of-truth seed updated** — `backend/scripts/seed_mas_academic_reference.py`:
- `MAS_PROGRAMS` / `MAS_CURRICULA` / `MAS_LEVELS` / `PROGRAM_KEY`: **removed Grammar Friends** (now 5 canonical programs; GF is a GRAMMAR_BOOK resource, not a program/curriculum).
- `_classify_source_book`: **Grammar Friends titles now classify under Family & Friends** (token = book N, suffix `GB`), so a fresh run composes GF books into the matching F&F package instead of creating a standalone GF catalog line.
- Module docstring updated to document the corrected hierarchy.

**Frontend corrected** (Academic Catalog / Books surfaces only — no other screens):
- `frontend/src/screens/AcademicCatalog.tsx` — removed `Grammar Friends` from `SUBJECT_OF_PROGRAM` and from the English landing subtitle (`Family and Friends · Beehive`). GF no longer renders as a standalone program card (its program is now inactive AND removed from the map).
- `frontend/src/screens/SourceBooksList.tsx` — removed `Grammar Friends` from `SUBJECT_OF_PROGRAM`; the Package-first Books landing no longer offers GF as a subject filter (the retired `PKG-GFR-*` packages are gone from active listings; F&F packages now surface their Grammar book).

## C. Grammar Friends — before → after

| Aspect | Before | After |
|--------|--------|-------|
| Program (operational) | Active standalone Program | **Inactive** (deactivated, preserved) |
| Curriculum `GF` | Active | **Inactive** (deactivated, preserved) |
| Levels L1–L12 (under GF) | Active | **Inactive** (deactivated, preserved) |
| Standalone packages `PKG-GFR-*` | Active | **Retired** (versioned, reversible) |
| Standalone products `GFR-*` | At GF levels | **Re-homed to matching F&F levels**, still ACTIVE, still GRAMMAR_BOOK |
| Source books (6) | Active | **Preserved — all 6 active** |
| Units (90) | Active | **Preserved — 90** |
| book→level (12) | GF1→MAS1/2 … GF6→MAS11/12 | **Preserved — identical** |

## D. Family & Friends packages — before → after

| Package | Before (items) | After (items) |
|---------|----------------|---------------|
| `PKG-FNF-L1` | F&F 1 CB, F&F 1 WB | **+ Grammar Friends 1 SB** (3 books) |
| `PKG-FNF-L3` | F&F 2 CB, F&F 2 WB | **+ Grammar Friends 2 SB** (3 books) |
| `PKG-FNF-L5` | F&F 3 CB, F&F 3 WB | **+ Grammar Friends 3 SB** (3 books) |
| `PKG-FNF-L7` | F&F 4 CB, F&F 4 WB | **+ Grammar Friends 4 SB** (3 books) |
| `PKG-FNF-L9` | F&F 5 CB, F&F 5 WB | **+ Grammar Friends 5 SB** (3 books) |
| `PKG-FNF-L11`| F&F 6 CB, F&F 6 WB | **+ Grammar Friends 6 SB** (3 books) |
| `PKG-FNF-ST` | F&F Starter CB, WB | **Unchanged** (2 books — Starter has no Grammar per mapping, correct) |

**Composition constraint honored:** each F&F package now = **Class Book · Workbook · Grammar Book** (the domain-model "operational bundle").

## E. Book preservation

- **6 Grammar Friends source books preserved** (all `is_active=TRUE`, `resource_type=GRAMMAR_BOOK`). **Verified.**
- No GF book deleted, deactivated, or duplicated.
- All F&F/Beehive/Édito/Loustics/Imagine source books untouched.

## F. Unit preservation

- **90 Grammar Friends units preserved** (all 15 per GF book × 6). **Verified.**
- **12 GF academic_book_level mappings preserved** (GF1→MAS1/2 … GF6→MAS11/12). **Verified.**
- No unit deleted or altered; no novel units/lessons/objectives/CEFR/books invented.

## G. Level-mapping verification (after)

- GF1 → MAS 1, 2 ✅
- GF2 → MAS 3, 4 ✅
- GF3 → MAS 5, 6 ✅
- GF4 → MAS 7, 8 ✅
- GF5 → MAS 9, 10 ✅
- GF6 → MAS 11, 12 ✅
- Unit split (odd 1–7 / even 8–15) preserved via `academic_book_level` `unit_start/unit_end/half`. ✅

## H. Package-composition verification (after)

- F&F packages L1/L3/L5/L7/L9/L11 → **3 items each** (CB + WB + Grammar). **Verified via item counts and per-package grammar-product join.**
- `PKG-FNF-ST` → 2 items (no grammar, correct). ✅
- **No duplicate package items** (query for duplicates = 0). ✅
- GF product re-homed to matching F&F level confirmed (e.g. `GFR-L1-SB` → F&F L1 id). ✅

## I. Frontend changes

- `AcademicCatalog.tsx`: removed GF from program map + English subtitle. GF no longer a standalone program card.
- `SourceBooksList.tsx`: removed GF from subject map — Package-first Books landing no longer lists GF as a standalone program/filter.
- No other screens touched (Dashboard, Schedule, Registration, Finance, Attendance, Student 360, D slices untouched).

## J. Tests

**Backend (focused regression):**
- `tests/infrastructure/program/` + `tests/infrastructure/academic_content/` → **64 passed**.
- `+ test_subjects_api / test_groups_api / test_enrollments_api` → **145 passed, 0 failed** (182 pre-existing deprecation warnings only).
- `test_academic_content_kb.py` (KB GRAMMAR_BOOK resource + series token) → **passes unchanged** — KB resource model intentionally left intact.

**Frontend:**
- `tsc -b --noEmit` → **PASS (0 errors)**.
- `npm test` → **32 files / 256 tests passed** (incl. `SourceBooksList.test.tsx`, `AcademicConfig.test.tsx`, `AcademicConfigUX.test.tsx`).

**Lint:** `ruff check` on both changed seed files → **clean**.

## K. DB safety

- Alembic head **unchanged** (`d4e5f6a7b8c9`) — **no migration created** (existing schema fully represents the reclassification; package items hold the grammar product).
- Idempotent: re-running the correction seed reports "already composed / already inactive" and makes no further writes. **Verified by second run.**
- Tenant-safe: all writes scoped to `tenant_id=EDU001` (demo school).
- No destructive deletion anywhere (soft deactivation + versioned retirement).

## L. Historical safety

- **Historical records unchanged:** students 20, enrollments 22, groups 7, admission_requests 1, attendance_records 16, assessments 2 — untouched (verified pre-state refs to GF = 0).
- Deactivation preserves referential integrity (identical to the existing legacy `eng`/`PRG-B1` soft-deactivation pattern).
- Re-home + composition are additive; reversible by reactivating GF rows / reverting the newly retired versions / removing the grammar items.

## M. Remaining OPEN items

- **Les Loustics 1–4 vs 1–6** — UNCHANGED / OPEN (requires a separate decision; not resolved here, per instructions).
- **Beehive Starter** mapping — UNCHANGED / OPEN (Starter book stays unmapped; not touched per instructions).
- **KB `SERIES_GRAMMAR_FRIENDS` token** — deliberately left intact (the KB models GF as a GRAMMAR_BOOK *resource*, which is correct and covered by `test_academic_content_kb.py`). Operational Program/Curriculum/Levels/Packages reclassification is complete.

## N. Final status

```
GRAMMAR FRIENDS:   RECLASSIFIED AS GRAMMAR_BOOK RESOURCE (Program/Curriculum/Levels deactivated; books in F&F packages)
FAMILY & FRIENDS:  PACKAGE COMPOSITION UPDATED (Class Book . Workbook . Grammar Book)
GF BOOKS:          PRESERVED (6, active)
GF UNITS:          PRESERVED (90)
HISTORICAL DATA:   UNCHANGED (0 GF program/level refs; student/enrollment/group/admission/attendance/assessment counts intact)
BEEHIVE:           UNCHANGED
ÉDITO:             UNCHANGED
LES LOUSTICS:      UNCHANGED / OPEN CONFLICT
IMAGINE:           UNCHANGED
DASHBOARD:         UNCHANGED
SCHEDULE:          UNCHANGED
REGISTRATION:      UNCHANGED
FINANCE:           UNCHANGED
ATTENDANCE:        UNCHANGED
STAGED:            NONE
COMMIT:            NONE
STOP AFTER VERIFICATION
```

Files (working tree, NOT staged/committed):
- `backend/scripts/seed_mas_grammar_friends_reclassification.py` (NEW, idempotent)
- `backend/scripts/seed_mas_academic_reference.py` (source-of-truth seed corrected)
- `frontend/src/screens/AcademicCatalog.tsx`
- `frontend/src/screens/SourceBooksList.tsx`
- `verification/EDUNOVA_MAS_GRAMMAR_FRIENDS_RECLASSIFICATION_IMPLEMENTATION_REPORT.md` (this file)
