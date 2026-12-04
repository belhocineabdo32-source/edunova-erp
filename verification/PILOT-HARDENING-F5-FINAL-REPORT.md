# PILOT-HARDENING-F5 — Final Report

## 1. Executive Summary

PASS.

F5 completes the existing frontend-only enrollment → finance contract
handoff. No backend, API, schema, migration, permission or pricing
changes were required.

## 2. Exact files changed

- frontend/src/screens/RegistrationConfirm.tsx — +20/-0
- frontend/src/screens/EnrollmentsList.tsx — +22/-1
- frontend/src/screens/student360/FinanceTab.tsx — +50/-1
- frontend/src/screens/FinanceHandoff.f5.test.tsx — NEW, 509 lines,
  18 tests

Tracked implementation diff: +92/-2.

## 3. Before / After workflow

Before:

Enrollment confirmation ended without a direct Finance handoff from
the relevant enrollment surfaces.

FinanceTab also contained an incorrect statement implying that a
contract is created when registration is confirmed.

After:

Enrollment surfaces can hand off directly to:

/finance/contracts/new?enrollment_id={enrollmentId}

The existing ContractForm receives the enrollment context and remains
responsible for contract creation and duplicate prevention.

FinanceTab now describes the ACT-29 behavior truthfully.

## 4. RegistrationConfirm behavior

Added a permission-gated navigation action using:

finance.contract_create

The enrollment id is carried directly in the destination URL.

No contract is created by the navigation itself.

Existing RegistrationConfirm actions remain intact.

## 5. EnrollmentsList behavior

Added the same permission-gated Finance handoff per enrollment.

The actual enrollment id is carried directly.

No Finance mutation is performed by the list.

Existing enrollment actions remain intact.

## 6. FinanceTab behavior

Removed the incorrect statement:

"A contract is created for an enrollment when the registration is
confirmed."

The panel now correctly explains that registration confirmation does
not automatically create a contract.

When finance.contract_create is available, the existing ContractForm
handoff is offered.

When the permission is absent, no inaccessible Finance action is
shown.

## 7. Permission behavior

No new permission was introduced.

Existing permission:

finance.contract_create

is read only.

No RBAC seed, role, permission definition or authorization policy was
changed.

## 8. API / backend impact

NONE.

F5 modified zero backend files.

No endpoint was added or changed.

No schema changed.

No migration changed.

No domain/application handler changed.

The handoff is frontend navigation only.

## 9. Tests added

New focused test file:

frontend/src/screens/FinanceHandoff.f5.test.tsx

18 tests.

Related existing suites were also executed without modifying their
existing assertions.

## 10. Exact test results

Focused verification:

13 test files
333 tests passed
0 failed
duration: 10.22s

Tests included:

- FinanceHandoff.f5.test.tsx — 18
- Admission.test.tsx — 85
- StudentDetail.test.tsx — 64
- EnrollmentWorkflowUX.test.tsx — 53
- AdmissionEnroll.test.tsx — 30
- permissionMessages.test.tsx — 22
- EnrollmentForm.test.tsx — 20
- Finance.test.tsx — 13
- RegistrationWizard.test.tsx — 9
- StudentAccounts.test.tsx — 7
- StudentAccounts.act11.test.tsx — 7
- EnrollmentsList.act10.test.tsx — 3
- App.routing.test.tsx — 2

Result:

333 passed / 0 failed.

## 11. Typecheck result

npx tsc -b --noEmit

exit 0.

TypeScript 5.9.3.

The protected:

frontend/tsconfig.tsbuildinfo

was restored to its pre-F5 state.

Hash:

75AA67E259FD55DA4AB1B90252C9C38C312E0A0980B507F3D312B66A4704AF40

Length:

6059 bytes

mtime:

2026-09-09 12:28:25

The pre-F5 and final values are identical.

## 12. Git before / after

HEAD:

d8d48b0

Branch:

feat/frontend-ux-01

Before:

99 modified
15 untracked
0 staged

After implementation:

102 modified
16 untracked
0 staged

The increase is exactly the three F5 implementation files plus the
new F5 test file.

All pre-existing dirty work was preserved.

No reset, checkout, restore, clean, stash, revert, commit or push was
performed.

## 13. Unexpected issues

The typecheck command transiently rewrote tsbuildinfo.

The file was restored from the pre-typecheck backup and verified by
hash, length and timestamp.

No final change remained.

No backend modification occurred.

## 14. Out-of-scope discoveries

Record only these without fixing them:

- EnrollmentsList action-column presentation remains a cosmetic issue.
- Existing New Enrollment navigation mismatch remains outside F5.
- Duplicate-contract detection remains owned by ContractForm rather
  than being added to every source screen.
- Existing bounded session selection limitation remains outside F5.
- Existing Finance wording tests impose constraints on future wording.

Do not fix any of these.

## 15. Final verdict

PASS / CLOSED

F5 is complete.

The enrollment → contract handoff is now available from the required
frontend surfaces, permission-gated, context-preserving and covered
by focused tests.

No backend or schema changes were necessary.
