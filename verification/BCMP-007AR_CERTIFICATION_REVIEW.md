# BCMP-007AR — Focused Independent Certification Review

| | |
|---|---|
| **Program** | Business Context Modernization Program |
| **Sprint** | BCMP-007AR (Focused Independent Review — verification of BCMP-007R finding closure) |
| **Business Context** | Assessment (BCMP-007 / ADR-034) |
| **Mode** | **READ-ONLY** — no implementation, no fixes, no commits; one artifact only |
| **Sources of truth** | `verification/BCMP-007R_CERTIFICATION_REVIEW.md` · ADR-034 (FROZEN) · live repository · live PostgreSQL |
| **Date** | 2026-08-04 |
| **Verdict** | **PASS WITH FINDINGS** (1 × LOW, documentation-only) — certification NOT granted; BCMP-007B recommended |

---

## 1. Executive Summary

BCMP-007AR re-verified, from live source, tests, live PostgreSQL, alembic,
and the governance documents, the closure of the four BCMP-007R items
(F-1 LOW, F-2 MEDIUM, F-3 MEDIUM, INFO). **Evidence findings:**

- **F-1 (lifecycle → 409) — CLOSED.** Source chain verified:
  `InvalidAssessmentStateError` → `Failure(code="CONFLICT")` in
  `app/application/assessment/handlers.py::_handle_domain_error`; router
  `app/api/v1/assessment.py::_fail` maps `CONFLICT` → HTTP 409 and
  `VALIDATION` → HTTP 400; `ConflictError` → 409 retained (line 203).
  Validation failures remain 400 (roster ≥ 1, unknown student, note
  bound — application tests assert `VALIDATION` at lines 283/501/565;
  API `test_unknown_student_result_400` asserts 400). The three lifecycle
  tests assert 409 (`test_published_is_terminal_409`, 
  `test_complete_from_scheduled_409`, `test_result_blocked_after_publish_409`).
  ADR-034 §5.5 item 5 / §16 ("lifecycle 409") both satisfied.
