# BCMP-002A — Implementation Report (Certification Findings Resolution)

| | |
|---|---|
| **Program** | Business Context Modernization |
| **Sprint** | BCMP-002A — Enrollment findings resolution (corrective, following BCMP-002R) |
| **Type** | Corrective sprint — scope strictly F-1…F-6; no feature work, no redesign, no opportunistic refactoring |
| **Architecture baseline** | LOCKED |
| **Prerequisites** | ADR-021 · ADR-025 · ADR-026 · ADR-027 · ADR-028 · ADR-029 · BCMP-002 · BCMP-002R |
| **Result** | 6/6 findings **RESOLVED** (F-2 by removal — mandated by the sprint directive after the STOP determination) |
| **Date** | 2026-08-02 |

---

## Summary

Every BCMP-002R finding resolved with code/test/doc changes confined to the findings. No migration (schema unchanged — corrective only), no API-surface change (OpenAPI still 60 paths), no new features. Regression: **2,496 passed** (2,489 prior + 7 new proof tests), zero failures.

---

## F-1 — RESOLVED: EnrollmentPaused/EnrollmentResumed carry `tenant_id`

**Finding (MEDIUM, BCMP-002R §14):** the two ADR-029-ratified events omitted `tenant_id` despite ADR-029 §7.3 requiring `enrollment_id`, `student_id`, `tenant_id` (ADR-027 ambient context) + mutated refs.

**Root cause:** the events were authored with the pre-existing event payload style (enrollment/student/group/level) without applying §7.3's ambient-context rule to the two *new* events.

**Fix:**
- `app/domains/enrollment/events/enrollment_paused.py` / `enrollment_resumed.py` — added `tenant_id: str` field (docstrings reference §7.3).
- `app/domains/enrollment/entities/enrollment.py` — `pause()`/`resume()` event factories now pass `tenant_id=self.tenant_id`.

**Evidence:** `TestPauseResume::test_pause_transitions_to_paused` / `test_resume_transitions_to_active` assert `events[0].tenant_id == "tenant-1"` (BCMP-002A additions). All 12 events now carry the ratified payloads.

## F-2 — RESOLVED (behavior removed per sprint directive): terminal-only Promote/Transfer/Fail

**Finding (MEDIUM):** handlers auto-created a new PENDING enrollment after Promote/Transfer/Fail; promote re-enroll wrote the old `level_id` with the new `level_code` (inconsistent references).

**STOP determination (per sprint directive, evidence-based):**
1. ADR-029 §7.2 ratifies `ACTIVE → PROMOTED/TRANSFERRED/FAILED` as **terminal** transitions; grep of the ADR yields **zero** references to re-enrollment.
2. ADR-029 §6.2 ratifies exactly three new commands (AssignGroup/Pause/Resume) — re-enrollment is not among them.
3. The legacy API (verified `git show HEAD:backend/app/api/v1/enrollments.py`) exposed 10 endpoints — **no promote/withdraw/fail existed**, so no legacy equivalence mandates re-enrollment.
4. The domain aggregate `promote()/transfer()/fail()` only transition state and emit events — the re-enrollment existed solely in the BCMP-002 application handlers.

