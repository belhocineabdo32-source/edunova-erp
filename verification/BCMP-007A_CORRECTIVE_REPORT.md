# BCMP-007A — Corrective Sprint Report: Assessment Domain Modernization

| | |
|---|---|
| **Sprint** | BCMP-007A (Corrective — findings closure only) |
| **Source of truth** | `verification/BCMP-007R_CERTIFICATION_REVIEW.md`; ADR-034 (FROZEN) |
| **Scope discipline** | Resolved ONLY F-1/F-2/F-3 + the OpenAPI INFO. No redesign, no features, no API redesign, no schema/migration changes, no business-logic changes, no architecture changes, no performance refactors, no DB operations. |
| **Date** | 2026-08-04 |
| **Status** | **COMPLETE — READY FOR BCMP-007AR** |

---

## 1. Finding Closure Matrix

| Finding | Severity | Fix | Verification | Status |
|---|---|---|---|---|
| F-1 — lifecycle `InvalidAssessmentStateError` mapped to 400; ADR-034 §§5.5/16 specify 409 | LOW | ADR is authoritative → aligned implementation to ADR: `_handle_domain_error` maps `InvalidAssessmentStateError` → `Failure(code="CONFLICT")` → HTTP 409; validation errors unchanged (400) | `test_published_is_terminal_409`, `test_complete_from_scheduled_409`, `test_result_blocked_after_publish_409` (API), `test_complete_from_scheduled_is_conflict` (application) — all green; full suite 2,204/0 | **CLOSED** |
| F-2 — `read_repository` contract entry removed, not re-added (ADR-034 §14: "re-add production-anchored `AssessmentRepository` entries after rebuild (BCMP-003/004/005/006 precedent)") | MEDIUM | Re-added `("assessment", AssessmentRepository, Assessment, AssessmentId)` to `REPOSITORY_CONTRACTS` + imports (`Assessment`, `AssessmentId`, `AssessmentRepository`) | File: 77 passed (+4 parametrized cases vs 73 pre-fix); row present at line 298; imports lines 20–22 | **CLOSED** |
| F-3 — real dev DB `edunova` at `b5f9d3e7c1a2` (3 tables, 0 rows) while 4 docs claimed "untouched at 7b1e5d9c2a83" | MEDIUM | Documentation reconciliation only (no DB operations — destructive ops forbidden): all four documents now state the live fact | Live `alembic_version` = `b5f9d3e7c1a2`; 0 remaining "untouched" claims in BCMP-007 sections (grep-clean); HANDOFF/PROJECT_STATUS/CHANGELOG/implementation report updated | **CLOSED** |
| INFO — ADR-034 §16 "OpenAPI 66 → 76" is an estimate (endpoint count); realized spec = 75 paths (9 unique paths, GET+POST share `/assessments`) | — | Governance doc updated to 75 with implementation evidence; runtime untouched | ADR-034 §16 roadmap + exit criteria amended; live spec = 75 paths | **CLOSED** |

---

## 2. F-1 — Lifecycle state error mapping (LOW)

