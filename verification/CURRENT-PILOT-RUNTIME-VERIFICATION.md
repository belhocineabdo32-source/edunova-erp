# EDUNOVA CURRENT PILOT RUNTIME VERIFICATION

**Mode:** READ-ONLY RUNTIME VERIFICATION. No application-code, test, schema, migration, permission, configuration, staging, commit, reset, checkout, restore, clean, stash, revert, or push operation was performed for the verification findings. Existing working-tree changes were preserved.

---

## 1. Verification date

2026-09-11

This verification was resumed after the previous pilot integration verification was interrupted. The purpose was to validate the current runtime rather than repeat the previous static reassessment blindly.

---

## 2. Repository and runtime baseline

| Item | Value |
|---|---|
| Repository root | `C:/Users/abdos/OneDrive/Desktop/EduNova/edunova-erp` |
| Branch | `feat/frontend-ux-01` |
| HEAD | `d8d48b0 fix(frontend): repair Vite API proxy reachability` |
| Working-tree entries | 121 total: 102 modified, 19 untracked, 0 deleted |
| Alembic revision | `u4d5e6f7a8b9 (head)` |
| Live OpenAPI paths | 171 |
| PostgreSQL container | `edunova-postgres`, running on host port `5433` |
| Backend | Listening on `8000` |
| Frontend dev server | Not listening on `5173` at the time of verification |

The enrollment mapper itself was clean in Git status. The defect documented below therefore exists in the committed code at HEAD; it is not an artifact of an uncommitted mapper edit.

---

## 3. Verification method

The verification used:

- Direct inspection of the live backend and database runtime.
- Direct execution of the mapper against every legacy enrollment-status enum member.
- Inspection of the SQLAlchemy Core table and repository read path.
- Inspection of the parity tests to determine which input types they exercise.
- Read-only inspection and execution of the focused frontend failures.
- Read-only inspection of the current Git state and generated-build artifact state.

No pilot write operation was performed. No enrollment, user, role, schema, or database row was created or changed.

---

## 4. Confirmed current blocker: enrollment status case leak

### 4.1 Finding

The enrollment read path can serve lowercase legacy enum values for three statuses even though the database and API vocabulary use uppercase status tokens:

| Database/API token | Incorrect served value |
|---|---|
| `WAITING_PLACEMENT` | `waiting_placement` |
| `WAITING_PAYMENT` | `waiting_payment` |
| `TRANSFERRED` | `transferred` |

This is a current pilot blocker for enrollments in those states. The frontend status maps and lifecycle-action logic use the uppercase DDD/API vocabulary, so the lowercase response is not equivalent to the expected token.

### 4.2 Evidence chain

1. `backend/app/infrastructure/persistence/enrollment/enrollment_table.py:42` declares the status column using the legacy Python enum through SQLAlchemy `Enum(EnrollmentStatus, ...)`.
2. SQLAlchemy therefore rehydrates a selected status as an `EnrollmentStatus` enum member.
3. `backend/app/infrastructure/persistence/enrollment/enrollment_mapper.py` performs `status_from_storage()` lookups using uppercase storage strings.
4. For the three affected members, the uppercase member-name lookup misses and the mapper falls through to the member's lowercase `.value`.
5. `backend/app/infrastructure/persistence/enrollment/enrollment_repository.py` reads through `select(enrollment_table)` and maps every result through `row_to_enrollment()`.
6. Consequently, the same behavior applies to single-record reads, list reads, roster reads, and other repository reads using that table.

The write/filter direction is different: `enrollment_repository.py:174` uses `status_to_storage(status)`, which produces the uppercase database token. This explains the runtime inconsistency in which filtering works but returned status fields can have the wrong case.

### 4.3 Direct enum-member verification

The mapper was exercised with every member of the legacy `EnrollmentStatus` enum. The affected member paths were:

