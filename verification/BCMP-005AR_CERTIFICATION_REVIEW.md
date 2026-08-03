# BCMP-005AR — Focused Independent Certification Review (Corrective Sprint)

| | |
|---|---|
| **Review** | BCMP-005AR (focused independent certification review — READ-ONLY) |
| **Subject** | BCMP-005A corrective sprint (findings F-2/F-3 of BCMP-005R, applied on top of the BCMP-005 changeset over `168b338`, uncommitted) |
| **Contract under review** | ADR-032 (APPROVED, FROZEN); BCMP-005R F-2/F-3 only — **no re-review of BCMP-005** |
| **Method** | Execution Standard §R: READ-ONLY, **trust nothing** — every BCMP-005A claim re-verified directly from live source (`git status`, `ruff`, `alembic`, pytest warning output) and re-executed gates; the BCMP-005R baseline (2,361 tests, 61 paths, single head `7b1e5d9c2a83`) independently re-confirmed |
| **Reviewer independence** | Zero source/test/migration/docs modifications during this review (only this report created). No commit performed — READ-ONLY. |
| **Runtime env** | Python 3.14.6 (`.venv`), ruff 0.15.22, pytest 9.1.1, mypy, SQLAlchemy 2.0.51 |
| **Date** | 2026-08-03 |
| **Verdict** | ✅ **PASS — BCMP-005 CERTIFIED** — F-2 and F-3 both CLOSED; 0 new findings (0 CRITICAL / 0 HIGH / 0 MEDIUM / 0 LOW); 2 INFO observations (non-blocking, pre-existing) |

---

## 1. Executive Summary

The corrective sprint was verified **directly from live source and re-executed
gates**, not from the corrective report or the implementation report.

**Scope confirmation (005A claim):** the corrective diff is documentation-only —
exactly 1 report edited (`verification/BCMP-005_IMPLEMENTATION_REPORT.md`,
net +5 lines: §8 G3/G6/G7 rows + gate note, §10 one line-number correction)
plus the new corrective report `BCMP-005A_CORRECTIVE_REPORT.md`. Zero files
under `backend/app/`, `backend/alembic/`, `backend/tests/`, `backend/scripts/`,
`docs/` altered by the corrective. Corrective scope discipline held (E-13/§6
"Success Criteria" verified by re-reading the diff record and the live tree).

**Findings closure (both verified live):**
- **F-2 CLOSED** — the implementation report §8 now carries the three missing
  gate statements, and each figure matches the live repository:
  - **G3** — untracked inventory row (17 BCMP-005 artifacts: migration
    `7b1e5d9c2a83` + 14 new `app/` files (8 domain + 6 infra) +
    `test_attendance_api.py` + ADR-032; `graphify-out/`; 6 verification docs)
    matches `git status --porcelain` entry-for-entry (E-002). The "24 at
    BCMP-005A verification" count is a correct point-in-time snapshot; the
    tree has since grown to 25 with the corrective report (and 26 with this
    review) — expected untracked verification-artifact accumulation (INFO 1).
    The historical review-time count "23" is consistent but not independently
    re-derivable (INFO 2).
  - **G6** — baseline statement matches live `ruff check tests/`: default
    select **11** findings (E741×7: `test_lessons_api.py`×3,
    `test_levels_api.py`×3, `test_program_repository.py`×1; E402×2:
    `test_attendance_api.py:77`, `test_programs_api.py:77`; E711×1:
    `test_concurrency_token.py:133`; F811×1: `test_programs_api.py:310`) —
    file/site level identical to the report; preview-inclusive (**F-06 family,
    `--preview`) **53** findings (B017×24, C408×20, RUF059×5, DTZ001×1,
    F811×1, RUF012×1, RUF015×1) — exact reproduction of the BCMP-005R count
    (E-008/E-009). None in BCMP-005 runtime code (all sites are test files).
  - **G7** — `alembic heads` → **single head `7b1e5d9c2a83`**; `alembic
    current` → **`7b1e5d9c2a83 (head)`** — current == head, dev PG
    (E-010; read-only commands only, per BCMP-005R F-1 lesson).
- **F-3 CLOSED** — the report §10 references `attendance.py:156`; pytest's
  live warning summary attributes the 422 `StarletteDeprecationWarning` to
  `app/api/v1/attendance.py:156` (`raise _fail(result)`) — the reference now
  matches the live source line exactly (E-004).

**Quality gates (re-executed live, this review):** ruff `app/` clean · **2,361
passed / 0 failed / 66 warnings** (byte-identical regression) · mypy 645 files
clean · compileall OK · configure_mappers OK · **OpenAPI 61 paths**
(unchanged) · **alembic single head, current == head** — all unchanged vs the
BCMP-005/005R certified state.