### Finding (from BCMP-007R)
`InvalidAssessmentStateError` (raised on any illegal lifecycle edge —
start/complete/publish/reschedule/reopen/reopen-from-PUBLISHED,
record_result on PUBLISHED) was mapped by
`app/application/assessment/handlers.py::_handle_domain_error` to
`Failure(code="VALIDATION")` → **HTTP 400**, while ADR-034 §5.5 item 5
("Status transitions per the ratified matrix only (§7) →
`InvalidAssessmentStateError` → **409**") and §16 exit criteria
("lifecycle 409") specify **409**. The mapping was inherited from the
BCMP-006 admission precedent, which BCMP-007R noted, but ADR-034 is the
authoritative contract for this BC.

### Decision (authority determination)
**ADR is authoritative** (APPROVED — FROZEN; §5.5 item 5 and §16 both
name 409 for lifecycle; the error map 404/409/422/400 reserves 409 for
state conflicts). The implementation was aligned to the ADR. No third
behavior was invented; the 409 path already existed for
`ConflictError` (version/delete guards) and is now shared by lifecycle
violations.

### Fix (code)
`backend/app/application/assessment/handlers.py`:

```python
def _handle_domain_error(e: Exception) -> Failure:
    if isinstance(e, InvalidAssessmentStateError):
        # ADR-034 §5.5 item 5 / §16 — lifecycle violations are state
        # conflicts: 409. BCMP-007A F-1 closure ...
        return Failure(code="CONFLICT", message=str(e))
    if isinstance(e, (InvalidAssessmentConfigurationError,
                      InvalidAssessmentResultError)):
        return Failure(code="VALIDATION", message=str(e))
    return Failure(code="UNKNOWN", message=str(e))
```

`backend/app/api/v1/assessment.py` — module docstring error-map line
updated: `CONFLICT->409 (lifecycle transitions + optimistic-lock/delete
guards; ADR-034 §5.5 item 5 — lifecycle 409; BCMP-007A F-1)`.

### Test changes (expectations corrected, count-neutral)
- `tests/api/business/test_assessment_api.py`:
  - `test_published_is_terminal_400` → `test_published_is_terminal_409` (assert 409)
  - `test_complete_from_scheduled_400` → `test_complete_from_scheduled_409` (assert 409)
  - `test_result_blocked_after_publish` → `test_result_blocked_after_publish_409` (assert 409)
  - module docstring: "lifecycle violations 409 per ADR-034 §5.5"
- `tests/application/assessment/test_assessment_application.py`:
  - `test_complete_from_scheduled_is_validated` → `test_complete_from_scheduled_is_conflict` (assert `code == "CONFLICT"`)
  - `test_published_blocks_result` — assert `code == "CONFLICT"` (terminal guard)
  - module docstring: "state guards -> CONFLICT 409 per ADR-034 §5.5"

Unchanged (still 400/VALIDATION — input validation, not state):
`test_empty_roster_validated`, `test_unknown_student_validated`,
`test_note_content_bound`, `test_unknown_student_result_400`,
`test_invalid_pass_fail_token_422`, `test_note_content_too_long_422`.

### Verification
- `pytest tests/api/business/test_assessment_api.py` → **32 passed**
  (the three renamed 409 tests green; targeted `-k "terminal or
  scheduled or blocked or conflict"` → 4 passed).
- `pytest tests/application/assessment/test_assessment_application.py`
  → **29 passed**.
- Full suite: **2,204 passed / 0 failed** (see §5).

---

## 3. F-2 — read_repository contract entry (MEDIUM)

### Finding (from BCMP-007R)
ADR-034 §14: "REWRITE fixture — remove island entry at retirement (−1);
**re-add production-anchored `AssessmentRepository` entries after
rebuild** (BCMP-003/004/005/006 precedent)". BCMP-007 removed the island
row but did not re-add it: `tests/domains/shared/test_read_repository.py`
had **0** assessment references while admission (2 entries), attendance
(2), program/level (2) all carried their production-anchored entries.

### Fix
Re-added, production-anchored (greenfield types — the island's `str`
id is replaced by the ratified `AssessmentId`):

```python
# tests/domains/shared/test_read_repository.py
from app.domains.assessment.entities.assessment import Assessment
from app.domains.assessment.identifiers import AssessmentId
from app.domains.assessment.repositories.assessment_repository import (
    AssessmentRepository,
)
...
REPOSITORY_CONTRACTS = [
    ("assessment", AssessmentRepository, Assessment, AssessmentId),
    ...
]
```

### Verification
- `pytest tests/domains/shared/test_read_repository.py` → **77 passed**
  (was 73 → +4 parametrized cases: the row feeds the 4 contract test
  functions).
- Full-suite arithmetic: **2,204 = 2,279 − 130 − 73 − 4 + 4 + 21 + 107**
  (the −4 removal and the +4 re-add both realized; the ADR §14 "−1"
  fixture-row semantics and §15's `−1` entry are the retirement-step
  record; the re-add restores the contract coverage per §14).

---

## 4. F-3 — Dev-database documentation reconciliation (MEDIUM)

### Finding (from BCMP-007R)
Live evidence: `SELECT version_num FROM alembic_version` on the real dev
DB `edunova` = **`b5f9d3e7c1a2`**; `assessments`, `assessment_results`,
`assessment_notes` exist (0 rows); `skill_results` absent. Observed at
BCMP-007R start — before any review-side upgrade command. Four documents
claimed "real dev DB untouched (`7b1e5d9c2a83`)": implementation report
(§3.2 + G6 row), HANDOFF (BCMP-007 block), CHANGELOG ([10.44.0]), and
PROJECT_STATUS (BCMP-007 IMPLEMENTED row).

### Fix (documentation only — mission: "Only documentation/environment
consistency. Do not modify migrations. Do not execute destructive
database operations." — no DB commands were run)
All four documents now state the live fact, referencing F-3:

| Doc | Corrected statement |
|---|---|
| `verification/BCMP-007_IMPLEMENTATION_REPORT.md` | §3.2 + G6 row: dev DB `edunova` at head `b5f9d3e7c1a2` (3 assessment tables created, 0 rows — reconciled in BCMP-007A F-3; original "untouched 7b1e5d9c2a83" claim incorrect) |
| `HANDOFF.md` | BCMP-007 current-state block + footer: dev DB at head (3 tables, 0 rows, per F-3 reconciliation); BCMP-007A block added at top |
| `CHANGELOG.md` | [10.44.0] BCMP-007 migration bullet: dev DB at head `b5f9d3e7c1a2` (3 tables, 0 rows — reconciled in BCMP-007A F-3) |
| `PROJECT_STATUS.yaml` | BCMP-007 IMPLEMENTED row: dev DB edunova at head b5f9d3e7c1a2 (3 tables, 0 rows); BCMP-007R + BCMP-007A rows added |

Historical admission/attendance "untouched" statements (BCMP-006/005
records) were **left intact** — they were true for those sprints
(verified at BCMP-007R; `7b1e5d9c2a83` remained the dev head until the
BCMP-007 migration).

### Verification
- Live `alembic current` (read-only) = `b5f9d3e7c1a2 (head)` — matches
  all corrected statements.
- `grep -rn "untouched"` over the four docs → only BCMP-006/005
  historical records remain (none in BCMP-007 sections).
- No DB operations executed during BCMP-007A.

---

## 5. INFO — OpenAPI path-count reconciliation (76 → 75)

### Finding (from BCMP-007R)
ADR-034 §16 roadmap row ("OpenAPI **66 → 76**") and exit criteria
("API Compatibility (OpenAPI 76 paths)") count the 10 ratified
**endpoints**; the realized OpenAPI spec has **75 paths** because
`GET`+`POST` share the `/assessments` path entry (9 unique new paths).

### Fix (governance documentation only — runtime untouched)
`docs/architecture/adr/ADR-034-assessment-domain-modernization.md`:
- §16 roadmap row: "OpenAPI **66 → 75** — 10 ratified endpoints over 9
  unique paths (GET+POST share `/assessments`; the originally-estimated
  76 counts endpoints; realized spec verified at 75 — BCMP-007A INFO
  closure, implementation evidence in `BCMP-007_IMPLEMENTATION_REPORT.md`
  §7.1)"
- §16 exit criteria: "API Compatibility (OpenAPI 75 paths — 10 endpoints
  over 9 unique paths, GET+POST share `/assessments`; BCMP-007A INFO
  closure; schemas per ratified DTOs)"

