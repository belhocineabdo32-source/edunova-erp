# BCMP-005A — Corrective Sprint Report (Attendance Domain Modernization)

| | |
|---|---|
| **Program** | Business Context Modernization |
| **Sprint** | BCMP-005A (CORRECTIVE — verified findings only, per BCMP-005R) |
| **Status** | **COMPLETE** — ready for BCMP-005AR independent focused review |
| **Source of truth** | `verification/BCMP-005R_CERTIFICATION_REVIEW.md` (F-2, F-3, G3, G6, G7 only) |
| **Architecture baseline** | LOCKED (ADR-032 FROZEN; ADR-021/025..031 untouched) |
| **Changeset under correction** | BCMP-005 changeset on top of `168b338` (BCMP-004 cert state) — no commit yet (standard §7) |
| **Date** | 2026-08-03 |
| **Scope discipline** | Zero redesign · zero new functionality · zero runtime changes · zero schema changes · zero migration changes · zero API changes · zero test changes · zero developer-script changes — **documentation only** |

---

## 1. Executive Summary

BCMP-005R certified the BCMP-005 implementation as **PASS WITH FINDINGS** — no
implementation defect, no contract drift, no ADR deviation. The two LOW
documentation findings (F-2 gate-completeness G3/G6/G7, F-3 line-number drift)
were resolved with **documentation-only edits to exactly one report**
(`verification/BCMP-005_IMPLEMENTATION_REPORT.md` §8 + §10) plus this
corrective report. Every quality gate was re-executed and is **unchanged**:
**2,361 passed / 0 failed / 66 warnings** (identical regression), ruff `app/`
clean, mypy 645 files clean, compileall OK, configure_mappers OK, **OpenAPI 61
paths**, **alembic single head `7b1e5d9c2a83` with `current` = head**.

All review-verified numbers re-hold. The BCMP-005R "53 pre-existing test-lint
errors" figure was re-derived exactly (`ruff check tests/ --preview` — the
F-06-family preview rules); the repo-default select reports 11. Both baselines
are now recorded in the implementation report (F-2 G6 closure) with the F-06
tracking discipline (tests out-of-lint-gate; tracked, not fixed).

---

## 2. Findings → Fix Matrix

| # | Severity (BCMP-005R) | Finding | Evidence (at review) | Fix applied | Verification |
|---|---|---|---|---|---|
| **F-2** | LOW | Implementation report gate-completeness gaps: G3 untracked inventory, G6 full-tree `ruff tests/` statement, G7 `alembic current` omitted from §8 (G1/G5/G8 covered) | §8 table lacked G3/G6/G7 rows; 23 untracked files existed at review (incl. `graphify-out/`); no F-06-style baseline recorded; only `alembic heads` printed | §8 amended: G3 inventory row, G6 baseline row (default select 11 / preview-inclusive 53, both measured), G7 row with `heads` + `current`; note referencing this report | Rows re-read; every figure in them re-measured live (§3) |
| **F-3** | LOW | Report §10 cites `attendance.py:159` for the 422 StarletteDeprecationWarning; the warning is emitted at `attendance.py:156` (3-line shift from the final `TypeVar` removal) | pytest warning summary at review showed `attendance.py:156` | §10 bullet corrected `159` → `156`; nothing else changed (all other report numbers re-verified accurate by BCMP-005R) | Re-run of the attendance API suite reproduces `attendance.py:156: StarletteDeprecationWarning` (E-1) |

---

## 3. Evidence Log (live, re-executed during BCMP-005A)

| # | Check | Command / method | Result |
|---|---|---|---|
| E-1 | F-3 site (ground truth) | `pytest tests/api/business/test_attendance_api.py -q -W "error::DeprecationWarning"` | warning summary: `app/api/v1/attendance.py:156: StarletteDeprecationWarning: 'HTTP_422_UNPROCESSABLE_ENTITY' is deprecated...` — matches the corrected reference |
| E-2 | F-3 fix | `grep -n "attendance.py:15" verification/BCMP-005_IMPLEMENTATION_REPORT.md` | `attendance.py:156` (was `:159`); no other §10 change |
| E-3 | G3 inventory | `git status --porcelain` | **24 untracked entries** at verification: 17 BCMP-005 artifacts (migration `7b1e5d9c2a83`, 14 new `app/` files — 8 domain + 6 infra, `tests/api/business/test_attendance_api.py`, `ADR-032`), `graphify-out/` (generated, never tracked), 6 `verification/` docs (BCMP-004A/AR residue ×3 + BCMP-005 Discovery/005R/Implementation). Review-time count 23 (review artifacts in-flight). No unexpected runtime files. |
| E-4 | G6 default select | `ruff check tests/` (repo `ruff.toml`, ruff 0.15.22) | **11 findings**: E741×7 (`test_lessons_api.py`×3, `test_levels_api.py`×3, `test_program_repository.py`×1), E402×2 (`test_attendance_api.py:77`, `test_programs_api.py:77`), E711×1 (`test_concurrency_token.py:133`), F811×1 (`test_programs_api.py:310`) — all pre-existing pattern; 1 E402 in the new attendance test file mirrors the `test_groups_api` import convention |
| E-5 | G6 preview-inclusive (F-06 family) | `ruff check tests/ --preview` | **53 findings** — B017×24, C408×20, RUF059×5, DTZ001×1, F811×1, RUF012×1, RUF015×1, dominated by identity (36) + shared-kernel (5) + programs/levels (5) test files — **exact reproduction of the BCMP-005R F-2 count**; none in BCMP-005 runtime files |
| E-6 | G7 | `alembic heads` / `alembic current` (dev PG) | heads → `7b1e5d9c2a83 (head)`; current → `7b1e5d9c2a83 (head)` — single head, DB at head (read-only; no roundtrip executed per F-1 lesson) |
| E-7 | Full regression | `pytest tests/ -q` | **2,361 passed, 0 failed, 66 warnings** — byte-identical to BCMP-005R re-run |
| E-8 | Lint gate | `ruff check app/` | **All checks passed** |
| E-9 | Types | `mypy app` | Success — 645 source files |
| E-10 | Bytecode | `compileall -q app/ tests/` | OK |
| E-11 | Mappers | `configure_mappers()` | OK |
| E-12 | API inventory | `app.openapi()['paths']` | **61 paths** (unchanged) |
| E-13 | Scope | edit record vs pre-005A tree | exactly 1 file modified (`BCMP-005_IMPLEMENTATION_REPORT.md`, net +5 lines: §8 G3/G6/G7 rows + gate note, §10 one line-number correction) + this report (new); zero code/test/schema/migration/API changes |

