# EDUNOVA — TEACHER COMPENSATION IMPLEMENTATION REPORT (OWNER DECISION D-3B)

**Date:** 2026-08-30
**Mandate:** OWNER DECISIONS D-1 → D-5 FINAL GOVERNANCE RULING → *GAP RESOLUTION RULING* → **D-3B RE-ISSUE** ("PROCEED WITH THE ALREADY-APPROVED INDEPENDENT SLICE — Implement ONLY D-3B: TEACHER COMPENSATION VISIBILITY")
**Status:** IMPLEMENTED + VERIFIED. Execution STOPPED at the mandated boundary.

**Governance status as declared by the owner in the re-issue:**

| Decision | Status | Consequence for this act |
|---|---|---|
| **D-1** (Director / Manager / Financial Officer / Receptionist as real roles) | **GOVERNANCE BLOCKED** — 85/93 permissions are `NOT_DEFINED`; creating incomplete canonical roles could cause `_reconcile_permissions` to remove live permissions | No role created, renamed, migrated or re-scoped |
| **D-2** (Person → Teacher identity) | **GOVERNANCE BLOCKED** — Person-first conflicts with ADR-037 §18.8 and ADR-041 §14; email correlation is not an authorized deterministic mapping key | No Person aggregate, no `teachers.person_id`, no migration, no backfill, no login-claim change, no `teachers.user_id` workaround |
| **D-3A** (Teacher own-data scope) | **BLOCKED ON D-2** | Not started |
| **D-3B** (teacher compensation visibility) | **AUTHORIZED — the only act** | This report |

Accepted prerequisites, referenced but not re-opened here:
[`EDUNOVA_ROLE_PERMISSION_MATRIX_V1.md`](EDUNOVA_ROLE_PERMISSION_MATRIX_V1.md) (GAP-1) and
[`EDUNOVA_TEACHER_IDENTITY_GOVERNANCE_GAP.md`](EDUNOVA_TEACHER_IDENTITY_GOVERNANCE_GAP.md) (GAP-2).

---

## 1. Scope boundary as ruled

The GAP RESOLUTION RULING, re-affirmed by the D-3B re-issue, narrowed
immediate scope to **exactly one** code implementation: D-3B compensation
visibility. This report covers that act and nothing else.

| Item | Ruling | This act |
|---|---|---|
| D-3B compensation visibility | **ONLY code implementation allowed** | ✅ DONE |
| D-1 role migration (Director/Manager/Financial Officer/Receptionist as real roles) | GOVERNANCE BLOCKED | ❌ NOT DONE |
| D-2 Person → Teacher (`teachers.person_id`, Person aggregate, migration, backfill, JWT/login-claim change, email-based mapping, `teachers.user_id` workaround) | GOVERNANCE BLOCKED | ❌ NOT DONE |
| D-3A Teacher own-data scope | BLOCKED ON D-2 | ❌ NOT DONE |
| D-5 Operations Center | FORBIDDEN now | ❌ NOT DONE |
| Guardian Portal | FORBIDDEN now | ❌ NOT DONE |
| D-4 union model (no deny, no precedence, no workspace authz) | KEEP AS IS | ✅ UNCHANGED |
| Attendance V1 (Receptionist records; Teacher = `attendance.view` only) | KEEP AS IS | ✅ UNCHANGED |
| School Admin compensation capability | **MUST be retained during transition** | ✅ RETAINED |
| School Admin role identity | **MUST NOT be modified** | ✅ UNCHANGED |
| Any current School Admin permission | **MUST NOT be removed** | ✅ NONE REMOVED |
| Existing authorization assignments | **MUST NOT change silently** | ✅ UNCHANGED (see §3.4) |

### 1.1 Transition rule implemented, exactly as ruled

| Actor | Ruled | Mechanism in this act |
|---|---|---|
| School Admin | **YES** | Holds `teachers.compensation.view` via the shared operational matrix |
| Future Director | **YES** | Will hold the code when D-1 creates the role; mechanism certified by test today |
| Future Manager / Financial Officer | **YES** | Same |
| Receptionist | **NO** | Not a baseline role; does not receive the code |
| Teacher | **NO** | Canonical 6-code spec omits the code; a hand-grant is pruned by reconciliation |