- **F-2 (read_repository contract) — CLOSED.** Exactly one registration
  `("assessment", AssessmentRepository, Assessment, AssessmentId)` at
  `tests/domains/shared/test_read_repository.py:298` with imports at
  lines 20–22, alphabetically placed (admission → **assessment** →
  attendance). No duplicates. ADR-034 §14 requirement ("remove island
  entry at retirement (−1); **re-add** production-anchored ...
  (BCMP-003/004/005/006 precedent)") met verbatim — production-anchored
  `AssessmentId` (not the island's `str`). File: 77 passed (+4 cases).
- **F-3 (dev-DB documentation) — CLOSED.** All four docs reference
  `b5f9d3e7c1a2` (PROJECT_STATUS 2×, HANDOFF 5×, CHANGELOG 5×,
  implementation report 8×). Zero residual false `7b1e5d9c2a83` claims:
  remaining mentions are corrective records quoting the correction
  (HANDOFF footer, CHANGELOG F-3 bullet, implementation-report
  reconciliation note), the Discovery-time fact (CHANGELOG STOP-GATE
  entry — true before the migration), and BCMP-006/005 historical
  records (independently true). Live `alembic current` = `b5f9d3e7c1a2`
  (dev DB at head) — matches the documentation.
- **INFO (OpenAPI 75) — PARTIALLY CLOSED → NEW LOW FINDING (F-4).**
  Runtime OpenAPI = **75 paths** (9 unique assessment paths / 10
  endpoints). ADR-034 §16 (roadmap row + exit criteria) = 75 with the
  reconciliation note; PROJECT_STATUS/HANDOFF/CHANGELOG state records =
  75. **However `ADR_INDEX.md:82` still states "OpenAPI grows 66 → 76
  (10 new endpoints)"** — a living index summary that now contradicts the
  ADR it indexes; the mission's explicit consistency check ("ADR-034,
  ADR_INDEX, PROJECT_STATUS, HANDOFF, CHANGELOG **all** consistently
  state OpenAPI 75 paths") fails on ADR_INDEX. Three dated approval
  records (PROJECT_STATUS:166, HANDOFF:11, CHANGELOG:68) also retain
  "66 → 76" — true at approval (2026-08-03) and defensible as records of
  the approval state, but flagged for explicit resolution (INFO-3).
- **Quality gates — identical to BCMP-007A.** pytest **2,204/0**
  (289 warnings); ruff app clean, tests = frozen 11-site baseline (0
  assessment sites); mypy 591; compileall + configure_mappers OK;
  OpenAPI 75; alembic single head `b5f9d3e7c1a2`, current==head.
- **Scope audit — clean.** 39 M / 55 D / 12 ?? at ``3706896``: 0
  modified files outside the allowed set, 0 deletions outside the island
  directories, `app/repositories/*` frozen readers untouched; the only
  non-assessment diffs are `main.py` (+2 router mount), 
  `seed_identity_roles.py` (+13 = 5 assessment permission codes),
  `app/application/__init__.py` (−66 export-block strip) — all BCMP-007
  scope. No API/schema/migration/domain/repository/runtime/permission/
  seed changes beyond BCMP-007 implementation + BCMP-007A closures.

**Certification decision:** BCMP-007R's three findings + INFO are
substantively closed, and every quality gate is identical to the
BCMP-007A record. One new LOW documentation inconsistency (ADR_INDEX)
— in a document explicitly named by the mission — prevents a clean
PASS. **Verdict: PASS WITH FINDINGS. BCMP-007 NOT certified.**
Recommend **BCMP-007B** (docs-only micro-corrective; ~3–4 one-line
edits), then **BCMP-007BR** focused review, then the stage-7 commit,
then BCMP-008 Phase 0 Discovery.

---

## 2. Finding Closure Matrix

| BCMP-007R item | Severity | Verification evidence | Status |
|---|---|---|---|
| F-1 — lifecycle 400 vs ADR 409 | LOW | `handlers.py` split mapping (source); `_fail` 409/400 map; ConflictError→409; 3 API tests assert 409, `test_unknown_student_result_400` asserts 400; app tests CONFLICT at 343/532, VALIDATION at 283/501/565; suites 29/29 + 29/29 + 32/32 | **CLOSED** |
| F-2 — read_repository entry not re-added | MEDIUM | single row line 298 + imports 20–22, no duplicates; ADR-034 §14 verbatim; file 77 passed (+4) | **CLOSED** |
| F-3 — dev-DB docs claim "untouched" | MEDIUM | all 4 docs cite `b5f9d3e7c1a2`; zero residual false claims; live current==`b5f9d3e7c1a2` | **CLOSED** |
| INFO — OpenAPI "76" estimate | — | runtime = 75; ADR-034 §16 = 75; state records = 75; **ADR_INDEX:82 = 76 → F-4 (LOW)**; dated approval records 76 → INFO-3 | **PARTIAL → F-4** |

### F-1 verbatim verification (source)
`handlers.py` (verified by read):
```python
if isinstance(e, InvalidAssessmentStateError):
    # ADR-034 §5.5 item 5 / §16 ... state conflicts: 409
    return Failure(code="CONFLICT", message=str(e))
if isinstance(e, (InvalidAssessmentConfigurationError,
                  InvalidAssessmentResultError)):
    return Failure(code="VALIDATION", message=str(e))
```
`assessment.py` (verified): `code == "CONFLICT"` → `HTTP_409_CONFLICT`;
`code == "VALIDATION"` → `HTTP_400_BAD_REQUEST`; `code == "INVALID_STATE"`
→ 422; `code == "NOT_FOUND"` → 404; `ConflictError` → 409.
Validation semantics unchanged: roster ≥ 1, unknown student, note
≤ 2000, PASS|FAIL token → 400; level↔program pairing → 422.

---

## 3. Quality Gates (re-run independently)

| Gate | Command | Result (this review) | BCMP-007A record | Match |
|---|---|---|---|---|
| G1 pytest | `pytest -q` | **2,204 passed / 0 failed** (289 warnings, 71s) | 2,204 / 0 | ✅ |
| G2 ruff | `ruff check app/`; `ruff check tests/` | **All checks passed**; tests = **11 findings, 0 assessment** (frozen 11-site baseline: E741×7, E402×2, F811×1, E711×1) | identical | ✅ |
| G3 mypy | `mypy app` | **Success — 591 source files** | 591 | ✅ |
| G4 compile/configure | `py_compile` (changed modules) + `configure_mappers()` | PASS | PASS | ✅ |
| G5 OpenAPI | live `app.openapi()` | **75 paths** (9 unique assessment paths / 10 endpoints) | 75 | ✅ |
| G6 alembic | `alembic heads`; `alembic current` (read-only) | single head **`b5f9d3e7c1a2`**; dev current == head | same | ✅ |
| Test-count identity | arithmetic | 2,204 = 2,279−130−73−4+4+21+107 | exact | ✅ |

Targeted suites (all green): domains/assessment 29, application/assessment
29, infrastructure/assessment 17, api/business/test_assessment_api 32,
domains/shared/test_read_repository 77 (F-2 +4 realized).

---

## 4. Scope Audit

Working tree vs `3706896` (git status): **39 M / 55 D / 12 ??**
(12 ?? = 5 verification reports incl. this one + new assessment sources
+ ADR-034 + `graphify-out/` untracked tool output — established INFO).

| Check | Result |
|---|---|
| Modified files outside allowed set (assessment + shared test + docs + seed + main.py + application/__init__) | **0** |
| Deleted files outside island dirs (`domains/application/infrastructure .../assessment`, island tests) | **0** |
| `app/repositories/*` (frozen readers) | untouched (**0** changes) |
| `main.py` | +2 lines (assessment router mount — BCMP-007 scope) |
| `scripts/seed_identity_roles.py` | +13 lines (`assessment.view/create/update/grade/result` — 5 codes, no delete; BCMP-007 scope) |
| `app/application/__init__.py` | −66 lines (island export block strip, `__all__` 95→63; BCMP-007 scope) |
| Migrations | 1 new (`b5f9d3e7c1a2`, BCMP-007) + island versions retired; no other migration touched |
| API/schema/domain/repository/runtime | only `assessment.py` docstring (F-1) + `handlers.py` mapping (F-1) beyond greenfield implementation |
| Changes beyond BCMP-007A scope | **None** |

---

## 5. Remaining Findings

### F-4 (NEW — LOW, documentation-only)
**`ADR_INDEX.md:82` states "OpenAPI grows 66 → 76 (10 new endpoints)"**
in its ADR-034 summary row while ADR-034 §16 (roadmap + exit criteria,
corrected at BCMP-007A) and every state record state **75**. ADR_INDEX
is a living index — its ADR-034 summary should mirror the corrected ADR;
the mission's INFO consistency check ("ADR-034, ADR_INDEX, PROJECT_STATUS,
HANDOFF, CHANGELOG all consistently state OpenAPI 75 paths") **fails on
ADR_INDEX**. Documentation-only; no runtime impact. BCMP-007A corrected
the ADR's own §16 but did not update the index row.

### INFO-3 (residual "66 → 76" in dated approval records)
`PROJECT_STATUS.yaml:166`, `HANDOFF.md:11`, `CHANGELOG.md:68` carry
"OpenAPI 66 → 76" inside their ADR-034 **approval records** (dated
2026-08-03) — true at approval, superseded by the BCMP-007A correction.
Per the F-3 historical-record precedent (BCMP-006/005 "untouched"
records left intact) these may stand, but the mission's consistency
wording covers them: **BCMP-007B should decide explicitly** — either
amend to "66 → 75 (10 endpoints over 9 unique paths; corrected at
BCMP-007A)" or annotate "later corrected to 75 (BCMP-007A)".

---

## 6. Final Verdict

**PASS WITH FINDINGS.**

- All substantive BCMP-007R closures (F-1, F-2, F-3) are verified closed:
  source, tests, and live environment all match the BCMP-007A record.
- Runtime OpenAPI = 75; ADR-034 §16 = 75; state records = 75.
- One new **LOW**, documentation-only inconsistency (F-4: ADR_INDEX:82
  stale "66 → 76") plus a documentation-consistency note (INFO-3: three
  dated approval records) — both fixable in a docs-only micro-sprint.
- The BCMP Execution Standard permits LOW findings to proceed, but
  certification discipline (007R→007A→007AR precedent) requires a clean
  review for certification. The mission names ADR_INDEX explicitly in
  the INFO verification; that item did not pass.

**BCMP-007: NOT CERTIFIED.**

## 7. Recommendation

1. **BCMP-007B** — documentation-only corrective sprint (no runtime, no
   tests, no DB): amend `ADR_INDEX.md:82` to "OpenAPI 66 → 75 (10
   endpoints over 9 unique paths — GET+POST share `/assessments`;
   corrected at BCMP-007A)"; explicitly resolve INFO-3 (amend or
   annotate the three dated approval records); update
   `BCMP-007A_CORRECTIVE_REPORT.md` F-3/INFO deltas (ADR_INDEX was not
   covered by 007A's INFO closure); produce
   `verification/BCMP-007B_CORRECTIVE_REPORT.md`.
2. **BCMP-007BR** — focused review of BCMP-007B (expectation: PASS).
3. **Stage-7 commit** — the combined BCMP-007+007A+007B changeset
   (clean-tree entry).
4. **BCMP-008 Phase 0 Discovery** — per the ADR-028 roadmap (R-7
   adjacent islands: assessment layer, finance GroupPriceSet).