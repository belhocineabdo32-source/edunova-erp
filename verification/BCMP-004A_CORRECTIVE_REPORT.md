# BCMP-004A — Corrective Sprint Report (Program Domain Modernization)

| | |
|---|---|
| **Program** | Business Context Modernization |
| **Sprint** | BCMP-004A (CORRECTIVE — findings-only per BCMP-004R) |
| **Status** | **COMPLETE** — ready for BCMP-004AR independent focused review |
| **Source of truth** | `verification/BCMP-004R_CERTIFICATION_REVIEW.md` (findings F-1..F-3 only) |
| **Architecture baseline** | LOCKED (ADR-021, ADR-025..ADR-031 untouched) |
| **Commit under correction** | `168b338` (BCMP-004) — corrective applied on top, no commit yet |
| **Date** | 2026-08-03 |
| **Scope discipline** | Zero redesign · zero refactoring outside findings · zero new functionality · zero API changes · zero schema changes · zero migration changes |

---

## 1. Executive Summary

Three verified findings from BCMP-004R were resolved with the **minimal possible edits** (3 files touched: 1 line in `handlers.py`, 26 dead export tokens removed from `app/application/__init__.py`, 3 documentation corrections in the BCMP-004 implementation report). Every gate was re-run: **ruff clean (app/)**, **2,438 tests passed (identical regression)**, mypy 653 files clean, compileall OK, configure_mappers OK, **OpenAPI 61 paths (unchanged)**, **alembic single head `6c3e8f2a91b4` (unchanged)**.

One pre-existing, out-of-scope issue was discovered during verification (group-era dead `__all__` tokens break `import *` on `app.application`) — **documented, NOT fixed** (STOP rule; scope discipline; pre-dates BCMP-004, accepted at BCMP-003R as O-1).

---

## 2. Findings → Fix Matrix

| # | Severity (BCMP-004R) | Finding | Evidence (at review) | Fix applied | Verification |
|---|---|---|---|---|---|
| **F-1** | MEDIUM | `ruff check app/` fails — `E741 Ambiguous variable name: 'l'` in `ListLevelsHandler` | `ruff check app/` (0.15.22) → `Found 1 error` at `app/application/program/handlers.py:397` (`[_level_dto(l) for l in levels]`); parent `8e68460` clean → regression | **Variable renamed only** (`l` → `lvl`), logic untouched | `ruff check app/` → **All checks passed** (0 findings) |
| **F-2** | LOW | Forbidden ADR-031 §9 vocabulary persisted as dead `__all__` exports in `app/application/__init__.py` (imports stripped by BCMP-004, string tokens not); incl. `ActivateProgram*`, `ArchiveProgram*`, `RestoreProgram*`, `AddLevel*`, `RemoveLevel*`, `GetProgramLevels*`, `ListActivePrograms*`, `AssignBookPackage*`, `AssignAssessmentPlan*` | AST analysis: 22 undefined program/level names + 4 undefined `Assign*` tokens in `__all__`; all unimportable (no consumer) | **26 dead tokens removed** (22 program/level + 4 Assign*); zero runtime-path changes (none were importable) | AST re-analysis: **0 forbidden tokens, 0 program/level tokens** in `__all__`; full suite green → public runtime behavior unchanged |
| **F-3** | LOW | Implementation report inaccuracies: (a) §3 claims "backfill `school_id`, then server_default removed" — migration/live PG retain `server_default "''"` (BCMP-002/003 parity); (b) §8/§10 claim "ruff clean" / "two ruff items … fixed in-sprint" — false at HEAD (E741 present) | migration source `6c3e8f2a91b4` (`server_default=sa.text("''")`, no drop); live PG default `''::character varying`; live ruff run | Report corrected: §3 states server_default retained; §8 states clean-after-004A; §10 residual corrected with the E741 disposition | Corrections re-read; consistent with migration source + live PG + post-fix ruff state |

---

## 3. Evidence Log (live)