### Verification
Live `app.openapi()` = **75 paths** (9 assessment paths / 10 endpoints).

---

## 6. Quality Gates (re-run after closures)

| Gate | Command | Result |
|---|---|---|
| G1 pytest | `pytest -q` | **2,204 passed / 0 failed** (289 warnings, pre-existing) |
| G2 ruff | `ruff check app/` → **All checks passed**; `ruff check tests/` → **exactly the frozen 11-site baseline** (E741×7, E402×2, F811×1, E711×1 — all pre-existing files; 0 assessment sites) |
| G3 mypy | `mypy app` | **Success: no issues found in 591 source files** |
| G4 compile/configure | `py_compile` (all changed modules) + `configure_mappers()` | PASS |
| G5 arithmetic | 2,204 = 2,279 − 130 − 73 − 4 + 4 + 21 + 107 | exact (F-2 +4 realized; F-1 count-neutral) |
| G6 alembic | `alembic heads` + `alembic current` (read-only) | single head `b5f9d3e7c1a2`; dev DB current == head (documented state) |
| G7 OpenAPI | live `app.openapi()` | **75 paths** (9 unique assessment paths / 10 endpoints) |

Targeted suites: API assessment **32/32**, application assessment
**29/29**, read_repository contract **77/77**, domain assessment
**29/29**, infrastructure assessment **17/17** (via full run).

## 7. Regression Statement

- Pre-existing (non-assessment) suite: unchanged behavior; every
  non-assessment test green in the full run.
- The only deltas vs BCMP-007's 2,200:
  - **+4**: F-2 contract row re-add (read_repository parametrization).
  - **0 (net)**: F-1 — 5 test expectations corrected (VALIDATION→
    CONFLICT / 400→409) with renames; no test added or removed.
- No file outside the finding-closure set was touched:
  `handlers.py`, `assessment.py` (docstring), 2 assessment test files,
  `test_read_repository.py`, ADR-034 (INFO), 4 state/report docs.

## 8. Remaining Findings

- **None.** All BCMP-007R findings closed (F-1, F-2, F-3) and the INFO
  item actioned. No new findings introduced (verified by the full gate
  sweep and the frozen ruff baseline).
- Historical INFO items from BCMP-007R (permission-count "43→48" figure
  vs live 47→52; `graphify-out/` tool output) remain closed as INFO —
  no functional impact, out of corrective scope per the mission.

---

## 9. Final Status

**BCMP-007A — COMPLETE.** All success criteria met:

- [x] F-1 resolved (implementation aligned to ADR — lifecycle → 409)
- [x] F-2 resolved (read_repository contract restored per ADR-034 §14)
- [x] F-3 resolved (dev-DB documentation reconciled; no DB operations)
- [x] INFO actioned (ADR-034 OpenAPI 76 → 75, runtime untouched)
- [x] No new findings
- [x] Regression unchanged except finding closures (2,200 → 2,204, +4)
- [x] Documentation synchronized (PROJECT_STATUS / HANDOFF / CHANGELOG /
      implementation report / ADR-034)

**Ready for BCMP-007AR — Focused Independent Review.**