**Determination: NOT authorized by ADR-029 → REMOVE the behavior** (the sprint forbids amending ADR-029 here; no architectural clarification needed — the removal is the directive's prescribed action).

**Fix:** `app/application/enrollment/handlers.py` — `PromoteEnrollmentHandler`, `TransferEnrollmentCommandHandler`, `FailEnrollmentHandler` no longer call `Enrollment.create`/`repository.add`; each transitions the aggregate, persists, commits, publishes the single terminal event, and returns the **terminal enrollment DTO**. Docstrings updated (transfer: "terminal — no automatic re-enrollment; new group reference travels in `EnrollmentTransferred`").

**Semantics now:** the aggregate ends terminal; `next_level_code`/`new_group_id`/`reason` travel in the domain events only (as the ratified catalog specifies). Open-enrollment invariant untouched (create still enforces §6.5).

**Evidence (new tests):**
- `TestTerminalHandlersNoReEnrollment` (3 tests, application layer): promote/transfer/fail → terminal status DTO, `repo.list_all()` == 1 (no new row), exactly 1 published event with the ratified payload (`next_level_code`/`new_group_id`/`reason`).
- Updated `TestPromoteEnrollmentHandler`/`TestTransferEnrollmentHandler`/`TestFailEnrollmentHandler` (existing suite) — terminal expectations.
- API e2e: `test_promote`, `test_transfer_group_terminal`, `test_fail` — terminal status, same id, list length 1.

## F-3 — RESOLVED: remove() tenant-scoped; every write path refuses unscoped

**Finding (MEDIUM):** `remove()` executed `DELETE ... WHERE id = …` with no tenant filter (only `tenant_id=None` refused); `update()` did not refuse an unscoped repository.

**Root cause:** the delete statement was authored before the `_scoped` wrapper pattern was applied to all writes.

**Fix:** `app/infrastructure/persistence/enrollment/enrollment_repository.py`
- `remove()` — the DELETE is now wrapped in `self._scoped(...)` (tenant filter on `enrollments.tenant_id`), in addition to the existing unscoped refusal.
- `update()` — now refuses `tenant_id=None` (`ValueError("update() requires a tenant_id")`), mirroring `add()`/`remove()`.
- Repository remains commit-free (zero `commit`/`rollback` calls — unchanged).

**Evidence (new tests, `test_enrollment_repository.py`):**
- `test_remove_is_tenant_scoped` — a tenant-2 `remove()` of a tenant-1 row leaves the row intact; tenant-1's own remove deletes it.
- `test_unscoped_writes_refused` — unscoped repo raises `ValueError` on `add`, `update`, and `remove`.

## F-4 — RESOLVED: list_assignments() tenant-scoped

**Finding (LOW):** `list_assignments()` queried `enrollment_group_assignments` without a tenant filter (table carries `tenant_id` + `ix_ega_tenant_id`).

**Fix:** `app/infrastructure/persistence/enrollment/enrollment_repository.py` — the query now filters `assignment_table.c.tenant_id == self._tenant_id` when a tenant is bound (same convention as every other read; the unscoped constructor remains exclusively the boolean-only ownership probe).

**Evidence (new test):** `test_list_assignments_is_tenant_scoped` — tenant-1 sees its 1 assignment; tenant-2's `list_assignments()` returns `[]` for the same enrollment id.

## F-5 — RESOLVED: all 12 events exported

**Finding (LOW):** `events/__init__.py` exported 11 of 12 events — `GroupChanged` missing from imports and `__all__`.

**Root cause:** `GroupChanged` was added to the aggregate before the package `__init__` was rewritten for BCMP-002 and never re-added.

**Fix:** `app/domains/enrollment/events/__init__.py` — `GroupChanged` imported and added to `__all__` (12/12).

**Evidence (new test):** `TestEventPackageExports::test_all_twelve_events_exported` — asserts `__all__` equals the 12-event catalog and every name resolves via `getattr`.

## F-6 — RESOLVED: documentation accuracy (corrections only)

| Inaccuracy | Correction |
|---|---|
| `BCMP-002_IMPLEMENTATION_REPORT.md` §1: extension tests "(26)" | → **(32)** |
| §11: parity tests "(15)" | → **(17)** |
| §4: "promote/transfer/fail re-enrollments carry refs/tenant/group" | → "terminal-only (no automatic re-enrollment — per ADR-029 §7.2, corrected in BCMP-002A after BCMP-002R)" |
| §5: transfer-group "(terminal + re-enroll)" | → "terminal only — ACTIVE → TRANSFERRED; stay-active transfers use assign-group per ADR-029 §6.2" |
| `enrollment_table.py` docstring: "Storage status vocabulary is legacy-compatible lowercase" | → "enum NAME tokens (e.g. 'PENDING', 'ACTIVE' — verified against the live PG type labels; see enrollment_mapper)" |

No report rewritten; only the inaccurate lines corrected. (The "exports all 12" claim is accurate again post-F-5.)

---

## Exit criteria

| BCMP-002R finding | Status |
|---|---|
| F-1 (MEDIUM — event payloads) | **RESOLVED** — tenant_id on both ratified events + tests |
| F-2 (MEDIUM — unratified re-enrollment) | **RESOLVED** — STOP determination (NOT authorized by ADR-029 §7.2/§6.2 + legacy HEAD evidence); behavior removed per directive; terminal-only semantics + tests |
| F-3 (MEDIUM — unscoped remove) | **RESOLVED** — scoped delete + unscoped-write refusal on all three write paths; commit-free preserved |
| F-4 (LOW — unscoped list_assignments) | **RESOLVED** — tenant filter + regression test |
| F-5 (LOW — 12th event export) | **RESOLVED** — GroupChanged exported + package test |
| F-6 (LOW — doc accuracy) | **RESOLVED** — counts/vocabulary/terminal wording corrected (impl report + table docstring) |

## Quality gates (all executed)

| Gate | Command | Outcome |
|---|---|---|
| Regression | `pytest tests/ -q` | **2,496 passed** (2,489 + 7 new), 0 failures |
| Lint | `ruff check app/ tests/domains/enrollment tests/application/enrollment tests/infrastructure/enrollment tests/api/business/test_enrollments_api.py` | clean |
| Types | `mypy app/` | Success (695 files) |
| Bytecode | `compileall -q app/` | OK |
| Mappers | `configure_mappers()` | OK |
| Migrations | `alembic heads` / `current` | single head `d3e8b5f1a902` (no schema change in this sprint) |
| OpenAPI | `app.openapi()['paths']` | **60 paths — unchanged** (corrective sprint; no API-surface change) |

## Scope discipline

- Files touched: 4 app modules (`enrollment_paused.py`, `enrollment_resumed.py`, `enrollment.py` events, `handlers.py`, `enrollment_repository.py`, `events/__init__.py`, `enrollment_table.py` docstring) + 5 test files + 1 report (F-6 corrections).
- No migration, no schema, no API-surface, no new feature, no redesign, no ADR amendment (F-2 resolution per the sprint directive's prescribed action: remove).
- Docs: this report; PROJECT_STATUS/CHANGELOG/HANDOFF version record 10.32.0 (standard sprint record — no other documentation changed).

---
**Next: BCMP-002AR — Independent Certification Review of this resolution sprint.**
