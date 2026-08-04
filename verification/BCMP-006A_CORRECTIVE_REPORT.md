# BCMP-006A — Corrective Sprint Report

| | |
|---|---|
| **Sprint** | BCMP-006A — Corrective (findings-only) |
| **Program** | Business Context Modernization |
| **Business context** | Admission |
| **Status** | CORRECTIVE |
| **Architecture baseline** | LOCKED |
| **Repository** | `~/OneDrive/Desktop/EduNova/edunova-erp` (branch `chore/tech-003-repository-hygiene`) |
| **Source of truth** | `verification/BCMP-006R_CERTIFICATION_REVIEW.md` (F-1, F-2, INFO) |
| **Date** | 2026-08-03 |

---

## Executive Summary

BCMP-006A resolved **exactly** the three items reported by the BCMP-006R
independent review — nothing else was touched. No redesign, no feature work, no
migration/API/schema/runtime changes.

| Item | Disposition |
|---|---|
| **F-1 (MEDIUM)** — remaining forbidden Admission island exports in `app/application/__init__.py` | **CLOSED** |
| **F-2 (LOW)** — stale `Person` entity reference in `PROJECT_STATUS.yaml` | **CLOSED** |
| **INFO** — ADR-033/docs repeat the incorrect OpenAPI count (61 → 67) | **CORRECTED** everywhere |

All quality gates re-run and reproduced: **pytest 2,279 passed / 0 failed**,
ruff `app/` clean, mypy 641 files clean, compileall OK, configure_mappers OK,
**OpenAPI still 66 paths**, **alembic head unchanged** (`a4e8c2f9b1d6`),
real dev DB untouched (`7b1e5d9c2a83`).

---

## 2. Finding F-1 (MEDIUM) — forbidden dead exports in `app/application/__init__.py`

### Evidence (from BCMP-006R, re-confirmed at sprint start)
- `backend/app/application/__init__.py` `__all__` contained 6 forbidden island
  tokens: `"DeclineRegistrationCommand"`, `"DeclineRegistrationHandler"`,
  `"DeferRegistrationCommand"`, `"DeferRegistrationHandler"`,
  `"ScheduleContactCommand"`, `"ScheduleContactHandler"` (lines 148–151, 221–222).
- AST check: none were bound/imported by the module → `from app.application import *`
  raised `AttributeError`; `__all__` was not resolvable.
- Contradicted the BCMP-006 docs claim "0 admission tokens remain" (HANDOFF §7 /
  CHANGELOG §9 / implementation report §9).
- ADR-033 §13 lists `Defer`, `Decline`, `ScheduleContact` (as admission commands)
  as forbidden terms; §14 retirement matrix item "island exports in
  `app/application/__init__.py` — CLEAN" was unmet.

### Fix
Removed the 6 forbidden tokens from `__all__` per the finding.

**Pre-requisite uncovered on execution:** F-1's verification gate requires
`from app.application import *` to succeed. Python iterates the **entire**
`__all__`, and the module still carried **33 additional identical-class dead
export tokens** (group-BC leftovers: `ActivateGroupCommand/Handler`,
`AdjustCapacity*`, `AdjustTuition*`, `Assign*`, `CancelGroup*`,
`CapacityHistoryEntryDTO`, `CloseGroup*`, `CreateGroup*`, `DeactivateGroup*`,
`EditGroupName*`, `GetGroupById*`, `GroupDTO`, `ListGroups*`,
`RecommendMerge*`, `ScheduleAssignmentDTO`, `TeacherAssignmentDTO`,
`TuitionHistoryEntryDTO`) — all bound nowhere since HEAD, all with **zero
importers** anywhere in `app/`, `tests/`, `scripts/` (verified by grep before
the edit). Fixing F-1's gate therefore required clearing the same-class dead
tokens in the same `__all__` — explicitly in the allowed scope
("`__init__.py` export" cleanup). **No runtime change** (no consumer of any
removed name exists; removing a dead `__all__` entry can only change
`import *` behavior — from a hard failure to success).

### Verification (executed live)
- ✅ AST: `__all__` = 95 names, dead tokens = **[]**, forbidden tokens = **[]**
- ✅ `import app.application` succeeds
- ✅ `from app.application import *` succeeds — 95 names bound
- ✅ Removed names are no longer exported (`not in app.application.__all__`)
- ✅ Existing live exports intact (`Command`, `CommandHandler`, `UnitOfWork`,
  `EventPublisher`, `Query`, `QueryHandler` all still bound)
- ✅ Runtime unchanged: full pytest suite reproduces **2,279 passed / 0 failed**
  (identical to BCMP-006R)

---

## 3. Finding F-2 (LOW) — Stale `Person` entity in `PROJECT_STATUS.yaml`