No role was renamed, migrated, deleted or re-scoped. No Director / Manager /
Receptionist role was created. No migration was written. No login-claim/JWT
shape changed. No seed was executed against any database. No destructive git
or DB operation was performed. No unrelated dirty file was touched.

---

## 2. Mandated pre-implementation verifications

The ruling required five verifications *before* implementing. All five were
executed against the live codebase.

### 2.1 Canonical permission naming convention — VERIFIED

`app/domains/identity/value_objects/permission_code.py` validates
`PermissionCode` against the pattern `<module>.<action>[.<resource>][.<scope>]`
— each dot-separated segment must match `^[a-z0-9_]+$`, with a minimum of two
segments. **There is no whitelist / enum of allowed codes.**

`teachers.compensation.view` is a well-formed 3-segment code
(`teachers` / `compensation` / `view`) and therefore requires **no change to
the value object, no new enum member, and no registry entry**. It is
accepted by construction.

### 2.2 Existing permission registry — VERIFIED

There is no central permission *registry* table or whitelist to extend. The
authoritative *matrix* is the seed script
`backend/scripts/seed_identity_roles.py`, which declares the canonical code
set per baseline role. Permission definition is data-driven: a code exists
because a role holds it.

### 2.3 Current School Admin grant — VERIFIED

Before this act, the `School Admin` baseline spec was the full
`OPERATIONAL_CANONICAL_CODES` tuple (92 codes), which is *shared* with the
`super_admin` spec. School Admin already had `teachers.view`,
`teachers.create`, `teachers.update` — and salary was exposed to **any**
`teachers.view` holder, which is precisely the leak.

### 2.4 Existing Teacher / Receptionist grants — VERIFIED

* **Teacher** baseline spec is exactly **6** codes:
  `students.view`, `students.update`, `teachers.view`, `attendance.view`,
  `teaching.view`, `teaching.update`.
  → Teacher holds `teachers.view` and therefore **was** seeing salary. This
  is the concrete leak D-3B closes.
* **Receptionist** is **not a baseline seed role**. It exists only as an
  operator-created (non-baseline) role. The seed's `_reconcile_permissions`
  never touches non-baseline roles, so nothing about Receptionist was
  altered. Receptionist does not receive the new code.

### 2.5 Compensation-isolation tests — ADDED

See §4 and §5.

---

## 3. Changes made

### 3.1 Canonical permission introduced — `backend/scripts/seed_identity_roles.py`

`"teachers.compensation.view"` was added to `OPERATIONAL_CANONICAL_CODES`
(immediately after `teachers.update`), with an explanatory comment recording
that School Admin retains it during the transition and that the Teacher spec
deliberately omits it.

Because `OPERATIONAL_CANONICAL_CODES` is shared by the `super_admin` and
`School Admin` specs, exactly those two baseline roles gain the code.

The stale module docstring (`super_admin (27) / School Admin (55) /
Teacher (8)`) was corrected to the true post-D-3B matrix.

**Canonical matrix movement:**

| Role | Before | After |
|---|---|---|
| `super_admin` | 92 | **93** |
| `School Admin` | 92 | **93** |
| `Teacher` | 6 | **6** (unchanged — no compensation) |
| **Total assignments** | 190 | **192** |

`super_admin` reaches the code through *enumeration* of the full operational
matrix (BOARD DECISION L2), not through a role-name bypass.

### 3.2 Backend — the security boundary — `backend/app/api/v1/teachers.py`

The gate is a single ordinary permission check:

```python
COMPENSATION_VIEW_CODE = "teachers.compensation.view"

def _can_view_compensation(current_user: ICurrentUser) -> bool:
    return current_user.has_permission(COMPENSATION_VIEW_CODE)
```

`_to_teacher_response(dto)` became
`_to_teacher_response(dto, *, can_view_compensation: bool)` and redacts:

```python
salary = dto.salary if can_view_compensation else None
```

All **four** call sites now pass the gate result:

