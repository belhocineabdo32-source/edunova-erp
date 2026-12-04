# Pilot Hardening F7 — Final Report

## 1. Scope

F7 was authorized as a surgical fix for the confirmed enrollment status read-mapper defect documented in `verification/CURRENT-PILOT-RUNTIME-VERIFICATION.md`.

Scope was limited to:

- Correcting `status_from_storage()` for legacy `EnrollmentStatus` enum-member input.
- Adding focused regression coverage for the production input type.
- Preserving the existing uppercase API/domain vocabulary and write/filter behavior.

No frontend work, lifecycle redesign, repository change, API-contract change, schema change, migration, database-data correction, RBAC change, or unrelated backend work was performed.

## 2. Confirmed blocker

The production SQLAlchemy read path returns legacy `app.models.enrollment.EnrollmentStatus` enum members from the `enrollments.status` column.

The affected members were:

- `EnrollmentStatus.WAITING_PLACEMENT`
- `EnrollmentStatus.WAITING_PAYMENT`
- `EnrollmentStatus.TRANSFERRED`

Before F7, those enum members fell through `status_from_storage()` and exposed their lowercase legacy `.value` strings. The required API/domain vocabulary is uppercase:

- `WAITING_PLACEMENT`
- `WAITING_PAYMENT`
- `TRANSFERRED`

The runtime verification found three affected live rows: two `WAITING_PLACEMENT` rows and one `WAITING_PAYMENT` row. No `TRANSFERRED` row was present at that time.

## 3. Root cause

`backend/app/infrastructure/persistence/enrollment/enrollment_table.py:42` binds the status column to the legacy Python enum through SQLAlchemy `Enum(EnrollmentStatus, ...)`.

`backend/app/infrastructure/persistence/enrollment/enrollment_repository.py` reads through `select(enrollment_table)` and maps rows with `row_to_enrollment()`, which calls `status_from_storage(row["status"])`.

The legacy enum is a `str, Enum` whose `.name` is uppercase and whose `.value` is lowercase. The previous implementation looked up the enum member directly in `_STORAGE_TO_STATUS`. For the affected members, that lookup followed the lowercase value and missed the uppercase storage-token map, returning the legacy member unchanged.

## 4. Exact files changed

F7 changed exactly these files:

1. `backend/app/infrastructure/persistence/enrollment/enrollment_mapper.py`
2. `backend/tests/infrastructure/enrollment/test_enrollment_parity.py`
3. `verification/PILOT-HARDENING-F7-FINAL-REPORT.md`

The existing `verification/CURRENT-PILOT-RUNTIME-VERIFICATION.md` was not modified. Existing unrelated working-tree changes were preserved.

## 5. Exact implementation change

`status_from_storage()` now normalizes an enum member to its `.name` before using the existing storage-to-domain map:

```python
def status_from_storage(value: str | Enum) -> str:
    # SQLAlchemy returns the legacy Python enum member on the production read
    # path. Its name is the PG/API storage token, while its value is the
    # lowercase legacy Python value; normalize to the storage token first.
    token = value.name if isinstance(value, Enum) else value
    return _STORAGE_TO_STATUS.get(token, token)
```

The change does not modify:

- `status_to_storage()` semantics.
- The `EnrollmentStatus` enum.
- Storage token names.
- Lifecycle transition semantics.
- Repository queries or filters.

## 6. Regression tests added

`backend/tests/infrastructure/enrollment/test_enrollment_parity.py` now directly passes actual legacy enum members to `status_from_storage()` and verifies:

- `LegacyEnrollmentStatus.WAITING_PLACEMENT -> "WAITING_PLACEMENT"`.
- `LegacyEnrollmentStatus.WAITING_PAYMENT -> "WAITING_PAYMENT"`.
- `LegacyEnrollmentStatus.TRANSFERRED -> "TRANSFERRED"`.
- `LegacyEnrollmentStatus.DRAFT -> "PENDING"`.
- `LegacyEnrollmentStatus.GRADUATED -> "COMPLETED"`.
- Every legacy enum member maps to a valid uppercase DDD status.
- The result is not a legacy enum-member passthrough.
- Write/filter tokens for the three affected states remain uppercase.

The existing uppercase string-path coverage was retained unchanged.

## 7. Test commands and results