### Evidence
`PROJECT_STATUS.yaml` `domains.admission` block (pre-existing at HEAD) listed:

```yaml
domains:
  admission:
    status: FULLY_IMPLEMENTED
    aggregate: AdmissionRequest
    entities:
      - Person
```

`Person` is forbidden vocabulary per ADR-033 §13.

### Fix

Removed the `entities: - Person` list (the aggregate-level line remains);

```yaml
domains:
  admission:
    status: FULLY_IMPLEMENTED
    aggregate: AdmissionRequest
```

### Verification

```text
YAML parses OK. domains.admission = {'status': 'FULLY_IMPLEMENTED', 'aggregate': 'AdmissionRequest'}
Person gone: True
```

---

## 4. INFO — OpenAPI count correction (documentation only)

The ratified 6-endpoint surface (5 path groups) yields **66** paths, not 67 —
confirmed both by the BCMP-006R review and by the live OpenAPI (66). Corrected
every statement repeating the incorrect count:

| File | Change |
|---|---|
| `docs/architecture/adr/ADR-033-admission-domain-modernization.md` | §16 roadmap sentence: "OpenAPI **61 → 67**" → "**61 → 66**"; §16 exit criteria: "OpenAPI 67 paths" → "OpenAPI 66 paths" |
| `ADR_INDEX.md` | ADR-033 summary: "OpenAPI grows 61 → 67 (6 new endpoints)" → "**61 → 66**" |
| `PROJECT_STATUS.yaml` | ADR-033 history row: "OpenAPI 61→67" → "**61→66**" |
| `CHANGELOG.md` | ADR-033 section: "OpenAPI 61 → 67 (6 new endpoints …)" → "**61 → 66**" |
| `HANDOFF.md` | ADR-033 block: "OpenAPI grows 61 → 67 (6 endpoints …)" → "**61 → 66**" |
| `verification/BCMP-006_IMPLEMENTATION_REPORT.md` | already correct ("61 → 66 paths") — no change needed (verified `grep 67` = 0 hits) |

Post-edit scan: **zero** remaining "61 → 67" / "61→67" / "OpenAPI 67" references
in `docs/`, `ADR_INDEX.md`, `PROJECT_STATUS.yaml`, `CHANGELOG.md`, `HANDOFF.md`,
and the implementation report (excluding the historical BCMP-006R and Discovery
reports, which are frozen review evidence).

---

## 5. Quality Gates (re-run after fix)

| Gate | Command | Result | vs BCMP-006R |
|---|---|---|---|
| pytest | `pytest -q` | **2,279 passed / 0 failed** (94 warnings, pre-existing) | identical ✅ |
| ruff | `ruff check app/` | **All checks passed** | clean ✅ |
| mypy | `mypy app/` | **Success: no issues found in 641 source files** | identical ✅ |
| compileall | `compileall -q app` | OK | ✅ |
| configure_mappers | `configure_mappers()` | OK | ✅ |
| OpenAPI | `GET /openapi.json` | **66 paths** (5 admission path groups / 6 methods) | unchanged ✅ |
| Alembic head | `alembic heads` / `current` | head **`a4e8c2f9b1d6`** unchanged; dev DB **`7b1e5d9c2a83`** | unchanged ✅ |

**Scope audit (git diff vs BCMP-006R):** touched files are exactly
`backend/app/application/__init__.py` (exports block only),
`PROJECT_STATUS.yaml` (F-2 + INFO), `docs/architecture/adr/ADR-033*.md`,
`ADR_INDEX.md`, `CHANGELOG.md`, `HANDOFF.md`, and the new
`BCMP-006A_CORRECTIVE_REPORT.md`. Zero changes to application logic,
repositories, domain, API, tests, migrations, schemas, permissions, or seed
data.

---

## 6. Remaining Findings

- **F-3 (INFO)** from BCMP-006R is documentation-only by determination; its
  correction is applied here (§4). It requires no code change and carries no
  certification impact.
- No new findings introduced by BCMP-006A.
- Nothing else outstanding; no runtime behavior delta (full suite identical).

---

## 7. Final Status

> # BCMP-006A — COMPLETE
>
> - ✓ F-1 closed (AST: zero dead/forbidden tokens; imports + `import *` succeed)
> - ✓ F-2 closed (Person removed; YAML parses)
> - ✓ INFO corrected everywhere (ADR-033, ADR_INDEX, PROJECT_STATUS, CHANGELOG,
>   HANDOFF)
> - ✓ No runtime changes — pytest identical 2,279/0
> - ✓ No migration changes — alembic head unchanged
> - ✓ No API changes — OpenAPI still 66 paths
> - ✓ All quality gates unchanged/green
>
> **Ready for BCMP-006AR — Focused Independent Review (OGR-001; certification
> restored only on PASS).**