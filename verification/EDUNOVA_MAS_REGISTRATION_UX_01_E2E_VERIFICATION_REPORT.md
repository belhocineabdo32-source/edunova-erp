# EDUNOVA — MAS → REGISTRATION UX-01 E2E VERIFICATION REPORT

**Date:** 2026-08-19
**Mode:** Verification only — **no new feature implementation, no production data written, no source file modified.**
**Source dataset (read-only):** `C:\Users\abdos\Downloads\MAS_Academie_Pro_v3_4.xlsx` (the owner-provided MAS school export; original file byte-identical, untouched).
**Git baseline:** branch `feat/frontend-ux-01`, HEAD `b506d9d0ab37460da4a2221a9a9ec3d4d6631019`, staged 0.

---

## 1. Source workbook profile

| Item | Value |
|---|---|
| File | `MAS_Academie_Pro_v3_4.xlsx` (104,056 bytes) |
| Sheet used | `👨 Students` |
| Student rows | **20** (MAS-001 … MAS-020) |
| Columns | Student ID, First Name, Last Name, Gender, Date of Birth, Age, Program, Level, Group, Teacher, Parent Name, Parent Phone, Reg. Date, Payment, Notes |
| Programs | Family and Friends (7) · Beehive (5) · Les Loustics (3) · Edito (4) · Imagine (1) — matches the ratified/known program list exactly |
| Levels | Level 1–5 **and** CEFR A1/A2/B1/B2 (mixed taxonomy) |
| Groups (`Group`) | `En-FF-A`(4) `En-BH-B`(4) `En-FF-B`(3) `En-BH-A`(1) `Fr-ED-C`(3) `Fr-LS-A`(3) `Fr-ED-A`(1) `Fr-IM-A`(1) → 8 distinct; **4 English (`En-*`), 4 French (`Fr-*`)** |
| Teachers | Ms. Amira (7) · Mr. Samir (5) · Ms. Leila (8) |
| Gender | M (4) · F (16) |
| Reg. Date | 2024-09-01 … 2024-09-05 |
| Dashboard note | `🏆 Dashboard` claims TOTAL 21 but the Students sheet has 20 rows → minor internal discrepancy (recorded, not a blocker) |
| **Absent columns** | Arabic name, English name, and government-school academic year/grade do **not exist** in this workbook |

## 2. Excel → EduNova mapping matrix

| MAS Field | EduNova Field | Classification | Rule | Status |
|---|---|---|---|---|
| Student ID (`MAS-001`) | `Student.legacy_source_code` / import reference | TRANSFORM | Preserved as source identity; EduNova generates the canonical `STU-…`; no reuse as canonical | IMPORT MAPPING OPEN |
| First Name | `Student.first_name` | DIRECT | Verbatim | OK |
| Last Name | `Student.last_name` | DIRECT | Verbatim | OK |
| Gender (M/F) | `Student.gender` (MALE/FEMALE) | TRANSFORM | `M→MALE`, `F→FEMALE` | OK (verified) |
| Date of Birth | `Student.birth_date` | DIRECT | Verbatim (all 20 parseable) | OK |
| Age | — | IGNORE | Mixed units (months vs years) + 1 missing; derived/unreliable | IGNORED |
| Program | `Program` (via Program→Curriculum→Level) | REQUIRES MAPPING | Program set matches ratified list, but no ratified Program↔Curriculum↔Level import mapping; publisher audience is recommendation only — **never auto-assign from age** | UNRESOLVED |
| Level (Level N / A1–B2) | `Level` (level_code/level_name) | REQUIRES MAPPING | Mixed taxonomy across programs (Level 1–5 vs CEFR); cannot be guessed | UNRESOLVED |
| Group (`En-FF-A`) | `Group.legacy_source_code` + candidate operational group | TRANSFORM / REQUIRES MAPPING | Historical code preserved verbatim; new operational code only when Subject+Segment+Level exist | HISTORICAL PRESERVED |
| Teacher (`Ms. Amira`) | `Teacher` (reference; assignment OUT OF SCOPE) | REQUIRES MAPPING | Teacher identity resolution; Teacher↔Group/Subject assignment not modeled | UNRESOLVED / OOS |
| Parent Name | `Student.guardian_name` | DIRECT | Verbatim | OK |
| Parent Phone | `Student.guardian_phone` | DIRECT | Verbatim | OK |
| Reg. Date | `Student.enrollment_date` | TRANSFORM | Format normalization (date string) | OK |
| Payment / Notes | — | IGNORE | Finance is OUT OF SCOPE (unchanged); Notes not represented | IGNORE |
| Arabic name | — | NOT REPRESENTED | No column in source | UNRESOLVED |
| English name | — | NOT REPRESENTED | No column in source | UNRESOLVED |
| Government-school year/grade | Government Grade | NOT REPRESENTED | No column; Grade model OPEN — never invented | UNRESOLVED / OPEN |

