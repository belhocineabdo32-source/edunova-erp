# BCMP-007B — Documentation Corrective Report

| | |
|---|---|
| **Sprint** | BCMP-007B (Documentation Corrective — BCMP-007AR F-4 closure) |
| **Source of truth** | `verification/BCMP-007AR_CERTIFICATION_REVIEW.md`; ADR-034 (FROZEN); live OpenAPI |
| **Scope discipline** | Documentation only. No code, no tests, no migrations, no API, no runtime, no commits. |
| **Date** | 2026-08-04 |
| **Status** | **COMPLETE — READY FOR BCMP-007BR** |

---

## 1. Finding

**F-4 (from BCMP-007AR, LOW, documentation-only):**
`ADR_INDEX.md:82` — the living index summary of ADR-034 — still stated
**"OpenAPI grows 66 → 76 (10 new endpoints)"** while ADR-034 §16
(corrected at BCMP-007A) and the live runtime report **75 paths**.
The BCMP-007AR mission's consistency check ("ADR-034, ADR_INDEX,
PROJECT_STATUS, HANDOFF, CHANGELOG all consistently state OpenAPI 75
paths") failed on ADR_INDEX, blocking certification.

## 2. Evidence

| Item | Evidence (verified live) |
|---|---|
| ADR_INDEX stale figure | `ADR_INDEX.md:82`: "OpenAPI grows 66 → 76 (10 new endpoints)" — pre-correction approval-time figure in the living index |
| ADR-034 operative text | §16 roadmap row + exit criteria both state **66 → 75** (10 endpoints over 9 unique paths — GET+POST share `/assessments`; BCMP-007A INFO closure) |
| Runtime | `app.openapi()` = **75 paths** (9 unique assessment paths / 10 endpoints) — unchanged, read-only verification |
| Dated approval records (INFO-3) | `PROJECT_STATUS.yaml:166` "OpenAPI 66→76", `HANDOFF.md:11` "OpenAPI grows 66 → 76 (10 endpoints…)", `CHANGELOG.md:68` "OpenAPI 66 → 76 (10 endpoints)" — true at approval (2026-08-03), superseded by the 007A correction |

## 3. Fix

### 3.1 ADR_INDEX corrected (the finding)
`ADR_INDEX.md` §ADR-034 summary row:
> "OpenAPI grows 66 → 76 (10 new endpoints)"
→
> "OpenAPI grows **66 → 75** (10 new endpoints over 9 unique paths —
> GET+POST share `/assessments`; realized spec, corrected from the
> approval-time estimate at BCMP-007A)"

### 3.2 Historical records preserved (mission: "Do NOT rewrite history")
No approval record was rewritten. Per the BCMP-007AR recommendation
(INFO-3), a **short correction note** was appended to each of the three
dated records (history intact, clarification added):

| Record (dated) | Amendment |
|---|---|
| `PROJECT_STATUS.yaml:166` (ADR-034 APPROVED row) | "OpenAPI 66→76 **at approval (realized spec 66→75 — 10 endpoints over 9 unique paths, GET+POST share /assessments; corrected at BCMP-007A/007B)**" |
| `HANDOFF.md:11` (ADR-034 approval block) | "OpenAPI grows 66 → 76 (10 endpoints: …) **at approval — realized spec corrected to 66 → 75 at BCMP-007A (10 endpoints over 9 unique paths; GET+POST share `/assessments`; BCMP-007B note)**" |
| `CHANGELOG.md:68` ([10.43.0] ADR-034 entry) | "OpenAPI 66 → 76 (10 endpoints) **at approval — realized spec corrected to 66 → 75 at BCMP-007A (10 endpoints over 9 unique paths; GET+POST share `/assessments`; BCMP-007B note)**" |

### 3.3 State docs synchronized (documentation work only)
- `PROJECT_STATUS.yaml` — BCMP-007AR COMPLETED row (PASS WITH FINDINGS,
  F-4 recorded) + BCMP-007B COMPLETED row added; `next:` → BCMP-007BR.
- `HANDOFF.md` — BCMP-007B current-state block added above the 007A
  block; next-tasks table updated (007AR DONE / 007B DONE / **007BR
  NEXT**); footer line appended — the 007A footer record was **retained**
  (a momentary replacement during editing was restored; history intact).
- `CHANGELOG.md` — "### BCMP-007B — Documentation Corrective" section +
  "### Changed (BCMP-007B)" list inserted under [10.44.0].

## 4. Verification

| Check | Result |
|---|---|
| ADR-034 §16 (roadmap + exit criteria) | **75** — consistent ✓ |
| ADR_INDEX §ADR-034 summary | **75** — corrected, consistent ✓ |
| Live OpenAPI spec | **75 paths** (`app.openapi()`, runtime untouched) ✓ |
| Residual bare "66 → 76" (no correction note) in the 5 named docs | **0** — remaining 3 mentions are records of the finding itself (BCMP-007AR rows, "History preserved" bullet) ✓ |
| YAML validity | `PROJECT_STATUS.yaml` parses; `next[0]` = BCMP-007BR ✓ |
| Working tree | Documentation only: exactly 4 files touched by 007B — `ADR_INDEX.md`, `PROJECT_STATUS.yaml`, `HANDOFF.md`, `CHANGELOG.md` ✓ |

## 5. Regression

- **No runtime changes:** zero `.py` / schema / migration / API / seed /
  permission files touched by 007B (git-verified; the working tree's
  `.py` set is byte-for-byte the BCMP-007/007A changeset verified at
  BCMP-007AR).
- **No test changes:** test count identity preserved (2,204 — no test
  file modified; a full pytest re-run is unnecessary for a docs-only
  sprint and was not executed).
- **No DB operations.**
- **History intact:** the three dated approval records and the HANDOFF
  007A footer record retain their original approval-time statements with
  appended notes — no rewriting.

## 6. Remaining Findings

- **None.** F-4 closed; INFO-3 resolved by explicit decision (append
  notes, preserve history — per the mission's "short note rather than
  rewriting history" instruction).
- No new findings introduced (change surface = 4 documentation files).

---

## 7. Final Status

**BCMP-007B — COMPLETE.** All success criteria met:

- [x] ADR_INDEX corrected (66 → 75, with the reconciliation note)
- [x] Runtime unchanged (live OpenAPI = 75, verified read-only)
- [x] Documentation internally consistent (ADR-034 = ADR_INDEX = runtime = 75)
- [x] Historical records preserved with short clarification notes
- [x] Working tree contains documentation only

**Ready for BCMP-007BR — Focused Independent Review.**