---

## 4. Regression

- Full suite: **2,361 passed / 0 failed / 66 warnings** — identical to the
  BCMP-005R certification re-run (2,361/66) and to the BCMP-005 implemented
  state; no test was added, removed, or modified.
- ruff `app/`: clean (unchanged). mypy: 645 files clean (unchanged).
  compileall + configure_mappers: OK (unchanged).
- OpenAPI: **61 paths** — no API-surface change (corrective scope held).
- Alembic: single head `7b1e5d9c2a83`, `current` = head — no schema/migration
  change (corrective scope held).
- The corrective diff is documentation-only: the implementation report gained
  the G3/G6/G7 gate statements and the F-3 line correction; no byte of
  runtime, test, schema, or migration code changed.

---

## 5. Remaining Findings / Discovered Issues

| # | Status | Issue | Disposition |
|---|---|---|---|
| — | Resolved | F-2 (G3/G6/G7 gate statements) · F-3 (line-number precision) | closed above |
| **R-1** | **Observed — NOT fixed (tests frozen)** | Under the repo-default select, `test_attendance_api.py:77` (new BCMP-005 test file) carries E402 (`from tests.api.business.test_groups_api import ...` after module-level fixtures) — same pattern whose `# noqa: E402` was stripped from `test_programs_api.py` by the BCMP-004A import normalizations. Not present in the review's 53-count invocation (`--preview` select does not report E402), so BCMP-005R's "none in BCMP-005 files" holds for its count; recorded here for completeness. | Tracked in the G6 baseline row; out of scope (mission freezes tests; F-06 practice: test lint findings tracked, not fixed) |
| **R-2** | Reconciled | BCMP-005R counted 53 test-lint findings; the repo-default `ruff check tests/` reports 11. The 53 is reproduced exactly with `--preview` (F-06-family rules B017/C408/RUF059/…); the two baselines are now both recorded in §8 G6. No discrepancy remains. | documented |
| **R-3** | Carried (INFO, out of scope) | BCMP-005R INFO items I-1 (initial migration `ff5db1e83255` downgrade leaves PG enum types — historical, pre-dates BCMP-005), I-2 (multi-sprint uncommitted tree — stage-7 commit sweep), I-3 (dev-script latent defects), I-4 (`graphify-out/` untracked residue) | explicitly out of scope per mission ("Do NOT fix INFO items"); unchanged; recommendations carried to their owning workstreams |
| **R-4** | Recommendation | BCMP-005R F-1 process recommendation: pin review migration roundtrips to throwaway databases by construction (dedicated review ini / `alembic -c` override) so the F-1 dev-PG incident cannot recur | process item for BCMP-005AR harness — not a documentation corrective; recorded here as carried forward. During BCMP-005A only read-only alembic commands (`heads`, `current`) were executed against dev PG |

---

## 6. Success Criteria

| Criterion | Result |
|---|---|
| F-2 closed | ✅ G3 inventory, G6 baseline, G7 current added to implementation report §8 |
| F-3 closed | ✅ `attendance.py:159` → `attendance.py:156`, verified against live warning output |
| No runtime changes | ✅ diff = documentation only (1 file modified, net +5 lines; §10 correction in place) |
| No schema changes | ✅ alembic single head, `current` = head, unchanged |
| No migration changes | ✅ no migration file touched |
| No API changes | ✅ OpenAPI 61 paths |
| Quality gates unchanged | ✅ 2,361 passed / 0 failed / 66 warnings; ruff `app/` clean; mypy 645; compileall OK; configure_mappers OK |
| Documentation scope | ✅ only `verification/BCMP-005_IMPLEMENTATION_REPORT.md` edited (F-2/F-3); this report created; ADR-032 and all architecture docs untouched |

---

## 7. Final Status

**BCMP-005A — COMPLETE.**

Both verified documentation findings from BCMP-005R (F-2, F-3) are closed with
minimal, evidence-verified, documentation-only edits; all quality gates
re-executed and unchanged; regression identical (2,361/0/66); scope discipline
held (zero runtime/schema/migration/API/test changes). The working tree
carries exactly: the BCMP-005 changeset + the BCMP-005A corrective
(1 modified report, 1 new report) + the review artifacts. **No commit
performed** (commit-per-sprint belongs to the sprint owner, standard §7).

**Next:** `BCMP-005AR` — independent focused review (F-2/F-3 closure); on
PASS, BCMP-005 → CERTIFIED → stage-7 Commit → **BCMP-006 Discovery**
(Admission, B greenfield per ADR-028 roadmap).