| # | Check | Command / method | Result |
|---|---|---|---|
| E-1 | F-1 site | `grep -n "_level_dto(l)\|for l in levels" app/application/program/handlers.py` | no matches (renamed) |
| E-2 | F-1 gate | `ruff check app/` (ruff 0.15.22) | **All checks passed** |
| E-3 | F-2 tokens | AST scan of `__all__` for the 9 forbidden families | **0 remaining** |
| E-4 | F-2 module surface | AST scan for undefined program/level `__all__` names | **0 remaining** |
| E-5 | Full regression | `pytest tests/ -q` | **2,438 passed, 0 failed** (65 pre-existing warnings) — identical to BCMP-004R baseline |
| E-6 | Types | `mypy app` | Success — 653 source files |
| E-7 | Bytecode | `compileall -q app/ tests/` | OK |
| E-8 | Mappers | `configure_mappers()` | OK |
| E-9 | API inventory | `app.openapi()['paths']` | **61 paths** (unchanged) |
| E-10 | Migrations | `alembic heads` / `branches` | single head `6c3e8f2a91b4`, no branches (unchanged) |
| E-11 | Scope | `git diff --stat` | 3 files: `__init__.py` (−26), `handlers.py` (±1 line), implementation report (+7/−4) — nothing else |

---

## 4. Regression

- Full suite: **2,438 passed / 0 failed** — byte-identical to the BCMP-004R re-run (2,438) and to the BCMP-004 certified baseline; no test was added, removed, or modified.
- Program suites unaffected: domain (27) / infra (31) / application (25) / API (37) / read_repository contracts all green inside the full run.
- OpenAPI: 61 paths — **no API-surface change** (corrective scope held).
- Alembic: single head unchanged — **no schema/migration change** (corrective scope held).

---

## 5. Remaining Findings / Discovered Issues

| # | Status | Issue | Disposition |
|---|---|---|---|
| — | Resolved | F-1 (ruff E741) · F-2 (forbidden `__all__` tokens) · F-3 (report inaccuracies) | all closed above |
| **N-1** | **Discovered — NOT fixed (STOP rule)** | `from app.application import *` raises `AttributeError` on pre-existing **group-era** dead `__all__` tokens (`ActivateGroupCommand`, `AssignSchedule*`, `AdjustCapacity*`, `TuitionHistoryEntryDTO`, … — 33 undefined names). Pre-dates BCMP-004 (verified present at parent `8e68460` and at BCMP-004R); zero consumers of `import *` in-tree (grep) → zero runtime impact. **Out of BCMP-004A scope** (not Program vocabulary; BCMP-003-era residue accepted at BCMP-003R O-1). | Documented here per the mission STOP rule; recommend a future hygiene BC (e.g., during TECH/roadmap cleanup) to purge all undefined `__all__` entries and add a package-export test |

---

## 6. Success Criteria

| Criterion | Result |
|---|---|
| F-1 resolved | ✅ (`l` → `lvl`; ruff green) |
| F-2 resolved | ✅ (0 forbidden / 0 program-level dead tokens in `__all__`) |
| F-3 resolved | ✅ (implementation report synchronized with migration source, live PG, and final ruff state) |
| Ruff clean | ✅ `All checks passed` |
| Regression unchanged | ✅ 2,438 passed / 0 failed (identical) |
| Mypy clean | ✅ 653 source files |
| Compileall clean | ✅ |
| Configure_mappers clean | ✅ |
| OpenAPI unchanged | ✅ 61 paths |
| Alembic unchanged | ✅ single head `6c3e8f2a91b4` |
| Documentation scope | ✅ only `verification/BCMP-004_IMPLEMENTATION_REPORT.md` edited (F-3); ADR-031, architecture docs, roadmap untouched |
| No new functionality / API / schema / migration changes | ✅ diff = 3 files, deletions + 1 rename only |

---

## 7. Final Status

**BCMP-004A — COMPLETE.**

All three BCMP-004R findings closed with minimal, evidence-verified edits; every gate green; regression identical; scope discipline held. The working tree carries exactly: the corrective diff (3 files) + the BCMP-004R review (untracked) + this report (untracked). **No commit performed** (commit-per-sprint belongs to the sprint owner; tree otherwise clean).

**Next:** `BCMP-004AR` — independent focused review (OGR-001) of this corrective; on PASS, BCMP-004 → CERTIFIED → BCMP-005 (Attendance B+C) Discovery.