## 3. Data-quality report

| Dimension | Result |
|---|---|
| Total rows | 20 |
| Valid rows (core fields present) | 20 |
| Duplicate candidates (exact ID / full name) | 0 / 0 (no exact duplicates in source) |
| Missing DOB | 0 |
| Missing phone | 0 |
| Missing names (first/last) | 0 |
| Missing Program / Level / Group / Teacher | 0 / 0 / 0 / 0 |
| Missing Age | 1 (MAS-003) — Age column otherwise unreliable (mixed units) |
| Missing Arabic / English name | 20 / 20 (column absent) |
| Missing Government grade/year | 20 (column absent) |
| Ambiguous values | Age units; Level taxonomy (Level N vs CEFR); Group letter (A/B/C) not a Level |
| Rows requiring manual review | All 20 (Program→Curriculum→Level requires a ratified import mapping; Segment must be a school decision, not inferred) |

## 4. Pilot sample

Chosen from the real MAS rows (read-only reference — nothing was inserted into production; the E2E ran on an isolated SQLite database):

- **English, complete context:** MAS-001 TANI Abderrahman (Family & Friends · Level 3 · `En-FF-A`), MAS-006 HADRI Nihal (`En-FF-A`), MAS-009 ZERARGUI Assil (`En-FF-B`), MAS-020 BELKADI Fatima (`En-FF-A`), MAS-018 MEKKI Sara (Beehive · `En-BH-A`).
- **Different age bands:** MAS-015 MEDJAOURI Hiba Allah (DOB 2010) vs MAS-008 DAHMANI Anfal (DOB 2016).
- **Existing MAS group:** `En-FF-A`, `En-BH-B`, `Fr-ED-C` (historical codes preserved).
- **Incomplete row:** MAS-003 SEHNIE Oumaima (missing Age; age is IGNORED anyway).
- **Manual-review rows:** CEFR-level rows MAS-005 (A2), MAS-013 (B1), MAS-015 (B2), MAS-019 (A1) — Level not mappable without a ratified mapping.
- **Duplicate/possible duplicate:** none exact in source; verified via a **synthetic** same-name/DOB/phone pair in Scenario G (clearly labeled synthetic) — no auto-merge, distinct records.

## 5. E2E scenarios (isolated SQLite; real app stack; production untouched)

`28 / 28 scenario assertions PASS`:

- **A — New English student, complete mapping:** student created → `STU-…` server-generated (submitted `MAS-001` preserved as legacy); Admission stores `subject_id`; Enrollment returns server `ENR-…`; Group with Segment K → **`EN-K-L2-G01`** (not `ENG-`), submitted code kept as `legacy_source_code`; Admission-confirm → ENROLLED with **`admission.subject_id == enrollment.subject_id`**.
- **B — Existing student:** second open enrollment for the same student+subject → 409 (no duplicate Student; student count unchanged).
- **C — Historical MAS group:** manual group `En-FF-A` created with **no segment and no rewrite** to `EN-…`.
- **D — Missing Program:** 404, no invented program.
- **E — Missing Level:** 404, no invented level.
- **F — Missing Segment:** group without a Segment stays a manual code, Segment NULL — no age/grade inference, no operational code manufactured.
- **G — Possible duplicate:** two identical-name/DOB/phone students created **distinctly** (review then create-distinct) — no auto-merge, no overwrite.
- **H — Client overrides:** `STU-`/`ENR-`/`EN-` all server-authoritative; a client `enrollment_number`/code is ignored or preserved as legacy, never adopted.

## 6. Identifier verification

| Check | Result |
|---|---|
| `English + K + L2 + seq 1 → EN-K-L2-G01` (never `ENG-`) | PASS |
| Atomic sequence (same scope → G02) | PASS |
| Tenant isolation (tenant B English K+L2 starts G01) | PASS |
| Operational group code immutable (PUT code change → 400) | PASS |
| Unresolved Subject token blocks operational code (400, no `MATH-` token) | PASS |
| `STU-YYYY-NNNNNN` / `ENR-YYYY-NNNNNN` server-generated | PASS |
| Canonical identifiers cannot be client-overridden | PASS |

## 7. Historical preservation