| Enum member | Member value | Result served by `status_from_storage(member)` | Classification |
|---|---|---|---|
| `WAITING_PLACEMENT` | `waiting_placement` | `waiting_placement` | Defect |
| `WAITING_PAYMENT` | `waiting_payment` | `waiting_payment` | Defect |
| `TRANSFERRED` | `transferred` | `transferred` | Defect |

The following apparent differences are intentional and were not counted as defects:

- `DRAFT -> PENDING`
- `GRADUATED -> COMPLETED`

Those equivalences are documented by ADR-029 §7.4.

### 4.4 Live pilot impact

The live pilot database contained 27 enrollment rows:

| Stored status | Count |
|---|---:|
| `ACTIVE` | 20 |
| `PENDING` | 3 |
| `WAITING_PLACEMENT` | 2 |
| `WAITING_PAYMENT` | 1 |
| `PAUSED` | 1 |
| **Total** | **27** |

The three currently affected rows were:

| ID | Stored status | Created |
|---|---|---|
| `98dcd115-60fc-4743-b973-bd04d346dbef` | `WAITING_PAYMENT` | 2026-08-17 |
| `85600a44-eb6e-49fe-ba31-aae7c79fb473` | `WAITING_PLACEMENT` | 2026-08-17 |
| `23c70d16-04a7-462c-a229-1b45f704885a` | `WAITING_PLACEMENT` | 2026-08-17 |

`TRANSFERRED` had no live rows during the check, but its read-path defect remains latent. The behavior is systemic rather than limited to the three existing rows: any enrollment read while in one of the affected states passes through the same mapper path.

---

## 5. Why the backend parity tests missed it

The relevant tests in `backend/tests/infrastructure/enrollment/test_enrollment_parity.py` pass plain uppercase strings to `status_from_storage()`:

- Line 63: `status_from_storage(token)` where `token` is an uppercase string.
- Line 70: `status_from_storage("DRAFT")`.
- Line 73: `status_from_storage("GRADUATED")`.
- Line 81: `status_from_storage(token)` for terminal storage tokens.

No test passes a legacy `EnrollmentStatus` enum member to `status_from_storage()`. The tested string path therefore does not reproduce the SQLAlchemy production path.

The focused enrollment test run completed with:

```text
86 passed in 0.77s
```

Those green tests do not disprove the defect because they do not exercise the production input type.

---

## 6. Operator-blocker assessment

This finding contradicts the prior reassessment's statement that every authorized enrollment lifecycle verb was reachable from a screen and its conclusion of `NO F7 CANDIDATE`.

For the three affected live rows, the runtime response can contain a lowercase status token that is not recognized by the frontend's uppercase status vocabulary. This can prevent the expected status-specific actions or queue presentation from being available for the record. The operator can therefore encounter an enrollment that exists in the database but is not represented consistently by the operational UI.

Classification: **CONFIRMED CURRENT BLOCKER**.

The likely remediation is a small, surgical mapper correction plus a regression test that exercises enum-member input. No remediation was implemented during this verification.

---

## 7. Full frontend suite result

The full frontend suite was executed once. It was not green:

| Result | Count |
|---|---:|
| Test files passed | 52 |
| Test files failed | 2 |
| Tests passed | 899 |
| Tests failed | 10 |
| Total tests | 909 |

### 7.1 `Schedule.act08.test.tsx`

Result: 1 failure out of 6 tests.

The failing assertion is the ACT-08 identity-boundary check:

```text
expected ... not to contain 'u1'
```

The test defines `const TODAY = new Date()` at line 40 and does not mock the clock. On the verification date, Friday 11 September 2026, the rendered week contains Thursday 10 September. The concatenated text includes `Thu10`, which contains the substring `u1`.

This is a date-dependent false positive in the test assertion. It does not demonstrate that the application leaked the principal ID `u1`.

Classification: **test defect / calendar-dependent false failure**, unrelated to the enrollment status-case blocker.

### 7.2 `AdmissionGuardianReference.test.tsx`

Result: 9 failures out of 18 tests. All failures had the same shape:

```text
expected [] to have a length of 1 but got +0
```

The empty array is `createPosts(calls)`, which filters captured POSTs to `/admission-requests`. The form does not issue the POST because the current uncommitted form rewrite filters programs by the selected subject:

- `frontend/src/screens/AdmissionForm.tsx` calls `programsForSubject(..., subjectId, 'exclude')`.
- `frontend/src/api/academicContext.ts:279-280` implements the exclude policy as `p.subject_id === subjectId`.
- The test fixture at `frontend/src/screens/AdmissionGuardianReference.test.tsx:103` returns a program without `subject_id`.
- The program is therefore excluded from the selector.
- `programId` remains empty.
- `AdmissionForm.tsx:237-239` returns early with `Subject, program and level are required.`.
- No admission POST is captured.

This is fixture lag against the uncommitted R-2/ACT-01 frontend rewrite. It is not a production runtime failure in the enrollment status path.

Classification: **uncommitted test-fixture defect**, unrelated to the enrollment status-case blocker.

---

## 8. Typecheck and repository-integrity disclosure

The frontend typecheck completed successfully:

```text
npx tsc -b --noEmit
exit = 0
```

However, the typecheck rewrote the tracked generated artifact `frontend/tsconfig.tsbuildinfo` during verification. Its observed hashes were:

| State | SHA-256 |
|---|---|
| HEAD blob | `CFFF7A3F086138ABD63A17FF6C49CFD3B960136A3B22D8AFFBF47DDFCE2C6B75` |
| Before typecheck | `75AA67E259FD55DA4AB1B90252C9C38C312E0A0980B507F3D312B66A4704AF40` |
| After typecheck | `F1694335264618612EC090CECA4D7F817CC635B26FA501CDCB7654012DE7628A` |

The pre-typecheck backup could not be located. Restoring from HEAD would discard the pre-existing working-tree version and violate the requirement to preserve existing changes, so the file was left untouched after the typecheck. This generated cache has no application runtime effect.

---

## 9. Corrections to the prior reassessment

`verification/CURRENT-PILOT-REASSESSMENT.md` §6, §10, and §11 should be read with the following correction:

- The prior reassessment was explicitly static-only and ran no tests or runtime checks.
- Its claim that every enrollment lifecycle verb was reachable from a screen is not valid for enrollments whose read response contains the three lowercase leaked tokens.
- Its `NO F7 CANDIDATE` conclusion is superseded by this runtime finding.
- The frontend full suite was not previously established as green; the current full run has 10 failures.

No changes were made to the prior reassessment.

---

## 10. Verdict

**PILOT STATUS: HOLD FOR A SURGICAL F7 FIX.**

The current pilot has one confirmed runtime blocker:

> Enrollment status read mapping leaks lowercase legacy enum values for `WAITING_PLACEMENT`, `WAITING_PAYMENT`, and `TRANSFERRED`.

The issue is present in committed backend code, affects three live rows today, and can affect any future row in those states. The appropriate next step is to authorize and implement the mapper correction and a regression test for enum-member input. That work was intentionally not performed here.

The two frontend test failures are separate:

- One is a date-dependent assertion defect.
- Nine are caused by an uncommitted test fixture not carrying the new `subject_id` field required by the current dependent selector logic.

---

## 11. Evidence limitations

- The frontend dev server was not running on port `5173` during the final environment check, so no browser-session walkthrough was performed in this pass.
- The live backend and PostgreSQL runtime were available and inspected read-only.
- The backend focused enrollment tests were run; the full backend suite was not run.
- The full frontend suite was run and produced the failure counts documented above.
- No write-path pilot mutation was attempted.
- No application code, tests, schema, migrations, permissions, or configuration were changed.
- The only verification-side working-tree side effect was the generated `frontend/tsconfig.tsbuildinfo` rewrite caused by the typecheck; its unrecoverable pre-typecheck bytes were not overwritten again or replaced with the HEAD version.
