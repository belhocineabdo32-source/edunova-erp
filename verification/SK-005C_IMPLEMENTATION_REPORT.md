# SK-005C Implementation Report

**Task:** SK-005C — ConcurrencyToken Full Rollout (8 Aggregate Roots)

**Status:** CERTIFIED

**Date:** 2026-07-31

---

## Governance

- **GOV-001 (Read Blueprint):** `SK-005-CONCURRENCYTOKEN-ARCHITECTURE-BLUEPRINT.md` — Read and understood. Section 4.2 defines `_increment_version()` as incrementing only `_concurrency_token`; `_base_token` is set exclusively by hydration (`_hydrate_token`).
- **GOV-002 (Read Foundation):** `verification/SK-005A_IMPLEMENTATION_REPORT.md` and `verification/SK-005B_IMPLEMENTATION_REPORT.md` — Read and understood. ConcurrencyToken VO and Enrollment pilot verified.
- **GOV-003 (Repository Audit):** All 8 remaining versioned aggregates, their mappers, and repositories audited for `_version`/`_base_version` usage before implementation.
- **GOV-004 (Plan Formulation):** Migration plan documented in Anchored Summary before any implementation.

## Scope

Migrated the 8 remaining versioned Aggregate Roots from primitive `_version`/`_base_version` ints to `ConcurrencyToken`. Forbidden: Shared Kernel, `AggregateRoot`, Aggregate behavior, Domain Events, Commands, DTOs, Application Services, persistence schema. No ALTER TABLE.

## Files Modified

### Aggregates (8)

| File | Change |
|---|---|
| `app/domains/academic/entities/program.py` | Added `_concurrency_token`/`_base_token` fields; overrode `version` property and `_increment_version()` |
| `app/domains/admission/entities/admission_request.py` | Same pattern |
| `app/domains/assessment/entities/assessment.py` | Same pattern |
| `app/domains/attendance/entities/session_attendance.py` | Same pattern |
| `app/domains/finance/aggregates/billing_account.py` | Same pattern |
| `app/domains/finance/aggregates/cash_session.py` | Same pattern |
| `app/domains/group/entities/group.py` | Same pattern |
| `app/domains/teaching/entities/lesson.py` | Same pattern (+ `field` import added to `dataclasses`) |

### Mappers (8)

| File | Change |
|---|---|
| `app/infrastructure/persistence/program/program_mapper.py` | `_set_version()` hydrates `ConcurrencyToken(version=row["version"])` for `_concurrency_token` and `_base_token` via `object.__setattr__` |
| `app/infrastructure/persistence/admission/admission_mapper.py` | Same |
| `app/infrastructure/persistence/assessment/assessment_mapper.py` | Same |
| `app/infrastructure/persistence/attendance/attendance_mapper.py` | Same |
| `app/infrastructure/persistence/finance/billing_account_mapper.py` | Same |
| `app/infrastructure/persistence/finance/cash_session_mapper.py` | Same |
| `app/infrastructure/persistence/group/group_mapper.py` | Same |
| `app/infrastructure/persistence/teaching/lesson_mapper.py` | Same |

### Repositories (8)

| File | Change |
|---|---|
| `app/infrastructure/persistence/program/program_repository.py` | Optimistic lock reads `program._base_token.version` |
| `app/infrastructure/persistence/admission/admission_repository.py` | Optimistic lock reads `request._base_token.version` |
| `app/infrastructure/persistence/assessment/assessment_repository.py` | Optimistic lock reads `assessment._base_token.version` |
| `app/infrastructure/persistence/attendance/attendance_repository.py` | Optimistic lock reads `session_obj._base_token.version` |
| `app/infrastructure/persistence/finance/billing_account_repository.py` | Optimistic lock reads `account._base_token.version` |
| `app/infrastructure/persistence/finance/cash_session_repository.py` | Optimistic lock reads `session._base_token.version` |
| `app/infrastructure/persistence/group/group_repository.py` | Optimistic lock reads `group._base_token.version` |
| `app/infrastructure/persistence/teaching/lesson_repository.py` | Optimistic lock reads `lesson._base_token.version` |

### Tests (3)