**Verdict:** both BCMP-005R findings closed with minimal, evidence-verified,
documentation-only edits; no new findings; no new MEDIUM/HIGH issues.
**PASS.** BCMP-005 is declared **CERTIFIED**; the stage-7 Commit is
recommended, then BCMP-006 Phase 0 Discovery (Admission). No additional
implementation.

---

## 2. Finding Closure Matrix (BCMP-005R → BCMP-005A → this review)

| # | Sev (005R) | Finding (verbatim summary) | Fix claimed (005A) | Independent verification (this review) | Status |
|---|---|---|---|---|---|
| **F-2** | LOW | Implementation report gate-completeness gaps: G3 untracked-files inventory, G6 full-tree `ruff tests/` statement (F-06 baseline), G7 `alembic current` check — omitted from §8 | §8 amended: G3 inventory row; G6 baseline row (default 11 / preview 53); G7 row with `heads` + `current`; note referencing `BCMP-005A_CORRECTIVE_REPORT.md` | G3: report inventory matches live `git status --porcelain` entry-for-entry (17 BCMP-005 artifacts + `graphify-out/` + 6 verification docs at 005A; 25 now = + the corrective report itself). G6: `ruff check tests/` = 11 findings, sites/rules identical to the report; `--preview` = 53, exact reproduction of the BCMP-005R count. G7: `alembic heads` = `alembic current` = `7b1e5d9c2a83` (current == head). | ✅ **CLOSED** |
| **F-3** | LOW | Report §10 cites `attendance.py:159`; the 422 StarletteDeprecationWarning is emitted at `attendance.py:156` (3-line shift from the final `TypeVar` removal) | §10 bullet corrected `159` → `156` | Report now cites `app/api/v1/attendance.py:156`; pytest warning summary of `tests/api/business/test_attendance_api.py` reports `attendance.py:156: StarletteDeprecationWarning` ('HTTP_422_UNPROCESSABLE_ENTITY' deprecated); live source line 156 = `raise _fail(result)` — the exact line the warning attributes to. | ✅ **CLOSED** |

---

## 3. Evidence Log (live, this review — trust nothing)

| # | Check | Command / method | Result |
|---|---|---|---|
| E-001 | F-3 report reference | `grep -n "attendance.py:15" verification/BCMP-005_IMPLEMENTATION_REPORT.md` | line 272: `attendance.py:156` ✓ (was `:159` pre-005A) |
| E-002 | F-3 ground truth (warning site) | `pytest tests/api/business/test_attendance_api.py -q --no-header` | warning summary: `app\api\v1\attendance.py:156: StarletteDeprecationWarning: 'HTTP_422_UNPROCESSABLE_ENTITY' is deprecated...` ✓ |
| E-003 | F-3 source line | `sed -n '154,157p' backend/app/api/v1/attendance.py` | line 156 = `raise _fail(result)` — the line cited by the warning ✓ |
| E-004 | F-2 G3 live inventory | `git status --porcelain \| grep "^??"` | 25 untracked entries: 17 BCMP-005 artifacts (1 migration `7b1e5d9c2a83`, 14 `app/` new files — 8 `domains/` + 6 `infrastructure/`, `test_attendance_api.py`, `ADR-032`), `graphify-out/` (generated), 7 verification docs (6 at 005A + `BCMP-005A_CORRECTIVE_REPORT.md`) ✓ matches report claims entry-for-entry (at-005A snapshot) |
| E-005 | G7 live | `alembic heads` / `alembic current` (dev PG, read-only) | heads → `7b1e5d9c2a83 (head)`; current → `7b1e5d9c2a83 (head)` — **current == head** ✓ |
| E-006 | G3 bucket arithmetic | live count of `??` entries by class | migration 1 + domain 8 + infra 6 + test 1 + ADR 1 = **17** BCMP-005 artifacts ✓; `graphify-out/` 1 ✓; verification docs 7 (6 at 005A) ✓ |
| E-007 | G6 default baseline | `ruff check tests/` (ruff 0.15.22, repo `ruff.toml`) | **11 findings**: E741×7, E402×2, E711×1, F811×1 — sites: `test_lessons_api.py:260/414/415`, `test_levels_api.py:206/335/336`, `test_program_repository.py:254`, `test_attendance_api.py:77`, `test_programs_api.py:77`, `test_concurrency_token.py:133`, `test_programs_api.py:310` — identical to §8 G6 row ✓ |
| E-008 | G6 preview-inclusive | `ruff check tests/ --preview` | **53 findings** — B017×24, C408×20, RUF059×5, DTZ001×1, F811×1, RUF012×1, RUF015×1 — exact reproduction of the BCMP-005R count ✓ |
| E-009 | G6 "none in BCMP-005 runtime" | sites of E-007/E-008 greps | all 11+53 findings in `tests/` only; 0 hits in `app/` ✓ |
| E-010 | Full regression | `pytest tests/ -q` | **2,361 passed, 0 failed, 66 warnings** — identical to BCMP-005R re-run ✓ |
| E-011 | Lint gate | `ruff check app/` | **All checks passed** ✓ |
| E-012 | Types | `mypy app` | Success — 645 source files ✓ |
| E-013 | Bytecode | `compileall -q app/ tests/` | OK ✓ |
| E-014 | Mappers | `configure_mappers()` | OK ✓ |
| E-015 | API inventory | `app.openapi()['paths']` | **61 paths** (unchanged) ✓ |
| E-016 | Review scope | `git status --porcelain` | only BCMP-005-chain tracked modifications; this review made **zero** edits; new status = the report itself (untracked) |