Executed from `backend/` using the existing virtual environment.

### Focused parity test

Command:

```text
.\.venv\Scripts\python.exe -m pytest tests/infrastructure/enrollment/test_enrollment_parity.py -q
```

Result:

```text
23 passed in 0.44s
EXIT1=0
```

### Focused enrollment test set

Command:

```text
.\.venv\Scripts\python.exe -m pytest tests/infrastructure/enrollment tests/application/enrollment -q
```

Result:

```text
92 passed in 0.74s
EXIT2=0
```

### Direct success-criteria proof

The mapper was also exercised directly with the five required legacy enum members. Results:

```text
WAITING_PLACEMENT  -> 'WAITING_PLACEMENT'  type=str
WAITING_PAYMENT    -> 'WAITING_PAYMENT'    type=str
TRANSFERRED        -> 'TRANSFERRED'        type=str
DRAFT              -> 'PENDING'            type=str
GRADUATED          -> 'COMPLETED'          type=str
```

The uppercase string path returned the same expected values, and the write path continued to return uppercase tokens for all three affected states.

No frontend tests were run or changed as part of F7.

## 8. Database/schema/migration impact

- No database rows changed.
- No live pilot rows were updated, seeded, deleted, or otherwise corrected manually.
- No schema changes.
- No migration created or run.
- No database migration files changed.
- No RBAC changes.
- No API contract changes.
- No lifecycle semantics changed.

The focused tests used their existing test fixtures. The live PostgreSQL database was not used for a write operation.

## 9. Git safety

### Before modification

| Item | Value |
|---|---|
| Repository root | `C:/Users/abdos/OneDrive/Desktop/EduNova/edunova-erp` |
| Branch | `feat/frontend-ux-01` |
| HEAD | `d8d48b0611ad5502f1e578403628e50c60cfd8e7` |
| Working-tree entries | 122 total: 102 modified, 20 untracked, 0 deleted |
| Relevant pre-existing `tsbuildinfo` hash | `F1694335264618612EC090CECA4D7F817CC635B26FA501CDCB7654012DE7628A` |

### After modification

The F7 changes added only the mapper modification, parity-test modification, and this report. Existing unrelated changes remained in place.

| Item | Value |
|---|---|
| Branch | `feat/frontend-ux-01` |
| HEAD | `d8d48b0611ad5502f1e578403628e50c60cfd8e7` |
| Working-tree entries including this report | 125 total: 104 modified, 21 untracked, 0 deleted |
| `frontend/tsconfig.tsbuildinfo` hash after F7 | `F1694335264618612EC090CECA4D7F817CC635B26FA501CDCB7654012DE7628A` |

The following operations were not performed:

- `git reset`
- `git checkout`
- `git restore`
- `git clean`
- `git stash`
- `git revert`
- `git commit`
- `git push`

No TypeScript command was run during F7. The pre-existing `frontend/tsconfig.tsbuildinfo` situation was left untouched.

## 10. Out-of-scope findings

The following frontend failures remain outside F7 and were not changed:

- `frontend/src/screens/Schedule.act08.test.tsx`: one date-dependent false-positive identity assertion caused by an unmocked clock and the substring `u1` appearing in `Thu10`.
- `frontend/src/screens/AdmissionGuardianReference.test.tsx`: nine failures caused by an uncommitted test fixture lacking `subject_id` required by the current dependent selector behavior.

F7 did not modify either frontend test, any frontend source, or any frontend fixture. The full frontend suite remains outside this surgical fix.

## 11. Verdict

**PASS — F7 SURGICAL MAPPER FIX VERIFIED**

All F7 success criteria passed:

1. `WAITING_PLACEMENT` enum input maps to `WAITING_PLACEMENT`.
2. `WAITING_PAYMENT` enum input maps to `WAITING_PAYMENT`.
3. `TRANSFERRED` enum input maps to `TRANSFERRED`.
4. `DRAFT` remains mapped to `PENDING`.
5. `GRADUATED` remains mapped to `COMPLETED`.
6. Existing string-path behavior remains correct.
7. Focused regression and enrollment tests pass.
8. No schema, database, migration, RBAC, or API-contract changes occurred.
9. No unrelated application or test files were changed.

F7 is complete. No F8 work or broad pilot reassessment was started automatically.