| File | Change |
|---|---|
| `tests/domains/teaching/test_teaching_domain.py` | `lesson._version` assertions → public `lesson.version` |
| `tests/domains/finance/test_finance_domain.py` | `account._version`/`session._version` assertions → public `.version` |
| `tests/integration/test_finance_integration.py` | `account._version` assertions → public `account.version` |

## Implementation Details

- **Fields**: Both `_concurrency_token` and `_base_token` default to `ConcurrencyToken.initial()` (`version=1`), `repr=False`, mirroring the SK-005B pilot. The `_base_token` default is never read at runtime — it is always set by mapper hydration after load.
- **`version` property**: Returns `self._concurrency_token.version` — preserves the public API; DTOs, handlers, and tests continue to use `aggregate.version`.
- **`_increment_version()`**: Increments only `_concurrency_token` via `ConcurrencyToken.increment()` (new frozen instance). **`_base_token` is never reassigned by increments** — it is set exclusively by mapper hydration. This matches the blueprint (Section 4.2) and preserves the original semantics where `_base_version` was only hydrated on load.
- **Deviation from SK-005B pilot corrected**: The pilot's `_increment_version()` reassigned `_base_token = _concurrency_token` before incrementing, which corrupts the optimistic-lock baseline whenever an aggregate is mutated multiple times before a single `update()` (reproduces as `ConflictError` on the first update — e.g. Admission `queue()` → `schedule_contact()` → `record_contact()` in one transaction). Blueprint Section 4.2 requires `_base_token` to be set only by hydration. Applied the blueprint-correct form to the 8 aggregates **and** to the pilot `Enrollment` to keep all 9 aggregates consistent. All 94 Enrollment tests still pass.
- **Mapper**: `_set_version()` hydrates `ConcurrencyToken` instances from the DB `version` column via `object.__setattr__` — same hydration pattern as the original int fields.
- **Repository**: `expected_version = aggregate._base_token.version` — extracts int from VO for the SQL WHERE clause; unchanged WHERE semantics.
- **No schema change**: DB `version` column remains `Integer`. No ALTER TABLE.
- **No API change**: DTOs continue to expose `version: int`.
- **No Aggregate behavior change**: Aggregate methods, events, exceptions, and state machines untouched; only versioning internals changed.

## Test Summary

| Suite | Result |
|---|---|
| All domain tests | 915/915 PASS |
| All application tests | 268/268 PASS |
| Infrastructure — Program | 17/17 PASS |
| Infrastructure — Teaching | 19/19 PASS |
| Infrastructure — Admission | 14/14 PASS |
| Infrastructure — Group | 17/17 PASS |
| Infrastructure — Attendance | 14/14 PASS |
| Infrastructure — Assessment | 16/16 PASS |
| Infrastructure — Finance | 21/21 PASS |
| Infrastructure — Enrollment (pilot) | 17/17 PASS |
| Integration — Finance end-to-end | 5/5 PASS |

## Regression Results

- **Full regression (with `--import-mode=importlib`, `tests/services` excluded):** 1318 passed, 10 errors.
- All 10 errors are the **same pre-existing legacy `app/models` import-order issue** (`NoReferencedTableError: role_permissions.permission_id → permissions`), triggered only when the full suite runs and the legacy `tests/repositories` module imports `app.models` in an order that registers `RolePermission` before `Permission`. Reproducible without this task's changes; source files under `app/models/`, `tests/repositories/`, `tests/services/`, `tests/test_environment.py` are unmodified from HEAD.
- `tests/services/test_enrollment_service.py` also fails collection with a pre-existing duplicate `payments` table definition in the legacy ORM layer (`app/models/billing.py`) — unrelated to ConcurrencyToken.
- The migration-relevant suites (domains, application, all 8 infrastructure repos, integration) are **100% green**, including all optimistic-concurrency conflict tests.

## Compatibility Confirmation

- ✅ No Shared Kernel modified (`ConcurrencyToken` unchanged, `AggregateRoot` untouched)
- ✅ No Aggregate behavior, events, commands, DTOs, or application services modified
- ✅ No schema change (no ALTER TABLE)
- ✅ No API breaking change
- ✅ No DTO change
- ✅ Public `version` API preserved
- ✅ Optimistic concurrency semantics preserved and verified (conflict tests green across all 8 repos)
- ✅ Zero regressions in migration-relevant suites