| Endpoint | Gating permission | Compensation gate |
|---|---|---|
| `POST /teachers/` | `teachers.create` | `_can_view_compensation(current_user)` |
| `GET /teachers/{teacher_id}` | `teachers.view` | `_can_view_compensation(current_user)` |
| `GET /teachers/` (list) | `teachers.view` | computed once, applied per item |
| `PUT /teachers/{teacher_id}` | `teachers.update` | `_can_view_compensation(current_user)` |

`teachers.view` alone no longer discloses salary anywhere on this surface.

**Why `has_permission` is the correct role-name-free gate.**
`app/infrastructure/current_user.py` implements
`has_permission(code) -> self._is_system or code in self._permissions`,
where `_permissions` is the login-time claims snapshot (TECH-003). There is
**no role-name branch in this class** — `super_admin` passes because the
snapshot enumerates the full operational matrix, not because of its name.
This satisfies acceptance criterion 9 by construction: the ruling's forbidden
constructs (`if role == "Teacher"`, `if role == "School Admin"`) cannot arise
from a code-membership test. A repository grep of `teachers.py` for
`has_role`, `role_names`, `require_role`, `== "Teacher"`, `== "School Admin"`
returns **no matches**.

**Disclosure form: `salary: null`, not key-removal.** The redaction emits the
declared field as `null`. This is the direct application of the ruling's
serialization constraint — *"If the current API schema makes conditional
response fields difficult, do not invent a new serialization architecture.
Use the smallest safe change compatible with the existing API."* Rationale:

* `TeacherResponse.salary` is typed `Decimal | None`; `None` is already a
  valid, declared "nothing to disclose" state.
* This preserves the ADR-041 §9 **response-shape legacy-parity** invariant
  that this router treats as architectural law — the response shape must not
  vary by caller.
* Achieving literal key-absence would require returning a raw `JSONResponse`
  and bypassing `response_model` on all four endpoints, i.e. deliberately
  diverging the wire shape from the declared schema — a new serialization
  architecture, which the ruling forbids.

The security property the ruling actually demands is upheld and is proven
**interpretation-independently**: the acceptance tests assert both
`body["salary"] is None` **and** that the salary *figure* (`"80000"`) does
not appear anywhere in the raw response text. No compensation value reaches
an unauthorized caller.

### 3.3 Frontend — second layer — `frontend/src/screens/TeacherDetail.tsx`

```tsx
const canViewCompensation = user?.permissions?.includes('teachers.compensation.view') ?? false
```

The previously **unconditional** `<DetailItem label="Salary" …>` — which
carried a `NOT_DECIDED (T-8/GD-6)` marker — is now gated:

```tsx
{canViewCompensation ? (
  <DetailItem label="Salary" value={teacher.salary == null ? '—' : String(teacher.salary)} />
) : null}
```

The row is **removed**, not blanked, so an unauthorized caller sees no
"Salary —" row implying a hidden value. Per the ruling, **the backend
remains the security boundary**; this gate is UI consistency only.

### 3.4 No silent authorization change

The ruling forbade silently changing existing authorization assignments.
Two consequences were verified rather than assumed:

* **School Admin gains, loses nothing.** The code is *added* to the shared
  operational matrix. School Admin's compensation visibility is preserved
  exactly as mandated, pending a safe School Admin → Director provisioning
  path (D-1, not in scope).
* **Non-baseline roles are untouched.** `_reconcile_permissions` prunes only
  against a *baseline* role's canonical matrix. Operator-created roles
  (including Receptionist) are never reconciled, so no operator grant was
  silently removed. Conversely, a hand-grant of the code to the baseline
  `Teacher` role **is** pruned on the next seed run — this is asserted as a
  test, not assumed.

---

## 4. The 10 mandated proofs → evidence

Numbering follows the owner's re-issued D-3B mandate verbatim.

Backend: `backend/tests/api/business/test_teacher_compensation_isolation.py`
(17 tests, self-contained harness: Identity login → tenant switch →
permission evaluation → business endpoint, matching the certified
`test_business_authorization` shape).
Frontend: `frontend/src/screens/Teachers.test.tsx`.