- The historical MAS group codes (`En-FF-A`, `En-BH-B`, …) are preserved verbatim as Group codes / `legacy_source_code`; no row was rewritten to `EN-K-…`.
- The source Excel was **not modified, renamed, or overwritten** (file timestamp/size unchanged); all generated artifacts are separate.
- No production or historical EduNova data was changed (E2E ran on an isolated file-SQLite database; the harness was deleted afterward).

## 8. Unresolved mappings

1. **Program → Curriculum → Level import mapping** (the whole academic chain): the source programs match the ratified list but there is **no ratified mapping** of MAS Program/Level (including the CEFR `A1/A2/B1/B2` vs `Level N` inconsistency) to EduNova Programs/Curricula/Levels. This blocks fully-automated registration of the real rows.
2. **Teacher mapping + assignment** (identity resolution; Teacher↔Group/Subject assignment is NOT modeled — OUT OF SCOPE).
3. **Arabic name / English name**: NOT REPRESENTED in the source; a mapping/field decision would be needed (currently unresolved).
4. **Government-school year/grade**: NOT REPRESENTED; Government Grade remains OPEN — never invented.
5. **Segment**: per row the school must decide `K/T/S/GA` (suggested-only analysis: DOB 2010–2016 spans approx. 10–16 yrs at 2026-08-19 → e.g. Primary-like rows suggest `K`/`T`) — **authoritative Segment is UNRESOLVED**, never auto-derived from age/grade.

## 9. Governance blockers (all already-OPEN; nothing silently ratified)

- **Import mapping mechanics** — OPEN (required to place real MAS rows automatically).
- **Government Grade model** — OPEN.
- **Teacher Assignment** — OPEN / OUT OF SCOPE.
- **Arabic/English name representation** — not ratified.
- Subject tokens remain exactly `EN`/`FR`/`AR` (all pilot rows are English (`En-*`) or French (`Fr-*`) — no token beyond these is required by this dataset).

No new governance decision was **required** to complete this verification; no decision was ratified. Where a field cannot be mapped, it is marked UNRESOLVED and the registration would require manual review (Scenario D–F pattern blocks or defers rather than guessing).

## 10. Recommended next act

A **governance-only proposal: "MAS → EduNova Registration Import Mapping"** (PROPOSE ONLY, not an importer) that ratifies:
1. Program set → EduNova Programs, with **Curriculum (Default) → Level** definitions, including the CEFR (`A1/A2/B1/B2`) vs `Level N` normalization and which Levels are seeded per Program;
2. the historical-group rule (preserve `En-FF-A`-style codes as `legacy_source_code`; generate operational codes only with a Segment decision);
3. the gender transform (`M/F → MALE/FEMALE`) and source-identity preservation (`MAS-### → legacy_source_code`);
4. whether Arabic/English name fields should be added (NOT REPRESENTED today).

Only after that mapping is ratified should an import path be implemented (the E2E already proves the underlying Registration UX-01 workflow itself passes against isolated MAS-like data).

---

## Verification results summary

| Check | Result |
|---|---|
| Backend regression (full) | see below (exact counts appended at completion) |
| Frontend regression | 256 passed / 32 files; `tsc` clean |
| Ruff / Mypy | PASS (no findings/mypy issues introduced by this verification act; the 34 ruff findings are the pre-existing baseline in already-modified files) |
| Migration tests + PostgreSQL | PASS (D1 + Subject-token migrations verified up/down/up and applied; historical rows backfilled=NULL) |
| E2E scenarios (isolated) | 28/28 PASS |
| Production/historical data | UNCHANGED |
| Source Excel | UNTOUCHED |

**Git:** branch `feat/frontend-ux-01` · HEAD `b506d9d0ab37460da4a2221a9a9ec3d4d6631019` · staged NONE · commit NONE. This act created exactly one file (`verification/EDUNOVA_MAS_REGISTRATION_UX_01_E2E_VERIFICATION_REPORT.md`) and a temporary harness that was deleted; no code, migration, schema, or test source was changed.

---

## FINAL CLASSIFICATION

```
MAS → REGISTRATION UX-01 E2E:
    PASS WITH MANUAL REVIEW
```

The implemented Registration UX-01 workflow itself passes every E2E scenario and identifier check against isolated MAS-like data (28/28; `EN-K-L2-G01`, atomic/tenant-isolated sequences, immutability, historical preservation, `admission.subject_id == enrollment.subject_id`). It is **not** graded PASS because the real MAS rows cannot be loaded reliably end-to-end without a ratified **Program→Curriculum→Level import mapping** and a Segment decision per row (plus Arabic/English-name and Government-Grade fields are NOT REPRESENTED in the source). These are manual-review/unresolved items, not system failures — so the classification is **PASS WITH MANUAL REVIEW**, not BLOCKED.