---

## 4. Quality Gates (re-executed live, this review)

| Gate | Result | vs BCMP-005R |
|---|---|---|
| Full suite | **2,361 passed / 0 failed / 66 warnings** | identical |
| ruff `app/` | **All checks passed** | identical |
| ruff `tests/` | 11 (default select) / 53 (preview-inclusive) — F-06-tracked, out of gate | identical (baseline now recorded in §8 G6) |
| mypy `app/` | Success — 645 source files | identical |
| compileall | OK | identical |
| configure_mappers | OK | identical |
| OpenAPI | **61 paths** | identical |
| Alembic | single head = current = `7b1e5d9c2a83` | identical |

---

## 5. Remaining Issues (INFO only — non-blocking)

| # | INFO | Observation | Disposition |
|---|---|---|---|
| I-1 | G3 point-in-time count | Untracked entries grew 24 (at 005A) → 25 (corrective report) → 26 (this review). The implementation report's G3 row states the count "at BCMP-005A verification" — accurate; the growth is untracked verification artifacts accumulating until the stage-7 commit. | no action; folded into the stage-7 commit sweep (BCMP-005R I-2/I-4 family) |
| I-2 | Historical review-time count "23" (BCMP-005R) | Not independently re-derivable; consistent with 24-at-005A (the BCMP-005R artifact itself was in-flight at counting). | no action; historical |
| I-3 | Carried INFO from BCMP-005R (I-1 initial-migration PG-enum downgrade defect; I-2 multi-sprint uncommitted tree; I-3 dev-script latent defects; I-4 `graphify-out/` residue) | Unchanged; out of this focused scope. | carried to owning workstreams (INFO per mission) |
| I-4 | Default-select E402 at `test_attendance_api.py:77` (new BCMP-005 test file) | Present under the repo-default select; **not** present in the BCMP-005R 53-count invocation (`--preview`), so "none in BCMP-005 files" holds for that count. Correctly documented in 005A R-1; tests are out-of-lint-gate per F-006 practice. | tracked in G6 baseline; not a finding |

---

## 6. Final Verdict

**PASS — BCMP-005 CERTIFIED.**

- **F-2 CLOSED** — report §2 (now §8 G3/G6/G7) verified live: G3 inventory
  matches the untracked tree entry-for-entry; G6 baseline exactly reproduces
  both ruff counts (11 default / 53 preview) with identical file sites and
  rule breakdowns; G7 `alembic current == head` confirmed.
- **F-3 CLOSED** — report reference `attendance.py:156` matches the live
  pytest warning attribution and the live source line.
- **0 new findings** (0 CRITICAL / 0 HIGH / 0 MEDIUM / 0 LOW); 2 INFO
  observations (I-1/I-2) plus carried pre-existing INFO (I-3/I-4) — none
  blocking.
- **Quality gates unchanged**: 2,361 passed / 0 failed / 66 warnings; ruff
  clean; mypy 645 clean; compileall + configure_mappers OK; OpenAPI 61 paths;
  alembic single head with current == head.
- **Scope discipline held**: documentation-only corrective; zero runtime /
  schema / migration / API / test / script changes.

**On PASS — declare:**

1. **BCMP-005 = CERTIFIED** (Attendance Domain Modernization per ADR-032).
2. **Recommend the stage-7 Commit** (standard §0/§7) — sweeping the BCMP-005
   changeset + BCMP-005A corrective + this review's artifacts into the
   sprint commit (also absorbing the pre-existing 004A/AR residue per
   BCMP-005R I-2).
3. **Next: BCMP-006 Phase 0 Discovery (Admission)** — per ADR-028 roadmap,
   BC B greenfield (new DI analysis only; no implementation).

*Reviewer note: every claim above was produced by re-execution during this
focused review — the corrective and implementation reports were used only as
assertion lists to verify; the BCMP-005 implementation itself was not
re-reviewed (mission scope: F-2/F-3 only).*