| # | Owner acceptance criterion | Test | Result |
|---|---|---|---|
| 1 | School Admin **can** view salary during transition | `TestAuthorizedRolesReadSalary::test_school_admin_reads_salary_during_transition` + `::test_role_holding_compensation_view_reads_salary[School Admin]` | ✅ PASS |
| 2 | Teacher **cannot** view salary | `TestUnauthorizedRolesCannotReadSalary::test_teacher_cannot_read_salary` (provisioned with the exact canonical 6-code Teacher spec) | ✅ PASS |
| 3 | Receptionist **cannot** view salary | `TestUnauthorizedRolesCannotReadSalary::test_receptionist_cannot_read_salary` | ✅ PASS |
| 4 | `teachers.view` alone does not expose salary | `TestUnauthorizedRolesCannotReadSalary::test_teachers_view_alone_does_not_expose_salary` | ✅ PASS |
| 5 | `teachers.compensation.view` allows salary | `TestAuthorizedRolesReadSalary::test_role_holding_compensation_view_reads_salary[Director\|Manager\|Financial Officer\|School Admin]`, `::test_director_can_read_salary`, `::test_manager_financial_officer_can_read_salary` | ✅ PASS |
| 6 | Backend response omits salary when unauthorized | `TestBackendResponseWithholdsSalary::test_unauthorized_get_body_has_no_salary_figure`, `::test_unauthorized_list_body_has_no_salary_figure` (assert `salary is None` **and** `"80000" not in resp.text`); control: `::test_authorized_body_does_carry_the_salary_figure` | ✅ PASS |
| 7 | Frontend hides salary without the compensation permission | `Teachers.test.tsx` → `TeacherDetail compensation gate (acceptance criterion 7)` → `does NOT render the Salary row when the caller lacks teachers.compensation.view` (+ positive counterpart) | ✅ PASS |
| 8 | Tenant isolation remains intact | `TestTenantIsolationIntactUnderGate::test_cross_tenant_get_is_403_even_for_compensation_holder`, `::test_own_tenant_disclosure_still_scoped` | ✅ PASS |
| 9 | **No role-name authorization branch exists** | `TestNoRoleNameBranch::test_role_named_receptionist_but_holding_code_reads_salary`, `::test_role_named_director_but_lacking_code_cannot_read_salary`; plus the static grep in §3.2 (`has_role` / `role_names` / `require_role` / `== "Teacher"` / `== "School Admin"` → no matches) | ✅ PASS |
| 10 | **Existing teacher API behaviour remains intact** | Full backend regression `pytest -q` → **4346 passed, 4 skipped, 0 failed**; plus the 143-test affected set (§5), incl. `test_teacher_anchor.py` contract tests, `test_business_authorization.py`, `test_teacher_assignment_api.py` | ✅ PASS |

### Why criterion 9 is proven, not merely claimed

Criterion 9 is tested **adversarially**: role names and permission codes are
bound in opposition.

* A role literally named **`Receptionist`** that *carries* the code **CAN**
  read salary → impossible if a role-name *deny* branch existed.
* A role literally named **`Director`** that *lacks* the code **CANNOT**
  read salary → impossible if a role-name *allow* branch existed.

Only the permission code decides. This is consistent with claims-only
authorization (ADR-027 §10) and the D-4 union model (no deny, no
precedence).

Note on criterion 5: `Director`, `Manager` and `Financial Officer` are **not
yet seeded baseline roles** (D-1 is GOVERNANCE BLOCKED). They are provisioned
in the tests as roles carrying the canonical code, which is precisely what a
future D-1 migration will produce. The tests therefore certify the
*mechanism* the canonical roles will use, **without creating or migrating any
role**, as ruled.

---

## 5. Verification executed

All four verification classes named in the ruling were run, and re-run after
the final documentation pass:

| # | Ruled verification | Command | Result |
|---|---|---|---|
| 1 | Focused backend tests | `pytest tests/api/business/test_teacher_compensation_isolation.py -q` | **17 passed** |
| 2 | Affected API tests | `pytest tests/api/business/test_teacher_anchor.py tests/api/business/test_business_authorization.py tests/infrastructure/identity/test_seed_identity_roles.py tests/api/identity/test_seed_super_admin_enumeration.py tests/api/identity/test_identity_endpoints.py -q` | **143 passed** |
| 3 | Frontend tests | `npx vitest run` | **562 passed / 45 files** |
| 4 | TypeScript typecheck | `npx tsc --noEmit` | **clean, exit 0, 0 errors** |
| + | Backend full regression (criterion 10) | `pytest -q` | **4346 passed, 4 skipped, 0 failed** (12m42s) |
| + | Earlier affected-set run | `pytest … test_teacher_assignment_api.py -q` | **129 passed** |

The full backend suite was run — not just the affected files — because the
canonical matrix moved 190 → 192 assignments, a global constant. Zero
regressions. The 4 skips are pre-existing and unrelated to this act.

**Prohibitions observed during verification:** the seed script was *edited*
but **never executed** against the live or dev database; no role assignment
was changed; School Admin was not migrated; no Alembic revision was created
(`ls backend/alembic/versions | grep -i "compensation\|salary"` → none); D-1
and D-2 were not touched.

### 5.1 Blast-radius updates required by the 92 → 93 matrix move

A repository-wide search for the affected constants confirmed the blast
radius is exactly three existing test files; all were updated and re-run.

* **`backend/tests/infrastructure/identity/test_seed_identity_roles.py`** —
  `TOTAL_CANONICAL` 190 → **192**; `CANONICAL_BY_ROLE` 92/92/6 → **93/93/6**;
  two test names renamed `…_190_…` → `…_192_…`; D-3B paragraph added to the
  module docstring. Added `TestCompensationViewOwnerDecision` (7 tests):
  School Admin holds it; `super_admin` enumerates it; Teacher does not hold
  it; the code is an ordinary `PermissionCode`; holders are **exactly**
  `{super_admin, School Admin}`; a hand-grant to baseline `Teacher` **is
  pruned** by reconciliation; `teachers.view` does not imply it.
* **`backend/tests/api/identity/test_seed_super_admin_enumeration.py`** —
  three `== 92` assertions → `== 93`. `test_canonical_completeness`
  (`super_admin == all_operational == School Admin`) still holds because
  Teacher ⊆ School Admin.
* **`backend/tests/api/business/test_teacher_anchor.py`** — the
  `admin_token` fixture (a School Admin) gained
  `"teachers.compensation.view"` so `test_update_preserves_contract_fields`
  keeps asserting `data["salary"] == "95000.00"`. This mirrors reality: the
  real seeded School Admin now holds the code. The `Teacher` role seeded by
  that fixture keeps its 6 codes.

### 5.2 Surface explicitly *not* changed

`backend/tests/api/business/test_teacher_assignment_api.py` →
`TestNoCompensationIsExposed` guards the **Group/Teacher-assignment**
projection, which already strips compensation entirely. That is a different
surface with a different rule (never disclose) and was correctly left
untouched. It passes unchanged.

---

## 6. Files touched

| File | Change |
|---|---|
| `backend/scripts/seed_identity_roles.py` | +`teachers.compensation.view` in `OPERATIONAL_CANONICAL_CODES`; docstring matrix corrected. **Canonical list only — NOT executed against any database.** |
| `backend/app/api/v1/teachers.py` | `COMPENSATION_VIEW_CODE`, `_can_view_compensation()`, redaction in `_to_teacher_response`, 4 call sites |
| `frontend/src/screens/TeacherDetail.tsx` | `canViewCompensation` gate replaces the unconditional Salary row (retires the `NOT_DECIDED T-8/GD-6` marker) |
| `backend/tests/api/business/test_teacher_compensation_isolation.py` | **NEW** — the acceptance suite (17 tests); criterion labels aligned to the re-issued 10-item list |
| `backend/tests/infrastructure/identity/test_seed_identity_roles.py` | counts 190→192, 92/92/6→93/93/6; `TestCompensationViewOwnerDecision` |
| `backend/tests/api/identity/test_seed_super_admin_enumeration.py` | `== 92` → `== 93` (×3) |
| `backend/tests/api/business/test_teacher_anchor.py` | `admin_token` fixture gains the compensation code |
| `frontend/src/screens/Teachers.test.tsx` | **NEW** describe block — frontend compensation gate (acceptance criterion 7) |

No other file was modified. No migration was created. No dirty file outside
this list was touched. Nothing was staged or committed: the working tree
carries a large volume of **pre-existing** unrelated modifications from other
work streams, and the standing safety constraint is *"Do not touch unrelated
dirty files."*

---

## 7. Residual items — deliberately left OPEN (owner decisions required)

These are **not** defects of this act; each is explicitly out of scope per
the ruling and is recorded here so nothing is lost. Items that depend on D-1
cannot proceed until the role/permission matrix is defined — GAP-1 found
85 of 93 permissions `NOT_DEFINED`, which is why the owner declared D-1
GOVERNANCE BLOCKED.

1. **School Admin still holds compensation.** Mandated for the transition.
   Removal requires the D-1 School Admin → Director migration/provisioning
   path to exist first. **Do not prune it before then.**
2. **`Director` / `Manager` / `Financial Officer` are not seeded roles.**
   The canonical code exists and the mechanism is certified, but the roles
   themselves arrive with D-1.
3. **`Receptionist` is not a baseline seed role.** It is operator-created.
   Its exclusion from compensation is therefore *by absence*, and holds only
   as long as no operator grants the code. Making it a guaranteed NO needs
   D-1 to promote Receptionist to a baseline role with a canonical matrix.
4. **Teacher own-data scope (D-3A) is absent.** A Teacher cannot read *any*
   salary, including a hypothetical "own" salary. Out of scope.
5. **`salary` remains writable via `teachers.update`.** D-3B, as ruled,
   governs **read** disclosure (`teachers.compensation.view`). No
   compensation-*write* permission was invented, because the ruling did not
   authorize one. A caller holding `teachers.update` can still set salary,
   and — if they lack the view code — the PUT response redacts the value
   they just wrote. **This asymmetry is flagged for an owner decision** (a
   future `teachers.compensation.update`); it was **not** implemented here,
   as inventing it would exceed the mandate.
6. **Existing tokens are stale until re-login.** Permissions are a
   login-time claims snapshot (TECH-003), so School Admins holding
   pre-seed tokens will not carry the new code until their next login /
   tenant switch. This is the established, unchanged claim-refresh
   behaviour — not introduced by D-3B.

---

## 8. Conclusion

D-3B is implemented at both layers, the backend remains the security
boundary, all 10 mandated proofs are satisfied by test, and the focused
backend suite, the affected API suites, the full frontend suite and the
TypeScript typecheck are green.

Nothing outside D-3B was executed. D-1, D-2 and D-3A remain **BLOCKED** per
the owner's declaration; no Person aggregate, `teachers.person_id`,
migration, backfill, login-claim change, email-based identity mapping or
`teachers.user_id` workaround was created. No Director / Manager /
Receptionist role was created or migrated; School Admin's role identity is
unchanged and none of its permissions were removed.

The two accepted governance documents that gated this act are
[`EDUNOVA_ROLE_PERMISSION_MATRIX_V1.md`](EDUNOVA_ROLE_PERMISSION_MATRIX_V1.md)
(GAP-1) and
[`EDUNOVA_TEACHER_IDENTITY_GOVERNANCE_GAP.md`](EDUNOVA_TEACHER_IDENTITY_GOVERNANCE_GAP.md)
(GAP-2); both are documentation only and contain no implementation.

---

```
TEACHER COMPENSATION = COMPLETE

D-1 = BLOCKED
D-2 = BLOCKED
D-3A = BLOCKED

CODE CHANGED = YES (backend/app/api/v1/teachers.py; frontend/src/screens/TeacherDetail.tsx)
DATABASE CHANGED = NO
MIGRATION CREATED = NO
SEED CHANGED = YES (backend/scripts/seed_identity_roles.py — canonical permission list only; NOT executed against any database)
TESTS CHANGED = YES (1 new file: test_teacher_compensation_isolation.py; 4 modified: test_seed_identity_roles.py, test_seed_super_admin_enumeration.py, test_teacher_anchor.py, Teachers.test.tsx)
STAGED = NO
COMMIT = NONE

STOP
```
